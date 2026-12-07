
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import CustomerProfile

User = get_user_model()


class CustomerSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    phone_number = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "full_name", "email", "phone_number"]

    def get_full_name(self, obj):
        return obj.get_full_name()

    def get_phone_number(self, obj):
        profile = getattr(obj, "customer_profile", None)
        return profile.phone_number if profile else ""


class RegistrationSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=150)
    phone_number = serializers.CharField(max_length=20)
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    def validate_email(self, value):
        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return value

    def validate_phone_number(self, value):
        value = value.strip()

        if len(value) < 9:
            raise serializers.ValidationError(
                "Please enter a valid phone number."
            )

        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({
                "password_confirm": "Your passwords do not match."
            })

        candidate = User(
            username=uuid.uuid4().hex,
            email=attrs["email"],
            first_name=attrs["full_name"].strip().split(" ")[0],
            last_name=" ".join(attrs["full_name"].strip().split(" ")[1:])
        )

        try:
            validate_password(attrs["password"], candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({
                "password": list(error.messages)
            })

        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        phone_number = validated_data.pop("phone_number")
        full_name = validated_data.pop("full_name").strip()

        names = full_name.split(" ", 1)

        user = User.objects.create_user(
            username=uuid.uuid4().hex,
            email=validated_data["email"],
            first_name=names[0],
            last_name=names[1] if len(names) > 1 else "",
            password=password
        )

        CustomerProfile.objects.create(
            user=user,
            phone_number=phone_number
        )

        return user
