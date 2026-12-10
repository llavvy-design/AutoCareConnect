
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import CustomerProfile

User = get_user_model()


class CustomerProfileUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    phone_number = serializers.CharField(max_length=20, allow_blank=True)

    def validate_full_name(self, value):
        value = " ".join(value.split())

        if not value:
            raise serializers.ValidationError("Full name is required.")

        return value

    def validate_phone_number(self, value):
        value = value.strip()

        if value and len(value) < 9:
            raise serializers.ValidationError("Please enter a valid phone number.")

        return value

    def update(self, instance, validated_data):
        full_name = validated_data["full_name"].split(" ", 1)
        instance.first_name = full_name[0]
        instance.last_name = full_name[1] if len(full_name) > 1 else ""
        instance.save(update_fields=["first_name", "last_name"])

        profile, created = CustomerProfile.objects.get_or_create(user=instance)
        profile.phone_number = validated_data["phone_number"]
        profile.save(update_fields=["phone_number", "updated_at"])

        return instance


class ProfilePhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerProfile
        fields = ["profile_photo"]

    def validate_profile_photo(self, value):
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("The profile photo must be 5 MB or smaller.")

        allowed_types = ["image/jpeg", "image/png", "image/webp"]

        if getattr(value, "content_type", "") not in allowed_types:
            raise serializers.ValidationError("Upload a JPG, PNG, or WebP image.")

        return value


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = self.context["request"].user

        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({
                "current_password": "Your current password is incorrect."
            })

        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "The new passwords do not match."
            })

        try:
            validate_password(attrs["new_password"], user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({
                "new_password": list(error.messages)
            })

        return attrs

    def save(self):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user
