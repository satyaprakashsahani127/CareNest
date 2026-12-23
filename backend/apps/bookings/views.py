"""DRF API views for the bookings app connected to SQLite ORM (Phase 4 - Task 2)."""
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.models import CaregiverProfile, ParentProfile
from carenest_backend.permissions import IsParentOrAdmin, _get_user_role
from carenest_backend.responses import api_error, api_success

from .models import Booking, ChildRequirement
from .serializers import (
    BOOKING_ACTIONS,
    BookingActionSerializer,
    BookingCreateSerializer,
    BookingQuoteSerializer,
    BookingRescheduleSerializer,
    ChildRequirementSerializer,
    calculate_booking_quote,
)

CAREGIVER_ONLY_ACTIONS = ("accept", "decline", "start", "complete")


def _serialize_booking(booking):
    return {
        "id": booking.pk,
        "booking_ref": booking.booking_ref,
        "parent_email": booking.parent.email,
        "parent_name": booking.parent.full_name,
        "caregiver_id": booking.caregiver_id,
        "caregiver_name": booking.caregiver.user.full_name,
        "child_name": booking.child_name,
        "session_date": booking.session_date.isoformat(),
        "start_time": booking.start_time,
        "duration_hours": booking.duration_hours,
        "pricing": {
            "hourly_rate": str(booking.hourly_rate),
            "subtotal": str(booking.subtotal),
            "guarantee_fee": str(booking.guarantee_fee),
            "total": str(booking.total_amount),
            "currency": "INR",
        },
        "location": booking.location,
        "instructions": booking.instructions,
        "emergency_phone": booking.emergency_phone,
        "status": booking.status,
        "escrow_status": booking.escrow_status,
        "status_note": booking.status_note,
        "created_at": booking.created_at.isoformat(),
    }


def _can_access_booking(user, booking):
    if _get_user_role(user) == "admin":
        return True
    return booking.parent_id == user.pk or booking.caregiver.user_id == user.pk


