"""DRF API views for the admin_panel app connected to SQLite ORM (Phase 4 - Task 2)."""
import platform
import sys

import django
from django.db import connection
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView

from apps.accounts.models import CaregiverProfile, User
from apps.bookings.models import Booking, ChildRequirement
from apps.caregivers.models import VerificationAuditLog, VerificationDocument
from apps.chatbot.models import ChatbotIntent
from apps.reviews.models import Review
from carenest_backend.permissions import IsAdminRole
from carenest_backend.responses import api_error, api_success

from .serializers import (
    CaregiverVisibilitySerializer,
    UserStatusUpdateSerializer,
    VerificationDecisionSerializer,
)


class AdminDashboardView(APIView):
    """GET /api/admin-panel/dashboard/ — Live SQLite KPI overview."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        gmv = (
            Booking.objects.exclude(status__in=[Booking.Status.CANCELLED, Booking.Status.DECLINED]).aggregate(
                total=Sum("total_amount")
            )["total"]
            or 0
        )
        return api_success(
            data={
                "total_users": User.objects.count(),
                "total_parents": User.objects.filter(role=User.Role.PARENT).count(),
                "total_caregivers": CaregiverProfile.objects.count(),
                "pending_verifications": CaregiverProfile.objects.filter(
                    verification_status=CaregiverProfile.VerificationStatus.PENDING
                ).count(),
                "booking_volume": f"{gmv:.2f}",
                "total_bookings": Booking.objects.count(),
                "flagged_reviews": Review.objects.filter(
                    Q(is_suspicious=True) | Q(moderation_status=Review.ModerationStatus.FLAGGED)
                ).count(),
                "persisted": True,
            },
            message="Admin dashboard KPIs retrieved from database.",
        )


class AdminUsersView(APIView):
    """GET /api/admin-panel/users/ — Filterable user directory."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = User.objects.all()
        role = request.query_params.get("role")
        status_filter = request.query_params.get("status")
        q = request.query_params.get("q")
        if role:
            qs = qs.filter(role=role)
        if status_filter:
            qs = qs.filter(account_status=status_filter)
        if q:
            qs = qs.filter(Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))

        users = [
            {
                "id": u.pk,
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role,
                "account_status": u.account_status,
                "is_active": u.is_active,
                "date_joined": u.date_joined.isoformat(),
            }
            for u in qs
        ]
        return api_success(data={"users": users, "total": len(users)})


class AdminUserStatusView(APIView):
    """POST /api/admin-panel/users/<int:user_id>/status/ — Moderate account state."""

    permission_classes = [IsAdminRole]

    def post(self, request, user_id):
        user = User.objects.filter(pk=user_id).first()
        if user is None:
            return api_error(message="User not found.", status_code=status.HTTP_404_NOT_FOUND)
        if user.is_superuser:
            return api_error(message="Superuser accounts cannot be modified here.", status_code=status.HTTP_403_FORBIDDEN)

        serializer = UserStatusUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Invalid user status payload.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        new_status = serializer.validated_data["status"]
        user.account_status = new_status
        user.is_active = new_status == User.AccountStatus.ACTIVE
        user.save(update_fields=["account_status", "is_active"])
        return api_success(
            data={"user_id": user.pk, "account_status": user.account_status, "is_active": user.is_active},
            message=f"Account status updated to '{new_status}'.",
        )


class AdminCaregiversView(APIView):
    """GET /api/admin-panel/caregivers/ — Caregiver roster management."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = CaregiverProfile.objects.select_related("user").prefetch_related("skills")
        items = [
            {
                "id": cp.pk,
                "full_name": cp.user.full_name,
                "email": cp.user.email,
                "hourly_rate": str(cp.hourly_rate),
                "verification_tier": cp.verification_tier,
                "verification_status": cp.verification_status,
                "is_visible_in_search": cp.is_visible_in_search,
                "average_rating": str(cp.average_rating),
                "review_count": cp.review_count,
                "skills": [s.name for s in cp.skills.all()],
            }
            for cp in qs
        ]
        return api_success(data={"caregivers": items, "total": len(items)})


class AdminCaregiverVisibilityView(APIView):
    """POST /api/admin-panel/caregivers/<int:caregiver_id>/visibility/."""

    permission_classes = [IsAdminRole]

    def post(self, request, caregiver_id):
        cp = CaregiverProfile.objects.filter(pk=caregiver_id).first()
        if cp is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)

        serializer = CaregiverVisibilitySerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Invalid visibility payload.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        cp.is_visible_in_search = serializer.validated_data["is_visible"]
        cp.save(update_fields=["is_visible_in_search"])
        return api_success(
            data={"caregiver_id": cp.pk, "is_visible_in_search": cp.is_visible_in_search},
            message="Caregiver search visibility updated.",
        )


class AdminVerificationsView(APIView):
    """GET /api/admin-panel/verifications/ — Pending verification audit queue."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = CaregiverProfile.objects.filter(
            verification_status=CaregiverProfile.VerificationStatus.PENDING
        ).select_related("user").prefetch_related("verification_documents")

        queue = [
            {
                "id": cp.pk,
                "caregiver_name": cp.user.full_name,
                "email": cp.user.email,
                "city": cp.user.city,
                "headline": cp.headline,
                "verification_tier": cp.verification_tier,
                "documents": [
                    {"id": d.pk, "document_type": d.document_type, "status": d.status}
                    for d in cp.verification_documents.all()
                ],
            }
            for cp in qs
        ]
        return api_success(data={"queue": queue, "total": len(queue)})


