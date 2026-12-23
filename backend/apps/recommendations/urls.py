"""URL routes for the recommendations app."""
from django.urls import path

from .views import RecommendationMatchView, RecommendationStatusView

urlpatterns = [
    path("status/", RecommendationStatusView.as_view(), name="recommendations-status"),
    path("match/", RecommendationMatchView.as_view(), name="recommendations-match"),
]
