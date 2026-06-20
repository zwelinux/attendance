from datetime import datetime, timedelta
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from .models import AttendanceRecord, AttendanceSession
from .services import APP_TIMEZONE, build_attendance_window


class AttendanceApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.current_tz = timezone.get_current_timezone()

    def aware(self, year, month, day, hour, minute=0):
        return timezone.make_aware(
            datetime(year, month, day, hour, minute),
            self.current_tz,
        )

    @patch("attendance.services.timezone.now")
    def test_calendar_marks_only_today_as_scannable(self, mock_now):
        mock_now.return_value = self.aware(2026, 6, 20, 9, 0)

        response = self.client.get(reverse("calendar-today"))

        self.assertEqual(response.status_code, 200)
        days = response.json()["days"]
        scannable = [day for day in days if day["scan_enabled"]]
        self.assertEqual(len(scannable), 1)
        self.assertEqual(scannable[0]["label"], "20/Jun/2026")

    @patch("attendance.services.timezone.now")
    def test_today_qr_endpoint_returns_end_of_day_expiry(self, mock_now):
        mock_now.return_value = self.aware(2026, 6, 20, 9, 0)

        response = self.client.get(reverse("attendance-qr"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["attendance_date"], "2026-06-20")
        self.assertTrue(payload["is_open"])
        self.assertTrue(payload["expires_at"].endswith("00:00:00+07:00"))
        self.assertTrue(payload["expires_at"].startswith("2026-06-21T"))

    @patch("attendance.serializers.timezone.now")
    @patch("attendance.services.timezone.now")
    def test_submit_attendance_creates_timestamped_record(
        self,
        mock_services_now,
        mock_serializers_now,
    ):
        current_time = self.aware(2026, 6, 20, 9, 30)
        mock_services_now.return_value = current_time
        mock_serializers_now.return_value = current_time

        qr_response = self.client.get(reverse("attendance-qr"))
        qr_value = qr_response.json()["qr_value"]

        response = self.client.post(
            reverse("attendance-submit"),
            {
                "qr_value": qr_value,
                "staff_code": "STF001",
                "full_name": "Alice Example",
                "email": "alice@example.com",
                "note": "Present",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(AttendanceRecord.objects.count(), 1)
        record = AttendanceRecord.objects.get()
        self.assertEqual(record.staff.staff_code, "STF001")
        self.assertEqual(str(record.attendance_date), "2026-06-20")

    @patch("attendance.serializers.timezone.now")
    @patch("attendance.services.timezone.now")
    def test_submit_attendance_accepts_nested_staff_payload(
        self,
        mock_services_now,
        mock_serializers_now,
    ):
        current_time = self.aware(2026, 6, 20, 10, 0)
        mock_services_now.return_value = current_time
        mock_serializers_now.return_value = current_time

        qr_response = self.client.get(reverse("attendance-qr"))
        qr_value = qr_response.json()["qr_value"]

        response = self.client.post(
            reverse("attendance-submit"),
            {
                "qr_value": qr_value,
                "staff": {
                    "staff_code": "STF002",
                    "full_name": "Bob Example",
                    "email": "bob@example.com",
                },
                "note": "Present",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(AttendanceRecord.objects.count(), 1)
        record = AttendanceRecord.objects.get()
        self.assertEqual(record.staff.staff_code, "STF002")

    @patch("attendance.services.timezone.now")
    def test_past_qr_cannot_be_validated(self, mock_now):
        mock_now.return_value = self.aware(2026, 6, 20, 9, 0)
        opens_at, expires_at = build_attendance_window(timezone.localdate() - timedelta(days=1))
        session = AttendanceSession.objects.create(
            attendance_date=timezone.localdate() - timedelta(days=1),
            qr_value="PAST-QR",
            opens_at=opens_at,
            expires_at=expires_at,
        )

        response = self.client.post(
            reverse("attendance-validate"),
            {"qr_value": session.qr_value},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("history only", str(response.json()))

    @patch("attendance.services.timezone.now")
    def test_qr_remains_valid_in_afternoon(self, mock_now):
        mock_now.return_value = self.aware(2026, 6, 20, 16, 1)
        opens_at, expires_at = build_attendance_window(timezone.localdate())
        session = AttendanceSession.objects.create(
            attendance_date=timezone.localdate(),
            qr_value="TODAY-STILL-VALID",
            opens_at=opens_at,
            expires_at=expires_at,
        )

        response = self.client.post(
            reverse("attendance-validate"),
            {"qr_value": session.qr_value},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["valid"], True)

    @patch("attendance.services.timezone.now")
    def test_qr_expires_after_midnight(self, mock_now):
        mock_now.return_value = self.aware(2026, 6, 21, 0, 1)
        opens_at, expires_at = build_attendance_window(timezone.localdate() - timedelta(days=1))
        session = AttendanceSession.objects.create(
            attendance_date=timezone.localdate() - timedelta(days=1),
            qr_value="YESTERDAY-EXPIRED",
            opens_at=opens_at,
            expires_at=expires_at,
        )

        response = self.client.post(
            reverse("attendance-validate"),
            {"qr_value": session.qr_value},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("history only", str(response.json()))

    @patch("attendance.services.timezone.now")
    def test_debug_time_endpoint_returns_bangkok_timezone(self, mock_now):
        mock_now.return_value = self.aware(2026, 6, 20, 9, 15)

        response = self.client.get(reverse("attendance-debug-time"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["timezone"], str(APP_TIMEZONE))
        self.assertTrue(payload["current_bangkok_time"].endswith("+07:00"))
        self.assertEqual(payload["attendance_date"], "2026-06-20")