class AdminVerificationDecisionView(APIView):
    """POST /api/admin-panel/verifications/<int:verification_id>/decision/."""

    permission_classes = [IsAdminRole]

    def post(self, request, verification_id):
        cp = CaregiverProfile.objects.filter(pk=verification_id).first()
        if cp is None:
            return api_error(message="Caregiver profile not found.", status_code=status.HTTP_404_NOT_FOUND)

        serializer = VerificationDecisionSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Invalid verification decision payload.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        decision = serializer.validated_data["decision"]
        remarks = serializer.validated_data.get("remarks", "")

        if decision == "approve_tier_1":
            cp.verification_tier = CaregiverProfile.VerificationTier.TIER_1
            cp.verification_status = CaregiverProfile.VerificationStatus.APPROVED
            cp.is_visible_in_search = True
        elif decision == "approve_tier_2":
            cp.verification_tier = CaregiverProfile.VerificationTier.TIER_2
            cp.verification_status = CaregiverProfile.VerificationStatus.APPROVED
            cp.is_visible_in_search = True
        elif decision == "approve_tier_3":
            cp.verification_tier = CaregiverProfile.VerificationTier.TIER_3
            cp.verification_status = CaregiverProfile.VerificationStatus.APPROVED
            cp.is_visible_in_search = True
        elif decision == "request_resubmission":
            cp.verification_status = CaregiverProfile.VerificationStatus.RESUBMISSION_REQUIRED
            cp.is_visible_in_search = False
        elif decision == "reject":
            cp.verification_status = CaregiverProfile.VerificationStatus.REJECTED
            cp.is_visible_in_search = False
        cp.save()

        doc_status = (
            VerificationDocument.Status.APPROVED
            if decision.startswith("approve_")
            else VerificationDocument.Status.RESUBMISSION_REQUIRED
            if decision == "request_resubmission"
            else VerificationDocument.Status.REJECTED
        )
        cp.verification_documents.filter(status=VerificationDocument.Status.PENDING).update(
            status=doc_status,
            admin_remarks=remarks,
            reviewed_at=timezone.now(),
        )
        audit = VerificationAuditLog.objects.create(
            caregiver=cp,
            reviewed_by=request.user,
            decision=decision,
            remarks=remarks,
        )

        return api_success(
            data={
                "caregiver_id": cp.pk,
                "verification_tier": cp.verification_tier,
                "verification_status": cp.verification_status,
                "audit_id": audit.pk,
            },
            message=f"Verification decision '{decision}' recorded.",
        )


class AdminBookingsView(APIView):
    """GET /api/admin-panel/bookings/ — Platform bookings & escrow overview."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = Booking.objects.select_related("parent", "caregiver", "caregiver__user")
        escrow_held = (
            qs.filter(
                escrow_status__in=[
                    Booking.EscrowStatus.HELD_PENDING_ACCEPT,
                    Booking.EscrowStatus.ESCROW_HELD,
                ]
            ).aggregate(total=Sum("total_amount"))["total"]
            or 0
        )
        items = [
            {
                "booking_ref": b.booking_ref,
                "parent": b.parent.full_name,
                "caregiver": b.caregiver.user.full_name,
                "session_date": b.session_date.isoformat(),
                "total_amount": str(b.total_amount),
                "status": b.status,
                "escrow_status": b.escrow_status,
            }
            for b in qs
        ]
        return api_success(data={"bookings": items, "total": len(items), "escrow_held": f"{escrow_held:.2f}"})


class AdminReportsView(APIView):
    """GET /api/admin-panel/reports/ — Live SQLite analytics summary."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        age_demand = list(
            ChildRequirement.objects.values("age_category").annotate(count=Count("id")).order_by("-count")
        )
        booking_breakdown = list(
            Booking.objects.values("status").annotate(count=Count("id")).order_by("-count")
        )
        return api_success(
            data={
                "period": request.query_params.get("period", "all"),
                "metrics": {
                    "users_total": User.objects.count(),
                    "caregivers_approved": CaregiverProfile.objects.filter(
                        verification_status=CaregiverProfile.VerificationStatus.APPROVED
                    ).count(),
                    "bookings_by_status": booking_breakdown,
                    "demand_by_age_category": age_demand,
                    "reviews_total": Review.objects.count(),
                    "reviews_flagged": Review.objects.filter(is_suspicious=True).count(),
                },
                "persisted": True,
            }
        )


class AdminMonitoringView(APIView):
    """GET /api/admin-panel/monitoring/ — Live runtime & DB health telemetry."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        db_ok = False
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                db_ok = cursor.fetchone() == (1,)
        except Exception:
            db_ok = False

        return api_success(
            data={
                "runtime": {
                    "python_version": sys.version.split()[0],
                    "django_version": django.get_version(),
                    "platform": platform.system(),
                },
                "components": {
                    "rest_api": "operational",
                    "database": "healthy" if db_ok else "error",
                    "ai_recommendations": "active",
                    "ai_fake_review_nlp": "active",
                    "ai_chatbot_nlp": "active",
                },
                "counts": {
                    "users": User.objects.count(),
                    "caregivers": CaregiverProfile.objects.count(),
                    "bookings": Booking.objects.count(),
                    "reviews": Review.objects.count(),
                    "chatbot_intents": ChatbotIntent.objects.count(),
                },
            },
            message="System runtime metadata retrieved.",
        )
