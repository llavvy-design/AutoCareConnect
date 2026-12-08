
from django.utils import timezone
from rest_framework import serializers

from services.models import Service
from vehicles.models import Vehicle
from .models import Booking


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

    class Meta:
        model = Booking
        fields = [
            "id",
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
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "quoted_amount",
            "final_amount",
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

    def validate_preferred_date(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError(
                "The preferred service date cannot be in the past."
            )

        return value
