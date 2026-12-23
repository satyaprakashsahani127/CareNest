"""DRF serializers for the recommendations app (Phase 5 AI matching)."""
from decimal import Decimal

from rest_framework import serializers


class RecommendationRequestSerializer(serializers.Serializer):
    """Validates parameters for hybrid caregiver matching."""

    child_requirement_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    location = serializers.CharField(max_length=120, required=False, allow_blank=True)
    max_radius_miles = serializers.IntegerField(min_value=1, max_value=25, default=10)
    max_hourly_rate = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("100.00"),
        max_value=Decimal("2000.00"),
        required=False,
    )
    required_skills = serializers.ListField(
        child=serializers.CharField(max_length=80), required=False, default=list
    )
    content_weight = serializers.FloatField(min_value=0.0, max_value=1.0, default=0.6)
    collaborative_weight = serializers.FloatField(min_value=0.0, max_value=1.0, default=0.4)
    top_k = serializers.IntegerField(min_value=1, max_value=50, default=10)

    def validate(self, attrs):
        total_weight = attrs["content_weight"] + attrs["collaborative_weight"]
        if abs(total_weight - 1.0) > 0.01:
            raise serializers.ValidationError(
                "content_weight and collaborative_weight must sum to 1.0."
            )
        return attrs
