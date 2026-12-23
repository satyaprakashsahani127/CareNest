"""DRF API views for the accounts app connected to SQLite ORM (Phase 4 - Task 1)."""
from django.contrib.auth import authenticate
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.caregivers.models import CaregiverSkill
from carenest_backend.responses import api_error, api_success

from .models import CaregiverProfile, ParentProfile, User
from .serializers import (
    ForgotPasswordSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserProfileUpdateSerializer,
)


def _issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


def _serialize_user(user):
    payload = {
        "id": user.pk,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "full_name": user.full_name,
        "phone": user.phone,
        "role": user.role,
        "account_status": user.account_status,
        "street_address": user.street_address,
        "apt_unit": user.apt_unit,
        "city": user.city,
        "state": user.state,
        "postal_code": user.postal_code,
        "emergency_contact_name": user.emergency_contact_name,
        "emergency_contact_relationship": user.emergency_contact_relationship,
        "emergency_contact_phone": user.emergency_contact_phone,
        "sms_alerts": user.sms_alerts,
        "email_recommendations": user.email_recommendations,
        "is_email_verified": user.is_email_verified,
        "is_phone_verified": user.is_phone_verified,
        "date_joined": user.date_joined.isoformat(),
    }
    if user.role == User.Role.PARENT and hasattr(user, "parent_profile"):
        pp = user.parent_profile
        payload["parent_profile"] = {
            "num_children": pp.num_children,
            "primary_child_age": pp.primary_child_age,
            "special_needs": pp.special_needs,
            "is_id_verified": pp.is_id_verified,
        }
    elif user.role == User.Role.CAREGIVER and hasattr(user, "caregiver_profile"):
        cp = user.caregiver_profile
        payload["caregiver_profile"] = {
            "id": cp.pk,
            "headline": cp.headline,
            "hourly_rate": str(cp.hourly_rate),
            "years_experience": cp.years_experience,
            "verification_tier": cp.verification_tier,
            "verification_status": cp.verification_status,
            "average_rating": str(cp.average_rating),
            "review_count": cp.review_count,
        }
    return payload


class RegisterView(APIView):
    """POST /api/accounts/register/ — Dual-role Parent/Caregiver registration."""

    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Registration validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        email = data["email"]
        if User.objects.filter(email=email).exists():
            return api_error(
                message="An account with this email already exists.",
                errors={"email": ["Email address is already registered."]},
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.create_user(
            email=email,
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            phone=data["phone"],
            role=data["role"],
            city=data["city"],
            postal_code=data["postal_code"],
        )

        if user.role == User.Role.PARENT:
            ParentProfile.objects.create(
                user=user,
                num_children=data.get("num_children", ""),
                primary_child_age=data.get("primary_child_age", ""),
                special_needs=data.get("special_needs", ""),
            )
        elif user.role == User.Role.CAREGIVER:
            cg_profile = CaregiverProfile.objects.create(
                user=user,
                years_experience=data.get("years_experience", ""),
                hourly_rate=data.get("hourly_rate") or 250,
                verification_status=CaregiverProfile.VerificationStatus.PENDING,
                is_visible_in_search=False,
            )
            for skill_name in data.get("skills", []):
                CaregiverSkill.objects.create(
                    caregiver=cg_profile,
                    category="Developmental & Care",
                    name=skill_name,
                    proficiency="Experienced",
                )

        tokens = _issue_tokens(user)
        return api_success(
            data={
                "user": _serialize_user(user),
                "tokens": tokens,
                "persisted": True,
            },
            message=f"{user.role.title()} account created successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """POST /api/accounts/login/ — Authenticate user, check role, issue JWT tokens."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Login validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]
        expected_role = serializer.validated_data["role"]

        user = authenticate(request, email=email, password=password)
        if user is None:
            return api_error(
                message="Invalid email or password.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        if user.account_status != User.AccountStatus.ACTIVE or not user.is_active:
            return api_error(
                message="This account is currently suspended or inactive.",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        if user.role != expected_role and not (expected_role == "admin" and user.is_staff):
            return api_error(
                message=f"This account is registered as '{user.role}', not '{expected_role}'.",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        tokens = _issue_tokens(user)
        return api_success(
            data={
                "user": _serialize_user(user),
                "tokens": tokens,
                "authenticated": True,
            },
            message="Signed in successfully.",
        )


class LogoutView(APIView):
    """POST /api/accounts/logout/ — Client logout acknowledgement."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        return api_success(message="Logged out successfully. Discard tokens on the client.")


class ForgotPasswordView(APIView):
    """POST /api/accounts/password-reset/ — Request password reset link."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Please provide a valid email address.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        return api_success(
            data={"email": serializer.validated_data["email"]},
            message="If an account matches that email, password reset instructions will be sent.",
        )


class MeProfileView(APIView):
    """GET/PATCH /api/accounts/me/ — Read or update authenticated user profile."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return api_success(
            data={"user": _serialize_user(request.user)},
            message="Authenticated profile retrieved.",
        )

    def patch(self, request):
        serializer = UserProfileUpdateSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return api_error(
                message="Profile update validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        data = serializer.validated_data
        new_email = data.get("email")
        if new_email and new_email.lower() != user.email.lower():
            if User.objects.filter(email=new_email.lower()).exclude(pk=user.pk).exists():
                return api_error(
                    message="That email address is already in use.",
                    errors={"email": ["Email already registered."]},
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            data["email"] = new_email.lower()

        for field, value in data.items():
            setattr(user, field, value)
        user.save()

        return api_success(
            data={"user": _serialize_user(user), "persisted": True},
            message="Profile updated successfully.",
        )
