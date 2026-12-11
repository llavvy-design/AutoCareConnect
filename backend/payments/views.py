
import logging
import hmac
from django.conf import settings
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsWorkshopStaff
from bookings.models import Booking, Estimate

from .models import Payment
from .serializers import PaymentSerializer, STKPushRequestSerializer
from .services import (
    DarajaError,
    initiate_stk_push,
    normalize_phone_number,
    parse_mpesa_transaction_date,
    query_stk_push,
)


logger = logging.getLogger(__name__)


def reconcile_payment_from_daraja(payment, result):
    result_code = str(result.get("ResultCode", ""))

    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment.pk)

        if payment.status != Payment.Status.PENDING:
            return payment, "Payment already has a final status."

        if result_code == "1032":
            payment.status = Payment.Status.CANCELLED
            payment.save(update_fields=["status", "updated_at"])
            return payment, "Safaricom confirmed that the payment was cancelled."

        if result_code == "1037":
            payment.status = Payment.Status.FAILED
            payment.save(update_fields=["status", "updated_at"])
            return payment, "Safaricom confirmed that the payment request timed out."

        if result_code != "0":
            return payment, "Safaricom has not confirmed a final payment outcome."

        if payment.callback_result_code != "0":
            return payment, "Waiting for successful callback transaction details."

        receipt = payment.callback_receipt_number
        received_amount = payment.callback_amount
        callback_phone = payment.callback_phone_number

        if not receipt or received_amount != payment.amount or not callback_phone:
            logger.warning(
                "Payment reconciliation lacks matching callback metadata. Payment=%s",
                payment.pk
            )
            return payment, "Callback transaction details are incomplete or do not match."

        try:
            phone_matches = (
                normalize_phone_number(callback_phone)
                == normalize_phone_number(payment.phone_number)
            )
        except ValueError:
            phone_matches = False

        if not phone_matches:
            logger.warning(
                "Payment reconciliation phone mismatch. Payment=%s",
                payment.pk
            )
            return payment, "Callback phone number does not match the payment."

        receipt_exists = Payment.objects.filter(
            mpesa_receipt_number=receipt
        ).exclude(pk=payment.pk).exists()

        if receipt_exists:
            logger.error(
                "Payment reconciliation found a reused M-Pesa receipt. Payment=%s",
                payment.pk
            )
            return payment, "The M-Pesa receipt is already associated with another payment."

        payment.status = Payment.Status.PAID
        payment.mpesa_receipt_number = receipt
        payment.transaction_date = payment.callback_transaction_date
        payment.save(update_fields=[
            "status",
            "mpesa_receipt_number",
            "transaction_date",
            "updated_at"
        ])

        logger.info(
            "Payment marked paid after Daraja verification. Payment=%s",
            payment.pk
        )

        return payment, "Safaricom verified the successful payment."


