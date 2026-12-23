"""Django Admin registrations for reviews & moderation flags."""
from django.contrib import admin

from .models import Review, ReviewFlag


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "caregiver",
        "author",
        "rating",
        "is_public",
        "is_suspicious",
        "authenticity_score",
        "moderation_status",
        "created_at",
    )
    list_filter = ("rating", "is_public", "is_suspicious", "moderation_status")
    search_fields = ("headline", "comment", "author__email", "caregiver__user__email")


@admin.register(ReviewFlag)
class ReviewFlagAdmin(admin.ModelAdmin):
    list_display = ("review", "reason", "reported_by", "is_resolved", "created_at")
    list_filter = ("reason", "is_resolved")
    search_fields = ("details", "reported_by__email")
