"""URL routes for the admin_panel app."""
from django.urls import path

from .views import (
    AdminBookingsView,
    AdminCaregiversView,
    AdminCaregiverVisibilityView,
    AdminDashboardView,
    AdminMonitoringView,
    AdminReportsView,
    AdminUsersView,
    AdminUserStatusView,
    AdminVerificationDecisionView,
    AdminVerificationsView,
)

urlpatterns = [
    path("dashboard/", AdminDashboardView.as_view(), name="admin-dashboard"),
    path("users/", AdminUsersView.as_view(), name="admin-users"),
    path("users/<int:user_id>/status/", AdminUserStatusView.as_view(), name="admin-user-status"),
    path("caregivers/", AdminCaregiversView.as_view(), name="admin-caregivers"),
    path(
        "caregivers/<int:caregiver_id>/visibility/",
        AdminCaregiverVisibilityView.as_view(),
        name="admin-caregiver-visibility",
    ),
    path("verifications/", AdminVerificationsView.as_view(), name="admin-verifications"),
    path(
        "verifications/<int:verification_id>/decision/",
        AdminVerificationDecisionView.as_view(),
        name="admin-verification-decision",
    ),
    path("bookings/", AdminBookingsView.as_view(), name="admin-bookings"),
    path("reports/", AdminReportsView.as_view(), name="admin-reports"),
    path("monitoring/", AdminMonitoringView.as_view(), name="admin-monitoring"),
]
