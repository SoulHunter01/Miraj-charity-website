"""
Feature engineering for fraud detection (Step 2).
build_features(event) returns a dict of numeric/boolean features for the model.
"""
import math
from decimal import Decimal


def _safe_float(x, default=0.0):
    if x is None:
        return default
    if isinstance(x, Decimal):
        return float(x)
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def _safe_int(x, default=0):
    if x is None:
        return default
    try:
        return int(x)
    except (TypeError, ValueError):
        return default


def build_features(event) -> dict:
    """
    Build numeric/boolean feature dict from a DonationEvent (or event-like dict).
    Used for both training (from DB) and inference (from API payload).
    """
    # Allow both model instance and dict (e.g. from request)
    if hasattr(event, "__dict__") and not isinstance(event, dict):
        e = {
            "account_age_days": getattr(event, "account_age_days", None),
            "amount": getattr(event, "amount", None),
            "time_on_site_seconds_before_donate": getattr(
                event, "time_on_site_seconds_before_donate", None
            ),
            "num_page_views_before_donate": getattr(event, "num_page_views_before_donate", 0),
            "is_first_time_donor": getattr(event, "is_first_time_donor", True),
            "donations_last_24h": getattr(event, "donations_last_24h", 0),
            "failed_payments_last_1h": getattr(event, "failed_payments_last_1h", 0),
            "donations_from_same_ip_24h": getattr(event, "donations_from_same_ip_24h", None),
            "donations_from_same_device_24h": getattr(
                event, "donations_from_same_device_24h", None
            ),
            "user_id": getattr(event, "user_id", None),
            "ip_country_mismatch": getattr(event, "ip_country_mismatch", None),
        }
    else:
        e = event

    account_age_days = _safe_int(e.get("account_age_days"), 0)
    amount = _safe_float(e.get("amount"), 0.0)
    time_on_site = _safe_int(e.get("time_on_site_seconds_before_donate"), 0)
    page_views = _safe_int(e.get("num_page_views_before_donate"), 0)
    is_first = bool(e.get("is_first_time_donor", True))
    donations_24h = _safe_int(e.get("donations_last_24h"), 0)
    failed_1h = _safe_int(e.get("failed_payments_last_1h"), 0)
    same_ip_24h = _safe_int(e.get("donations_from_same_ip_24h"), 0)
    same_device_24h = _safe_int(e.get("donations_from_same_device_24h"), 0)
    is_guest = e.get("user_id") is None or e.get("user_id") == ""
    ip_mismatch = bool(e.get("ip_country_mismatch", False))

    # amount_zscore_per_user: would need user history; placeholder 0 = average
    amount_zscore_per_user = 0.0

    return {
        "account_age_days": max(0, account_age_days),
        "amount": amount,
        "amount_zscore_per_user": amount_zscore_per_user,
        "time_on_site_seconds_before_donate": max(0, time_on_site),
        "num_page_views_before_donate": max(0, page_views),
        "is_first_time_donor": 1 if is_first else 0,
        "donations_last_24h": max(0, donations_24h),
        "failed_payments_last_1h": max(0, failed_1h),
        "donations_from_same_ip_24h": max(0, same_ip_24h),
        "donations_from_same_device_24h": max(0, same_device_24h),
        "is_guest": 1 if is_guest else 0,
        "ip_country_mismatch": 1 if ip_mismatch else 0,
    }


def get_feature_names_for_training():
    """Ordered list of feature names used by the model (must match build_features keys)."""
    return [
        "account_age_days",
        "amount",
        "amount_zscore_per_user",
        "time_on_site_seconds_before_donate",
        "num_page_views_before_donate",
        "is_first_time_donor",
        "donations_last_24h",
        "failed_payments_last_1h",
        "donations_from_same_ip_24h",
        "donations_from_same_device_24h",
        "is_guest",
        "ip_country_mismatch",
    ]
