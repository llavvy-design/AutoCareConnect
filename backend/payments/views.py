import logging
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

        payment.refresh_from_db()

        return Response({
            "payment": PaymentSerializer(payment).data,
            "query_performed": True,
            "daraja_response_code": result.get("ResponseCode"),
            "result_code": result.get("ResultCode"),
            "result_description": result.get("ResultDesc"),
            "message": (
                "Daraja returned a query response. The payment remains pending "
                "until the callback supplies verifiable transaction details."
            )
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
        callback = request.data.get("Body", {}).get("stkCallback", {})
        checkout_request_id = callback.get("CheckoutRequestID")
        result_code = callback.get("ResultCode")

        result_description = callback.get("ResultDesc", "")

        logger.info(
            "M-Pesa callback received. CheckoutRequestID=%s ResultCode=%s ResultDesc=%s",
            checkout_request_id or "MISSING",
            result_code,
            result_description or "NOT_PROVIDED"
        )

        if not checkout_request_id or result_code is None:
            logger.warning("M-Pesa callback rejected because required identifiers are missing.")
            return Response(
                {"Result": "Invalid callback payload"},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            payment = Payment.objects.select_for_update().filter(
                checkout_request_id=checkout_request_id
            ).first()

            if payment is None:
                logger.warning("M-Pesa callback received for an unknown CheckoutRequestID.")
                return Response(
                    {"Result": "Payment not found"},
                    status=status.HTTP_404_NOT_FOUND
                )

            logger.info(
                "M-Pesa callback matched payment. Payment=%s CheckoutRequestID=%s ResultCode=%s ResultDesc=%s",
                payment.pk,
                checkout_request_id,
                result_code,
                result_description or "NOT_PROVIDED"
            )

            if payment.status in [Payment.Status.PAID, Payment.Status.CANCELLED]:
                logger.info("M-Pesa callback already processed. Payment=%s", payment.pk)
                return Response({"Result": "Callback already processed"})

            if str(result_code) != "0":
                payment.status = Payment.Status.CANCELLED
                payment.save(update_fields=["status", "updated_at"])
                logger.info(
                    "M-Pesa callback indicates unsuccessful transaction. Payment=%s",
                    payment.pk
                )
                return Response({"Result": "Payment was not completed"})

            items = callback.get("CallbackMetadata", {}).get("Item", [])
            metadata = {
                item.get("Name"): item.get("Value")
                for item in items
                if isinstance(item, dict) and item.get("Name")
            }

            receipt = metadata.get("MpesaReceiptNumber")
            try:
                received_amount = Decimal(str(metadata.get("Amount")))
            except (InvalidOperation, TypeError, ValueError):
                received_amount = None

            if not receipt or received_amount != payment.amount:
                payment.status = Payment.Status.FAILED
                payment.save(update_fields=["status", "updated_at"])
                logger.error(
                    "M-Pesa callback failed receipt or amount validation. Payment=%s "
                    "ReceiptPresent=%s AmountMatched=%s",
                    payment.pk,
                    bool(receipt),
                    received_amount == payment.amount
                )
                return Response({"Result": "Payment details could not be verified"})

            callback_phone = metadata.get("PhoneNumber")
            if callback_phone:
                try:
                    phone_matches = (
                        normalize_phone_number(callback_phone)
                        == normalize_phone_number(payment.phone_number)
                    )
                except ValueError:
                    phone_matches = False

                if not phone_matches:
                    payment.status = Payment.Status.FAILED
                    payment.save(update_fields=["status", "updated_at"])
                    logger.error(
                        "M-Pesa callback phone number did not match payment. Payment=%s",
                        payment.pk
                    )
                    return Response({"Result": "Payment phone number did not match"})

            if Payment.objects.filter(
                mpesa_receipt_number=receipt
            ).exclude(pk=payment.pk).exists():
                payment.status = Payment.Status.FAILED
                payment.save(update_fields=["status", "updated_at"])
                logger.error(
                    "M-Pesa callback receipt number was already used. Payment=%s",
                    payment.pk
                )
                return Response({"Result": "Receipt number has already been used"})

            payment.status = Payment.Status.PAID
            payment.mpesa_receipt_number = str(receipt)[:30]
            payment.transaction_date = parse_mpesa_transaction_date(
                metadata.get("TransactionDate")
            )
            payment.save(update_fields=[
                "status",
                "mpesa_receipt_number",
                "transaction_date",
                "updated_at"
            ])

            logger.info(
                "M-Pesa callback successfully processed. Payment=%s ReceiptPresent=True",
                payment.pk
            )

        return Response({"Result": "Success"})
