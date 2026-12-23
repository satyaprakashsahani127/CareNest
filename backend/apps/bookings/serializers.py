"""DRF serializers and pricing helpers for the bookings app.

Field names mirror frontend/parent/child_requirements.html, booking.html,
my_bookings.html, and frontend/caregiver/booking_requests.html.
ORM persistence is implemented in Phase 3.
"""
from decimal import Decimal

from rest_framework import serializers

AGE_CATEGORIES = (
    "Infant (0 - 12 Months)",
    "Toddler (1 - 3 Years)",
    "Preschooler (3 - 5 Years)",
    "School Age (6+ Years)",
)

SCHEDULE_TYPES = (
    "Part-Time (Morning slots, 3-4 days/week)",
    "Full-Time Nanny (Mon-Fri, 9am - 5pm)",
    "Weekend & Date Night Care",
    "Emergency / On-Call Babysitter",
)

BOOKING_ACTIONS = ("accept", "decline", "reschedule", "cancel", "start", "complete")


def calculate_booking_quote(hourly_rate, duration_hours):
    """Server-side booking cost calculation."""
    rate = Decimal(str(hourly_rate)).quantize(Decimal("0.01"))
    hours = int(duration_hours)
    subtotal = (rate * hours).quantize(Decimal("0.01"))
    guarantee_fee = Decimal("0.00")
    total = (subtotal + guarantee_fee).quantize(Decimal("0.01"))
    return {
        "hourly_rate": str(rate),
        "duration_hours": hours,
        "subtotal": str(subtotal),
        "guarantee_fee": str(guarantee_fee),
        "total": str(total),
        "currency": "INR",
    }


class ChildRequirementSerializer(serializers.Serializer):
    """Child profile, allergies, required skills, schedule & budget."""

    child_name = serializers.CharField(max_length=100)
    age_category = serializers.ChoiceField(choices=AGE_CATEGORIES)
    health_conditions = serializers.ListField(
        child=serializers.CharField(max_length=100), required=False, default=list
    )
    special_instructions = serializers.CharField(max_length=1500, required=False, allow_blank=True)
    required_certifications = serializers.ListField(
        child=serializers.CharField(max_length=100), required=False, default=list
    )
    language_preference = serializers.CharField(max_length=80, required=False, default="English")
    creative_play = serializers.BooleanField(required=False, default=False)
    typical_schedule = serializers.ChoiceField(
        choices=SCHEDULE_TYPES,
        required=False,
        default="Part-Time (Morning slots, 3-4 days/week)",
    )
    max_hourly_rate = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("100.00"),
        max_value=Decimal("2000.00"),
        default=Decimal("350.00"),
    )


class BookingQuoteSerializer(serializers.Serializer):
    """Validates inputs for live booking cost estimation."""

    hourly_rate = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("100.00"),
        max_value=Decimal("2000.00"),
    )
    duration_hours = serializers.IntegerField(min_value=1, max_value=12)


class BookingCreateSerializer(serializers.Serializer):
    """Validates booking checkout submission (frontend/parent/booking.html)."""

    caregiver_id = serializers.IntegerField(min_value=1)
    child_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    child_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    session_date = serializers.DateField()
    start_time = serializers.CharField(max_length=20)
    duration_hours = serializers.IntegerField(min_value=1, max_value=12)
    hourly_rate = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("100.00"),
        max_value=Decimal("2000.00"),
        required=False,
        default=Decimal("250.00"),
    )
    location = serializers.CharField(max_length=255)
    instructions = serializers.CharField(max_length=1500, required=False, allow_blank=True)
    emergency_phone = serializers.CharField(max_length=30)
    policy_accepted = serializers.BooleanField()

    def validate_policy_accepted(self, value):
        if not value:
            raise serializers.ValidationError(
                "You must confirm the child details and accept the Safety & Cancellation Policy."
            )
        return value

    def validate(self, attrs):
        if not attrs.get("child_id") and not attrs.get("child_name"):
            raise serializers.ValidationError(
                {"child_name": "Provide either child_id or child_name for the care recipient."}
            )
        return attrs


class BookingRescheduleSerializer(serializers.Serializer):
    """Validates booking reschedule requests."""

    new_date = serializers.DateField()
    new_start_time = serializers.CharField(max_length=20)
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)


class BookingActionSerializer(serializers.Serializer):
    """Optional note/reason payload for accept, decline, cancel, start, complete."""

    note = serializers.CharField(max_length=500, required=False, allow_blank=True)
