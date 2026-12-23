"""DRF API views for the reviews app connected to SQLite ORM (Phase 4 - Task 2).

Fake review NLP inference is wired in Phase 5.
"""
from decimal import Decimal

from django.db.models import Avg, Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from ai_engine.fake_review_detector import analyze_review
from apps.accounts.models import CaregiverProfile, User
from apps.bookings.models import Booking
from carenest_backend.permissions import (
    IsAdminRole,
    IsCaregiverOrAdmin,
    IsParentOrAdmin,
    _get_user_role,
)
from carenest_backend.responses import api_error, api_success

from .models import Review, ReviewFlag
from .serializers import (
    ReviewCreateSerializer,
    ReviewFlagSerializer,
    ReviewModerationSerializer,
    ReviewReplySerializer,
    ReviewScanSerializer,
)


def _recalculate_caregiver_rating(caregiver):
    """Update cached average_rating & review_count from published genuine reviews."""
    agg = Review.objects.filter(
        caregiver=caregiver,
        is_public=True,
        is_suspicious=False,
        moderation_status=Review.ModerationStatus.PUBLISHED,
    ).aggregate(avg=Avg("rating"), cnt=Count("id"))
    caregiver.average_rating = Decimal(str(round(agg["avg"] or 0.0, 2)))
    caregiver.review_count = agg["cnt"] or 0
    caregiver.save(update_fields=["average_rating", "review_count"])


def _serialize_review(review):
    return {
        "id": review.pk,
        "booking_ref": review.booking.booking_ref if review.booking else None,
        "author_name": review.author.full_name,
        "caregiver_id": review.caregiver_id,
        "caregiver_name": review.caregiver.user.full_name,
        "rating": review.rating,
        "punctuality_rating": review.punctuality_rating,
        "safety_rating": review.safety_rating,
        "allergy_protocol_rating": review.allergy_protocol_rating,
        "communication_rating": review.communication_rating,
        "headline": review.headline,
        "comment": review.comment,
        "caregiver_reply": review.caregiver_reply,
        "replied_at": review.replied_at.isoformat() if review.replied_at else None,
        "is_public": review.is_public,
        "is_suspicious": review.is_suspicious,
        "authenticity_score": review.authenticity_score,
        "nlp_flags": review.nlp_flags,
        "moderation_status": review.moderation_status,
        "created_at": review.created_at.isoformat(),
    }


