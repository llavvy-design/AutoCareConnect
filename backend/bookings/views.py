from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsWorkshopStaff

from .models import Booking, Estimate
from .serializers import (
    BookingSerializer,
    EstimateDecisionSerializer,
    EstimateSerializer,
    WorkshopBookingStatusSerializer,
    WorkshopEstimateWriteSerializer,
)


class BookingListCreateView(generics.ListCreateAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(
            customer=self.request.user
        ).select_related(
            "customer",
            "vehicle",
            "service"
        ).prefetch_related("estimate")

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)


class BookingDetailView(generics.RetrieveAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(
            customer=self.request.user
        ).select_related(
            "customer",
            "vehicle",
            "service"
        ).prefetch_related("estimate")


class WorkshopBookingListView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated, IsWorkshopStaff]

    def get_queryset(self):
        return Booking.objects.select_related(
            "customer",
            "vehicle",
            "service"
        ).prefetch_related("estimate")


class WorkshopBookingStatusUpdateView(generics.UpdateAPIView):
    serializer_class = WorkshopBookingStatusSerializer
    permission_classes = [IsAuthenticated, IsWorkshopStaff]
    http_method_names = ["patch", "options", "head"]

    def get_queryset(self):
        return Booking.objects.all()


class CustomerEstimateListView(generics.ListAPIView):
    serializer_class = EstimateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Estimate.objects.filter(
            booking__customer=self.request.user
        ).select_related(
            "booking",
            "booking__service",
            "booking__vehicle"
        ).order_by("-created_at")


class CustomerEstimateDecisionView(generics.UpdateAPIView):
    serializer_class = EstimateDecisionSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["patch", "options", "head"]

    def get_queryset(self):
        return Estimate.objects.filter(
            booking__customer=self.request.user
        ).select_related("booking")

    def perform_update(self, serializer):
        estimate = serializer.save()
        estimate.booking.quoted_amount = estimate.total_amount
        estimate.booking.save(update_fields=["quoted_amount", "updated_at"])


class WorkshopBookingEstimateView(APIView):
    permission_classes = [IsAuthenticated, IsWorkshopStaff]
    http_method_names = ["get", "post", "patch", "options", "head"]

    def get_booking(self, booking_id):
        return get_object_or_404(
            Booking.objects.select_related(
                "customer",
                "vehicle",
                "service"
            ),
            pk=booking_id
        )

    def get_estimate(self, booking):
        return get_object_or_404(
            Estimate.objects.select_related(
                "booking",
                "booking__service",
                "booking__vehicle"
            ),
            booking=booking
        )

    def get(self, request, booking_id):
        booking = self.get_booking(booking_id)
        estimate = self.get_estimate(booking)
        return Response(EstimateSerializer(estimate).data)

    def post(self, request, booking_id):
        booking = self.get_booking(booking_id)

        if hasattr(booking, "estimate"):
            raise ValidationError(
                "An estimate already exists for this booking. Update the existing estimate instead."
            )

        serializer = WorkshopEstimateWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        estimate = serializer.save(
            booking=booking,
            total_amount=(
                serializer.validated_data["labour_cost"]
                + serializer.validated_data["parts_cost"]
            )
        )

        booking.quoted_amount = estimate.total_amount
        booking.save(update_fields=["quoted_amount", "updated_at"])

        return Response(
            EstimateSerializer(estimate).data,
            status=status.HTTP_201_CREATED
        )

    def patch(self, request, booking_id):
        booking = self.get_booking(booking_id)
        estimate = self.get_estimate(booking)

        serializer = WorkshopEstimateWriteSerializer(
            estimate,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        estimate = serializer.save()

        booking.quoted_amount = estimate.total_amount
        booking.save(update_fields=["quoted_amount", "updated_at"])

        return Response(EstimateSerializer(estimate).data)
