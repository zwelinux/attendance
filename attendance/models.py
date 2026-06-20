from django.db import models
from django.utils import timezone


class Staff(models.Model):
    staff_code = models.CharField(max_length=32, unique=True)
    full_name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["staff_code"]

    def __str__(self):
        return f"{self.staff_code} - {self.full_name}"


class AttendanceSession(models.Model):
    attendance_date = models.DateField(unique=True)
    qr_value = models.CharField(max_length=255, unique=True)
    opens_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-attendance_date"]

    def __str__(self):
        return f"Attendance QR {self.attendance_date}"

    @property
    def is_open(self):
        now = timezone.localtime()
        return self.opens_at <= now < self.expires_at


class AttendanceRecord(models.Model):
    staff = models.ForeignKey(
        Staff,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )
    session = models.ForeignKey(
        AttendanceSession,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )
    attendance_date = models.DateField()
    scanned_at = models.DateTimeField()
    submitted_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-submitted_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["staff", "attendance_date"],
                name="unique_staff_attendance_per_day",
            )
        ]

    def __str__(self):
        return f"{self.staff.staff_code} @ {self.attendance_date}"
