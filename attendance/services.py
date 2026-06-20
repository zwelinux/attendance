import secrets
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import AttendanceSession

APP_TIMEZONE = ZoneInfo("Asia/Bangkok")


def today_local_date():
    return timezone.localtime(timezone.now(), APP_TIMEZONE).date()


def now_local():
    return timezone.localtime(timezone.now(), APP_TIMEZONE)


def build_attendance_window(target_date):
    opens_at = timezone.make_aware(datetime.combine(target_date, time.min), APP_TIMEZONE)
    expires_at = timezone.make_aware(
        datetime.combine(target_date + timedelta(days=1), time.min),
        APP_TIMEZONE,
    )
    return opens_at, expires_at


def get_or_create_today_session():
    target_date = today_local_date()
    opens_at, expires_at = build_attendance_window(target_date)
    session, created = AttendanceSession.objects.get_or_create(
        attendance_date=target_date,
        defaults={
            "qr_value": f"ATTEND-{target_date.isoformat()}-{secrets.token_urlsafe(18)}",
            "opens_at": opens_at,
            "expires_at": expires_at,
        },
    )
    if not created and (session.opens_at != opens_at or session.expires_at != expires_at):
        session.opens_at = opens_at
        session.expires_at = expires_at
        session.save(update_fields=["opens_at", "expires_at"])
    return session


def validate_qr_value(qr_value):
    try:
        session = AttendanceSession.objects.get(qr_value=qr_value)
    except AttendanceSession.DoesNotExist as exc:
        raise ValidationError("QR code is invalid.") from exc

    now = now_local()
    today = today_local_date()

    if session.attendance_date != today:
        raise ValidationError("Past QR codes are history only and cannot be scanned.")
    if now < session.opens_at:
        raise ValidationError("QR code is not active yet.")
    if now >= session.expires_at:
        raise ValidationError("QR code expired at 24:00.")

    return session


def attendance_debug_snapshot():
    session = get_or_create_today_session()
    local_now = now_local()
    utc_now = timezone.now().astimezone(ZoneInfo("UTC"))
    return {
        "timezone": str(APP_TIMEZONE),
        "current_bangkok_time": local_now,
        "current_utc_time": utc_now,
        "attendance_date": session.attendance_date,
        "opens_at": session.opens_at.astimezone(APP_TIMEZONE),
        "expires_at": session.expires_at.astimezone(APP_TIMEZONE),
        "is_open": session.opens_at <= local_now < session.expires_at,
    }


def list_calendar_days(history_days=6):
    today = today_local_date()
    days = []
    for offset in range(history_days, -1, -1):
        target_date = today - timedelta(days=offset)
        is_today = target_date == today
        opens_at, expires_at = build_attendance_window(target_date)
        days.append(
            {
                "date": target_date,
                "label": target_date.strftime("%d/%b/%Y"),
                "is_today": is_today,
                "scan_enabled": is_today,
                "status": "active" if is_today else "history",
                "opens_at": opens_at,
                "expires_at": expires_at,
            }
        )
    return days
