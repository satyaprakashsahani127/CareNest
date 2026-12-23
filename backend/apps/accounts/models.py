"""Core identity & role profile ORM models for CareNest (Phase 3 - Task 1)."""
from decimal import Decimal

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    """Custom manager using email as the unique login identifier."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        email = self.normalize_email(email).strip().lower()
        extra_fields.setdefault("role", User.Role.PARENT)
        extra_fields.setdefault("account_status", User.AccountStatus.ACTIVE)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("account_status", User.AccountStatus.ACTIVE)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Custom CareNest user account supporting Parent, Caregiver, and Admin roles."""

    class Role(models.TextChoices):
        PARENT = "parent", "Parent"
        CAREGIVER = "caregiver", "Caregiver"
        ADMIN = "admin", "Admin"

    class AccountStatus(models.TextChoices):
        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"
        BANNED = "banned", "Banned"

    # Authentication & identity
    email = models.EmailField(unique=True, db_index=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=30, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.PARENT, db_index=True)
    account_status = models.CharField(
        max_length=20,
        choices=AccountStatus.choices,
        default=AccountStatus.ACTIVE,
        db_index=True,
    )

    # Address / location (used for AI proximity matching)
    street_address = models.CharField(max_length=255, blank=True)
    apt_unit = models.CharField(max_length=50, blank=True)
    city = models.CharField(max_length=120, blank=True)
    state = models.CharField(max_length=60, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)

    # Emergency contact
    emergency_contact_name = models.CharField(max_length=150, blank=True)
    emergency_contact_relationship = models.CharField(max_length=60, blank=True)
    emergency_contact_phone = models.CharField(max_length=30, blank=True)

    # Notification & verification flags
    sms_alerts = models.BooleanField(default=True)
    email_recommendations = models.BooleanField(default=True)
    is_email_verified = models.BooleanField(default=False)
    is_phone_verified = models.BooleanField(default=False)

    # Django auth flags
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        ordering = ["-date_joined"]
        verbose_name = "User"
        verbose_name_plural = "Users"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def __str__(self):
        return f"{self.email} ({self.role})"


class ParentProfile(models.Model):
    """Extended profile data for Parent accounts."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="parent_profile")
    num_children = models.CharField(max_length=30, blank=True)
    primary_child_age = models.CharField(max_length=40, blank=True)
    special_needs = models.TextField(blank=True)
    is_id_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Parent Profile"
        verbose_name_plural = "Parent Profiles"

    def __str__(self):
        return f"ParentProfile<{self.user.email}>"


class CaregiverProfile(models.Model):
    """Extended profile data, pricing, travel radius, and verification state for Caregivers."""

    class VerificationTier(models.TextChoices):
        UNVERIFIED = "unverified", "Unverified"
        TIER_1 = "tier_1", "Tier 1 (ID Verified)"
        TIER_2 = "tier_2", "Tier 2 (Background Cleared)"
        TIER_3 = "tier_3", "Tier 3 (Gold Fully Verified)"

    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending Review"
        APPROVED = "approved", "Approved"
        RESUBMISSION_REQUIRED = "resubmission_required", "Resubmission Required"
        REJECTED = "rejected", "Rejected"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="caregiver_profile")
    headline = models.CharField(max_length=200, blank=True)
    bio = models.TextField(blank=True)
    years_experience = models.CharField(max_length=40, blank=True)

    # Pricing
    hourly_rate = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("250.00"))
    weekend_surcharge = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    extra_sibling_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    bank_name = models.CharField(max_length=120, blank=True)

    # Service radius & transportation
    travel_radius_miles = models.PositiveSmallIntegerField(default=10)
    has_vehicle = models.BooleanField(default=False)
    clean_driving_record = models.BooleanField(default=False)
    neighborhoods = models.JSONField(default=list, blank=True)

    # Verification & visibility
    verification_tier = models.CharField(
        max_length=20,
        choices=VerificationTier.choices,
        default=VerificationTier.UNVERIFIED,
        db_index=True,
    )
    verification_status = models.CharField(
        max_length=30,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True,
    )
    is_visible_in_search = models.BooleanField(default=True, db_index=True)

    # Cached rating aggregates (updated when reviews are moderated/published)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("0.00"))
    review_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-average_rating", "-review_count"]
        verbose_name = "Caregiver Profile"
        verbose_name_plural = "Caregiver Profiles"

    def __str__(self):
        return f"CaregiverProfile<{self.user.email}> ({self.verification_tier})"
