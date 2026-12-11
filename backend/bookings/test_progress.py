
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from bookings.models import Booking, Estimate, ServiceProgressEvent
from payments.models import Payment
from services.models import Service
from vehicles.models import Vehicle


User = get_user_model()


class ServiceProgressApiTests(APITestCase):
    def setUp(self):
        group, created = Group.objects.get_or_create(name="Workshop Staff")
        self.workshop = User.objects.create_user(
            username="progress.workshop",
            password="WorkshopPassword123!",
        )
        self.workshop.groups.add(group)

        self.customer = User.objects.create_user(
            username="progress.customer",
            password="CustomerPassword123!",
        )

        self.other_customer = User.objects.create_user(
            username="progress.other",
            password="CustomerPassword123!",
        )

        self.service = Service.objects.create(
            name="Progress Test Service",
            description="Service used to test progress tracking",
            base_price=1000,
        )

        self.vehicle = Vehicle.objects.create(
            owner=self.customer,
            make="Toyota",
            model="Axio",
            year=2020,
            registration_number="PROGRESS-001",
        )

        self.booking = Booking.objects.create(
            customer=self.customer,
            vehicle=self.vehicle,
            service=self.service,
            preferred_date="2027-01-10",
        )

    def confirm_booking(self):
        """Confirm the booking through the workshop API."""
        self.client.force_authenticate(user=self.workshop)

        response = self.client.patch(
            f"/api/bookings/workshop/{self.booking.pk}/status/",
            {"status": Booking.Status.CONFIRMED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        return response

    def test_workshop_confirmation_creates_first_tracking_event(self):
        self.client.force_authenticate(user=self.workshop)

        response = self.client.patch(
            f"/api/bookings/workshop/{self.booking.pk}/status/",
            {"status": Booking.Status.CONFIRMED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        event = self.booking.progress_events.get()

        self.assertEqual(
            event.stage,
            ServiceProgressEvent.Stage.BOOKING_CONFIRMED
        )

    def test_customer_can_view_own_tracking(self):
        ServiceProgressEvent.objects.create(
            booking=self.booking,
            stage=ServiceProgressEvent.Stage.BOOKING_CONFIRMED,
            note="Booking confirmed",
            updated_by=self.workshop,
        )

        self.client.force_authenticate(user=self.customer)

        response = self.client.get(
            f"/api/bookings/tracking/{self.booking.pk}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["current_stage"], "booking_confirmed")
        self.assertEqual(len(response.data["progress_history"]), 1)

    def test_customer_cannot_view_another_customers_tracking(self):
        self.client.force_authenticate(user=self.other_customer)

        response = self.client.get(
            f"/api/bookings/tracking/{self.booking.pk}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_only_workshop_staff_can_update_progress(self):
        self.client.force_authenticate(user=self.customer)

        response = self.client.post(
            f"/api/bookings/workshop/{self.booking.pk}/progress/",
            {"stage": "booking_confirmed", "note": "Confirmed"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_progress_must_follow_the_defined_sequence(self):
        self.client.force_authenticate(user=self.workshop)

        response = self.client.post(
            f"/api/bookings/workshop/{self.booking.pk}/progress/",
            {"stage": "vehicle_received", "note": "Vehicle received"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_estimate_must_exist_before_estimate_stage(self):
        ServiceProgressEvent.objects.create(
            booking=self.booking,
            stage=ServiceProgressEvent.Stage.BOOKING_CONFIRMED,
        )

        ServiceProgressEvent.objects.create(
            booking=self.booking,
            stage=ServiceProgressEvent.Stage.VEHICLE_RECEIVED,
        )

        ServiceProgressEvent.objects.create(
            booking=self.booking,
            stage=ServiceProgressEvent.Stage.INSPECTION_IN_PROGRESS,
        )

        self.client.force_authenticate(user=self.workshop)

        response = self.client.post(
            f"/api/bookings/workshop/{self.booking.pk}/progress/",
            {"stage": "estimate_prepared", "note": "Estimate ready"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_customer_and_workshop_complete_full_service_tracking_lifecycle(self):
        self.client.force_authenticate(user=self.workshop)

        confirmation = self.client.patch(
            f"/api/bookings/workshop/{self.booking.pk}/status/",
            {"status": Booking.Status.CONFIRMED},
            format="json",
        )

        self.assertEqual(confirmation.status_code, status.HTTP_200_OK)

        next_stages = [
            ("vehicle_received", "Vehicle received by the workshop"),
            ("inspection_in_progress", "Inspection started"),
        ]

        for stage, note in next_stages:
            response = self.client.post(
                f"/api/bookings/workshop/{self.booking.pk}/progress/",
                {"stage": stage, "note": note},
                format="json",
            )

            self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        estimate_response = self.client.post(
            f"/api/bookings/workshop/{self.booking.pk}/estimate/",
            {
                "description": "Replace worn components",
                "labour_cost": "500.00",
                "parts_cost": "750.00",
                "valid_until": "2027-01-20",
            },
            format="json",
        )

        self.assertEqual(
            estimate_response.status_code,
            status.HTTP_201_CREATED
        )

        estimate_id = estimate_response.data["id"]

        for stage, note in [
            ("estimate_prepared", "Estimate prepared"),
            ("awaiting_customer_approval", "Please review the estimate"),
        ]:
            response = self.client.post(
                f"/api/bookings/workshop/{self.booking.pk}/progress/",
                {"stage": stage, "note": note},
                format="json",
            )

            self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=self.customer)

        decision = self.client.patch(
            f"/api/bookings/estimates/{estimate_id}/decision/",
            {"status": Estimate.Status.ACCEPTED},
            format="json",
        )

        self.assertEqual(decision.status_code, status.HTTP_200_OK)

        # Simulate successful customer payment before repairs begin.
        Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=1250,
            status=Payment.Status.PAID,
        )

        self.client.force_authenticate(user=self.workshop)

        for stage, note in [
            ("repair_in_progress", "Repairs have started"),
            ("quality_check", "Final quality inspection"),
            ("ready_for_collection", "Vehicle ready for collection"),
            ("completed", "Vehicle collected"),
        ]:
            response = self.client.post(
                f"/api/bookings/workshop/{self.booking.pk}/progress/",
                {"stage": stage, "note": note},
                format="json",
            )

            self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.booking.refresh_from_db()

        self.assertEqual(self.booking.status, Booking.Status.COMPLETED)
        self.assertEqual(self.booking.progress_events.count(), 9)

        self.client.force_authenticate(user=self.customer)

        tracking = self.client.get(
            f"/api/bookings/tracking/{self.booking.pk}/"
        )

        self.assertEqual(tracking.status_code, status.HTTP_200_OK)
        self.assertEqual(tracking.data["current_stage"], "completed")
        self.assertEqual(len(tracking.data["progress_history"]), 9)

        self.assertEqual(
            tracking.data["progress_history"][-1]["note"],
            "Vehicle collected",
        )

    def test_repair_cannot_begin_until_estimate_is_accepted(self):
        Estimate.objects.create(
            booking=self.booking,
            description="Required repairs",
            labour_cost=500,
            parts_cost=500,
            total_amount=1000,
            status=Estimate.Status.PENDING,
        )

        stages = [
            ServiceProgressEvent.Stage.BOOKING_CONFIRMED,
            ServiceProgressEvent.Stage.VEHICLE_RECEIVED,
            ServiceProgressEvent.Stage.INSPECTION_IN_PROGRESS,
            ServiceProgressEvent.Stage.ESTIMATE_PREPARED,
            ServiceProgressEvent.Stage.AWAITING_CUSTOMER_APPROVAL,
        ]

        for stage in stages:
            ServiceProgressEvent.objects.create(
                booking=self.booking,
                stage=stage
            )

        self.client.force_authenticate(user=self.workshop)

        response = self.client.post(
            f"/api/bookings/workshop/{self.booking.pk}/progress/",
            {"stage": "repair_in_progress", "note": "Starting repairs"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_repair_cannot_begin_without_successful_payment(self):
        # A booking must be confirmed before progress can be updated.
        self.confirm_booking()

        Estimate.objects.create(
            booking=self.booking,
            description="Required repairs",
            labour_cost=500,
            parts_cost=500,
            total_amount=1000,
            status=Estimate.Status.ACCEPTED,
        )

        stages = [
            ServiceProgressEvent.Stage.VEHICLE_RECEIVED,
            ServiceProgressEvent.Stage.INSPECTION_IN_PROGRESS,
            ServiceProgressEvent.Stage.ESTIMATE_PREPARED,
        ]

        for stage in stages:
            ServiceProgressEvent.objects.create(
                booking=self.booking,
                stage=stage
            )

        self.client.force_authenticate(user=self.workshop)

        response = self.client.post(
            f"/api/bookings/workshop/{self.booking.pk}/progress/",
            {"stage": "repair_in_progress", "note": "Starting repairs"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertIn(
            "Payment must be completed",
            str(response.data["stage"])
        )

    def test_repair_can_begin_after_successful_payment(self):
        # A booking must be confirmed before progress can be updated.
        self.confirm_booking()

        Estimate.objects.create(
            booking=self.booking,
            description="Required repairs",
            labour_cost=500,
            parts_cost=500,
            total_amount=1000,
            status=Estimate.Status.ACCEPTED,
        )

        stages = [
            ServiceProgressEvent.Stage.VEHICLE_RECEIVED,
            ServiceProgressEvent.Stage.INSPECTION_IN_PROGRESS,
            ServiceProgressEvent.Stage.ESTIMATE_PREPARED,
        ]

        for stage in stages:
            ServiceProgressEvent.objects.create(
                booking=self.booking,
                stage=stage
            )

        Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=1000,
            status=Payment.Status.PAID,
        )

        self.client.force_authenticate(user=self.workshop)

        response = self.client.post(
            f"/api/bookings/workshop/{self.booking.pk}/progress/",
            {"stage": "repair_in_progress", "note": "Starting repairs"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.assertEqual(
            self.booking.progress_events.latest("created_at").stage,
            ServiceProgressEvent.Stage.REPAIR_IN_PROGRESS
        )
