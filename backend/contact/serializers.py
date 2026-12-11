from rest_framework import serializers

from .models import ContactEnquiry


class ContactEnquiryCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactEnquiry
        fields = ("full_name", "email", "phone_number", "subject", "message")

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Enter your full name.")
        return value

    def validate_subject(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError("Subject must contain at least 3 characters.")
        return value

    def validate_message(self, value):
        value = value.strip()
        if len(value) < 10:
            raise serializers.ValidationError("Please provide a little more detail in your message.")
        return value

    def validate_phone_number(self, value):
        return value.strip()
