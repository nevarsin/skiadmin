from django.db import migrations

DEFAULTS = {
    "registration_notification_email": "info@sciclubtarcento.it",
}


def seed_registration_notification_settings(apps, schema_editor):
    Settings = apps.get_model("core", "Settings")
    for key, value in DEFAULTS.items():
        Settings.objects.get_or_create(key=key, defaults={"value": value})


def unseed_registration_notification_settings(apps, schema_editor):
    Settings = apps.get_model("core", "Settings")
    Settings.objects.filter(key__in=DEFAULTS).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0003_seed_health_certificate_settings"),
    ]

    operations = [
        migrations.RunPython(
            seed_registration_notification_settings,
            unseed_registration_notification_settings,
        ),
    ]
