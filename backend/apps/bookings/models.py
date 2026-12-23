"""Bookings & child requirement ORM models (Phase 3 - Task 3)."""
import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models


def generate_booking_ref():
    return f"CN-{uuid.uuid4().hex[:6].upper()}"


class ChildRequirement(models.Model):
    """Child profile, allergies, required skills, schedule & budget constraints."""

    parent = models.ForeignKey(
        "accounts.ParentProfile",
        on_delete=models.CASCADE,
        related_name="child_requirements",
    )
    child_name = models.CharField(max_length=100)
    age_category = models.CharField(max_length=60)
    health_conditions = models.JSONField(default=list, blank=True)
    special_instructions = models.TextField(blank=True)
    required_certifications = models.JSONField(default=list, blank=True)
    language_preference = models.CharField(max_length=80, default="English")
    creative_play = models.BooleanField(default=False)
    typical_schedule = models.CharField(max_length=100, default="Part-Time (Morning slots, 3-4 days/week)")
    max_hourly_rate = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("350.00"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Child Requirement"
        verbose_name_plural = "Child Requirements"

    def __str__(self):
        return f"{self.child_name} ({self.age_category}) - {self.parent.user.email}"


class Booking(models.Model):
    """Childcare booking record with server-calculated pricing & escrow status."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending Acceptance"
        CONFIRMED = "confirmed", "Confirmed"
        DECLINED = "declined", "Declined"
        RESCHEDULE_REQUESTED = "reschedule_requested", "Reschedule Requested"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class EscrowStatus(models.TextChoices):
        HELD_PENDING_ACCEPT = "held_pending_accept", "Held Pending Acceptance"
        ESCROW_HELD = "escrow_held", "Escrow Held"
        PAYOUT_DEPOSITED = "payout_deposited", "Payout Deposited"
        REFUNDED = "refunded", "Refunded"

    booking_ref = models.CharField(max_length=20, unique=True, default=generate_booking_ref, db_index=True)
    parent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="parent_bookings",
    )
    caregiver = models.ForeignKey(
        "accounts.CaregiverProfile",
        on_delete=models.CASCADE,
        related_name="caregiver_bookings",
    )
    child_requirement = models.ForeignKey(
        ChildRequirement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bookings",
    )
    child_name = models.CharField(max_length=100)
    session_date = models.DateField(db_index=True)
    start_time = models.CharField(max_length=20)
    duration_hours = models.PositiveSmallIntegerField()

    # Authoritative server-calculated pricing
    hourly_rate = models.DecimalField(max_digits=6, decimal_places=2)
    subtotal = models.DecimalField(max_digits=8, decimal_places=2)
    guarantee_fee = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=8, decimal_places=2)

    location = models.CharField(max_length=255)
    instructions = models.TextField(blank=True)
    emergency_phone = models.CharField(max_length=30)

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    escrow_status = models.CharField(
        max_length=30,
        choices=EscrowStatus.choices,
        default=EscrowStatus.HELD_PENDING_ACCEPT,
        db_index=True,
    )
    status_note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-session_date", "-created_at"]
        verbose_name = "Booking"
        verbose_name_plural = "Bookings"

    def __str__(self):
        return f"{self.booking_ref} | {self.parent.email} -> {self.caregiver.user.email} ({self.status})"
