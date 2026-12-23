"""URL routes for the reviews app."""
from django.urls import path

from .views import (
    ReviewFlagView,
    ReviewListCreateView,
    ReviewModerateView,
    ReviewReplyView,
    ReviewScanPreviewView,
    SuspiciousReviewListView,
)

urlpatterns = [
    path("", ReviewListCreateView.as_view(), name="reviews-list-create"),
    path("scan/", ReviewScanPreviewView.as_view(), name="reviews-scan"),
    path("suspicious/", SuspiciousReviewListView.as_view(), name="reviews-suspicious"),
    path("<int:review_id>/reply/", ReviewReplyView.as_view(), name="reviews-reply"),
    path("<int:review_id>/flag/", ReviewFlagView.as_view(), name="reviews-flag"),
    path("<int:review_id>/moderate/", ReviewModerateView.as_view(), name="reviews-moderate"),
]
