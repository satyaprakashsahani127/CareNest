"""Django Admin registration for AI recommendation logs."""
from django.contrib import admin

from .models import RecommendationLog


@admin.register(RecommendationLog)
class RecommendationLogAdmin(admin.ModelAdmin):
    list_display = ("id", "parent", "model_version", "content_weight", "collaborative_weight", "created_at")
    list_filter = ("model_version",)
    search_fields = ("parent__email",)
