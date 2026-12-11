from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsWorkshopStaff

from .models import Booking, Estimate, ServiceProgressEvent
from .progress_serializers import (
    ServiceProgressTrackingSerializer,
    WorkshopProgressUpdateSerializer,
)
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

    @transaction.atomic
    def perform_update(self, serializer):
        booking = serializer.save()
        if booking.status == Booking.Status.CONFIRMED and not booking.progress_events.exists():
            ServiceProgressEvent.objects.create(
                booking=booking,
                stage=ServiceProgressEvent.Stage.BOOKING_CONFIRMED,
                note="Your booking has been confirmed by the workshop.",
                updated_by=self.request.user,
            )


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


class CustomerServiceTrackingListView(generics.ListAPIView):
    serializer_class = ServiceProgressTrackingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(
            customer=self.request.user
        ).select_related(
            "customer", "vehicle", "service", "estimate"
        ).prefetch_related("progress_events__updated_by").order_by("-updated_at")


class CustomerServiceTrackingDetailView(generics.RetrieveAPIView):
    serializer_class = ServiceProgressTrackingSerializer
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = "booking_id"

    def get_queryset(self):
        return Booking.objects.filter(
            customer=self.request.user
        ).select_related(
            "customer", "vehicle", "service", "estimate"
        ).prefetch_related("progress_events__updated_by")


class WorkshopServiceProgressView(APIView):
    permission_classes = [IsAuthenticated, IsWorkshopStaff]
    http_method_names = ["get", "post", "options", "head"]

    def get_booking(self, booking_id):
        return get_object_or_404(
            Booking.objects.select_related("customer", "vehicle", "service", "estimate").prefetch_related("progress_events__updated_by"),
            pk=booking_id,
        )

    def get(self, request, booking_id):
        booking = self.get_booking(booking_id)
        return Response(ServiceProgressTrackingSerializer(booking).data)

    @transaction.atomic
    def post(self, request, booking_id):
        booking = get_object_or_404(
            Booking.objects.select_for_update().select_related(
                "customer",
                "vehicle",
                "service",
                "estimate",
            ).prefetch_related("progress_events__updated_by"),
            pk=booking_id,
        )
        serializer = WorkshopProgressUpdateSerializer(
            data=request.data,
            context={"booking": booking},
        )
        serializer.is_valid(raise_exception=True)
        event = ServiceProgressEvent.objects.create(
            booking=booking,
            stage=serializer.validated_data["stage"],
            note=serializer.validated_data.get("note", ""),
            updated_by=request.user,
        )
        update_fields = ["updated_at"]
        if event.stage == ServiceProgressEvent.Stage.REPAIR_IN_PROGRESS:
            booking.status = Booking.Status.IN_PROGRESS
            update_fields.append("status")
        elif event.stage == ServiceProgressEvent.Stage.COMPLETED:
            booking.status = Booking.Status.COMPLETED
            update_fields.append("status")
        booking.save(update_fields=update_fields)
        booking.refresh_from_db()
        return Response(
            ServiceProgressTrackingSerializer(booking).data,
            status=status.HTTP_201_CREATED,
        )
