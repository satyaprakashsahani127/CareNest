"""DRF API views for the caregivers app connected to SQLite ORM (Phase 4 - Task 1)."""
from django.db import transaction
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.accounts.models import CaregiverProfile
from apps.reviews.models import Review
from carenest_backend.permissions import IsCaregiverOrAdmin
from carenest_backend.responses import api_error, api_success

from .models import (
    CaregiverAvailabilitySlot,
    CaregiverExperience,
    CaregiverLanguage,
    CaregiverSkill,
    CaregiverTimeOff,
    VerificationDocument,
)
from .serializers import (
    AvailabilityUpdateSerializer,
    CaregiverExperienceSerializer,
    CaregiverLanguageSerializer,
    CaregiverLocationSerializer,
    CaregiverProfileSerializer,
    CaregiverSearchQuerySerializer,
    CaregiverSkillSerializer,
    VerificationDocumentUploadSerializer,
)


def _get_caregiver_profile(user):
    return CaregiverProfile.objects.select_related("user").filter(user=user).first()


def _serialize_caregiver_summary(profile):
    user = profile.user
    return {
        "id": profile.pk,
        "user_id": user.pk,
        "full_name": user.full_name,
        "headline": profile.headline,
        "bio": profile.bio,
        "city": user.city,
        "state": user.state,
        "postal_code": user.postal_code,
        "years_experience": profile.years_experience,
        "hourly_rate": str(profile.hourly_rate),
        "travel_radius_miles": profile.travel_radius_miles,
        "verification_tier": profile.verification_tier,
        "verification_status": profile.verification_status,
        "average_rating": str(profile.average_rating),
        "review_count": profile.review_count,
        "skills": [
            {"id": s.pk, "category": s.category, "name": s.name, "proficiency": s.proficiency, "is_verified": s.is_verified}
            for s in profile.skills.all()
        ],
        "languages": [
            {"id": l.pk, "language": l.language, "proficiency": l.proficiency, "can_teach_children": l.can_teach_children}
            for l in profile.languages.all()
        ],
    }


def _serialize_caregiver_detail(profile):
    data = _serialize_caregiver_summary(profile)
    data.update(
        {
            "weekend_surcharge": str(profile.weekend_surcharge),
            "extra_sibling_rate": str(profile.extra_sibling_rate),
            "has_vehicle": profile.has_vehicle,
            "clean_driving_record": profile.clean_driving_record,
            "neighborhoods": profile.neighborhoods,
            "experiences": [
                {
                    "id": e.pk,
                    "job_title": e.job_title,
                    "employer_name": e.employer_name,
                    "start_month": e.start_month,
                    "end_month": e.end_month,
                    "is_current": e.is_current,
                    "age_groups": e.age_groups,
                    "description": e.description,
                    "is_reference_verified": e.is_reference_verified,
                }
                for e in profile.experiences.all()
            ],
            "availability_slots": [
                {"day": a.day, "slot": a.slot, "is_open": a.is_open}
                for a in profile.availability_slots.all()
            ],
            "reviews": [
                {
                    "id": r.pk,
                    "author_name": r.author.full_name,
                    "rating": r.rating,
                    "headline": r.headline,
                    "comment": r.comment,
                    "caregiver_reply": r.caregiver_reply,
                    "created_at": r.created_at.isoformat(),
                }
                for r in Review.objects.filter(
                    caregiver=profile,
                    is_public=True,
                    is_suspicious=False,
                    moderation_status=Review.ModerationStatus.PUBLISHED,
                ).select_related("author")
            ],
        }
    )
    return data


