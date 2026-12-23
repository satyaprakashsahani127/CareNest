"""DRF serializers for CareNest accounts, auth, and profile endpoints.

Field names mirror frontend/public/register.html, login.html, and
frontend/parent/profile.html. ORM persistence is added in Phase 3.
"""
from rest_framework import serializers

PUBLIC_ROLES = ("parent", "caregiver")
ALL_ROLES = ("parent", "caregiver", "admin")


class RegisterSerializer(serializers.Serializer):
    """Validates dual-role registration payloads (Parent or Caregiver)."""

    role = serializers.ChoiceField(choices=PUBLIC_ROLES, default="parent")
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=30)
    city = serializers.CharField(max_length=120)
    postal_code = serializers.CharField(max_length=20)
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, min_length=8)
    terms_accepted = serializers.BooleanField()

    # Optional Parent-specific fields
    num_children = serializers.CharField(max_length=30, required=False, allow_blank=True)
    primary_child_age = serializers.CharField(max_length=40, required=False, allow_blank=True)
    special_needs = serializers.CharField(required=False, allow_blank=True)

    # Optional Caregiver-specific fields
    years_experience = serializers.CharField(max_length=40, required=False, allow_blank=True)
    hourly_rate = serializers.DecimalField(
        max_digits=6, decimal_places=2, min_value=100, max_value=2000, required=False
    )
    skills = serializers.ListField(
        child=serializers.CharField(max_length=60), required=False, default=list
    )

    def validate_email(self, value):
        return value.strip().lower()

    def validate_terms_accepted(self, value):
        if not value:
            raise serializers.ValidationError("You must accept the Terms of Service to register.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        return attrs


class LoginSerializer(serializers.Serializer):
    """Validates role-aware login requests."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    role = serializers.ChoiceField(choices=ALL_ROLES, default="parent")
    remember_me = serializers.BooleanField(required=False, default=True)

    def validate_email(self, value):
        return value.strip().lower()


class ForgotPasswordSerializer(serializers.Serializer):
    """Validates password reset request payloads."""

    email = serializers.EmailField()

    def validate_email(self, value):
        return value.strip().lower()


class UserProfileUpdateSerializer(serializers.Serializer):
    """Validates personal info, home address, emergency contact, and alerts."""

    first_name = serializers.CharField(max_length=100, required=False)
    last_name = serializers.CharField(max_length=100, required=False)
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(max_length=30, required=False)

    # Home address (used for AI proximity matching)
    street_address = serializers.CharField(max_length=255, required=False, allow_blank=True)
    apt_unit = serializers.CharField(max_length=50, required=False, allow_blank=True)
    city = serializers.CharField(max_length=120, required=False, allow_blank=True)
    state = serializers.CharField(max_length=60, required=False, allow_blank=True)
    postal_code = serializers.CharField(max_length=20, required=False, allow_blank=True)

    # Emergency contact
    emergency_contact_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    emergency_contact_relationship = serializers.CharField(max_length=60, required=False, allow_blank=True)
    emergency_contact_phone = serializers.CharField(max_length=30, required=False, allow_blank=True)

    # Notification preferences
    sms_alerts = serializers.BooleanField(required=False)
    email_recommendations = serializers.BooleanField(required=False)
