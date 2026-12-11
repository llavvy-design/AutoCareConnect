
from rest_framework import serializers

from payments.models import Payment
from .models import Booking, Estimate, ServiceProgressEvent


class ServiceProgressEventSerializer(serializers.ModelSerializer):
    stage_label = serializers.CharField(
        source="get_stage_display",
        read_only=True
    )
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = ServiceProgressEvent
        fields = [
            "id",
            "stage",
            "stage_label",
            "note",
            "updated_by_name",
            "created_at",
        ]
        read_only_fields = fields

    def get_updated_by_name(self, obj):
        if not obj.updated_by:
            return "AutoCare Connect"

        return (
            obj.updated_by.get_full_name()
            or obj.updated_by.get_username()
        )


class ServiceProgressTrackingSerializer(serializers.ModelSerializer):
    customer_name = serializers.SerializerMethodField()

    vehicle_registration = serializers.CharField(
        source="vehicle.registration_number",
        read_only=True
    )

    vehicle_make = serializers.CharField(
        source="vehicle.make",
        read_only=True
    )

    vehicle_model = serializers.CharField(
        source="vehicle.model",
        read_only=True
    )

    service_name = serializers.CharField(
        source="service.name",
        read_only=True
    )

    current_stage = serializers.SerializerMethodField()
    current_stage_label = serializers.SerializerMethodField()
    current_note = serializers.SerializerMethodField()

    progress_history = ServiceProgressEventSerializer(
        source="progress_events",
        many=True,
        read_only=True,
    )

    estimate = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            "id",
            "customer_name",
            "vehicle_registration",
            "vehicle_make",
            "vehicle_model",
            "service_name",
            "preferred_date",
            "status",
            "quoted_amount",
            "final_amount",
            "current_stage",
            "current_stage_label",
            "current_note",
            "progress_history",
            "estimate",
            "updated_at",
        ]

    def _latest_event(self, obj):
        return obj.progress_events.order_by(
            "-created_at",
            "-id"
        ).first()

    def get_customer_name(self, obj):
        return (
            obj.customer.get_full_name()
            or obj.customer.get_username()
        )

    def get_current_stage(self, obj):
        event = self._latest_event(obj)
        return event.stage if event else None

    def get_current_stage_label(self, obj):
        event = self._latest_event(obj)

        return (
            event.get_stage_display()
            if event
            else "Awaiting workshop confirmation"
        )

    def get_current_note(self, obj):
        event = self._latest_event(obj)

        return (
            event.note
            if event
            else "Your booking has been received. "
                 "The workshop will update progress after confirmation."
        )

    def get_estimate(self, obj):
        try:
            estimate = obj.estimate
        except Estimate.DoesNotExist:
            return None

        return {
            "id": estimate.id,
            "description": estimate.description,
            "labour_cost": estimate.labour_cost,
            "parts_cost": estimate.parts_cost,
            "total_amount": estimate.total_amount,
            "status": estimate.status,
            "valid_until": estimate.valid_until,
        }


class WorkshopProgressUpdateSerializer(serializers.Serializer):
    stage = serializers.ChoiceField(
        choices=ServiceProgressEvent.Stage.choices
    )

    note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000
    )

    def validate(self, attrs):
        booking = self.context["booking"]
        requested_stage = attrs["stage"]

        # Prevent updates to bookings that cannot receive progress events.
        if booking.status in [
            Booking.Status.CANCELLED,
            Booking.Status.COMPLETED,
        ]:
            raise serializers.ValidationError({
                "stage": (
                    "Progress cannot be updated for a cancelled "
                    "or completed booking."
                )
            })

        if booking.status == Booking.Status.PENDING:
            raise serializers.ValidationError({
                "stage": (
                    "Confirm the booking before updating "
                    "service progress."
                )
            })

        # Find the latest recorded service stage.
        latest = booking.progress_events.order_by(
            "-created_at",
            "-id"
        ).first()

        current_stage = latest.stage if latest else None

        stages = [
            value
            for value, label in ServiceProgressEvent.Stage.choices
        ]

        if current_stage is None:
            current_index = -1
        else:
            current_index = stages.index(current_stage)

        # Determine whether this transition requires an estimate.
        estimate_required_stages = [
            ServiceProgressEvent.Stage.ESTIMATE_PREPARED,
            ServiceProgressEvent.Stage.AWAITING_CUSTOMER_APPROVAL,
            ServiceProgressEvent.Stage.REPAIR_IN_PROGRESS,
        ]

        estimate = None

        if requested_stage in estimate_required_stages:
            try:
                estimate = booking.estimate
            except Estimate.DoesNotExist:
                raise serializers.ValidationError({
                    "stage": (
                        "Create an estimate before moving "
                        "to this stage."
                    )
                })

        # Calculate the next sequential stage.
        expected_index = current_index + 1

        # If the customer has already accepted the estimate,
        # skip the waiting-for-approval stage.
        if (
            current_stage == ServiceProgressEvent.Stage.ESTIMATE_PREPARED
            and estimate is not None
            and estimate.status == Estimate.Status.ACCEPTED
            and expected_index < len(stages)
            and stages[expected_index]
            == ServiceProgressEvent.Stage.AWAITING_CUSTOMER_APPROVAL
        ):
            expected_index += 1

        expected_stage = (
            stages[expected_index]
            if expected_index < len(stages)
            else None
        )

        if requested_stage == current_stage:
            raise serializers.ValidationError({
                "stage": "This stage is already current."
            })

        if requested_stage != expected_stage:
            raise serializers.ValidationError({
                "stage": (
                    f"The next allowed stage is "
                    f"{expected_stage or 'none'}."
                )
            })

        # Only pending estimates can enter the approval waiting stage.
        if (
            requested_stage
            == ServiceProgressEvent.Stage.AWAITING_CUSTOMER_APPROVAL
            and estimate.status != Estimate.Status.PENDING
        ):
            raise serializers.ValidationError({
                "stage": (
                    "Only a pending estimate can await "
                    "customer approval."
                )
            })

        # Repairs can only begin after customer acceptance.
        if (
            requested_stage
            == ServiceProgressEvent.Stage.REPAIR_IN_PROGRESS
            and estimate.status != Estimate.Status.ACCEPTED
        ):
            raise serializers.ValidationError({
                "stage": (
                    "The customer must accept the estimate "
                    "before repairs begin."
                )
            })

        # Repairs can only begin after at least one successful payment.
        # Failed, pending and cancelled payment attempts do not qualify.
        if (
            requested_stage
            == ServiceProgressEvent.Stage.REPAIR_IN_PROGRESS
            and not booking.payments.filter(
                status=Payment.Status.PAID
            ).exists()
        ):
            raise serializers.ValidationError({
                "stage": (
                    "Payment must be completed before repairs can begin."
                )
            })

        return attrs
