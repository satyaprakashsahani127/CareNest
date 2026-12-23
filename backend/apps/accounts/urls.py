"""URL routes for the accounts app (auth, registration, profile & JWT)."""
from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from .views import (
    ForgotPasswordView,
    LoginView,
    LogoutView,
    MeProfileView,
    RegisterView,
)

urlpatterns = [
    # Registration, login & profile contracts
    path("register/", RegisterView.as_view(), name="accounts-register"),
    path("login/", LoginView.as_view(), name="accounts-login"),
    path("logout/", LogoutView.as_view(), name="accounts-logout"),
    path("me/", MeProfileView.as_view(), name="accounts-me"),
    path("password-reset/", ForgotPasswordView.as_view(), name="accounts-password-reset"),
    # SimpleJWT token endpoints (active once Phase 3 User model is migrated)
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("token/verify/", TokenVerifyView.as_view(), name="token_verify"),
]
