"""Root URL configuration for the CareNest backend."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def api_root(_request):
    """Root endpoint summarizing available CareNest API prefixes."""
    return JsonResponse(
        {
            "success": True,
            "service": "CareNest Backend API",
            "version": "1.0.0",
            "endpoints": {
                "health": "/api/health/",
                "admin": "/admin/",
                "accounts": "/api/accounts/",
                "caregivers": "/api/caregivers/",
                "bookings": "/api/bookings/",
                "reviews": "/api/reviews/",
                "chatbot": "/api/chatbot/",
                "recommendations": "/api/recommendations/",
                "admin_panel": "/api/admin-panel/",
            },
        }
    )


def health_check(_request):
    """Lightweight health endpoint to verify the Django server is running."""
    return JsonResponse(
        {
            "status": "ok",
            "service": "CareNest Backend API",
            "phase": "Phase 2 - Backend Coding",
            "apps": [
                "accounts",
                "caregivers",
                "bookings",
                "reviews",
                "chatbot",
                "recommendations",
                "admin_panel",
            ],
        }
    )


urlpatterns = [
    path("", api_root, name="api-root"),
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="api-health"),
    # Domain API routes (endpoints will be added in subsequent Phase 2 tasks)
    path("api/accounts/", include("apps.accounts.urls")),
    path("api/caregivers/", include("apps.caregivers.urls")),
    path("api/bookings/", include("apps.bookings.urls")),
    path("api/reviews/", include("apps.reviews.urls")),
    path("api/chatbot/", include("apps.chatbot.urls")),
    path("api/recommendations/", include("apps.recommendations.urls")),
    path("api/admin-panel/", include("apps.admin_panel.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
