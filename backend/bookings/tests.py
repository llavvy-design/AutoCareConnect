
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from rest_framework import status
from rest_framework.test import APITestCase

from bookings.models import Booking
from services.models import Service
from vehicles.models import Vehicle


User = get_user_model()


class WorkshopPortalTests(APITestCase):

    def setUp(self):
        self.workshop_group, created = Group.objects.get_or_create(
            name="Workshop Staff"
        )

        self.workshop_user = User.objects.create_user(
            username="workshop.staff",
            email="workshop.staff@test.com",
            password="WorkshopTestPassword123!"
        )
        self.workshop_user.groups.add(self.workshop_group)

        self.customer_one = User.objects.create_user(
            username="customer.one",
            email="customer.one@test.com",
            password="CustomerTestPassword123!"
        )

        self.customer_two = User.objects.create_user(
            username="customer.two",
            email="customer.two@test.com",
            password="CustomerTestPassword123!"
        )

        self.service = Service.objects.create(
            name="Test Maintenance",
            description="Test vehicle maintenance service",
            base_price=2500,
            estimated_duration_hours=1
        )

        self.vehicle_one = Vehicle.objects.create(
            owner=self.customer_one,
            make="Toyota",
            model="Axio",
            year=2020,
            registration_number="TEST 001"
        )

        self.vehicle_two = Vehicle.objects.create(
            owner=self.customer_two,
            make="Honda",
            model="Fit",
            year=2021,
            registration_number="TEST 002"
        )

        self.booking_one = Booking.objects.create(
            customer=self.customer_one,
            vehicle=self.vehicle_one,
            service=self.service,
            preferred_date="2027-01-10"
        )

        self.booking_two = Booking.objects.create(
            customer=self.customer_two,
            vehicle=self.vehicle_two,
            service=self.service,
            preferred_date="2027-01-11"
        )

    def test_workshop_staff_can_login(self):
        response = self.client.post(
            "/api/accounts/workshop/login/",
            {
                "email": "workshop.staff@test.com",
                "password": "WorkshopTestPassword123!"
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["message"],
            "Workshop staff login successful."
        )
        self.assertIn("access", response.data["tokens"])
        self.assertIn("refresh", response.data["tokens"])

    def test_workshop_staff_can_view_all_customer_bookings(self):
        self.client.force_authenticate(user=self.workshop_user)

        response = self.client.get("/api/bookings/workshop/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_customer_cannot_view_workshop_bookings(self):
        self.client.force_authenticate(user=self.customer_one)

        response = self.client.get("/api/bookings/workshop/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_customer_cannot_update_booking_status(self):
        self.client.force_authenticate(user=self.customer_one)

        response = self.client.patch(
            f"/api/bookings/workshop/{self.booking_one.pk}/status/",
            {"status": Booking.Status.IN_PROGRESS},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.booking_one.refresh_from_db()
        self.assertEqual(
            self.booking_one.status,
            Booking.Status.PENDING
        )

    def test_workshop_staff_can_confirm_pending_booking(self):
        self.client.force_authenticate(user=self.workshop_user)

        response = self.client.patch(
            f"/api/bookings/workshop/{self.booking_one.pk}/status/",
            {"status": Booking.Status.CONFIRMED},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.booking_one.refresh_from_db()
        self.assertEqual(
            self.booking_one.status,
            Booking.Status.CONFIRMED
        )

    def test_invalid_booking_status_transition_is_rejected(self):
        self.client.force_authenticate(user=self.workshop_user)

        response = self.client.patch(
            f"/api/bookings/workshop/{self.booking_one.pk}/status/",
            {"status": Booking.Status.COMPLETED},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.booking_one.refresh_from_db()
        self.assertEqual(
            self.booking_one.status,
            Booking.Status.PENDING
        )

    def test_customer_can_only_view_own_bookings(self):
        self.client.force_authenticate(user=self.customer_one)

        response = self.client.get("/api/bookings/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["id"],
            self.booking_one.pk
        )
