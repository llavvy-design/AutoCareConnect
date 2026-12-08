
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsWorkshopStaff

from .models import Booking
from .serializers import (
    BookingSerializer,
    WorkshopBookingStatusSerializer,
)


class BookingListCreateView(generics.ListCreateAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(
            customer=self.request.user
        ).select_related("customer", "vehicle", "service")

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)


class BookingDetailView(generics.RetrieveAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(
            customer=self.request.user
        ).select_related("customer", "vehicle", "service")


class WorkshopBookingListView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated, IsWorkshopStaff]

    def get_queryset(self):
        return Booking.objects.select_related(
            "customer",
            "vehicle",
            "service"
        ).all()


class WorkshopBookingStatusUpdateView(generics.UpdateAPIView):
    serializer_class = WorkshopBookingStatusSerializer
    permission_classes = [IsAuthenticated, IsWorkshopStaff]
    http_method_names = ["patch", "options", "head"]

    def get_queryset(self):
        return Booking.objects.all()
