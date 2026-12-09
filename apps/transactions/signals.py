from datetime import date
from decimal import Decimal

import logging

from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from apps.articles.models import MINOR_MEMBERSHIP_MAX_AGE, Article
from apps.transactions.models import Transaction, TransactionLine
from apps.transactions.utils import (
    COUNSELOR_DISCOUNT_ARTICLE_NAME,
    counselor_discount_amount,
    counselor_discount_categories,
    counselor_discount_percentage,
)

from apps.associates.utils import membership_expiration, send_membership_card_via_email

logger = logging.getLogger(__name__)


def _age_on(birth_date, today=None):
    """Full years elapsed between `birth_date` and `today` (default: today)."""
    today = today or date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))


def _current_membership_article(associate):
    """The membership fee article the Articles panel designates for this associate.

    Which article that is comes from the `is_current_membership_fee` /
    `is_current_minor_membership_fee` flags, so the season's articles are chosen
    in the Articles panel instead of being hardcoded here. Returns None when
    nothing is flagged.
    """
    if _age_on(associate.birth_date) <= MINOR_MEMBERSHIP_MAX_AGE:
        return Article.objects.filter(is_current_minor_membership_fee=True).first()
    return Article.objects.filter(is_current_membership_fee=True).first()


def _refresh_counselor_discount(transaction, associate):
    """Recompute the single counselor discount line from the eligible lines.

    Runs on every line save/delete. Lines in the `discount` category are skipped
    by the receivers, which is also what stops this from recursing.
    """
    if associate.membership_type != "counselor":
        return

    percentage = counselor_discount_percentage()
    categories = counselor_discount_categories()

    discount_lines = TransactionLine.objects.filter(
        transaction=transaction,
        associate=associate,
        article__category="discount",
    )

    def _clear():
        deleted, _ = discount_lines.delete()
        if deleted:
            transaction.update_total()

    if percentage <= 0 or not categories:
        _clear()
        return

    eligible_total = sum(
        (
            line.price * line.quantity
            for line in transaction.lines.filter(associate=associate).select_related("article")
            if line.article and line.article.category in categories
        ),
        Decimal("0"),
    )
    if eligible_total <= 0:
        _clear()
        return

    discount_article = Article.objects.filter(
        name=COUNSELOR_DISCOUNT_ARTICLE_NAME
    ).first()
    if discount_article is None:
        logger.warning(
            "Counselor discount article %r is missing: no discount line created.",
            COUNSELOR_DISCOUNT_ARTICLE_NAME,
        )
        return

    discount_lines.exclude(article=discount_article).delete()

    TransactionLine.objects.update_or_create(
        transaction=transaction,
        associate=associate,
        article=discount_article,
        defaults={"quantity": 1, "price": -counselor_discount_amount(eligible_total)},
    )


@receiver(post_save, sender=TransactionLine)
def create_membership_renewal(sender, instance, created, **kwargs):
    
    # Handle Transaction post-saving logic
    associate = instance.associate
    
    if not created or associate.active:
        return

    membership_article = _current_membership_article(associate)
    if membership_article is None:
        # No article flagged in the Articles panel: charge no fee and leave the
        # associate inactive rather than activating them for free.
        logger.warning(
            "No current membership fee article flagged for associate %s: "
            "set is_current_membership_fee (and is_current_minor_membership_fee "
            "for under-%ds) on the Articles panel.",
            associate.pk, MINOR_MEMBERSHIP_MAX_AGE,
        )
        return

    TransactionLine.objects.get_or_create(
        article=membership_article,
        associate=associate,
        transaction=instance.transaction,
        price=membership_article.price,
        line_total=membership_article.price,
        quantity=1,
    )

    associate.active = True
    associate.expiration_date = membership_expiration()
    associate.save(update_fields=["active", "expiration_date"])
    
    # Send membership card if not already sent
    if not associate.card_sent and associate.email:                
        send_membership_card_via_email(associate)


@receiver(post_save, sender=TransactionLine)
def refresh_counselor_discount_on_save(sender, instance, **kwargs):
    if instance.article and instance.article.category == "discount":
        return
    transaction = Transaction.objects.filter(pk=instance.transaction_id).first()
    if transaction is not None:
        _refresh_counselor_discount(transaction, instance.associate)


@receiver(post_delete, sender=TransactionLine)
def refresh_counselor_discount_on_delete(sender, instance, **kwargs):
    if instance.article and instance.article.category == "discount":
        return
    transaction = Transaction.objects.filter(pk=instance.transaction_id).first()
    if transaction is not None:
        _refresh_counselor_discount(transaction, instance.associate)
