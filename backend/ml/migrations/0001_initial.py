# Generated manually for fraud detection (Step 0)

from decimal import Decimal
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("accounts", "0019_remove_user_email_otp_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="DonationEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("account_age_days", models.PositiveIntegerField(blank=True, null=True)),
                ("email_domain", models.CharField(blank=True, default="", max_length=64)),
                ("phone_verified", models.BooleanField(blank=True, default=False, null=True)),
                ("kyc_verified", models.BooleanField(blank=True, default=False, null=True)),
                ("amount", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=12)),
                ("currency", models.CharField(blank=True, default="PKR", max_length=10)),
                ("payment_method", models.CharField(blank=True, default="", max_length=32)),
                ("status", models.CharField(blank=True, default="", max_length=20)),
                ("attempt_count", models.PositiveIntegerField(default=1)),
                ("ip_address", models.GenericIPAddressField(blank=True, null=True)),
                ("ip_country", models.CharField(blank=True, default="", max_length=8)),
                ("device_id", models.CharField(blank=True, default="", max_length=64)),
                ("user_agent_hash", models.CharField(blank=True, default="", max_length=64)),
                ("is_vpn_or_proxy", models.BooleanField(blank=True, null=True)),
                ("time_on_site_seconds_before_donate", models.PositiveIntegerField(blank=True, null=True)),
                ("num_page_views_before_donate", models.PositiveIntegerField(default=0)),
                ("is_first_time_donor", models.BooleanField(default=True)),
                ("donations_last_24h", models.PositiveIntegerField(default=0)),
                ("failed_payments_last_1h", models.PositiveIntegerField(default=0)),
                ("risk_score", models.FloatField(blank=True, null=True)),
                ("risk_level", models.CharField(blank=True, default="", max_length=12)),
                ("reasons", models.JSONField(blank=True, default=list)),
                ("model_version", models.CharField(blank=True, default="", max_length=64)),
                ("label", models.SmallIntegerField(blank=True, help_text="0=legit, 1=fraud", null=True)),
                ("label_reason", models.CharField(blank=True, default="", max_length=255)),
                ("labeled_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("campaign", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="donation_events", to="accounts.fundraiser")),
                ("donation", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="fraud_event", to="accounts.donation")),
                ("labeled_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="labeled_donation_events", to=settings.AUTH_USER_MODEL)),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="donation_events", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-created_at"],
                "verbose_name": "Donation event (fraud)",
                "verbose_name_plural": "Donation events (fraud)",
            },
        ),
    ]
