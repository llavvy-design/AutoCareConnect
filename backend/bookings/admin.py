
from django.contrib import admin
from .models import Booking, Estimate


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer",
        "vehicle",
        "service",
        "preferred_date",
        "status",
        "created_at"
    )
    search_fields = (
        "customer__username",
        "vehicle__registration_number"
    )
    list_filter = ("status", "preferred_date", "service")


@admin.register(Estimate)
class EstimateAdmin(admin.ModelAdmin):
    list_display = (
        "booking",
        "labour_cost",
        "parts_cost",
        "total_amount",
        "status",
        "valid_until"
    )
    list_filter = ("status",)
