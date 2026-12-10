
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image
from rest_framework.test import APIClient
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken

from .models import CustomerProfile


User = get_user_model()


class CustomerProfileAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.password = "OldStrongPass!2026"

        self.user = User.objects.create_user(
            username="profilecustomer",
            email="customer@example.com",
            first_name="Lavine",
            last_name="Lornah",
            password=self.password,
        )

        CustomerProfile.objects.create(
            user=self.user,
            phone_number="0712345678",
        )

        self.profile_url = "/api/accounts/profile/"
        self.photo_url = "/api/accounts/profile/photo/"
        self.password_url = "/api/accounts/profile/password/"

        self.client.force_authenticate(user=self.user)

    def create_png_upload(self):
        image_buffer = BytesIO()
        image = Image.new("RGB", (100, 100), color="orange")
        image.save(image_buffer, format="PNG")
        image_buffer.seek(0)

        return SimpleUploadedFile(
            "profile.png",
            image_buffer.read(),
            content_type="image/png",
        )

    def test_customer_can_retrieve_profile(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["customer"]["full_name"], "Lavine Lornah")
        self.assertEqual(response.data["customer"]["email"], "customer@example.com")
        self.assertEqual(response.data["customer"]["phone_number"], "0712345678")
        self.assertIsNone(response.data["customer"]["profile_photo"])

    def test_customer_can_update_name_and_phone(self):
        response = self.client.patch(
            self.profile_url,
            {
                "full_name": "Lavine Updated",
                "phone_number": "0798765432",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        self.user.customer_profile.refresh_from_db()

        self.assertEqual(self.user.get_full_name(), "Lavine Updated")
        self.assertEqual(self.user.customer_profile.phone_number, "0798765432")

    def test_profile_update_does_not_change_email(self):
        response = self.client.patch(
            self.profile_url,
            {
                "full_name": "Lavine Lornah",
                "phone_number": "0712345678",
                "email": "changed@example.com",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "customer@example.com")

    def test_customer_can_upload_profile_photo(self):
        response = self.client.post(
            self.photo_url,
            {"profile_photo": self.create_png_upload()},
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)

        self.user.customer_profile.refresh_from_db()
        self.assertTrue(self.user.customer_profile.profile_photo)

        photo_url = response.data["customer"]["profile_photo"]

        self.assertIn("/media/customer_profiles/profile_", photo_url)
        self.assertTrue(photo_url.endswith(".png"))

    def test_customer_can_remove_profile_photo(self):
        self.user.customer_profile.profile_photo.save(
            "existing.png",
            self.create_png_upload(),
            save=True,
        )

        response = self.client.delete(self.photo_url)

        self.assertEqual(response.status_code, 200)

        self.user.customer_profile.refresh_from_db()
        self.assertFalse(self.user.customer_profile.profile_photo)

    def test_customer_can_change_password(self):
        response = self.client.post(
            self.password_url,
            {
                "current_password": self.password,
                "new_password": "NewStrongPass!2026",
                "confirm_password": "NewStrongPass!2026",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPass!2026"))

    def test_password_change_blacklists_existing_refresh_tokens(self):
        refresh_token = RefreshToken.for_user(self.user)
        refresh_token_string = str(refresh_token)

        response = self.client.post(
            self.password_url,
            {
                "current_password": self.password,
                "new_password": "NewStrongPass!2026",
                "confirm_password": "NewStrongPass!2026",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            BlacklistedToken.objects.filter(
                token__jti=refresh_token["jti"]
            ).exists()
        )

        with self.assertRaises(TokenError):
            RefreshToken(refresh_token_string)

    def test_password_change_rejects_incorrect_current_password(self):
        response = self.client.post(
            self.password_url,
            {
                "current_password": "WrongPassword!2026",
                "new_password": "NewStrongPass!2026",
                "confirm_password": "NewStrongPass!2026",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(self.user.check_password(self.password))

    def test_password_change_rejects_mismatched_confirmation(self):
        response = self.client.post(
            self.password_url,
            {
                "current_password": self.password,
                "new_password": "NewStrongPass!2026",
                "confirm_password": "DifferentStrongPass!2026",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(self.user.check_password(self.password))

    def test_unauthenticated_user_cannot_access_profile(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, 401)

    def test_workshop_staff_cannot_access_customer_profile(self):
        staff = User.objects.create_user(
            username="workshopstaff",
            email="staff@example.com",
            password=self.password,
        )

        group, created = Group.objects.get_or_create(name="Workshop Staff")
        staff.groups.add(group)

        CustomerProfile.objects.create(user=staff)

        self.client.force_authenticate(user=staff)

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, 403)
