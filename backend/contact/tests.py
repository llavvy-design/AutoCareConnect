from rest_framework import status
from rest_framework.test import APITestCase

from .models import ContactEnquiry


class ContactEnquiryApiTests(APITestCase):
    def test_visitor_can_submit_contact_enquiry(self):
        response = self.client.post("/api/contact/enquiries/", {
            "full_name": "Test Customer",
            "email": "customer@example.com",
            "phone_number": "0712345678",
            "subject": "Service question",
            "message": "I would like to know more about your vehicle services.",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ContactEnquiry.objects.count(), 1)
        self.assertTrue(response.data["success"])

    def test_short_message_is_rejected(self):
        response = self.client.post("/api/contact/enquiries/", {
            "full_name": "Test Customer",
            "email": "customer@example.com",
            "subject": "Help",
            "message": "Short",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ContactEnquiry.objects.count(), 0)
