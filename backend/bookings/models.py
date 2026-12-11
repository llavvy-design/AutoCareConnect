
from django.conf import settings
from django.db import models


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings"
    )
    vehicle = models.ForeignKey(
        "vehicles.Vehicle",
        on_delete=models.PROTECT,
        related_name="bookings"
    )
    service = models.ForeignKey(
        "services.Service",
        on_delete=models.PROTECT,
        related_name="bookings"
    )
    preferred_date = models.DateField()
    preferred_time = models.TimeField(null=True, blank=True)
    issue_description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    quoted_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    final_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Booking #{self.pk} - {self.vehicle.registration_number}"


class Estimate(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"

    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name="estimate"
    )
    description = models.TextField(blank=True)
    labour_cost = models.DecimalField(max_digits=10, decimal_places=2)
    parts_cost = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING
    )
    valid_until = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Estimate for booking #{self.booking_id}"


class ServiceProgressEvent(models.Model):
    class Stage(models.TextChoices):
        BOOKING_CONFIRMED = "booking_confirmed", "Booking Confirmed"
        VEHICLE_RECEIVED = "vehicle_received", "Vehicle Received"
        INSPECTION_IN_PROGRESS = "inspection_in_progress", "Inspection in Progress"
        ESTIMATE_PREPARED = "estimate_prepared", "Estimate Prepared"
        AWAITING_CUSTOMER_APPROVAL = "awaiting_customer_approval", "Awaiting Customer Approval"
        REPAIR_IN_PROGRESS = "repair_in_progress", "Repair in Progress"
        QUALITY_CHECK = "quality_check", "Quality Check"
        READY_FOR_COLLECTION = "ready_for_collection", "Ready for Collection"
        COMPLETED = "completed", "Completed"

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name="progress_events"
    )
    stage = models.CharField(max_length=40, choices=Stage.choices)
    note = models.TextField(blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="service_progress_updates"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["booking", "stage"],
                name="unique_booking_progress_stage"
            )
        ]

    def __str__(self):
        return f"Booking #{self.booking_id}: {self.get_stage_display()}"
