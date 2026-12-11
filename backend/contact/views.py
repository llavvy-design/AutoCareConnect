from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .serializers import ContactEnquiryCreateSerializer


class ContactEnquiryCreateView(generics.CreateAPIView):
    serializer_class = ContactEnquiryCreateSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {
                "success": True,
                "message": "Your enquiry has been received. Our team will get back to you.",
            },
            status=status.HTTP_201_CREATED,
        )
