from django.test import TestCase

from apps.core.models import Settings


class CounselorDiscountSeedTests(TestCase):

    def test_defaults_are_seeded(self):
        self.assertEqual(Settings.get_value("counselor_discount_percentage"), "50")
        self.assertEqual(
            Settings.get_value("counselor_discount_categories"),
            "gymnastics,skischool,tripfee,skipass,merchandising,donations",
        )
