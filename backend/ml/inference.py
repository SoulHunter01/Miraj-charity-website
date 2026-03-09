"""
Step 4 — Inference: build features from payload, run model, return risk_score, risk_level, reasons.
"""
import numpy as np
from scipy.special import expit

from ml.features import build_features, get_feature_names_for_training
from ml.model_store import load_model, load_metadata


def _anomaly_score_to_risk(anomaly_score: float) -> float:
    """Map IsolationForest decision_function (negative = anomalous) to 0-1 risk."""
    # decision_function: more negative = more anomalous -> we want higher risk
    return float(expit(-anomaly_score))


def get_risk_score(payload: dict) -> dict:
    """
    Compute fraud risk for a donation attempt.
    payload: dict with keys matching DonationEvent / API (user_id, amount, ip_address, etc.)
    Returns: { "risk_score", "risk_level", "reasons", "model_version" }
    """
    metadata = load_metadata()
    feature_names = metadata.get("feature_names") or get_feature_names_for_training()
    thresholds = metadata.get("thresholds") or {"high": 0.80, "med": 0.50}
    model_version = metadata.get("model_version", "none")

    feats = build_features(payload)
    X = np.array([[feats.get(k, 0) for k in feature_names]], dtype=np.float64)
    np.nan_to_num(X, copy=False, nan=0.0, posinf=0.0, neginf=0.0)

    model = load_model()
    if model is None:
        # No model trained yet: rule-based fallback
        return _rule_based_risk(payload, feats, model_version)

    anomaly_score = model.decision_function(X)[0]
    risk_score = _anomaly_score_to_risk(anomaly_score)
    risk_level = _score_to_level(risk_score, thresholds)
    reasons = _rule_based_reasons(payload, feats, risk_score)
    return {
        "risk_score": round(risk_score, 4),
        "risk_level": risk_level,
        "reasons": reasons,
        "model_version": model_version,
    }


def _score_to_level(score: float, thresholds: dict) -> str:
    high = float(thresholds.get("high", 0.80))
    med = float(thresholds.get("med", 0.50))
    if score >= high:
        return "HIGH"
    if score >= med:
        return "MED"
    return "LOW"


def _rule_based_risk(payload: dict, feats: dict, model_version: str) -> dict:
    """Fallback when no model: simple rules -> pseudo risk_score and reasons."""
    reasons = []
    score = 0.0

    if feats.get("is_first_time_donor") and feats.get("amount", 0) > 5000:
        score += 0.25
        reasons.append("New donor with high amount")
    if feats.get("time_on_site_seconds_before_donate", 0) < 30:
        score += 0.2
        reasons.append("Very low time on site before donating")
    if feats.get("donations_from_same_device_24h", 0) >= 3:
        score += 0.3
        reasons.append("Multiple donations from same device in last 24h")
    if feats.get("donations_from_same_ip_24h", 0) >= 3:
        score += 0.25
        reasons.append("Multiple donations from same IP in last 24h")
    if feats.get("failed_payments_last_1h", 0) >= 2:
        score += 0.2
        reasons.append("Multiple failed payment attempts in last hour")
    if feats.get("is_guest"):
        score += 0.1
        reasons.append("Guest or unauthenticated attempt")

    risk_score = min(1.0, score)
    if not reasons:
        reasons = ["No strong risk signals detected"]
    risk_level = _score_to_level(risk_score, {"high": 0.80, "med": 0.50})
    return {
        "risk_score": round(risk_score, 4),
        "risk_level": risk_level,
        "reasons": reasons,
        "model_version": model_version or "rule_based_v0",
    }


def _rule_based_reasons(payload: dict, feats: dict, risk_score: float) -> list:
    """Top contributing factors (rule-based, good for demo)."""
    reasons = []
    if feats.get("is_first_time_donor") and feats.get("amount", 0) > 3000:
        reasons.append("New account with high amount")
    if feats.get("donations_from_same_device_24h", 0) >= 2:
        reasons.append("Multiple donations from same device in last 24h")
    if feats.get("time_on_site_seconds_before_donate", 999) < 60:
        reasons.append("Very low time on site before donating")
    if feats.get("donations_from_same_ip_24h", 0) >= 2:
        reasons.append("Multiple donations from same IP in last 24h")
    if feats.get("failed_payments_last_1h", 0) >= 1:
        reasons.append("Recent failed payment attempts")
    if risk_score >= 0.5 and not reasons:
        reasons.append("Unusual pattern vs. typical donations")
    return reasons[:5] if reasons else ["No strong risk factors"]
