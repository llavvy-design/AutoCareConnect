
from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "booking",
        "customer",
        "amount",
        "method",
        "status",
        "mpesa_receipt_number",
        "created_at"
    )
    search_fields = (
        "customer__username",
        "mpesa_receipt_number",
        "phone_number"
    )
    list_filter = ("method", "status", "created_at")
