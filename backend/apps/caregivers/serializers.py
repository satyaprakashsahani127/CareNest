"""DRF serializers for the caregivers app (Pages 11-13 & Pages 19-27).

ORM models and persistence are implemented in Phase 3.
"""
from decimal import Decimal

from rest_framework import serializers

SKILL_CATEGORIES = (
    "Medical & Emergency Safety",
    "Developmental & Care",
    "Special Needs Support",
    "Educational & Tutoring",
)

PROFICIENCY_LEVELS = (
    "Basic",
    "Conversational",
    "Experienced",
    "Advanced",
    "Fluent",
    "Certified Expert",
    "Native / Bilingual",
)

DOCUMENT_TYPES = (
    ("govt_id", "Government Photo ID"),
    ("background_check", "Criminal Background Check"),
    ("cpr", "Pediatric CPR & First Aid"),
    ("degree", "Child Development Degree / Diploma"),
)

DAYS_OF_WEEK = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
TIME_SLOTS = ("morning", "afternoon", "evening")

ALLOWED_DOC_EXTENSIONS = (".pdf", ".jpg", ".jpeg", ".png")
MAX_DOC_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


class CaregiverProfileSerializer(serializers.Serializer):
    """Caregiver bio, headline, and pricing (frontend/caregiver/profile.html)."""

    first_name = serializers.CharField(max_length=100, required=False)
    last_name = serializers.CharField(max_length=100, required=False)
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(max_length=30, required=False)
    headline = serializers.CharField(max_length=200)
    bio = serializers.CharField(max_length=2000)
    hourly_rate = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("100.00"),
        max_value=Decimal("2000.00"),
    )
    weekend_surcharge = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("500.00"),
        required=False,
        default=Decimal("0.00"),
    )
    extra_sibling_rate = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("500.00"),
        required=False,
        default=Decimal("0.00"),
    )
    bank_name = serializers.CharField(max_length=120, required=False, allow_blank=True)


class CaregiverSkillSerializer(serializers.Serializer):
    """Caregiver skill or certification entry (frontend/caregiver/skills.html)."""

    category = serializers.ChoiceField(choices=SKILL_CATEGORIES)
    name = serializers.CharField(max_length=120)
    proficiency = serializers.ChoiceField(choices=PROFICIENCY_LEVELS)
    issuing_body = serializers.CharField(max_length=120, required=False, allow_blank=True)
    valid_through = serializers.DateField(required=False, allow_null=True)
    certificate_file = serializers.FileField(required=False, allow_null=True)


class CaregiverExperienceSerializer(serializers.Serializer):
    """Work history entry (frontend/caregiver/experience.html)."""

    job_title = serializers.CharField(max_length=120)
    employer_name = serializers.CharField(max_length=150)
    start_month = serializers.CharField(max_length=7)  # YYYY-MM
    end_month = serializers.CharField(max_length=7, required=False, allow_blank=True)
    is_current = serializers.BooleanField(required=False, default=False)
    age_groups = serializers.CharField(max_length=120, required=False, allow_blank=True)
    description = serializers.CharField(max_length=1500)
    reference_contact = serializers.CharField(max_length=150, required=False, allow_blank=True)


class CaregiverLanguageSerializer(serializers.Serializer):
    """Spoken or sign language entry (frontend/caregiver/languages.html)."""

    language = serializers.CharField(max_length=80)
    proficiency = serializers.ChoiceField(choices=PROFICIENCY_LEVELS)
    can_teach_children = serializers.BooleanField(required=False, default=True)


class CaregiverLocationSerializer(serializers.Serializer):
    """Home base location & travel radius (frontend/caregiver/location.html)."""

    street_address = serializers.CharField(max_length=255)
    apt_unit = serializers.CharField(max_length=50, required=False, allow_blank=True)
    city = serializers.CharField(max_length=120)
    state = serializers.CharField(max_length=60)
    postal_code = serializers.CharField(max_length=20)
    travel_radius_miles = serializers.IntegerField(min_value=1, max_value=25)
    has_vehicle = serializers.BooleanField(required=False, default=False)
    clean_driving_record = serializers.BooleanField(required=False, default=False)
    neighborhoods = serializers.ListField(
        child=serializers.CharField(max_length=80), required=False, default=list
    )


class AvailabilitySlotSerializer(serializers.Serializer):
    """Single recurring day/time slot (frontend/caregiver/availability.html)."""

    day = serializers.ChoiceField(choices=DAYS_OF_WEEK)
    slot = serializers.ChoiceField(choices=TIME_SLOTS)
    is_open = serializers.BooleanField(default=True)


class AvailabilityUpdateSerializer(serializers.Serializer):
    """Batch weekly availability matrix and optional time-off blocks."""

    slots = AvailabilitySlotSerializer(many=True)
    time_off_start = serializers.DateField(required=False, allow_null=True)
    time_off_end = serializers.DateField(required=False, allow_null=True)
    time_off_label = serializers.CharField(max_length=120, required=False, allow_blank=True)

    def validate(self, attrs):
        start = attrs.get("time_off_start")
        end = attrs.get("time_off_end")
        if (start and end) and end < start:
            raise serializers.ValidationError(
                {"time_off_end": "End date cannot be earlier than start date."}
            )
        return attrs


class VerificationDocumentUploadSerializer(serializers.Serializer):
    """Secure verification document upload (verification_documents.html)."""

    document_type = serializers.ChoiceField(choices=DOCUMENT_TYPES)
    file = serializers.FileField()

    def validate_file(self, uploaded_file):
        name = (uploaded_file.name or "").lower()
        if not name.endswith(ALLOWED_DOC_EXTENSIONS):
            raise serializers.ValidationError(
                "Unsupported file format. Allowed: PDF, JPG, JPEG, PNG."
            )
        if uploaded_file.size > MAX_DOC_SIZE_BYTES:
            raise serializers.ValidationError("File size must not exceed 10 MB.")
        return uploaded_file


class CaregiverSearchQuerySerializer(serializers.Serializer):
    """Query parameter validator for caregiver search & listing (search.html)."""

    q = serializers.CharField(max_length=120, required=False, allow_blank=True)
    location = serializers.CharField(max_length=120, required=False, allow_blank=True)
    radius = serializers.IntegerField(min_value=1, max_value=25, required=False, default=10)
    max_rate = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("100.00"),
        max_value=Decimal("2000.00"),
        required=False,
    )
    min_rating = serializers.DecimalField(
        max_digits=3,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("5.00"),
        required=False,
    )
    skills = serializers.CharField(max_length=255, required=False, allow_blank=True)
    sort = serializers.ChoiceField(
        choices=("ai_best_match", "rating_desc", "rate_asc", "experience_desc"),
        required=False,
        default="ai_best_match",
    )
