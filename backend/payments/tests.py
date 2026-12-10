from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from bookings.models import Booking, Estimate
from payments.models import Payment
from services.models import Service
from vehicles.models import Vehicle


User = get_user_model()


@override_settings(
    MPESA_ENVIRONMENT="sandbox",
    MPESA_CONSUMER_KEY="test-key",
    MPESA_CONSUMER_SECRET="test-secret",
    MPESA_SHORTCODE="174379",
    MPESA_PASSKEY="test-passkey",
    MPESA_CALLBACK_URL="https://example.com/api/payments/callback/",
    MPESA_ACCOUNT_REFERENCE="AutoCareConnect",
    MPESA_TRANSACTION_DESC="VehicleServicePayment",
)
class PaymentAPITests(APITestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username="customer1",
            email="customer@example.com",
            password="StrongPassword123!"
        )

        self.other_customer = User.objects.create_user(
            username="customer2",
            email="customer2@example.com",
            password="StrongPassword123!"
        )

        self.workshop = User.objects.create_user(
            username="workshop1",
            email="workshop@example.com",
            password="StrongPassword123!"
        )

        workshop_group, _ = Group.objects.get_or_create(
            name="Workshop Staff"
        )
        self.workshop.groups.add(workshop_group)

        self.vehicle = Vehicle.objects.create(
            owner=self.customer,
            make="Toyota",
            model="Axio",
            year=2018,
            registration_number="KDA123A",
            color="Silver"
        )

        self.service = Service.objects.create(
            name="General Service",
            description="General vehicle service",
            base_price=Decimal("5000.00"),
            estimated_duration_hours=2,
            is_active=True
        )

        self.booking = Booking.objects.create(
            customer=self.customer,
            vehicle=self.vehicle,
            service=self.service,
            preferred_date=timezone.localdate() + timedelta(days=2)
        )

        self.estimate = Estimate.objects.create(
            booking=self.booking,
            description="Service estimate",
            labour_cost=Decimal("2000.00"),
            parts_cost=Decimal("3500.00"),
            total_amount=Decimal("5500.00"),
            status=Estimate.Status.ACCEPTED,
            valid_until=timezone.localdate() + timedelta(days=5)
        )

    @patch("payments.views.initiate_stk_push")
    def test_customer_can_start_stk_push_for_accepted_estimate(
        self,
        mocked_push
    ):
        def simulate_stk_push(payment):
            payment.phone_number = "254712345678"
            payment.merchant_request_id = "merchant-1"
            payment.checkout_request_id = "checkout-1"
            payment.save(update_fields=[
                "phone_number",
                "merchant_request_id",
                "checkout_request_id",
                "updated_at"
            ])

            return {
                "ResponseCode": "0",
                "MerchantRequestID": "merchant-1",
                "CheckoutRequestID": "checkout-1",
                "CustomerMessage": "Success"
            }

        mocked_push.side_effect = simulate_stk_push

        self.client.force_authenticate(self.customer)

        response = self.client.post(
            reverse("stk-push"),
            {
                "booking_id": self.booking.pk,
                "phone_number": "0712345678"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 202)

        payment = Payment.objects.get()

        self.assertEqual(payment.amount, Decimal("5500.00"))
        self.assertEqual(payment.phone_number, "254712345678")
        self.assertEqual(
            payment.checkout_request_id,
            "checkout-1"
        )
        self.assertEqual(
            payment.merchant_request_id,
            "merchant-1"
        )
        self.assertEqual(payment.status, Payment.Status.PENDING)

        mocked_push.assert_called_once()


    def test_customer_cannot_pay_unaccepted_estimate(self):
        self.estimate.status = Estimate.Status.PENDING
        self.estimate.save()

        self.client.force_authenticate(self.customer)

        response = self.client.post(
            reverse("stk-push"),
            {
                "booking_id": self.booking.pk,
                "phone_number": "0712345678"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)

    def test_customer_cannot_pay_expired_estimate(self):
        self.estimate.valid_until = timezone.localdate() - timedelta(days=1)
        self.estimate.save()

        self.client.force_authenticate(self.customer)

        response = self.client.post(
            reverse("stk-push"),
            {
                "booking_id": self.booking.pk,
                "phone_number": "0712345678"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)

    def test_customer_cannot_pay_another_customers_booking(self):
        self.client.force_authenticate(self.other_customer)

        response = self.client.post(
            reverse("stk-push"),
            {
                "booking_id": self.booking.pk,
                "phone_number": "0712345678"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Payment.objects.count(), 0)

    def test_invalid_phone_number_is_rejected(self):
        self.client.force_authenticate(self.customer)

        response = self.client.post(
            reverse("stk-push"),
            {
                "booking_id": self.booking.pk,
                "phone_number": "12345"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)

    @patch("payments.views.initiate_stk_push")
    def test_customer_cannot_create_second_pending_payment(
        self,
        mocked_push
    ):
        Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            status=Payment.Status.PENDING
        )

        self.client.force_authenticate(self.customer)

        response = self.client.post(
            reverse("stk-push"),
            {
                "booking_id": self.booking.pk,
                "phone_number": "0712345678"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 409)
        mocked_push.assert_not_called()

    @patch("payments.views.initiate_stk_push")
    def test_failed_daraja_request_marks_payment_as_failed(
        self,
        mocked_push
    ):
        from payments.services import DarajaError

        mocked_push.side_effect = DarajaError(
            "Unable to submit the M-Pesa payment request."
        )

        self.client.force_authenticate(self.customer)

        response = self.client.post(
            reverse("stk-push"),
            {
                "booking_id": self.booking.pk,
                "phone_number": "0712345678"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 502)

        payment = Payment.objects.get()
        self.assertEqual(payment.status, Payment.Status.FAILED)

    def test_callback_stores_success_details_without_marking_payment_paid(self):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-success"
        )

        response = self.client.post(
            reverse("mpesa-callback"),
            {
                "Body": {
                    "stkCallback": {
                        "CheckoutRequestID": "checkout-success",
                        "ResultCode": 0,
                        "ResultDesc": "Success",
                        "CallbackMetadata": {
                            "Item": [
                                {"Name": "Amount", "Value": 5500},
                                {"Name": "MpesaReceiptNumber", "Value": "QAB123XYZ"},
                                {"Name": "TransactionDate", "Value": 20261208123000},
                                {"Name": "PhoneNumber", "Value": 254712345678}
                            ]
                        }
                    }
                }
            },
            format="json"
        )

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(payment.callback_result_code, "0")
        self.assertEqual(payment.callback_receipt_number, "QAB123XYZ")
        self.assertEqual(payment.callback_amount, Decimal("5500"))
        self.assertEqual(payment.callback_phone_number, "254712345678")
        self.assertIsNotNone(payment.callback_transaction_date)
        self.assertIsNone(payment.mpesa_receipt_number)
        self.assertIsNone(payment.transaction_date)

    def test_callback_amount_mismatch_is_retained_but_not_settled(self):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-mismatch"
        )

        response = self.client.post(
            reverse("mpesa-callback"),
            {
                "Body": {
                    "stkCallback": {
                        "CheckoutRequestID": "checkout-mismatch",
                        "ResultCode": 0,
                        "CallbackMetadata": {
                            "Item": [
                                {"Name": "Amount", "Value": 5000},
                                {"Name": "MpesaReceiptNumber", "Value": "QAB123XYZ"},
                                {"Name": "PhoneNumber", "Value": 254712345678}
                            ]
                        }
                    }
                }
            },
            format="json"
        )

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(payment.callback_amount, Decimal("5000"))
        self.assertIsNone(payment.mpesa_receipt_number)

    def test_callback_phone_mismatch_is_retained_but_not_settled(self):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-phone"
        )

        response = self.client.post(
            reverse("mpesa-callback"),
            {
                "Body": {
                    "stkCallback": {
                        "CheckoutRequestID": "checkout-phone",
                        "ResultCode": 0,
                        "CallbackMetadata": {
                            "Item": [
                                {"Name": "Amount", "Value": 5500},
                                {"Name": "MpesaReceiptNumber", "Value": "QAB123XYZ"},
                                {"Name": "PhoneNumber", "Value": 254722222222}
                            ]
                        }
                    }
                }
            },
            format="json"
        )

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(payment.callback_phone_number, "254722222222")
        self.assertIsNone(payment.mpesa_receipt_number)

    def test_callback_cannot_reuse_an_existing_receipt(self):
        Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-original",
            status=Payment.Status.PAID,
            mpesa_receipt_number="QAB123XYZ"
        )

        second_booking = Booking.objects.create(
            customer=self.customer,
            vehicle=self.vehicle,
            service=self.service,
            preferred_date=timezone.localdate() + timedelta(days=3)
        )

        payment = Payment.objects.create(
            booking=second_booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-duplicate"
        )

        self.client.post(
            reverse("mpesa-callback"),
            {
                "Body": {
                    "stkCallback": {
                        "CheckoutRequestID": "checkout-duplicate",
                        "ResultCode": 0,
                        "CallbackMetadata": {
                            "Item": [
                                {"Name": "Amount", "Value": 5500},
                                {"Name": "MpesaReceiptNumber", "Value": "QAB123XYZ"},
                                {"Name": "PhoneNumber", "Value": 254712345678}
                            ]
                        }
                    }
                }
            },
            format="json"
        )

        self.client.force_authenticate(self.customer)
        with patch("payments.views.query_stk_push") as mocked_query:
            mocked_query.return_value = {
                "ResponseCode": "0",
                "ResultCode": "0",
                "ResultDesc": "The service request is processed successfully."
            }
            response = self.client.get(
                reverse("customer-payment-status", kwargs={"pk": payment.pk})
            )

        payment.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertIsNone(payment.mpesa_receipt_number)
        self.assertEqual(payment.callback_receipt_number, "QAB123XYZ")
        mocked_query.assert_called_once()

    def test_callback_cannot_process_same_successful_payment_twice(self):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-repeat",
            status=Payment.Status.PAID,
            mpesa_receipt_number="QAB123XYZ"
        )

        response = self.client.post(
            reverse("mpesa-callback"),
            {
                "Body": {
                    "stkCallback": {
                        "CheckoutRequestID": "checkout-repeat",
                        "ResultCode": 0,
                        "CallbackMetadata": {
                            "Item": [
                                {"Name": "Amount", "Value": 5500},
                                {
                                    "Name": "MpesaReceiptNumber",
                                    "Value": "QAB123XYZ"
                                },
                                {
                                    "Name": "PhoneNumber",
                                    "Value": 254712345678
                                }
                            ]
                        }
                    }
                }
            },
            format="json"
        )

        self.assertEqual(response.status_code, 200)

        payment.refresh_from_db()

        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertEqual(
            payment.mpesa_receipt_number,
            "QAB123XYZ"
        )

    def test_callback_failure_requires_provider_confirmation_before_cancellation(self):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-cancelled"
        )

        response = self.client.post(
            reverse("mpesa-callback"),
            {
                "Body": {
                    "stkCallback": {
                        "CheckoutRequestID": "checkout-cancelled",
                        "ResultCode": 1032,
                        "ResultDesc": "Request cancelled by user"
                    }
                }
            },
            format="json"
        )

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(payment.callback_result_code, "1032")

        self.client.force_authenticate(self.customer)
        with patch("payments.views.query_stk_push") as mocked_query:
            mocked_query.return_value = {
                "ResponseCode": "0",
                "ResultCode": "1032",
                "ResultDesc": "Request cancelled by user"
            }
            query_response = self.client.get(
                reverse("customer-payment-status", kwargs={"pk": payment.pk})
            )

        payment.refresh_from_db()
        self.assertEqual(query_response.status_code, 200)
        self.assertEqual(payment.status, Payment.Status.CANCELLED)
        mocked_query.assert_called_once()


    def test_successful_callback_requires_successful_provider_query_to_mark_paid(self):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-verified"
        )

        callback_response = self.client.post(
            reverse("mpesa-callback"),
            {
                "Body": {
                    "stkCallback": {
                        "CheckoutRequestID": "checkout-verified",
                        "ResultCode": 0,
                        "ResultDesc": "Success",
                        "CallbackMetadata": {
                            "Item": [
                                {"Name": "Amount", "Value": 5500},
                                {"Name": "MpesaReceiptNumber", "Value": "QAB456XYZ"},
                                {"Name": "TransactionDate", "Value": 20261211120000},
                                {"Name": "PhoneNumber", "Value": 254712345678}
                            ]
                        }
                    }
                }
            },
            format="json"
        )

        self.assertEqual(callback_response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)

        self.client.force_authenticate(self.customer)
        with patch("payments.views.query_stk_push") as mocked_query:
            mocked_query.return_value = {
                "ResponseCode": "0",
                "ResultCode": "0",
                "ResultDesc": "The service request is processed successfully."
            }
            response = self.client.get(
                reverse("customer-payment-status", kwargs={"pk": payment.pk})
            )

        payment.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertEqual(payment.mpesa_receipt_number, "QAB456XYZ")
        self.assertIsNotNone(payment.transaction_date)
        mocked_query.assert_called_once()

    def test_successful_callback_with_pending_provider_query_stays_pending(self):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-unconfirmed"
        )

        self.client.post(
            reverse("mpesa-callback"),
            {
                "Body": {
                    "stkCallback": {
                        "CheckoutRequestID": "checkout-unconfirmed",
                        "ResultCode": 0,
                        "CallbackMetadata": {
                            "Item": [
                                {"Name": "Amount", "Value": 5500},
                                {"Name": "MpesaReceiptNumber", "Value": "QAB789XYZ"},
                                {"Name": "PhoneNumber", "Value": 254712345678}
                            ]
                        }
                    }
                }
            },
            format="json"
        )

        self.client.force_authenticate(self.customer)
        with patch("payments.views.query_stk_push") as mocked_query:
            mocked_query.return_value = {
                "ResponseCode": "0",
                "ResultCode": "4999",
                "ResultDesc": "The transaction is still under processing"
            }
            response = self.client.get(
                reverse("customer-payment-status", kwargs={"pk": payment.pk})
            )

        payment.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertIsNone(payment.mpesa_receipt_number)
        mocked_query.assert_called_once()

    def test_customer_can_view_own_payment_history(self):
        Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678"
        )

        self.client.force_authenticate(self.customer)

        response = self.client.get(
            reverse("customer-payment-list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_customer_cannot_view_another_customers_payment(self):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678"
        )

        self.client.force_authenticate(self.other_customer)

        response = self.client.get(
            reverse(
                "customer-payment-detail",
                kwargs={"pk": payment.pk}
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_workshop_can_view_payment_history(self):
        Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678"
        )

        self.client.force_authenticate(self.workshop)

        response = self.client.get(
            reverse("workshop-payment-list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_customer_cannot_view_workshop_payment_history(self):
        self.client.force_authenticate(self.customer)

        response = self.client.get(
            reverse("workshop-payment-list")
        )

        self.assertEqual(response.status_code, 403)

    @patch("payments.views.query_stk_push")
    def test_customer_can_query_own_pending_payment(self, mocked_query):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-query"
        )
        mocked_query.return_value = {
            "ResponseCode": "0",
            "ResultCode": "0",
            "ResultDesc": "The service request is processed successfully."
        }

        self.client.force_authenticate(self.customer)
        response = self.client.get(
            reverse("customer-payment-status", kwargs={"pk": payment.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["query_performed"])
        self.assertEqual(response.data["result_code"], "0")
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertIsNone(payment.mpesa_receipt_number)
        mocked_query.assert_called_once()

    @patch("payments.views.query_stk_push")
    def test_customer_cannot_query_another_customers_payment(self, mocked_query):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-private"
        )

        self.client.force_authenticate(self.other_customer)
        response = self.client.get(
            reverse("customer-payment-status", kwargs={"pk": payment.pk})
        )

        self.assertEqual(response.status_code, 404)
        mocked_query.assert_not_called()

    @patch("payments.views.query_stk_push")
    def test_payment_without_checkout_id_cannot_be_queried(self, mocked_query):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678"
        )

        self.client.force_authenticate(self.customer)
        response = self.client.get(
            reverse("customer-payment-status", kwargs={"pk": payment.pk})
        )

        self.assertEqual(response.status_code, 400)
        mocked_query.assert_not_called()

    @patch("payments.views.query_stk_push")
    def test_query_daraja_error_does_not_change_pending_payment(self, mocked_query):
        from payments.services import DarajaError

        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-query-error"
        )
        mocked_query.side_effect = DarajaError(
            "Unable to query the M-Pesa transaction."
        )

        self.client.force_authenticate(self.customer)
        response = self.client.get(
            reverse("customer-payment-status", kwargs={"pk": payment.pk})
        )

        self.assertEqual(response.status_code, 502)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)
        mocked_query.assert_called_once()

    @patch("payments.views.query_stk_push")
    def test_query_does_not_change_already_final_payment(self, mocked_query):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-already-paid",
            status=Payment.Status.PAID,
            mpesa_receipt_number="QAB123XYZ"
        )

        self.client.force_authenticate(self.customer)
        response = self.client.get(
            reverse("customer-payment-status", kwargs={"pk": payment.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["query_performed"])
        mocked_query.assert_not_called()

    @patch("payments.views.query_stk_push")
    def test_query_result_4999_keeps_payment_pending(self, mocked_query):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-4999"
        )

        mocked_query.return_value = {
            "ResponseCode": "0",
            "ResultCode": "4999",
            "ResultDesc": "The transaction is still under processing"
        }

        self.client.force_authenticate(self.customer)
        response = self.client.get(
            reverse("customer-payment-status", kwargs={"pk": payment.pk})
        )

        payment.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(response.data["result_code"], "4999")
        mocked_query.assert_called_once()

    @patch("payments.views.query_stk_push")
    def test_query_result_1037_marks_payment_failed(self, mocked_query):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-1037"
        )

        mocked_query.return_value = {
            "ResponseCode": "0",
            "ResultCode": "1037",
            "ResultDesc": "DS timeout user cannot be reached."
        }

        self.client.force_authenticate(self.customer)
        response = self.client.get(
            reverse("customer-payment-status", kwargs={"pk": payment.pk})
        )

        payment.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(payment.status, Payment.Status.FAILED)
        self.assertEqual(response.data["result_code"], "1037")
        mocked_query.assert_called_once()

    @patch("payments.views.query_stk_push")
    def test_query_result_1032_marks_payment_cancelled(self, mocked_query):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=Decimal("5500.00"),
            phone_number="254712345678",
            checkout_request_id="checkout-1032"
        )

        mocked_query.return_value = {
            "ResponseCode": "0",
            "ResultCode": "1032",
            "ResultDesc": "Request cancelled by user"
        }

        self.client.force_authenticate(self.customer)
        response = self.client.get(
            reverse("customer-payment-status", kwargs={"pk": payment.pk})
        )

        payment.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(payment.status, Payment.Status.CANCELLED)
        self.assertEqual(response.data["result_code"], "1032")
        mocked_query.assert_called_once()
