from rest_framework import serializers

from .models import Vehicle


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = [
            "id",
            "make",
            "model",
            "year",
            "registration_number",
            "color",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_registration_number(self, value):
        registration_number = value.strip().upper()

        queryset = Vehicle.objects.filter(
            registration_number__iexact=registration_number
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                "A vehicle with this registration number already exists."
            )

        return registration_number

    def validate_year(self, value):
        from datetime import date

        if value < 1900 or value > date.today().year + 1:
            raise serializers.ValidationError(
                "Enter a valid vehicle manufacturing year."
            )

        return value