"""URL routes for the bookings app."""
from django.urls import path

from .views import (
    BookingActionView,
    BookingDetailView,
    BookingListCreateView,
    BookingQuoteView,
    ChildRequirementsView,
)

urlpatterns = [
    path(
        "child-requirements/",
        ChildRequirementsView.as_view(),
        name="bookings-child-requirements",
    ),
    path("quote/", BookingQuoteView.as_view(), name="bookings-quote"),
    path("", BookingListCreateView.as_view(), name="bookings-list-create"),
    path("<str:booking_ref>/", BookingDetailView.as_view(), name="bookings-detail"),
    path(
        "<str:booking_ref>/<str:action>/",
        BookingActionView.as_view(),
        name="bookings-action",
    ),
]
