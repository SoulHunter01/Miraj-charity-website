"""
Build fraud payload from request + user + fundraiser, and create DonationEvent after donation.
"""
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from accounts.models import Donation, Fundraiser
from ml.models import DonationEvent
from ml.inference import get_risk_score


def _get_client_ip(request):
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR") or ""


def build_event_payload(request, fundraiser, amount, payment_method, **kwargs):
    """Build payload for fraud score and DonationEvent from request + context."""
    user = request.user
    now = timezone.now()
    ip = kwargs.get("ip_address") or _get_client_ip(request)
    device_id = (kwargs.get("device_id") or request.data.get("device_id") or "").strip()
    time_on_site = kwargs.get("time_on_site_seconds_before_donate")
    page_views = kwargs.get("num_page_views_before_donate", 0)

    account_age_days = None
    email_domain = ""
    if user:
        account_age_days = max(0, (now - user.date_joined).days)
        if user.email and "@" in user.email:
            email_domain = user.email.split("@")[-1].lower()
        if email_domain in ("gmail.com", "yahoo.com", "outlook.com", "hotmail.com"):
            pass
        else:
            email_domain = "custom"
    donations_24h = 0
    is_first = True
    if user:
        since_24h = now - timedelta(hours=24)
        donations_24h = Donation.objects.filter(
            donor=user, created_at__gte=since_24h
        ).count()
        is_first = not Donation.objects.filter(donor=user).exists()
    since_1h = now - timedelta(hours=1)
    failed_1h = DonationEvent.objects.filter(
        status="failed", created_at__gte=since_1h
    ).count()
    same_ip_24h = 0
    same_device_24h = 0
    if ip:
        same_ip_24h = DonationEvent.objects.filter(
            ip_address=ip, created_at__gte=now - timedelta(hours=24)
        ).count()
    if device_id:
        same_device_24h = DonationEvent.objects.filter(
            device_id=device_id, created_at__gte=now - timedelta(hours=24)
        ).count()

    payload = {
        "user_id": user.id if user else None,
        "campaign_id": fundraiser.id,
        "amount": amount,
        "currency": kwargs.get("currency", "PKR"),
        "payment_method": payment_method,
        "ip_address": ip,
        "device_id": device_id,
        "time_on_site_seconds_before_donate": time_on_site,
        "num_page_views_before_donate": page_views,
        "is_first_time_donor": is_first,
        "donations_last_24h": donations_24h,
        "failed_payments_last_1h": failed_1h,
        "donations_from_same_ip_24h": same_ip_24h,
        "donations_from_same_device_24h": same_device_24h,
        "ip_country_mismatch": False,
    }
    return payload, {
        "account_age_days": account_age_days,
        "email_domain": email_domain,
        "phone_verified": getattr(user, "is_email_verified", False) if user else False,
        "kyc_verified": False,
    }


def create_donation_event_and_get_risk(request, fundraiser, amount, payment_method, **kwargs):
    """
    Build payload, run fraud score, return (risk_result, extra_event_data).
    Caller creates Donation then DonationEvent with risk_result + donation_id.
    """
    payload, extra = build_event_payload(
        request, fundraiser, amount, payment_method, **kwargs
    )
    risk_result = get_risk_score(payload)
    return risk_result, payload, extra


def create_donation_event(
    donation,
    request,
    fundraiser,
    amount,
    payment_method,
    status="success",
    risk_result=None,
    payload=None,
    extra=None,
    **kwargs,
):
    """Create DonationEvent row linked to Donation after donation is created."""
    if payload is None or extra is None:
        payload, extra = build_event_payload(
            request, fundraiser, amount, payment_method, **kwargs
        )
    if risk_result is None:
        risk_result = get_risk_score(payload)

    ip = _get_client_ip(request)
    device_id = (kwargs.get("device_id") or (request.data.get("device_id") if request else "") or "").strip()
    user_agent = (request.META.get("HTTP_USER_AGENT") or "")[:500]
    user_agent_hash = str(hash(user_agent)) if user_agent else ""

    DonationEvent.objects.create(
        user=request.user if request and request.user else None,
        account_age_days=extra.get("account_age_days"),
        email_domain=extra.get("email_domain", ""),
        phone_verified=extra.get("phone_verified"),
        kyc_verified=extra.get("kyc_verified"),
        donation=donation,
        campaign=fundraiser,
        amount=amount,
        currency=payload.get("currency", "PKR"),
        payment_method=payment_method,
        status=status,
        attempt_count=1,
        ip_address=ip or None,
        ip_country="",
        device_id=device_id,
        user_agent_hash=user_agent_hash,
        is_vpn_or_proxy=None,
        time_on_site_seconds_before_donate=payload.get("time_on_site_seconds_before_donate"),
        num_page_views_before_donate=payload.get("num_page_views_before_donate", 0),
        is_first_time_donor=payload.get("is_first_time_donor", True),
        donations_last_24h=payload.get("donations_last_24h", 0),
        failed_payments_last_1h=payload.get("failed_payments_last_1h", 0),
        risk_score=risk_result.get("risk_score"),
        risk_level=risk_result.get("risk_level", ""),
        reasons=risk_result.get("reasons", []),
        model_version=risk_result.get("model_version", ""),
    )
