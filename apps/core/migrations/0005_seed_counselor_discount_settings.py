from django.db import migrations

DEFAULTS = {
    "counselor_discount_percentage": "50",
    "counselor_discount_categories": (
        "gymnastics,skischool,tripfee,skipass,merchandising,donations"
    ),
}


def seed_counselor_discount_settings(apps, schema_editor):
    Settings = apps.get_model("core", "Settings")
    for key, value in DEFAULTS.items():
        Settings.objects.get_or_create(key=key, defaults={"value": value})


def unseed_counselor_discount_settings(apps, schema_editor):
    Settings = apps.get_model("core", "Settings")
    Settings.objects.filter(key__in=DEFAULTS).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0004_seed_registration_notification_settings"),
    ]

    operations = [
        migrations.RunPython(
            seed_counselor_discount_settings, unseed_counselor_discount_settings
        ),
    ]
