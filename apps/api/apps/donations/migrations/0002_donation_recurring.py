from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("donations", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="donation",
            name="frequency",
            field=models.CharField(
                choices=[("one_time", "One-time"), ("monthly", "Monthly")],
                db_index=True,
                default="one_time",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="donation",
            name="paystack_plan_code",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="donation",
            name="paystack_subscription_code",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.CreateModel(
            name="DonationPlan",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=160)),
                ("amount_minor", models.PositiveIntegerField()),
                ("currency", models.CharField(default="NGN", max_length=8)),
                ("interval", models.CharField(default="monthly", max_length=20)),
                ("paystack_plan_code", models.CharField(blank=True, max_length=120)),
                ("active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "ordering": ["-created_at"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("amount_minor", "currency", "interval"),
                        name="uniq_donation_plan_key",
                    )
                ],
            },
        ),
    ]
