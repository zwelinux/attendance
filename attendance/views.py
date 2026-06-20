from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AttendanceRecord, Staff
from .serializers import (
    AttendanceCalendarSerializer,
    AttendanceRecordSerializer,
    AttendanceSessionSerializer,
    StaffSerializer,
    AttendanceSubmitSerializer,
    AttendanceValidateSerializer,
)
from .services import attendance_debug_snapshot, get_or_create_today_session, list_calendar_days


class TodayCalendarView(APIView):
    def get(self, request):
        serializer = AttendanceCalendarSerializer({"days": list_calendar_days()})
        return Response(serializer.data)


class TodayQRCodeView(APIView):
    def get(self, request):
        session = get_or_create_today_session()
        serializer = AttendanceSessionSerializer(session)
        return Response(serializer.data)


class AttendanceTimeDebugView(APIView):
    def get(self, request):
        return Response(attendance_debug_snapshot())


class ValidateQRCodeView(APIView):
    def post(self, request):
        serializer = AttendanceValidateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = serializer.validated_data["session"]
        return Response(
            {
                "valid": True,
                "attendance_date": session.attendance_date,
                "expires_at": session.expires_at,
                "message": "QR is valid. Continue to the attendance form.",
            }
        )


class SubmitAttendanceView(APIView):
    def post(self, request):
        serializer = AttendanceSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        record = serializer.save()
        return Response(
            AttendanceRecordSerializer(record).data,
            status=status.HTTP_201_CREATED,
        )


class AttendanceHistoryView(generics.ListAPIView):
    serializer_class = AttendanceRecordSerializer

    def get_queryset(self):
        queryset = AttendanceRecord.objects.select_related("staff", "session")
        staff_code = self.request.query_params.get("staff_code")
        attendance_date = self.request.query_params.get("attendance_date")

        if staff_code:
            queryset = queryset.filter(staff__staff_code=staff_code)
        if attendance_date:
            queryset = queryset.filter(attendance_date=attendance_date)

        return queryset


class StaffListCreateView(generics.ListCreateAPIView):
    queryset = Staff.objects.all()
    serializer_class = StaffSerializer