class ReviewListCreateView(APIView):
    """GET /api/reviews/?caregiver_id= (public) | POST /api/reviews/ (parent/admin)."""

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsParentOrAdmin()]

    def get(self, request):
        caregiver_id = request.query_params.get("caregiver_id")
        include_all = request.query_params.get("include_all") == "1" and _get_user_role(request.user) == "admin"
        qs = Review.objects.select_related("author", "caregiver", "caregiver__user", "booking")
        if not include_all:
            qs = qs.filter(
                is_public=True,
                is_suspicious=False,
                moderation_status=Review.ModerationStatus.PUBLISHED,
            )

        if caregiver_id:
            qs = qs.filter(caregiver_id=caregiver_id)

        avg = qs.aggregate(avg=Avg("rating"))["avg"]
        items = [_serialize_review(r) for r in qs]
        return api_success(
            data={
                "caregiver_id": caregiver_id,
                "average_rating": round(avg, 2) if avg is not None else None,
                "reviews": items,
                "total": len(items),
                "persisted": True,
            },
            message=f"Retrieved {len(items)} published review(s).",
        )

    def post(self, request):
        serializer = ReviewCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Review validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        caregiver = CaregiverProfile.objects.filter(pk=data["caregiver_id"]).first()
        if caregiver is None:
            return api_error(message="Caregiver not found.", status_code=status.HTTP_404_NOT_FOUND)

        booking = Booking.objects.filter(booking_ref=data["booking_ref"]).first()
        if booking and hasattr(booking, "review"):
            return api_error(
                message="A review has already been submitted for this booking.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        scan = analyze_review(data["comment"], data["rating"])
        is_flagged = scan["is_suspicious"]

        review = Review.objects.create(
            booking=booking,
            author=request.user,
            caregiver=caregiver,
            rating=data["rating"],
            punctuality_rating=data.get("punctuality_rating", 5),
            safety_rating=data.get("safety_rating", 5),
            allergy_protocol_rating=data.get("allergy_protocol_rating"),
            communication_rating=data.get("communication_rating"),
            headline=data["headline"],
            comment=data["comment"],
            is_public=not is_flagged,
            is_suspicious=is_flagged,
            authenticity_score=scan["authenticity_score"],
            nlp_flags=scan["flags"],
            nlp_model_version=scan["model_version"],
            moderation_status=(
                Review.ModerationStatus.FLAGGED
                if is_flagged
                else Review.ModerationStatus.PUBLISHED
            ),
        )
        _recalculate_caregiver_rating(caregiver)

        msg = (
            "Review submitted and flagged for admin moderation."
            if is_flagged
            else "Review verified and published successfully."
        )
        return api_success(
            data={"review": _serialize_review(review), "authenticity_scan": scan, "persisted": True},
            message=msg,
            status_code=status.HTTP_201_CREATED,
        )


class ReviewScanPreviewView(APIView):
    """POST /api/reviews/scan/ — Live NLP authenticity check."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ReviewScanSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Review text is required for authenticity scanning.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        scan = analyze_review(
            serializer.validated_data["text"],
            serializer.validated_data["rating"],
        )
        return api_success(
            data={
                "text_length": len(serializer.validated_data["text"]),
                "rating": serializer.validated_data["rating"],
                **scan,
            },
            message="NLP authenticity scan completed.",
        )


class ReviewReplyView(APIView):
    """POST /api/reviews/<int:review_id>/reply/ — Caregiver public reply."""

    permission_classes = [IsCaregiverOrAdmin]

    def post(self, request, review_id):
        review = Review.objects.select_related("caregiver", "caregiver__user", "author", "booking").filter(pk=review_id).first()
        if review is None:
            return api_error(message="Review not found.", status_code=status.HTTP_404_NOT_FOUND)
        if _get_user_role(request.user) != "admin" and review.caregiver.user_id != request.user.pk:
            return api_error(message="You can only reply to your own reviews.", status_code=status.HTTP_403_FORBIDDEN)

        serializer = ReviewReplySerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Reply validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        review.caregiver_reply = serializer.validated_data["reply_text"]
        review.replied_at = timezone.now()
        review.save(update_fields=["caregiver_reply", "replied_at"])

        return api_success(
            data={"review": _serialize_review(review), "persisted": True},
            message="Reply published successfully.",
        )


class ReviewFlagView(APIView):
    """POST /api/reviews/<int:review_id>/flag/ — Flag suspicious review."""

    permission_classes = [IsAuthenticated]

    def post(self, request, review_id):
        review = Review.objects.select_related("caregiver").filter(pk=review_id).first()
        if review is None:
            return api_error(message="Review not found.", status_code=status.HTTP_404_NOT_FOUND)

        serializer = ReviewFlagSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Flag submission validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        flag = ReviewFlag.objects.create(
            review=review,
            reported_by=request.user,
            reason=serializer.validated_data["reason"],
            details=serializer.validated_data.get("details", ""),
        )
        review.is_suspicious = True
        review.moderation_status = Review.ModerationStatus.FLAGGED
        review.save(update_fields=["is_suspicious", "moderation_status"])
        _recalculate_caregiver_rating(review.caregiver)

        return api_success(
            data={"flag_id": flag.pk, "review_id": review.pk, "persisted": True},
            message="Review flagged and sent to the moderation queue.",
        )


class SuspiciousReviewListView(APIView):
    """GET /api/reviews/suspicious/ — Admin queue of flagged reviews."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = Review.objects.filter(
            Q(is_suspicious=True) | Q(moderation_status=Review.ModerationStatus.FLAGGED)
        ).select_related("author", "caregiver", "caregiver__user", "booking")
        items = [_serialize_review(r) for r in qs]
        return api_success(data={"flagged_reviews": items, "total": len(items)})


class ReviewModerateView(APIView):
    """POST /api/reviews/<int:review_id>/moderate/ — Admin moderation decision."""

    permission_classes = [IsAdminRole]

    def post(self, request, review_id):
        review = Review.objects.select_related("author", "caregiver", "caregiver__user", "booking").filter(pk=review_id).first()
        if review is None:
            return api_error(message="Review not found.", status_code=status.HTTP_404_NOT_FOUND)

        serializer = ReviewModerationSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Moderation action validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        action = serializer.validated_data["action"]
        if action in ("publish", "dismiss_flag"):
            review.is_public = True
            review.is_suspicious = False
            review.moderation_status = Review.ModerationStatus.PUBLISHED
            review.flags.filter(is_resolved=False).update(is_resolved=True, resolved_by=request.user)
        elif action == "hide":
            review.is_public = False
            review.moderation_status = Review.ModerationStatus.HIDDEN
        elif action == "delete":
            review.is_public = False
            review.is_suspicious = True
            review.moderation_status = Review.ModerationStatus.DELETED
            review.flags.filter(is_resolved=False).update(is_resolved=True, resolved_by=request.user)
        elif action == "ban_author":
            review.is_public = False
            review.is_suspicious = True
            review.moderation_status = Review.ModerationStatus.DELETED
            review.author.account_status = User.AccountStatus.BANNED
            review.author.is_active = False
            review.author.save(update_fields=["account_status", "is_active"])
            review.flags.filter(is_resolved=False).update(is_resolved=True, resolved_by=request.user)

        review.save()
        _recalculate_caregiver_rating(review.caregiver)

        return api_success(
            data={"review": _serialize_review(review), "action": action, "persisted": True},
            message=f"Review #{review.pk} moderated via '{action}'.",
        )
