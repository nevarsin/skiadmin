from django.test import TestCase
from django.urls import reverse

from apps.core.models import Settings


class CounselorDiscountSeedTests(TestCase):

    def test_defaults_are_seeded(self):
        self.assertEqual(Settings.get_value("counselor_discount_percentage"), "50")
        self.assertEqual(
            Settings.get_value("counselor_discount_categories"),
            "gymnastics,skischool,tripfee,skipass,merchandising,donations",
        )


class CounselorDiscountSettingsViewTests(TestCase):

    def setUp(self):
        Settings.objects.update_or_create(
            key="counselor_discount_percentage", defaults={"value": "50"},
        )
        Settings.objects.update_or_create(
            key="counselor_discount_categories",
            defaults={"value": "skipass,tripfee"},
        )

    def test_settings_page_renders_the_discount_card(self):
        response = self.client.get(reverse("manage_settings"))
        self.assertContains(response, "Counselor discount")
        self.assertContains(response, 'name="percentage"')
        self.assertContains(response, 'value="skipass"')

    def test_form_saves_percentage_and_categories(self):
        response = self.client.post(reverse("edit_counselor_discount"), {
            "percentage": "10",
            "categories": ["skipass", "merchandising"],
        })
        self.assertRedirects(response, reverse("manage_settings"))
        self.assertEqual(Settings.get_value("counselor_discount_percentage"), "10")
        self.assertEqual(
            Settings.get_value("counselor_discount_categories"), "skipass,merchandising",
        )

    def test_invalid_percentage_rerenders_with_the_error_and_changes_nothing(self):
        response = self.client.post(reverse("edit_counselor_discount"), {"percentage": "150"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("percentage", response.context["discount_form"].errors)
        self.assertEqual(Settings.get_value("counselor_discount_percentage"), "50")

    def test_raw_discount_keys_are_hidden_from_the_generic_table(self):
        response = self.client.get(reverse("manage_settings"))
        self.assertNotContains(response, "counselor_discount_percentage")
        self.assertNotContains(response, "counselor_discount_categories")

    def test_empty_categories_are_saved_as_an_empty_string(self):
        response = self.client.post(reverse("edit_counselor_discount"), {"percentage": "10"})
        self.assertRedirects(response, reverse("manage_settings"))
        self.assertEqual(Settings.get_value("counselor_discount_categories"), "")

    def test_fractional_stored_percentage_is_offered_as_an_integer(self):
        Settings.objects.update_or_create(
            key="counselor_discount_percentage", defaults={"value": "12.5"},
        )
        response = self.client.get(reverse("manage_settings"))
        self.assertEqual(response.context["discount_form"].initial["percentage"], 12)
