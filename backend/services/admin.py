
from django.contrib import admin
from .models import Service


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "base_price",
        "estimated_duration_hours",
        "is_active"
    )
    search_fields = ("name", "description")
    list_filter = ("is_active",)
