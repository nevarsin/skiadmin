from django import forms
from django.utils.translation import gettext_lazy as _

from apps.articles.models import Article
from apps.transactions.utils import DISCOUNTABLE_CATEGORIES

from .models import Settings


class SettingsForm(forms.ModelForm):
    class Meta:
        model = Settings
        fields = ["key", "value", "logo"]


class CounselorDiscountForm(forms.Form):
    percentage = forms.IntegerField(
        label=_("Discount percentage (%)"),
        min_value=0,
        max_value=100,
        help_text=_("0 turns the counselor discount off."),
    )
    categories = forms.MultipleChoiceField(
        label=_("Applies to categories"),
        choices=[
            (code, label)
            for code, label in Article.ARTICLE_CATEGORIES
            if code in DISCOUNTABLE_CATEGORIES
        ],
        widget=forms.CheckboxSelectMultiple,
        required=False,
        help_text=_("Counselors get the discount only on lines in these categories."),
    )
