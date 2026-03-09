"""
One-time backfill: create DonationEvent rows from existing Donation rows
that don't have one yet. Use this so you can train the fraud model on
donations that happened before the ML logging was added.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import Donation
from ml.models import DonationEvent


class Command(BaseCommand):
    help = "Create DonationEvent records for Donations that don't have one (e.g. old data)."

    def handle(self, *args, **options):
        # Donations that don't have a linked DonationEvent yet (OneToOne reverse = fraud_event)
        # Include all Donations (even without fundraiser) so we don't miss any
        donations = Donation.objects.filter(fraud_event__isnull=True).order_by("created_at")
        total_donations = Donation.objects.count()
        self.stdout.write(f"Total Donations in DB: {total_donations}. Donations without DonationEvent: {donations.count()}")

        count = 0
        for d in donations:
            donor = d.donor
            campaign = getattr(d, "fundraiser", None)  # may be None for old data
            created = d.created_at
            now = created  # use donation time for "now" when computing age/counts

            account_age_days = None
            email_domain = ""
            if donor:
                account_age_days = max(0, (created - donor.date_joined).days)
                if donor.email and "@" in donor.email:
                    email_domain = donor.email.split("@")[-1].lower()
                    if email_domain not in ("gmail.com", "yahoo.com", "outlook.com", "hotmail.com"):
                        email_domain = "custom"

            # How many donations this donor had made before this one (at donation time)
            prev_donations = Donation.objects.filter(donor=donor, created_at__lt=created).count()
            is_first = prev_donations == 0
            donations_last_24h = Donation.objects.filter(
                donor=donor,
                created_at__gte=created - timezone.timedelta(hours=24),
                created_at__lte=created,
            ).count()

            DonationEvent.objects.create(
                user=donor,
                account_age_days=account_age_days,
                email_domain=email_domain,
                phone_verified=getattr(donor, "is_email_verified", False) if donor else False,
                kyc_verified=False,
                donation=d,
                campaign=campaign,
                amount=d.amount,
                currency="PKR",
                payment_method=d.payment_method or "",
                status="success",
                attempt_count=1,
                ip_address=None,
                ip_country="",
                device_id="",
                user_agent_hash="",
                is_vpn_or_proxy=None,
                time_on_site_seconds_before_donate=None,
                num_page_views_before_donate=0,
                is_first_time_donor=is_first,
                donations_last_24h=donations_last_24h,
                failed_payments_last_1h=0,
                risk_score=None,
                risk_level="",
                reasons=[],
                model_version="",
            )
            count += 1

        self.stdout.write(self.style.SUCCESS(f"Backfilled {count} DonationEvent(s). You can now run train_fraud_model."))