class CaregiverSearchView(APIView):
    """GET /api/caregivers/search/ — Live SQLite search & filter endpoint."""

    permission_classes = [AllowAny]

    def get(self, request):
        serializer = CaregiverSearchQuerySerializer(data=request.query_params)
        if not serializer.is_valid():
            return api_error(
                message="Invalid search filter parameters.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        filters = serializer.validated_data
        qs = (
            CaregiverProfile.objects.filter(
                is_visible_in_search=True,
                verification_status=CaregiverProfile.VerificationStatus.APPROVED,
                user__is_active=True,
            )
            .select_related("user")
            .prefetch_related("skills", "languages")
        )

        query_text = filters.get("q", "").strip()
        if query_text:
            for token in [t for t in query_text.split() if t]:
                qs = qs.filter(
                    Q(user__first_name__icontains=token)
                    | Q(user__last_name__icontains=token)
                    | Q(headline__icontains=token)
                    | Q(bio__icontains=token)
                    | Q(skills__name__icontains=token)
                )
            qs = qs.distinct()

        location_text = filters.get("location", "").strip()
        if location_text:
            city_part = location_text.split(",")[0].strip()
            qs = qs.filter(
                Q(user__city__icontains=city_part)
                | Q(user__state__icontains=city_part)
                | Q(user__postal_code__icontains=city_part)
            )

        if filters.get("max_rate") is not None:
            qs = qs.filter(hourly_rate__lte=filters["max_rate"])

        if filters.get("min_rating") is not None:
            qs = qs.filter(average_rating__gte=filters["min_rating"])

        skills_param = filters.get("skills", "").strip()
        if skills_param:
            for skill_term in [s.strip() for s in skills_param.split(",") if s.strip()]:
                qs = qs.filter(skills__name__icontains=skill_term)
            qs = qs.distinct()

        sort_map = {
            "ai_best_match": ["-average_rating", "-review_count", "hourly_rate"],
            "rating_desc": ["-average_rating", "-review_count"],
            "rate_asc": ["hourly_rate", "-average_rating"],
            "experience_desc": ["-years_experience", "-average_rating"],
        }
        qs = qs.order_by(*sort_map[filters["sort"]])

        results = [_serialize_caregiver_summary(p) for p in qs]
        return api_success(
            data={
                "filters": filters,
                "results": results,
                "total": len(results),
                "persisted": True,
            },
            message=f"Found {len(results)} verified caregiver(s).",
        )


class CaregiverDetailView(APIView):
    """GET /api/caregivers/<int:caregiver_id>/ — Full caregiver profile detail."""

    permission_classes = [AllowAny]

    def get(self, request, caregiver_id):
        profile = (
            CaregiverProfile.objects.select_related("user")
            .prefetch_related("skills", "languages", "experiences", "availability_slots")
            .filter(pk=caregiver_id)
            .first()
        )
        if profile is None:
            return api_error(
                message="Caregiver profile not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return api_success(
            data={"profile": _serialize_caregiver_detail(profile)},
            message="Caregiver profile retrieved.",
        )


class CaregiverProfileManageView(APIView):
    """GET/PUT /api/caregivers/me/profile/ — Caregiver profile & pricing editor."""

    permission_classes = [IsCaregiverOrAdmin]

    def get(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(
                message="No caregiver profile exists for this account.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return api_success(data={"profile": _serialize_caregiver_detail(profile)})

    def put(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(
                message="No caregiver profile exists for this account.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        serializer = CaregiverProfileSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Caregiver profile validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        user = request.user
        for u_field in ("first_name", "last_name", "phone"):
            if u_field in data:
                setattr(user, u_field, data[u_field])
        user.save()

        for c_field in ("headline", "bio", "hourly_rate", "weekend_surcharge", "extra_sibling_rate", "bank_name"):
            if c_field in data:
                setattr(profile, c_field, data[c_field])
        profile.save()

        return api_success(
            data={"profile": _serialize_caregiver_detail(profile), "persisted": True},
            message="Caregiver profile updated successfully.",
        )


class CaregiverSkillsView(APIView):
    """GET/POST /api/caregivers/me/skills/ — Manage skills & certifications."""

    permission_classes = [IsCaregiverOrAdmin]

    def get(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)
        skills = [
            {
                "id": s.pk,
                "category": s.category,
                "name": s.name,
                "proficiency": s.proficiency,
                "issuing_body": s.issuing_body,
                "valid_through": s.valid_through.isoformat() if s.valid_through else None,
                "is_verified": s.is_verified,
            }
            for s in profile.skills.all()
        ]
        return api_success(data={"skills": skills})

    def post(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)

        serializer = CaregiverSkillSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Skill validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        skill = CaregiverSkill.objects.create(caregiver=profile, **serializer.validated_data)
        return api_success(
            data={
                "skill": {
                    "id": skill.pk,
                    "category": skill.category,
                    "name": skill.name,
                    "proficiency": skill.proficiency,
                    "is_verified": skill.is_verified,
                },
                "persisted": True,
            },
            message="Skill added to your profile.",
            status_code=status.HTTP_201_CREATED,
        )


class CaregiverExperienceView(APIView):
    """GET/POST /api/caregivers/me/experience/ — Manage work history."""

    permission_classes = [IsCaregiverOrAdmin]

    def get(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)
        items = list(
            profile.experiences.values(
                "id",
                "job_title",
                "employer_name",
                "start_month",
                "end_month",
                "is_current",
                "age_groups",
                "description",
                "reference_contact",
                "is_reference_verified",
            )
        )
        return api_success(data={"experience": items})

    def post(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)

        serializer = CaregiverExperienceSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Experience entry validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        exp = CaregiverExperience.objects.create(caregiver=profile, **serializer.validated_data)
        return api_success(
            data={"experience": {"id": exp.pk, **serializer.validated_data}, "persisted": True},
            message="Experience entry saved.",
            status_code=status.HTTP_201_CREATED,
        )


class CaregiverLanguagesView(APIView):
    """GET/POST /api/caregivers/me/languages/ — Manage spoken & sign languages."""

    permission_classes = [IsCaregiverOrAdmin]

    def get(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)
        langs = list(profile.languages.values("id", "language", "proficiency", "can_teach_children"))
        return api_success(data={"languages": langs})

    def post(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)

        serializer = CaregiverLanguageSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Language validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        data = serializer.validated_data
        lang, _ = CaregiverLanguage.objects.update_or_create(
            caregiver=profile,
            language=data["language"],
            defaults={
                "proficiency": data["proficiency"],
                "can_teach_children": data.get("can_teach_children", True),
            },
        )
        return api_success(
            data={"language": {"id": lang.pk, **data}, "persisted": True},
            message="Language saved.",
            status_code=status.HTTP_201_CREATED,
        )


class CaregiverLocationView(APIView):
    """GET/PUT /api/caregivers/me/location/ — Base address & service radius."""

    permission_classes = [IsCaregiverOrAdmin]

    def get(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)
        user = request.user
        return api_success(
            data={
                "location": {
                    "street_address": user.street_address,
                    "apt_unit": user.apt_unit,
                    "city": user.city,
                    "state": user.state,
                    "postal_code": user.postal_code,
                    "travel_radius_miles": profile.travel_radius_miles,
                    "has_vehicle": profile.has_vehicle,
                    "clean_driving_record": profile.clean_driving_record,
                    "neighborhoods": profile.neighborhoods,
                }
            }
        )

    def put(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)

        serializer = CaregiverLocationSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Location validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        user = request.user
        for field in ("street_address", "apt_unit", "city", "state", "postal_code"):
            setattr(user, field, data.get(field, ""))
        user.save()

        profile.travel_radius_miles = data["travel_radius_miles"]
        profile.has_vehicle = data.get("has_vehicle", False)
        profile.clean_driving_record = data.get("clean_driving_record", False)
        profile.neighborhoods = data.get("neighborhoods", [])
        profile.save()

        return api_success(
            data={"location": data, "persisted": True},
            message="Location & travel radius updated.",
        )


class CaregiverAvailabilityView(APIView):
    """GET/PUT /api/caregivers/me/availability/ — Weekly slot matrix & time off."""

    permission_classes = [IsCaregiverOrAdmin]

    def get(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)
        return api_success(
            data={
                "slots": list(profile.availability_slots.values("day", "slot", "is_open")),
                "time_off": list(profile.time_off_blocks.values("id", "label", "start_date", "end_date")),
            }
        )

    @transaction.atomic
    def put(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)

        serializer = AvailabilityUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Availability schedule validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        for item in data["slots"]:
            CaregiverAvailabilitySlot.objects.update_or_create(
                caregiver=profile,
                day=item["day"],
                slot=item["slot"],
                defaults={"is_open": item["is_open"]},
            )

        if data.get("time_off_start") and data.get("time_off_end"):
            CaregiverTimeOff.objects.create(
                caregiver=profile,
                label=data.get("time_off_label") or "Time Off",
                start_date=data["time_off_start"],
                end_date=data["time_off_end"],
            )

        return api_success(
            data={
                "slots": list(profile.availability_slots.values("day", "slot", "is_open")),
                "time_off": list(profile.time_off_blocks.values("id", "label", "start_date", "end_date")),
                "persisted": True,
            },
            message="Availability schedule saved.",
        )


class CaregiverVerificationDocumentsView(APIView):
    """GET/POST /api/caregivers/me/verification/documents/ — Upload ID/CPR/checks."""

    permission_classes = [IsCaregiverOrAdmin]

    def get(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)
        docs = [
            {
                "id": d.pk,
                "document_type": d.document_type,
                "status": d.status,
                "filename": d.file.name,
                "admin_remarks": d.admin_remarks,
                "uploaded_at": d.uploaded_at.isoformat(),
            }
            for d in profile.verification_documents.all()
        ]
        return api_success(data={"documents": docs})

    def post(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)

        serializer = VerificationDocumentUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Document upload validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        doc = VerificationDocument.objects.create(
            caregiver=profile,
            document_type=serializer.validated_data["document_type"],
            file=serializer.validated_data["file"],
            status=VerificationDocument.Status.PENDING,
        )
        return api_success(
            data={
                "id": doc.pk,
                "document_type": doc.document_type,
                "status": doc.status,
                "filename": doc.file.name,
                "persisted": True,
            },
            message="Verification document uploaded for admin review.",
            status_code=status.HTTP_201_CREATED,
        )


class CaregiverVerificationStatusView(APIView):
    """GET /api/caregivers/me/verification/status/ — Tier & audit history."""

    permission_classes = [IsCaregiverOrAdmin]

    def get(self, request):
        profile = _get_caregiver_profile(request.user)
        if profile is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)
        audits = [
            {
                "id": a.pk,
                "decision": a.decision,
                "remarks": a.remarks,
                "created_at": a.created_at.isoformat(),
            }
            for a in profile.verification_audits.all()
        ]
        return api_success(
            data={
                "verification_tier": profile.verification_tier,
                "status": profile.verification_status,
                "audit_history": audits,
            }
        )
