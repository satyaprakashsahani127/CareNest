"""DRF serializers for the admin_panel app (Pages 31-40)."""
from rest_framework import serializers


class UserStatusUpdateSerializer(serializers.Serializer):
    """Validates administrator account status changes."""

    status = serializers.ChoiceField(choices=("active", "suspended", "banned"))
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)


class CaregiverVisibilitySerializer(serializers.Serializer):
    """Validates toggling caregiver search/recommendation visibility."""

    is_visible = serializers.BooleanField()
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class VerificationDecisionSerializer(serializers.Serializer):
    """Validates admin audit decisions for submitted caregiver documents."""

    decision = serializers.ChoiceField(
        choices=("approve_tier_1", "approve_tier_2", "approve_tier_3", "request_resubmission", "reject")
    )
    remarks = serializers.CharField(max_length=1000, required=False, allow_blank=True)
