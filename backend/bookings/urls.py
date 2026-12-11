from django.urls import path

from .views import (
    BookingDetailView,
    BookingListCreateView,
    CustomerEstimateDecisionView,
    CustomerEstimateListView,
    CustomerServiceTrackingDetailView,
    CustomerServiceTrackingListView,
    WorkshopBookingEstimateView,
    WorkshopBookingListView,
    WorkshopBookingStatusUpdateView,
    WorkshopServiceProgressView,
)

urlpatterns = [
    path("", BookingListCreateView.as_view(), name="booking-list-create"),
    path("<int:pk>/", BookingDetailView.as_view(), name="booking-detail"),
    path("tracking/", CustomerServiceTrackingListView.as_view(), name="customer-service-tracking-list"),
    path("tracking/<int:booking_id>/", CustomerServiceTrackingDetailView.as_view(), name="customer-service-tracking-detail"),
    path(
        "estimates/",
        CustomerEstimateListView.as_view(),
        name="customer-estimate-list"
    ),
    path(
        "estimates/<int:pk>/decision/",
        CustomerEstimateDecisionView.as_view(),
        name="customer-estimate-decision"
    ),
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
    path("workshop/<int:booking_id>/progress/", WorkshopServiceProgressView.as_view(), name="workshop-service-progress"),
    path(
        "workshop/<int:booking_id>/estimate/",
        WorkshopBookingEstimateView.as_view(),
        name="workshop-booking-estimate"
    ),
]
