"""Caregiver detail, availability & verification ORM models (Phase 3 - Task 2)."""
from django.conf import settings
from django.db import models


class CaregiverSkill(models.Model):
    """Skill or certification linked to a CaregiverProfile."""

    caregiver = models.ForeignKey(
        "accounts.CaregiverProfile",
        on_delete=models.CASCADE,
        related_name="skills",
    )
    category = models.CharField(max_length=80)
    name = models.CharField(max_length=120)
    proficiency = models.CharField(max_length=40)
    issuing_body = models.CharField(max_length=120, blank=True)
    valid_through = models.DateField(null=True, blank=True)
    certificate_file = models.FileField(upload_to="certificates/", null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["category", "name"]
        verbose_name = "Caregiver Skill"
        verbose_name_plural = "Caregiver Skills"

    def __str__(self):
        return f"{self.name} ({self.caregiver.user.email})"


class CaregiverExperience(models.Model):
    """Chronological childcare work history entry."""

    caregiver = models.ForeignKey(
        "accounts.CaregiverProfile",
        on_delete=models.CASCADE,
        related_name="experiences",
    )
    job_title = models.CharField(max_length=120)
    employer_name = models.CharField(max_length=150)
    start_month = models.CharField(max_length=7)  # YYYY-MM
    end_month = models.CharField(max_length=7, blank=True)
    is_current = models.BooleanField(default=False)
    age_groups = models.CharField(max_length=120, blank=True)
    description = models.TextField()
    reference_contact = models.CharField(max_length=150, blank=True)
    is_reference_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_current", "-start_month"]
        verbose_name = "Caregiver Experience"
        verbose_name_plural = "Caregiver Experiences"

    def __str__(self):
        return f"{self.job_title} at {self.employer_name}"


class CaregiverLanguage(models.Model):
    """Spoken or sign language proficiency."""

    caregiver = models.ForeignKey(
        "accounts.CaregiverProfile",
        on_delete=models.CASCADE,
        related_name="languages",
    )
    language = models.CharField(max_length=80)
    proficiency = models.CharField(max_length=40)
    can_teach_children = models.BooleanField(default=True)

    class Meta:
        ordering = ["language"]
        unique_together = ("caregiver", "language")
        verbose_name = "Caregiver Language"
        verbose_name_plural = "Caregiver Languages"

    def __str__(self):
        return f"{self.language} - {self.proficiency} ({self.caregiver.user.email})"


class CaregiverAvailabilitySlot(models.Model):
    """Recurring weekly availability matrix slot."""

    class Day(models.TextChoices):
        MON = "mon", "Monday"
        TUE = "tue", "Tuesday"
        WED = "wed", "Wednesday"
        THU = "thu", "Thursday"
        FRI = "fri", "Friday"
        SAT = "sat", "Saturday"
        SUN = "sun", "Sunday"

    class Slot(models.TextChoices):
        MORNING = "morning", "Morning (8am-12pm)"
        AFTERNOON = "afternoon", "Afternoon (12pm-5pm)"
        EVENING = "evening", "Evening (5pm-9pm)"

    caregiver = models.ForeignKey(
        "accounts.CaregiverProfile",
        on_delete=models.CASCADE,
        related_name="availability_slots",
    )
    day = models.CharField(max_length=3, choices=Day.choices)
    slot = models.CharField(max_length=12, choices=Slot.choices)
    is_open = models.BooleanField(default=True)

    class Meta:
        unique_together = ("caregiver", "day", "slot")
        verbose_name = "Availability Slot"
        verbose_name_plural = "Availability Slots"

    def __str__(self):
        state = "Open" if self.is_open else "Off"
        return f"{self.caregiver.user.email} | {self.day} {self.slot}: {state}"


class CaregiverTimeOff(models.Model):
    """Date-specific vacation or unavailability override."""

    caregiver = models.ForeignKey(
        "accounts.CaregiverProfile",
        on_delete=models.CASCADE,
        related_name="time_off_blocks",
    )
    label = models.CharField(max_length=120, default="Time Off")
    start_date = models.DateField()
    end_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["start_date"]
        verbose_name = "Caregiver Time Off"
        verbose_name_plural = "Caregiver Time Off Blocks"

    def __str__(self):
        return f"{self.label}: {self.start_date} to {self.end_date}"


class VerificationDocument(models.Model):
    """Uploaded identity, criminal background, CPR, or degree document."""

    class DocumentType(models.TextChoices):
        GOVT_ID = "govt_id", "Government Photo ID"
        BACKGROUND_CHECK = "background_check", "Criminal Background Check"
        CPR = "cpr", "Pediatric CPR & First Aid"
        DEGREE = "degree", "Child Development Degree / Diploma"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending Review"
        APPROVED = "approved", "Approved"
        RESUBMISSION_REQUIRED = "resubmission_required", "Resubmission Required"
        REJECTED = "rejected", "Rejected"

    caregiver = models.ForeignKey(
        "accounts.CaregiverProfile",
        on_delete=models.CASCADE,
        related_name="verification_documents",
    )
    document_type = models.CharField(max_length=30, choices=DocumentType.choices)
    file = models.FileField(upload_to="verification_docs/")
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    admin_remarks = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-uploaded_at"]
        verbose_name = "Verification Document"
        verbose_name_plural = "Verification Documents"

    def __str__(self):
        return f"{self.get_document_type_display()} - {self.status} ({self.caregiver.user.email})"


class VerificationAuditLog(models.Model):
    """Immutable audit log of administrator verification decisions."""

    caregiver = models.ForeignKey(
        "accounts.CaregiverProfile",
        on_delete=models.CASCADE,
        related_name="verification_audits",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verification_reviews_performed",
    )
    decision = models.CharField(max_length=40)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Verification Audit Log"
        verbose_name_plural = "Verification Audit Logs"

    def __str__(self):
        return f"{self.caregiver.user.email} -> {self.decision} ({self.created_at:%Y-%m-%d})"
