"""Reviews, ratings, flags & NLP moderation ORM models (Phase 3 - Task 3)."""
from django.conf import settings
from django.db import models


class Review(models.Model):
    """Parent review linked to a caregiver (and optionally a completed booking)."""

    class ModerationStatus(models.TextChoices):
        PUBLISHED = "published", "Published"
        HIDDEN = "hidden", "Hidden"
        FLAGGED = "flagged", "Flagged for Audit"
        DELETED = "deleted", "Deleted"

    booking = models.OneToOneField(
        "bookings.Booking",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="review",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews_written",
    )
    caregiver = models.ForeignKey(
        "accounts.CaregiverProfile",
        on_delete=models.CASCADE,
        related_name="reviews_received",
    )
    rating = models.PositiveSmallIntegerField()
    punctuality_rating = models.PositiveSmallIntegerField(default=5)
    safety_rating = models.PositiveSmallIntegerField(default=5)
    allergy_protocol_rating = models.PositiveSmallIntegerField(null=True, blank=True)
    communication_rating = models.PositiveSmallIntegerField(null=True, blank=True)
    headline = models.CharField(max_length=160)
    comment = models.TextField()

    caregiver_reply = models.TextField(blank=True)
    replied_at = models.DateTimeField(null=True, blank=True)

    # Visibility & NLP authenticity metadata (populated in Phase 5)
    is_public = models.BooleanField(default=True, db_index=True)
    is_suspicious = models.BooleanField(default=False, db_index=True)
    authenticity_score = models.FloatField(null=True, blank=True)
    nlp_flags = models.JSONField(default=list, blank=True)
    nlp_model_version = models.CharField(max_length=50, blank=True)
    moderation_status = models.CharField(
        max_length=20,
        choices=ModerationStatus.choices,
        default=ModerationStatus.PUBLISHED,
        db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Review"
        verbose_name_plural = "Reviews"

    def __str__(self):
        return f"{self.rating}★ by {self.author.email} for {self.caregiver.user.email}"


class ReviewFlag(models.Model):
    """User or admin report flagging a review for moderation."""

    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name="flags")
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="review_flags_submitted",
    )
    reason = models.CharField(max_length=40)
    details = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=False, db_index=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="review_flags_resolved",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Review Flag"
        verbose_name_plural = "Review Flags"

    def __str__(self):
        return f"Flag<{self.reason}> on Review #{self.review_id}"
