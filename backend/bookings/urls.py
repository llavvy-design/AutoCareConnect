
from django.urls import path

from .views import (
    BookingDetailView,
    BookingListCreateView,
    WorkshopBookingListView,
    WorkshopBookingStatusUpdateView,
)

urlpatterns = [
    path("", BookingListCreateView.as_view(), name="booking-list-create"),
    path("<int:pk>/", BookingDetailView.as_view(), name="booking-detail"),
    path(
        "workshop/",
        WorkshopBookingListView.as_view(),
        name="workshop-booking-list"
    ),
    path(
        "workshop/<int:pk>/status/",
        WorkshopBookingStatusUpdateView.as_view(),
        name="workshop-booking-status"
    ),
]
