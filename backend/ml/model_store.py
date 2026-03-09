"""
Paths and load/save for fraud model + metadata.
"""
import json
import os
from pathlib import Path

from django.conf import settings

MODEL_DIR = Path(settings.BASE_DIR) / "ml" / "saved_models"
MODEL_FILE = MODEL_DIR / "fraud_model.joblib"
METADATA_FILE = MODEL_DIR / "fraud_metadata.json"


def ensure_model_dir():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)


def load_model():
    """Load fitted IsolationForest (or None if not trained yet)."""
    import joblib
    if not MODEL_FILE.exists():
        return None
    return joblib.load(MODEL_FILE)


def save_model(model, metadata):
    """Save model and metadata (feature list, version, thresholds)."""
    import joblib
    ensure_model_dir()
    joblib.dump(model, MODEL_FILE)
    with open(METADATA_FILE, "w") as f:
        json.dump(metadata, f, indent=2)


def load_metadata():
    """Load training metadata or empty dict."""
    if not METADATA_FILE.exists():
        return {}
    with open(METADATA_FILE) as f:
        return json.load(f)
