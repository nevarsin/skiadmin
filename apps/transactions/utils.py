"""Transaction helpers.

Besides receipt delivery, this module owns the settings-driven policy for the
counselor discount: percentage and eligible article categories live in the
`Settings` key/value store so the club edits them from `/core/settings/`
without a deploy.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from io import BytesIO

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils.translation import gettext_lazy as _

from apps.articles.models import Article

COUNSELOR_DISCOUNT_ARTICLE_NAME = "Sconto consigliere"

DEFAULT_COUNSELOR_DISCOUNT_PERCENTAGE = Decimal("50")

# The discount itself and the membership fee (auto-added) can never be discounted.
DISCOUNTABLE_CATEGORIES = tuple(
    code for code, _label in Article.ARTICLE_CATEGORIES
    if code not in ("discount", "membership")
)

DEFAULT_COUNSELOR_DISCOUNT_CATEGORIES = frozenset(DISCOUNTABLE_CATEGORIES)

PERCENTAGE_KEY = "counselor_discount_percentage"
CATEGORIES_KEY = "counselor_discount_categories"


def send_receipt_via_email(transaction, transaction_lines, to_email):
    """
    Generate a receipt PDF and send it via email.
    """
    from django.template.loader import render_to_string
    # Imported here, not at module level: this module is pulled in by the signal
    # receivers, and weasyprint needs the system pango libs. Keeping it lazy means
    # manage.py commands boot without them, as in apps/associates/utils.py.
    from weasyprint import HTML

    # Render the PDF content
    html_string = render_to_string(
        "transactions/receipt.html",
        {"transaction": transaction, "transaction_lines": transaction_lines},
    )

    pdf_file = BytesIO()
    HTML(string=html_string,base_url=f"{settings.BASE_URL}/{settings.STATIC_ROOT}/").write_pdf(pdf_file)
    pdf_file.seek(0)

    # Build the email
    subject = _("Receipt %(id)s/%(year)s") % {"id": transaction.id, "year": transaction.date.year}
    body = _("Dear %(first_name)s %(last_name)s,\n\nPlease find attached your receipt.\n\nSci Club Tarcento"
    ) % {"first_name": transaction.associate.first_name.title(),"last_name": transaction.associate.last_name.title()}
    email = EmailMessage(subject, body, to=[to_email], cc=['info@sciclubtarcento.it'])
    email.attach(f"receipt_{transaction.id}-{transaction.date.year}.pdf", pdf_file.read(), "application/pdf")    
    email.send()


def counselor_discount_percentage():
    """Configured percentage, never raising.

    A missing key preserves the historical 50%; a malformed value disables the
    discount (0) because silently over-discounting is worse than not discounting.
    """
    from apps.core.models import Settings

    raw = Settings.get_value(PERCENTAGE_KEY)
    if raw is None:
        return DEFAULT_COUNSELOR_DISCOUNT_PERCENTAGE
    try:
        percentage = Decimal(str(raw).strip())
    except (InvalidOperation, ValueError):
        return Decimal("0")
    if not percentage.is_finite():
        return Decimal("0")
    return min(max(percentage, Decimal("0")), Decimal("100"))


def counselor_discount_categories():
    """Categories the discount applies to, as a set of valid Article codes."""
    from apps.core.models import Settings

    raw = Settings.get_value(CATEGORIES_KEY)
    if raw is None:
        return DEFAULT_COUNSELOR_DISCOUNT_CATEGORIES
    tokens = {token.strip() for token in str(raw).split(",")}
    return frozenset(token for token in tokens if token in DISCOUNTABLE_CATEGORIES)


def counselor_discount_amount(total):
    """Discount for an eligible total, rounded half-up to cents."""
    percentage = counselor_discount_percentage()
    return (Decimal(total) * percentage / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
