"""Django Admin registrations for CareNest accounts and role profiles."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import CaregiverProfile, ParentProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("-date_joined",)
    list_display = ("email", "first_name", "last_name", "role", "account_status", "is_staff", "date_joined")
    list_filter = ("role", "account_status", "is_staff", "is_active")
    search_fields = ("email", "first_name", "last_name", "city")

    fieldsets = (
        ("Credentials", {"fields": ("email", "password")}),
        ("Personal Info", {"fields": ("first_name", "last_name", "phone", "role", "account_status")}),
        ("Address", {"fields": ("street_address", "apt_unit", "city", "state", "postal_code")}),
        (
            "Emergency Contact",
            {
                "fields": (
                    "emergency_contact_name",
                    "emergency_contact_relationship",
                    "emergency_contact_phone",
                )
            },
        ),
        (
            "Preferences & Verification",
            {"fields": ("sms_alerts", "email_recommendations", "is_email_verified", "is_phone_verified")},
        ),
        (
            "Permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Important Dates", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "first_name", "last_name", "role", "password1", "password2"),
            },
        ),
    )


@admin.register(ParentProfile)
class ParentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "num_children", "primary_child_age", "is_id_verified", "created_at")
    list_filter = ("is_id_verified",)
    search_fields = ("user__email", "user__first_name", "user__last_name")


@admin.register(CaregiverProfile)
class CaregiverProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "hourly_rate",
        "travel_radius_miles",
        "verification_tier",
        "verification_status",
        "is_visible_in_search",
        "average_rating",
        "review_count",
    )
    list_filter = ("verification_tier", "verification_status", "is_visible_in_search")
    search_fields = ("user__email", "user__first_name", "user__last_name", "headline")
