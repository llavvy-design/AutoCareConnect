from django.contrib import admin

from .models import ContactEnquiry


@admin.register(ContactEnquiry)
class ContactEnquiryAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "subject", "reviewed", "created_at")
    list_filter = ("reviewed", "created_at")
    search_fields = ("full_name", "email", "phone_number", "subject", "message")
    readonly_fields = ("created_at",)
