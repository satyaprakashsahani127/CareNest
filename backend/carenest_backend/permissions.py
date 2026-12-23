"""Role-based permission classes for CareNest (Parent, Caregiver, Admin)."""
from rest_framework.permissions import BasePermission


def _get_user_role(user):
    """Safely return normalized lowercase role string for an authenticated user."""
    if not user or not user.is_authenticated:
        return None
    role = getattr(user, "role", None)
    if role:
        return str(role).lower()
    if user.is_superuser or user.is_staff:
        return "admin"
    return None


class IsParentRole(BasePermission):
    """Allow access only to authenticated Parent accounts."""

    message = "Parent account role is required to access this resource."

    def has_permission(self, request, view):
        return _get_user_role(request.user) == "parent"


class IsCaregiverRole(BasePermission):
    """Allow access only to authenticated Caregiver accounts."""

    message = "Caregiver account role is required to access this resource."

    def has_permission(self, request, view):
        return _get_user_role(request.user) == "caregiver"


class IsAdminRole(BasePermission):
    """Allow access only to authenticated Admin or staff accounts."""

    message = "Administrator privileges are required to access this resource."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_staff or user.is_superuser or _get_user_role(user) == "admin")
        )


class IsParentOrAdmin(BasePermission):
    """Allow access to Parents or Admins."""

    message = "Parent or Admin role is required to access this resource."

    def has_permission(self, request, view):
        return _get_user_role(request.user) in ("parent", "admin")


class IsCaregiverOrAdmin(BasePermission):
    """Allow access to Caregivers or Admins."""

    message = "Caregiver or Admin role is required to access this resource."

    def has_permission(self, request, view):
        return _get_user_role(request.user) in ("caregiver", "admin")


class IsOwnerOrAdmin(BasePermission):
    """Object-level permission allowing only the resource owner or an Admin."""

    message = "You do not have permission to modify this resource."

    def has_object_permission(self, request, view, obj):
        if _get_user_role(request.user) == "admin":
            return True
        if obj == request.user:
            return True
        owner = getattr(obj, "user", None)
        return owner == request.user
