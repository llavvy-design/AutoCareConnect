
from django.conf import settings
from django.db import models


class Payment(models.Model):
    class Method(models.TextChoices):
        MPESA = "mpesa", "M-Pesa"
        CASH = "cash", "Cash"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    booking = models.ForeignKey(
        "bookings.Booking",
        on_delete=models.PROTECT,
        related_name="payments"
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="payments"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(
        max_length=10,
        choices=Method.choices,
        default=Method.MPESA
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING
    )
    phone_number = models.CharField(max_length=20, blank=True)
    merchant_request_id = models.CharField(
        max_length=100,
        blank=True
    )
    checkout_request_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        unique=True
    )
    mpesa_receipt_number = models.CharField(
        max_length=30,
        blank=True,
        null=True,
        unique=True
    )
    transaction_date = models.DateTimeField(null=True, blank=True)
    callback_result_code = models.CharField(max_length=20, blank=True)
    callback_result_description = models.CharField(
        max_length=255,
        blank=True
    )
    callback_receipt_number = models.CharField(max_length=30, blank=True)
    callback_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    callback_phone_number = models.CharField(max_length=20, blank=True)
    callback_transaction_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Payment #{self.pk} - {self.amount} KES"
