from django.contrib import admin

from .models import AttendanceRecord, AttendanceSession, Staff


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ("staff_code", "full_name", "email", "is_active")
    search_fields = ("staff_code", "full_name", "email")
    list_filter = ("is_active",)


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ("attendance_date", "opens_at", "expires_at", "qr_value")
    search_fields = ("attendance_date", "qr_value")


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("staff", "attendance_date", "scanned_at", "submitted_at")
    search_fields = ("staff__staff_code", "staff__full_name")
    list_filter = ("attendance_date",)