class ChildRequirementsView(APIView):
    """GET/POST /api/bookings/child-requirements/ — Child profiles & allergies."""

    permission_classes = [IsParentOrAdmin]

    def get(self, request):
        parent_profile = ParentProfile.objects.filter(user=request.user).first()
        if parent_profile is None:
            return api_success(data={"children": [], "total": 0})
        children = list(
            parent_profile.child_requirements.values(
                "id",
                "child_name",
                "age_category",
                "health_conditions",
                "special_instructions",
                "required_certifications",
                "language_preference",
                "creative_play",
                "typical_schedule",
                "max_hourly_rate",
                "created_at",
            )
        )
        return api_success(data={"children": children, "total": len(children)})

    def post(self, request):
        serializer = ChildRequirementSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Child requirements validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        parent_profile, _ = ParentProfile.objects.get_or_create(user=request.user)
        child_req = ChildRequirement.objects.create(parent=parent_profile, **serializer.validated_data)
        return api_success(
            data={"id": child_req.pk, "child_requirement": serializer.validated_data, "persisted": True},
            message="Child requirements saved successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class BookingQuoteView(APIView):
    """POST /api/bookings/quote/ — Server-side booking cost estimator."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = BookingQuoteSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Invalid booking quote parameters.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        quote = calculate_booking_quote(
            serializer.validated_data["hourly_rate"],
            serializer.validated_data["duration_hours"],
        )
        return api_success(data=quote, message="Booking cost calculated.")


class BookingListCreateView(APIView):
    """GET/POST /api/bookings/ — List user bookings or create a booking request."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = _get_user_role(request.user)
        qs = Booking.objects.select_related("parent", "caregiver", "caregiver__user")
        if role == "parent":
            qs = qs.filter(parent=request.user)
        elif role == "caregiver":
            qs = qs.filter(caregiver__user=request.user)
        elif role != "admin":
            return api_success(data={"bookings": [], "total": 0})

        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)

        items = [_serialize_booking(b) for b in qs]
        return api_success(data={"bookings": items, "total": len(items)})

    def post(self, request):
        serializer = BookingCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Booking request validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        caregiver = CaregiverProfile.objects.select_related("user").filter(pk=data["caregiver_id"]).first()
        if caregiver is None:
            return api_error(message="Selected caregiver was not found.", status_code=status.HTTP_404_NOT_FOUND)

        child_req = None
        child_name = data.get("child_name", "").strip()
        if data.get("child_id"):
            child_req = ChildRequirement.objects.filter(pk=data["child_id"], parent__user=request.user).first()
            if child_req and not child_name:
                child_name = child_req.child_name
        if not child_name:
            return api_error(message="Child name or valid child_id is required.", status_code=status.HTTP_400_BAD_REQUEST)

        # Authoritative pricing always comes from the caregiver's DB rate
        quote = calculate_booking_quote(caregiver.hourly_rate, data["duration_hours"])

        booking = Booking.objects.create(
            parent=request.user,
            caregiver=caregiver,
            child_requirement=child_req,
            child_name=child_name,
            session_date=data["session_date"],
            start_time=data["start_time"],
            duration_hours=data["duration_hours"],
            hourly_rate=quote["hourly_rate"],
            subtotal=quote["subtotal"],
            guarantee_fee=quote["guarantee_fee"],
            total_amount=quote["total"],
            location=data["location"],
            instructions=data.get("instructions", ""),
            emergency_phone=data["emergency_phone"],
            status=Booking.Status.PENDING,
            escrow_status=Booking.EscrowStatus.HELD_PENDING_ACCEPT,
        )
        return api_success(
            data={"booking": _serialize_booking(booking), "persisted": True},
            message="Booking request created successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class BookingDetailView(APIView):
    """GET /api/bookings/<str:booking_ref>/ — Booking detail view."""

    permission_classes = [IsAuthenticated]

    def get(self, request, booking_ref):
        booking = (
            Booking.objects.select_related("parent", "caregiver", "caregiver__user")
            .filter(booking_ref=booking_ref)
            .first()
        )
        if booking is None:
            return api_error(message="Booking not found.", status_code=status.HTTP_404_NOT_FOUND)
        if not _can_access_booking(request.user, booking):
            return api_error(message="You do not have access to this booking.", status_code=status.HTTP_403_FORBIDDEN)
        return api_success(data={"booking": _serialize_booking(booking)})


class BookingActionView(APIView):
    """POST /api/bookings/<str:booking_ref>/<str:action>/ — Lifecycle transitions."""

    permission_classes = [IsAuthenticated]

    def post(self, request, booking_ref, action):
        action = action.lower()
        if action not in BOOKING_ACTIONS:
            return api_error(
                message=f"Unsupported booking action '{action}'.",
                errors={"allowed_actions": list(BOOKING_ACTIONS)},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        booking = (
            Booking.objects.select_related("parent", "caregiver", "caregiver__user")
            .filter(booking_ref=booking_ref)
            .first()
        )
        if booking is None:
            return api_error(message="Booking not found.", status_code=status.HTTP_404_NOT_FOUND)
        if not _can_access_booking(request.user, booking):
            return api_error(message="You do not have access to this booking.", status_code=status.HTTP_403_FORBIDDEN)

        role = _get_user_role(request.user)
        if action in CAREGIVER_ONLY_ACTIONS and role not in ("caregiver", "admin"):
            return api_error(
                message=f"Only a caregiver or admin can perform '{action}'.",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        if action == "reschedule":
            serializer = BookingRescheduleSerializer(data=request.data)
        else:
            serializer = BookingActionSerializer(data=request.data)

        if not serializer.is_valid():
            return api_error(
                message=f"Invalid payload for booking action '{action}'.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        if action == "accept":
            booking.status = Booking.Status.CONFIRMED
            booking.escrow_status = Booking.EscrowStatus.ESCROW_HELD
        elif action == "decline":
            booking.status = Booking.Status.DECLINED
            booking.escrow_status = Booking.EscrowStatus.REFUNDED
        elif action == "reschedule":
            booking.session_date = data["new_date"]
            booking.start_time = data["new_start_time"]
            booking.status = Booking.Status.RESCHEDULE_REQUESTED
            booking.status_note = data.get("reason", "")
        elif action == "cancel":
            booking.status = Booking.Status.CANCELLED
            booking.escrow_status = Booking.EscrowStatus.REFUNDED
        elif action == "start":
            booking.status = Booking.Status.IN_PROGRESS
        elif action == "complete":
            booking.status = Booking.Status.COMPLETED
            booking.escrow_status = Booking.EscrowStatus.PAYOUT_DEPOSITED

        if action != "reschedule" and data.get("note"):
            booking.status_note = data["note"]
        booking.save()

        return api_success(
            data={"booking": _serialize_booking(booking), "persisted": True},
            message=f"Booking {booking.booking_ref} updated via '{action}'.",
        )
