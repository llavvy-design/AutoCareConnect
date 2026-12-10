from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from .models import CustomerProfile
from .serializers import CustomerSerializer
from .profile_serializers import (
    ChangePasswordSerializer,
    CustomerProfileUpdateSerializer,
    ProfilePhotoSerializer,
)


def is_customer_account(user):
    if user.is_staff or user.is_superuser:
        return False

    if user.groups.filter(name="Workshop Staff").exists():
        return False

    return CustomerProfile.objects.filter(user=user).exists()


def customer_response(user, request):
    customer = CustomerSerializer(user, context={"request": request}).data
    profile = user.customer_profile

    customer["profile_photo"] = (
        request.build_absolute_uri(profile.profile_photo.url)
        if profile.profile_photo
        else None
    )

    return customer


class CustomerProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not is_customer_account(request.user):
            return Response(
                {"message": "This feature is available to customer accounts only."},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(
            {"customer": customer_response(request.user, request)},
            status=status.HTTP_200_OK,
        )

    def patch(self, request):
        if not is_customer_account(request.user):
            return Response(
                {"message": "This feature is available to customer accounts only."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = CustomerProfileUpdateSerializer(
            request.user,
            data=request.data,
            partial=False,
        )

        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response(
            {
                "message": "Your profile has been updated successfully.",
                "customer": customer_response(user, request),
            },
            status=status.HTTP_200_OK,
        )


class CustomerProfilePhotoView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if not is_customer_account(request.user):
            return Response(
                {"message": "This feature is available to customer accounts only."},
                status=status.HTTP_403_FORBIDDEN,
            )

        profile = request.user.customer_profile
        serializer = ProfilePhotoSerializer(
            profile,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {
                "message": "Your profile photo has been updated.",
                "customer": customer_response(request.user, request),
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request):
        if not is_customer_account(request.user):
            return Response(
                {"message": "This feature is available to customer accounts only."},
                status=status.HTTP_403_FORBIDDEN,
            )

        profile = request.user.customer_profile

        if profile.profile_photo:
            profile.profile_photo.delete(save=False)
            profile.profile_photo = None
            profile.save(update_fields=["profile_photo", "updated_at"])

        return Response(
            {
                "message": "Your profile photo has been removed.",
                "customer": customer_response(request.user, request),
            },
            status=status.HTTP_200_OK,
        )


class CustomerChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not is_customer_account(request.user):
            return Response(
                {"message": "This feature is available to customer accounts only."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        outstanding_tokens = OutstandingToken.objects.filter(user=request.user)

        for outstanding_token in outstanding_tokens:
            BlacklistedToken.objects.get_or_create(token=outstanding_token)

        return Response(
            {"message": "Your password has been changed successfully. Please log in again on your devices."},
            status=status.HTTP_200_OK,
        )
