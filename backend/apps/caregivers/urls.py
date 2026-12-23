"""URL routes for the caregivers app."""
from django.urls import path

from .views import (
    CaregiverAvailabilityView,
    CaregiverDetailView,
    CaregiverExperienceView,
    CaregiverLanguagesView,
    CaregiverLocationView,
    CaregiverProfileManageView,
    CaregiverSearchView,
    CaregiverSkillsView,
    CaregiverVerificationDocumentsView,
    CaregiverVerificationStatusView,
)

urlpatterns = [
    # Public discovery & profile detail
    path("search/", CaregiverSearchView.as_view(), name="caregivers-search"),
    path("<int:caregiver_id>/", CaregiverDetailView.as_view(), name="caregivers-detail"),
    # Caregiver self-management endpoints
    path("me/profile/", CaregiverProfileManageView.as_view(), name="caregivers-me-profile"),
    path("me/skills/", CaregiverSkillsView.as_view(), name="caregivers-me-skills"),
    path("me/experience/", CaregiverExperienceView.as_view(), name="caregivers-me-experience"),
    path("me/languages/", CaregiverLanguagesView.as_view(), name="caregivers-me-languages"),
    path("me/location/", CaregiverLocationView.as_view(), name="caregivers-me-location"),
    path("me/availability/", CaregiverAvailabilityView.as_view(), name="caregivers-me-availability"),
    path(
        "me/verification/documents/",
        CaregiverVerificationDocumentsView.as_view(),
        name="caregivers-me-verification-documents",
    ),
    path(
        "me/verification/status/",
        CaregiverVerificationStatusView.as_view(),
        name="caregivers-me-verification-status",
    ),
]
