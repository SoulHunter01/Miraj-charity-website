"""
Step 3 — Training script: python manage.py train_fraud_model
Pulls last N donation events, builds feature matrix, trains IsolationForest, saves model.
"""
import numpy as np
from django.core.management.base import BaseCommand
from django.utils import timezone

from ml.features import build_features, get_feature_names_for_training
from ml.model_store import save_model, ensure_model_dir
from ml.models import DonationEvent


class Command(BaseCommand):
    help = "Train fraud detection model (IsolationForest) on DonationEvent data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=10_000,
            help="Max number of DonationEvents to use for training (default 10000)",
        )
        # Use a custom flag name to avoid clashing with Django's built-in --version
        parser.add_argument(
            "--model-version",
            type=str,
            default=None,
            help="Model version string (default: date-based)",
        )

    def handle(self, *args, **options):
        limit = options["limit"]
        version = options["model_version"] or timezone.now().strftime("%Y-%m-%d_v0")

        qs = DonationEvent.objects.all().order_by("-created_at")[:limit]
        events = list(qs)
        if len(events) < 5:
            self.stdout.write(
                self.style.WARNING(
                    f"Only {len(events)} events found. Need at least 5 for training. "
                    "Run backfill_donation_events to create events from old Donations, or make more donations."
                )
            )
            return

        feature_names = get_feature_names_for_training()
        X_list = []
        for ev in events:
            feats = build_features(ev)
            X_list.append([feats.get(k, 0) for k in feature_names])
        X = np.array(X_list, dtype=np.float64)
        # Handle NaN/inf from DB nulls
        np.nan_to_num(X, copy=False, nan=0.0, posinf=0.0, neginf=0.0)

        from sklearn.ensemble import IsolationForest
        model = IsolationForest(
            contamination=0.05,
            random_state=42,
            n_estimators=100,
        )
        model.fit(X)

        ensure_model_dir()
        metadata = {
            "feature_names": feature_names,
            "model_version": version,
            "trained_at": timezone.now().isoformat(),
            "n_samples": len(events),
            "thresholds": {
                "high": 0.80,
                "med": 0.50,
            },
        }
        save_model(model, metadata)
        self.stdout.write(
            self.style.SUCCESS(
                f"Saved model version={version} (n_samples={len(events)}). "
                f"Model file: ml/saved_models/fraud_model.joblib"
            )
        )
