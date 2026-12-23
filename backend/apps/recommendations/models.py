"""AI recommendation history ORM model (Phase 3 - Task 3)."""
from django.conf import settings
from django.db import models


class RecommendationLog(models.Model):
    """Stores AI matching requests & ranked outputs for evaluation and analytics."""

    parent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recommendation_logs",
    )
    child_requirement = models.ForeignKey(
        "bookings.ChildRequirement",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recommendation_logs",
    )
    request_params = models.JSONField(default=dict, blank=True)
    results = models.JSONField(default=list, blank=True)
    content_weight = models.FloatField(default=0.6)
    collaborative_weight = models.FloatField(default=0.4)
    model_version = models.CharField(max_length=50, default="hybrid-v1")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Recommendation Log"
        verbose_name_plural = "Recommendation Logs"

    def __str__(self):
        return f"RecLog#{self.pk} ({self.model_version})"
