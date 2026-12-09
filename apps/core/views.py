from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _

from apps.transactions.utils import (
    counselor_discount_categories,
    counselor_discount_percentage,
)

from .forms import CounselorDiscountForm, SettingsForm
from .models import Settings

COUNSELOR_DISCOUNT_KEYS = (
    "counselor_discount_percentage",
    "counselor_discount_categories",
)


def _discount_form():
    return CounselorDiscountForm(initial={
        "percentage": int(counselor_discount_percentage()),
        "categories": sorted(counselor_discount_categories()),
    })


def _settings_context(*, form=None, discount_form=None):
    return {
        "options": Settings.objects.exclude(key__in=COUNSELOR_DISCOUNT_KEYS),
        "form": form if form is not None else SettingsForm(),
        "discount_form": discount_form if discount_form is not None else _discount_form(),
    }


def manage_settings(request):
    if request.method == "POST":
        form = SettingsForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, _("Option added successfully."))
            return redirect("manage_settings")
        return render(request, "core/settings.html", _settings_context(form=form))
    return render(request, "core/settings.html", _settings_context())


def edit_counselor_discount(request):
    if request.method != "POST":
        return redirect("manage_settings")
    form = CounselorDiscountForm(request.POST)
    if not form.is_valid():
        return render(request, "core/settings.html", _settings_context(discount_form=form))
    Settings.objects.update_or_create(
        key="counselor_discount_percentage",
        defaults={"value": str(form.cleaned_data["percentage"])},
    )
    Settings.objects.update_or_create(
        key="counselor_discount_categories",
        defaults={"value": ",".join(form.cleaned_data["categories"])},
    )
    messages.success(request, _("Counselor discount updated."))
    return redirect("manage_settings")


def edit_settings(request, option_id):
    option = get_object_or_404(Settings, id=option_id)

    if request.method == "POST":
        option.value = request.POST.get("value", option.value)
        option.save()
        messages.success(request, _("Option updated successfully."))

    return redirect("manage_settings")

def delete_settings(request, option_id):
    option = get_object_or_404(Settings, id=option_id)
    option.delete()
    messages.success(request, _("Option deleted successfully."))
    return redirect("manage_settings")
