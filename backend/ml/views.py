"""
Step 4 — Inference API: POST /api/ml/fraud-risk-score/
"""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ml.inference import get_risk_score


class FraudRiskScoreView(APIView):
    """
    POST /api/ml/fraud-risk-score/
    Input: donation attempt details (amount, user, device/IP, behavior).
    Output: risk_score (0–1), risk_level (LOW/MED/HIGH), reasons, model_version.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        payload = request.data or {}
        # Normalize keys from frontend (snake_case)
        user_id = request.user.id if request.user else None
        data = {
            "user_id": payload.get("user_id") or user_id,
            "donation_id": payload.get("donation_id"),
            "campaign_id": payload.get("campaign_id"),
            "amount": payload.get("amount"),
            "currency": (payload.get("currency") or "PKR").strip(),
            "payment_method": (payload.get("payment_method") or "").strip(),
            "ip_address": payload.get("ip_address"),
            "device_id": (payload.get("device_id") or "").strip(),
            "time_on_site_seconds_before_donate": payload.get("time_on_site_seconds_before_donate"),
            "num_page_views_before_donate": payload.get("num_page_views_before_donate"),
            "is_first_time_donor": payload.get("is_first_time_donor", True),
            "donations_last_24h": payload.get("donations_last_24h", 0),
            "failed_payments_last_1h": payload.get("failed_payments_last_1h", 0),
            "donations_from_same_ip_24h": payload.get("donations_from_same_ip_24h"),
            "donations_from_same_device_24h": payload.get("donations_from_same_device_24h"),
            "ip_country_mismatch": payload.get("ip_country_mismatch", False),
        }
        try:
            result = get_risk_score(data)
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": str(e), "risk_score": 0.0, "risk_level": "LOW", "reasons": []},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
