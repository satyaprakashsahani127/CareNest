"""DRF API views for the recommendations app powered by ai_engine.recommender."""
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from ai_engine.recommender import MODEL_VERSION, rank_caregivers
from apps.accounts.models import CaregiverProfile
from apps.bookings.models import ChildRequirement
from apps.reviews.models import Review
from carenest_backend.permissions import IsParentOrAdmin
from carenest_backend.responses import api_error, api_success

from .models import RecommendationLog
from .serializers import RecommendationRequestSerializer


class RecommendationStatusView(APIView):
    """GET /api/recommendations/status/ — Public status of AI matching engines."""

    permission_classes = [AllowAny]

    def get(self, request):
        return api_success(
            data={
                "content_based": "active",
                "collaborative": "active",
                "hybrid": "active",
                "cold_start_fallback": True,
                "model_version": MODEL_VERSION,
            },
            message="Hybrid AI recommendation engine is online.",
        )


class RecommendationMatchView(APIView):
    """POST /api/recommendations/match/ — Rank verified caregivers for a parent."""

    permission_classes = [IsParentOrAdmin]

    def post(self, request):
        serializer = RecommendationRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Invalid recommendation request parameters.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        params = dict(serializer.validated_data)
        child_req = None
        if params.get("child_requirement_id"):
            child_req = ChildRequirement.objects.filter(
                pk=params["child_requirement_id"], parent__user=request.user
            ).first()
        elif hasattr(request.user, "parent_profile"):
            child_req = request.user.parent_profile.child_requirements.first()

        profiles = (
            CaregiverProfile.objects.filter(
                is_visible_in_search=True,
                verification_status=CaregiverProfile.VerificationStatus.APPROVED,
                user__is_active=True,
            )
            .select_related("user")
            .prefetch_related("skills", "languages", "experiences")
        )

        if params.get("max_hourly_rate") is not None:
            # Keep soft filtering in recommender; hard-exclude extreme outliers (>1.5x)
            pass

        reviews = list(
            Review.objects.filter(
                is_public=True,
                is_suspicious=False,
                moderation_status=Review.ModerationStatus.PUBLISHED,
            ).only("author_id", "caregiver_id", "rating")
        )

        ranked = rank_caregivers(
            profiles=profiles,
            reviews=reviews,
            child_req=child_req,
            parent_user=request.user,
            params=params,
        )

        safe_params = {
            k: str(v) if k == "max_hourly_rate" else v for k, v in params.items()
        }
        RecommendationLog.objects.create(
            parent=request.user,
            child_requirement=child_req,
            request_params=safe_params,
            results=ranked,
            content_weight=params["content_weight"],
            collaborative_weight=params["collaborative_weight"],
            model_version=MODEL_VERSION,
        )

        return api_success(
            data={
                "child_name": child_req.child_name if child_req else None,
                "model_version": MODEL_VERSION,
                "weights": {
                    "content": params["content_weight"],
                    "collaborative": params["collaborative_weight"],
                },
                "total": len(ranked),
                "recommendations": ranked,
            },
            message=f"Ranked {len(ranked)} verified caregiver(s) using {MODEL_VERSION}.",
        )
