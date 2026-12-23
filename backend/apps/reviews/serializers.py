"""DRF serializers for the reviews app (parent, caregiver, and admin flows).

Field names mirror frontend/parent/reviews.html, caregiver/reviews.html,
admin/reviews.html, and admin/suspicious_reviews.html.
ORM persistence is implemented in Phase 3; NLP model inference in Phase 5.
"""
from rest_framework import serializers

MODERATION_ACTIONS = ("publish", "hide", "delete", "dismiss_flag", "ban_author")


class ReviewCreateSerializer(serializers.Serializer):
    """Validates a verified parent review submission."""

    booking_ref = serializers.CharField(max_length=32)
    caregiver_id = serializers.IntegerField(min_value=1)
    rating = serializers.IntegerField(min_value=1, max_value=5)
    punctuality_rating = serializers.IntegerField(min_value=1, max_value=5, default=5)
    safety_rating = serializers.IntegerField(min_value=1, max_value=5, default=5)
    allergy_protocol_rating = serializers.IntegerField(
        min_value=1, max_value=5, required=False, allow_null=True
    )
    communication_rating = serializers.IntegerField(
        min_value=1, max_value=5, required=False, allow_null=True
    )
    headline = serializers.CharField(max_length=160)
    comment = serializers.CharField(min_length=15, max_length=2000)


class ReviewScanSerializer(serializers.Serializer):
    """Validates input for the real-time review authenticity check preview."""

    text = serializers.CharField(min_length=1, max_length=2000)
    rating = serializers.IntegerField(min_value=1, max_value=5, required=False, default=5)


class ReviewReplySerializer(serializers.Serializer):
    """Validates a caregiver's public response to a parent review."""

    reply_text = serializers.CharField(min_length=5, max_length=1000)


class ReviewFlagSerializer(serializers.Serializer):
    """Validates user/admin reporting of a suspicious or unfair review."""

    reason = serializers.ChoiceField(
        choices=(
            "spam_or_fake",
            "harassment",
            "off_topic",
            "conflict_of_interest",
            "other",
        )
    )
    details = serializers.CharField(max_length=500, required=False, allow_blank=True)


class ReviewModerationSerializer(serializers.Serializer):
    """Validates administrator moderation actions."""

    action = serializers.ChoiceField(choices=MODERATION_ACTIONS)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)
