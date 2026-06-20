from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from .models import AttendanceRecord, Staff
from .services import validate_qr_value


class StaffSerializer(serializers.ModelSerializer):
    class Meta:
        model = Staff
        fields = ("id", "staff_code", "full_name", "email", "is_active", "created_at")
        read_only_fields = ("id", "created_at")


class StaffInputSerializer(serializers.Serializer):
    staff_code = serializers.CharField(max_length=32)
    full_name = serializers.CharField(max_length=255)
    email = serializers.EmailField(required=False, allow_blank=True)


class AttendanceDaySerializer(serializers.Serializer):
    date = serializers.DateField()
    label = serializers.CharField()
    is_today = serializers.BooleanField()
    scan_enabled = serializers.BooleanField()
    status = serializers.CharField()
    opens_at = serializers.DateTimeField()
    expires_at = serializers.DateTimeField()


class AttendanceCalendarSerializer(serializers.Serializer):
    days = AttendanceDaySerializer(many=True)


class AttendanceSessionSerializer(serializers.Serializer):
    attendance_date = serializers.DateField()
    qr_value = serializers.CharField()
    opens_at = serializers.DateTimeField()
    expires_at = serializers.DateTimeField()
    is_open = serializers.BooleanField()
    qr_note = serializers.SerializerMethodField()

    def get_qr_note(self, obj):
        return "Show this QR only for today's attendance. It expires at 24:00."


class AttendanceValidateSerializer(serializers.Serializer):
    qr_value = serializers.CharField()

    def validate(self, attrs):
        try:
            attrs["session"] = validate_qr_value(attrs["qr_value"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"qr_value": exc.messages})
        return attrs


class AttendanceSubmitSerializer(serializers.Serializer):
    qr_value = serializers.CharField()
    staff = StaffInputSerializer(required=False)
    staff_code = serializers.CharField(max_length=32, required=False)
    full_name = serializers.CharField(max_length=255, required=False)
    email = serializers.EmailField(required=False, allow_blank=True)
    note = serializers.CharField(max_length=255, required=False, allow_blank=True)

    def validate(self, attrs):
        try:
            attrs["session"] = validate_qr_value(attrs["qr_value"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"qr_value": exc.messages})

        staff_payload = attrs.get("staff")
        if staff_payload:
            attrs["staff_payload"] = staff_payload
            return attrs

        missing = {}
        if not attrs.get("staff_code"):
            missing["staff_code"] = ["This field is required."]
        if not attrs.get("full_name"):
            missing["full_name"] = ["This field is required."]
        if missing:
            raise serializers.ValidationError(missing)

        attrs["staff_payload"] = {
            "staff_code": attrs["staff_code"],
            "full_name": attrs["full_name"],
            "email": attrs.get("email", ""),
        }
        return attrs

    def create(self, validated_data):
        session = validated_data["session"]
        staff_payload = validated_data["staff_payload"]
        staff, _ = Staff.objects.update_or_create(
            staff_code=staff_payload["staff_code"],
            defaults={
                "full_name": staff_payload["full_name"],
                "email": staff_payload.get("email", ""),
                "is_active": True,
            },
        )

        if AttendanceRecord.objects.filter(
            staff=staff,
            attendance_date=session.attendance_date,
        ).exists():
            raise serializers.ValidationError(
                {"staff_code": "Attendance already submitted for today."}
            )

        return AttendanceRecord.objects.create(
            staff=staff,
            session=session,
            attendance_date=session.attendance_date,
            scanned_at=timezone.localtime(),
            note=validated_data.get("note", ""),
        )


class AttendanceRecordSerializer(serializers.ModelSerializer):
    staff_code = serializers.CharField(source="staff.staff_code", read_only=True)
    full_name = serializers.CharField(source="staff.full_name", read_only=True)
    email = serializers.CharField(source="staff.email", read_only=True)
    qr_value = serializers.CharField(source="session.qr_value", read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = (
            "id",
            "staff_code",
            "full_name",
            "email",
            "attendance_date",
            "scanned_at",
            "submitted_at",
            "note",
            "qr_value",
        )
        read_only_fields = fields
