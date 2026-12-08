
from rest_framework import serializers

from .models import Service


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = [
            "id",
            "name",
            "description",
            "base_price",
            "estimated_duration_hours",
        ]
        read_only_fields = fields
