"""Django Admin registrations for bookings & child requirements."""
from django.contrib import admin

from .models import Booking, ChildRequirement


@admin.register(ChildRequirement)
class ChildRequirementAdmin(admin.ModelAdmin):
    list_display = ("child_name", "age_category", "parent", "language_preference", "max_hourly_rate")
    list_filter = ("age_category", "creative_play")
    search_fields = ("child_name", "parent__user__email")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "booking_ref",
        "parent",
        "caregiver",
        "session_date",
        "duration_hours",
        "total_amount",
        "status",
        "escrow_status",
    )
    list_filter = ("status", "escrow_status", "session_date")
    search_fields = ("booking_ref", "parent__email", "caregiver__user__email", "child_name")
