from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("bookings", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="ServiceProgressEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("stage", models.CharField(choices=[("booking_confirmed", "Booking Confirmed"), ("vehicle_received", "Vehicle Received"), ("inspection_in_progress", "Inspection in Progress"), ("estimate_prepared", "Estimate Prepared"), ("awaiting_customer_approval", "Awaiting Customer Approval"), ("repair_in_progress", "Repair in Progress"), ("quality_check", "Quality Check"), ("ready_for_collection", "Ready for Collection"), ("completed", "Completed")], max_length=40)),
                ("note", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("booking", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="progress_events", to="bookings.booking")),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="service_progress_updates", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["created_at", "id"]},
        ),
        migrations.AddConstraint(
            model_name="serviceprogressevent",
            constraint=models.UniqueConstraint(fields=("booking", "stage"), name="unique_booking_progress_stage"),
        ),
    ]