class StartSTKPushView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request_serializer = STKPushRequestSerializer(data=request.data)
        request_serializer.is_valid(raise_exception=True)

        booking = get_object_or_404(
            Booking.objects.select_related("customer").prefetch_related("estimate"),
            pk=request_serializer.validated_data["booking_id"],
            customer=request.user
        )

        try:
            estimate = booking.estimate
        except Estimate.DoesNotExist:
            return Response(
                {"detail": "This booking does not have an estimate yet."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if estimate.status != Estimate.Status.ACCEPTED:
            return Response(
                {"detail": "You must accept the estimate before making a payment."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if estimate.valid_until and estimate.valid_until < timezone.localdate():
            return Response(
                {"detail": "This estimate has expired."},
                status=status.HTTP_400_BAD_REQUEST
            )

        amount = Decimal(estimate.total_amount)

        if amount <= 0:
            return Response(
                {"detail": "The estimate amount must be greater than zero."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if amount != amount.to_integral_value():
            return Response(
                {"detail": "The estimate must be in whole Kenyan shillings for M-Pesa STK Push."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if Payment.objects.filter(
            booking=booking,
            status=Payment.Status.PENDING
        ).exists():
            return Response(
                {"detail": "A payment request is already pending for this booking."},
                status=status.HTTP_409_CONFLICT
            )

        payment = Payment.objects.create(
            booking=booking,
            customer=request.user,
            amount=amount,
            method=Payment.Method.MPESA,
            status=Payment.Status.PENDING,
            phone_number=request_serializer.validated_data["phone_number"]
        )

        logger.info(
            "Payment record created before STK Push. Payment=%s Booking=%s Amount=%s",
            payment.pk,
            booking.pk,
            payment.amount
        )

        try:
            daraja_result = initiate_stk_push(payment)
        except DarajaError as error:
            payment.status = Payment.Status.FAILED
            payment.save(update_fields=["status", "updated_at"])
            logger.error(
                "STK Push failed for payment. Payment=%s Booking=%s Reason=%s",
                payment.pk,
                booking.pk,
                error
            )
            return Response(
                {"detail": str(error), "payment": PaymentSerializer(payment).data},
                status=status.HTTP_502_BAD_GATEWAY
            )

        logger.info(
            "STK Push accepted by Daraja. Payment=%s Booking=%s",
            payment.pk,
            booking.pk
        )

        return Response(
            {
                "message": "M-Pesa payment request accepted. Await transaction confirmation.",
                "payment": PaymentSerializer(payment).data,
                "merchant_request_id": daraja_result.get("MerchantRequestID"),
                "checkout_request_id": daraja_result.get("CheckoutRequestID"),
                "customer_message": daraja_result.get("CustomerMessage", "")
            },
            status=status.HTTP_202_ACCEPTED
        )


class CustomerPaymentListView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(
            customer=self.request.user
        ).select_related("booking", "booking__service", "booking__vehicle")


class CustomerPaymentStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        payment = get_object_or_404(
            Payment.objects.select_related("booking", "booking__service", "booking__vehicle"),
            pk=pk,
            customer=request.user
        )

        if payment.status != Payment.Status.PENDING:
            return Response({
                "payment": PaymentSerializer(payment).data,
                "query_performed": False,
                "message": "This payment already has a final local status."
            })

        if not payment.checkout_request_id:
            return Response(
                {"detail": "This payment does not have a Daraja Checkout Request ID."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            result = query_stk_push(payment)
        except DarajaError as error:
            logger.warning(
                "Customer payment status query failed. Payment=%s Reason=%s",
                payment.pk,
                error
            )
            return Response(
                {
                    "detail": str(error),
                    "payment": PaymentSerializer(payment).data,
                    "query_performed": False
                },
                status=status.HTTP_502_BAD_GATEWAY
            )

        payment, reconciliation_message = reconcile_payment_from_daraja(
            payment,
            result
        )

        return Response({
            "payment": PaymentSerializer(payment).data,
            "query_performed": True,
            "daraja_response_code": result.get("ResponseCode"),
            "result_code": result.get("ResultCode"),
            "result_description": result.get("ResultDesc"),
            "message": reconciliation_message
        })


class CustomerPaymentDetailView(generics.RetrieveAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(
            customer=self.request.user
        ).select_related("booking", "booking__service", "booking__vehicle")


class WorkshopPaymentListView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated, IsWorkshopStaff]

    def get_queryset(self):
        return Payment.objects.select_related(
            "customer",
            "booking",
            "booking__service",
            "booking__vehicle"
        )


class MpesaCallbackView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        body = request.data.get("Body", {})
        if not isinstance(body, dict):
            body = {}

        callback = body.get("stkCallback", {})
        if not isinstance(callback, dict):
            callback = {}

        checkout_request_id = callback.get("CheckoutRequestID")
        result_code = callback.get("ResultCode")
        result_description = str(callback.get("ResultDesc", ""))[:255]

        logger.info(
            "M-Pesa callback received. CheckoutRequestID=%s ResultCode=%s ResultDesc=%s",
            checkout_request_id or "MISSING",
            result_code,
            result_description or "NOT_PROVIDED"
        )

        if not checkout_request_id or result_code is None:
            logger.warning(
                "M-Pesa callback rejected because required identifiers are missing."
            )
            return Response(
                {"Result": "Invalid callback payload"},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            payment = Payment.objects.select_for_update().filter(
                checkout_request_id=checkout_request_id
            ).first()

            if payment is None:
                logger.warning(
                    "M-Pesa callback received for an unknown CheckoutRequestID."
                )
                return Response(
                    {"Result": "Payment not found"},
                    status=status.HTTP_404_NOT_FOUND
                )

            if payment.status != Payment.Status.PENDING:
                return Response({"Result": "Callback acknowledged"})

            items = callback.get("CallbackMetadata", {}).get("Item", [])
            if not isinstance(items, list):
                items = []

            metadata = {
                item.get("Name"): item.get("Value")
                for item in items
                if isinstance(item, dict) and item.get("Name")
            }

            receipt = metadata.get("MpesaReceiptNumber")
            amount_value = metadata.get("Amount")
            phone_value = metadata.get("PhoneNumber")
            transaction_date_value = metadata.get("TransactionDate")

            try:
                callback_amount = Decimal(str(amount_value))
            except (InvalidOperation, TypeError, ValueError):
                callback_amount = None

            callback_transaction_date = None
            if transaction_date_value is not None:
                try:
                    callback_transaction_date = parse_mpesa_transaction_date(
                        transaction_date_value
                    )
                except (TypeError, ValueError, OverflowError):
                    callback_transaction_date = None

            payment.callback_result_code = str(result_code)[:20]
            payment.callback_result_description = result_description
            payment.callback_receipt_number = str(receipt)[:30] if receipt else ""
            payment.callback_amount = callback_amount
            payment.callback_phone_number = str(phone_value)[:20] if phone_value else ""
            payment.callback_transaction_date = callback_transaction_date

            payment.save(update_fields=[
                "callback_result_code",
                "callback_result_description",
                "callback_receipt_number",
                "callback_amount",
                "callback_phone_number",
                "callback_transaction_date",
                "updated_at"
            ])

            logger.info(
                "M-Pesa callback details stored for later provider verification. Payment=%s ResultCode=%s",
                payment.pk,
                payment.callback_result_code
            )

        return Response({"Result": "Callback received"})
class SandboxPaymentDemoView(APIView):
    """
    Development-only endpoint for simulating a successful M-Pesa callback.
    Never enable this endpoint in production.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        if (
            not settings.DEBUG
            or settings.MPESA_ENVIRONMENT.lower() != "sandbox"
            or not settings.MPESA_DEMO_CALLBACK_TOKEN
        ):
            return Response(
                {"detail": "Sandbox payment simulation is disabled."},
                status=status.HTTP_403_FORBIDDEN
            )

        supplied_token = request.headers.get("X-Demo-Callback-Token", "")

        if not hmac.compare_digest(
            supplied_token,
            settings.MPESA_DEMO_CALLBACK_TOKEN
        ):
            return Response(
                {"detail": "Invalid demo token."},
                status=status.HTTP_403_FORBIDDEN
            )

        body = request.data.get("Body", {})
        callback = body.get("stkCallback", {}) if isinstance(body, dict) else {}

        if str(callback.get("ResultCode")) != "0":
            return Response(
                {"detail": "The demo endpoint only accepts a successful callback (ResultCode 0)."},
                status=status.HTTP_400_BAD_REQUEST
            )

        callback_response = MpesaCallbackView().post(request)

        if callback_response.status_code != status.HTTP_200_OK:
            return callback_response

        checkout_id = callback.get("CheckoutRequestID")

        payment = Payment.objects.filter(
            checkout_request_id=checkout_id
        ).first()

        if payment is None:
            return Response(
                {"detail": "Payment not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        payment, message = reconcile_payment_from_daraja(
            payment,
            {"ResultCode": "0"}
        )

        return Response({
            "message": "Sandbox demonstration successful. Simulated payment marked as paid.",
            "payment": PaymentSerializer(payment).data,
            "demo_mode": True
        })
