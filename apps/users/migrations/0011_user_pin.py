# Generated manually for Phase 2: Local Edge Authentication

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0010_alter_user_is_platform_employee"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="pin",
            field=models.CharField(
                blank=True,
                help_text="Hashed 4-6 digit numeric PIN for cashier POS terminal quick login.",
                max_length=128,
                null=True,
                verbose_name="Cashier PIN",
            ),
        ),
    ]
