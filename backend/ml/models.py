"""
DonationEvent: one row per donation attempt (success or failed).
Used for fraud ML: feature building, training, and labeling.
"""
from decimal import Decimal
from django.conf import settings
from django.db import models


class DonationEvent(models.Model):
    """Minimum dataset for fraud detection (Step 0)."""

    # --- Identity / account ---
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="donation_events",
    )
    account_age_days = models.PositiveIntegerField(null=True, blank=True)
    email_domain = models.CharField(max_length=64, blank=True, default="")  # gmail, outlook, custom
    phone_verified = models.BooleanField(default=False, null=True, blank=True)
    kyc_verified = models.BooleanField(default=False, null=True, blank=True)

    # --- Transaction ---
    donation = models.OneToOneField(
        "accounts.Donation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fraud_event",
    )
    campaign = models.ForeignKey(
        "accounts.Fundraiser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="donation_events",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    currency = models.CharField(max_length=10, blank=True, default="PKR")
    payment_method = models.CharField(max_length=32, blank=True, default="")  # card, bank, wallet
    status = models.CharField(
        max_length=20,
        blank=True,
        default="",
    )  # initiated, success, failed, refunded, chargeback
    attempt_count = models.PositiveIntegerField(default=1)  # same session/user

    # --- Network / device ---
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    ip_country = models.CharField(max_length=8, blank=True, default="")
    device_id = models.CharField(max_length=64, blank=True, default="")
    user_agent_hash = models.CharField(max_length=64, blank=True, default="")
    is_vpn_or_proxy = models.BooleanField(null=True, blank=True)

    # --- Behavior ---
    time_on_site_seconds_before_donate = models.PositiveIntegerField(null=True, blank=True)
    num_page_views_before_donate = models.PositiveIntegerField(default=0)
    is_first_time_donor = models.BooleanField(default=True)
    donations_last_24h = models.PositiveIntegerField(default=0)
    failed_payments_last_1h = models.PositiveIntegerField(default=0)

    # --- ML output (filled after inference or training) ---
    risk_score = models.FloatField(null=True, blank=True)  # 0–1
    risk_level = models.CharField(
        max_length=12,
        blank=True,
        default="",
    )  # LOW, MED, HIGH
    reasons = models.JSONField(default=list, blank=True)  # list of strings
    model_version = models.CharField(max_length=64, blank=True, default="")

    # --- Label (for supervised ML later) ---
    label = models.SmallIntegerField(
        null=True,
        blank=True,
        help_text="0=legit, 1=fraud",
    )
    label_reason = models.CharField(max_length=255, blank=True, default="")
    labeled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="labeled_donation_events",
    )
    labeled_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Donation event (fraud)"
        verbose_name_plural = "Donation events (fraud)"

    def __str__(self):
        return f"DonationEvent #{self.id} amount={self.amount} risk={self.risk_level or '—'}"
