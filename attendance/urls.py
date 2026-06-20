from django.urls import path

from .views import (
    AttendanceHistoryView,
    AttendanceTimeDebugView,
    StaffListCreateView,
    SubmitAttendanceView,
    TodayCalendarView,
    TodayQRCodeView,
    ValidateQRCodeView,
)

urlpatterns = [
    path("calendar/today/", TodayCalendarView.as_view(), name="calendar-today"),
    path("attendance/debug-time/", AttendanceTimeDebugView.as_view(), name="attendance-debug-time"),
    path("attendance/qr/", TodayQRCodeView.as_view(), name="attendance-qr"),
    path("attendance/validate/", ValidateQRCodeView.as_view(), name="attendance-validate"),
    path("attendance/submit/", SubmitAttendanceView.as_view(), name="attendance-submit"),
    path("attendance/history/", AttendanceHistoryView.as_view(), name="attendance-history"),
    path("staff/", StaffListCreateView.as_view(), name="staff-list-create"),
]
