from django.contrib import admin

from .models import Booking, Estimate, ServiceProgressEvent


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer",
        "vehicle",
        "service",
        "preferred_date",
        "status",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "customer__username",
        "customer__email",
        "vehicle__registration_number",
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
        "valid_until",
    )
    list_filter = ("status",)


@admin.register(ServiceProgressEvent)
class ServiceProgressEventAdmin(admin.ModelAdmin):
    list_display = (
        "booking",
        "stage",
        "updated_by",
        "created_at",
    )
    list_filter = ("stage", "created_at")
    search_fields = (
        "booking__customer__username",
        "booking__vehicle__registration_number",
        "note",
    )
    readonly_fields = (
        "booking",
        "stage",
        "note",
        "updated_by",
        "created_at",
    )
    ordering = ("-created_at", "-id")
