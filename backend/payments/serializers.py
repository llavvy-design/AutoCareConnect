
from rest_framework import serializers

from .models import Payment
from .services import normalize_phone_number


class STKPushRequestSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField(min_value=1)
    phone_number = serializers.CharField(max_length=20)

    def validate_phone_number(self, value):
        try:
            return normalize_phone_number(value)
        except ValueError as error:
            raise serializers.ValidationError(str(error)) from error


class PaymentSerializer(serializers.ModelSerializer):
    booking_id = serializers.IntegerField(read_only=True)
    customer_name = serializers.SerializerMethodField()
    customer_email = serializers.EmailField(
        source="customer.email",
        read_only=True
    )
    service_name = serializers.CharField(
        source="booking.service.name",
        read_only=True
    )
    vehicle_registration = serializers.CharField(
        source="booking.vehicle.registration_number",
        read_only=True
    )

    class Meta:
        model = Payment
        fields = [
            "id",
            "booking_id",
            "customer_name",
            "customer_email",
            "service_name",
            "vehicle_registration",
            "amount",
            "method",
            "status",
            "phone_number",
            "mpesa_receipt_number",
            "transaction_date",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_customer_name(self, obj):
        full_name = obj.customer.get_full_name().strip()
        return full_name or obj.customer.username
