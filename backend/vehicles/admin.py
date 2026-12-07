
from django.contrib import admin
from .models import Vehicle


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = (
        "registration_number",
        "owner",
        "make",
        "model",
        "year",
        "color"
    )
    search_fields = (
        "registration_number",
        "owner__username",
        "make",
        "model"
    )
    list_filter = ("make", "year")
