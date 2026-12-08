from django.utils import timezone
from rest_framework import serializers

from services.models import Service
from vehicles.models import Vehicle

from .models import Booking, Estimate


class EstimateSerializer(serializers.ModelSerializer):
    booking_id = serializers.IntegerField(read_only=True)
    service_name = serializers.CharField(
        source="booking.service.name",
        read_only=True
    )
    vehicle_registration = serializers.CharField(
        source="booking.vehicle.registration_number",
        read_only=True
    )
    vehicle_make = serializers.CharField(
        source="booking.vehicle.make",
        read_only=True
    )
    vehicle_model = serializers.CharField(
        source="booking.vehicle.model",
        read_only=True
    )
    preferred_date = serializers.DateField(
        source="booking.preferred_date",
        read_only=True
    )

    class Meta:
        model = Estimate
        fields = [
            "id",
            "booking_id",
            "service_name",
            "vehicle_registration",
            "vehicle_make",
            "vehicle_model",
            "preferred_date",
            "description",
            "labour_cost",
            "parts_cost",
            "total_amount",
            "status",
            "valid_until",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "booking_id",
            "total_amount",
            "status",
            "created_at",
            "updated_at",
        ]


class WorkshopEstimateWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Estimate
        fields = [
            "description",
            "labour_cost",
            "parts_cost",
            "valid_until",
        ]

    def validate_labour_cost(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Labour cost cannot be negative."
            )
        return value

    def validate_parts_cost(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Parts cost cannot be negative."
            )
        return value

    def validate_valid_until(self, value):
        if value and value < timezone.localdate():
            raise serializers.ValidationError(
                "The estimate validity date cannot be in the past."
            )
        return value

    def validate(self, attrs):
        if self.instance and self.instance.status != Estimate.Status.PENDING:
            raise serializers.ValidationError(
                "Only pending estimates can be updated."
            )
        return attrs

    def create(self, validated_data):
        validated_data["total_amount"] = (
            validated_data["labour_cost"] + validated_data["parts_cost"]
        )
        return super().create(validated_data)

    def update(self, instance, validated_data):
        labour_cost = validated_data.get(
            "labour_cost",
            instance.labour_cost
        )
        parts_cost = validated_data.get(
            "parts_cost",
            instance.parts_cost
        )
        validated_data["total_amount"] = labour_cost + parts_cost
        return super().update(instance, validated_data)


class EstimateDecisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Estimate
        fields = ["status"]

    def validate_status(self, value):
        if value not in [
            Estimate.Status.ACCEPTED,
            Estimate.Status.REJECTED,
        ]:
            raise serializers.ValidationError(
                "You can only accept or reject an estimate."
            )

        if self.instance.status != Estimate.Status.PENDING:
            raise serializers.ValidationError(
                "This estimate has already been responded to."
            )

        valid_until = self.instance.valid_until
        if valid_until and valid_until < timezone.localdate():
            raise serializers.ValidationError(
                "This estimate has expired and can no longer be accepted or rejected."
            )

        return value


class BookingSerializer(serializers.ModelSerializer):
    vehicle = serializers.PrimaryKeyRelatedField(
        queryset=Vehicle.objects.none()
    )
    service = serializers.PrimaryKeyRelatedField(
        queryset=Service.objects.filter(is_active=True)
    )
    vehicle_registration = serializers.CharField(
        source="vehicle.registration_number",
        read_only=True
    )
    vehicle_make = serializers.CharField(
        source="vehicle.make",
        read_only=True
    )
    vehicle_model = serializers.CharField(
        source="vehicle.model",
        read_only=True
    )
    service_name = serializers.CharField(
        source="service.name",
        read_only=True
    )
    service_base_price = serializers.DecimalField(
        source="service.base_price",
        max_digits=10,
        decimal_places=2,
        read_only=True
    )
    customer_name = serializers.SerializerMethodField()
    customer_email = serializers.EmailField(
        source="customer.email",
        read_only=True
    )
    customer_phone = serializers.SerializerMethodField()
    estimate = EstimateSerializer(read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "customer_name",
            "customer_email",
            "customer_phone",
            "vehicle",
            "vehicle_registration",
            "vehicle_make",
            "vehicle_model",
            "service",
            "service_name",
            "service_base_price",
            "preferred_date",
            "preferred_time",
            "issue_description",
            "status",
            "quoted_amount",
            "final_amount",
            "estimate",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "quoted_amount",
            "final_amount",
            "estimate",
            "created_at",
            "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        request = self.context.get("request")

        if request and request.user.is_authenticated:
            self.fields["vehicle"].queryset = Vehicle.objects.filter(
                owner=request.user
            )

    def get_customer_name(self, obj):
        return obj.customer.get_full_name()

    def get_customer_phone(self, obj):
        profile = getattr(obj.customer, "customer_profile", None)
        return profile.phone_number if profile else ""

    def validate_preferred_date(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError(
                "The preferred service date cannot be in the past."
            )
        return value


class WorkshopBookingStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ["status"]

    def validate_status(self, value):
        current_status = self.instance.status

        allowed_transitions = {
            Booking.Status.PENDING: [
                Booking.Status.CONFIRMED,
                Booking.Status.CANCELLED,
            ],
            Booking.Status.CONFIRMED: [
                Booking.Status.IN_PROGRESS,
                Booking.Status.CANCELLED,
            ],
            Booking.Status.IN_PROGRESS: [
                Booking.Status.COMPLETED,
            ],
            Booking.Status.COMPLETED: [],
            Booking.Status.CANCELLED: [],
        }

        if value == current_status:
            return value

        if value not in allowed_transitions.get(current_status, []):
            raise serializers.ValidationError(
                f"A booking cannot move from {current_status} to {value}."
            )

        return value
