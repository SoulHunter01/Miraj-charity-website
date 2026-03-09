from django.urls import path
from .views import FraudRiskScoreView

urlpatterns = [
    path("fraud-risk-score/", FraudRiskScoreView.as_view(), name="fraud-risk-score"),
]
