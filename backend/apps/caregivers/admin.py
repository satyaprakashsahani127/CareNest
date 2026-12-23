"""Django Admin registrations for caregiver details & verification models."""
from django.contrib import admin

from .models import (
    CaregiverAvailabilitySlot,
    CaregiverExperience,
    CaregiverLanguage,
    CaregiverSkill,
    CaregiverTimeOff,
    VerificationAuditLog,
    VerificationDocument,
)


@admin.register(CaregiverSkill)
class CaregiverSkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "proficiency", "caregiver", "is_verified", "valid_through")
    list_filter = ("category", "proficiency", "is_verified")
    search_fields = ("name", "caregiver__user__email")


@admin.register(CaregiverExperience)
class CaregiverExperienceAdmin(admin.ModelAdmin):
    list_display = ("job_title", "employer_name", "start_month", "end_month", "is_current", "is_reference_verified")
    list_filter = ("is_current", "is_reference_verified")
    search_fields = ("job_title", "employer_name", "caregiver__user__email")


@admin.register(CaregiverLanguage)
class CaregiverLanguageAdmin(admin.ModelAdmin):
    list_display = ("language", "proficiency", "can_teach_children", "caregiver")
    list_filter = ("proficiency", "can_teach_children")
    search_fields = ("language", "caregiver__user__email")


@admin.register(CaregiverAvailabilitySlot)
class CaregiverAvailabilitySlotAdmin(admin.ModelAdmin):
    list_display = ("caregiver", "day", "slot", "is_open")
    list_filter = ("day", "slot", "is_open")


@admin.register(CaregiverTimeOff)
class CaregiverTimeOffAdmin(admin.ModelAdmin):
    list_display = ("caregiver", "label", "start_date", "end_date")
    search_fields = ("label", "caregiver__user__email")


@admin.register(VerificationDocument)
class VerificationDocumentAdmin(admin.ModelAdmin):
    list_display = ("caregiver", "document_type", "status", "uploaded_at", "reviewed_at")
    list_filter = ("document_type", "status")
    search_fields = ("caregiver__user__email",)


@admin.register(VerificationAuditLog)
class VerificationAuditLogAdmin(admin.ModelAdmin):
    list_display = ("caregiver", "decision", "reviewed_by", "created_at")
    list_filter = ("decision",)
    search_fields = ("caregiver__user__email", "reviewed_by__email")
