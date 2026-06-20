# QR Attendance Backend Prototype

Backend stack:
- Django
- Django REST Framework
- SQLite for local prototype data

Prototype flow:
1. Frontend calls `GET /api/calendar/today/` to render the calendar.
2. Only today's date has `"scan_enabled": true`.
3. Frontend calls `GET /api/attendance/qr/` to fetch today's QR payload.
4. QR is valid from `00:00` until `24:00` on the same day.
5. Flutter scanner reads `qr_value`.
6. Frontend calls `POST /api/attendance/validate/`.
7. If valid, frontend shows the attendance form.
8. Frontend calls `POST /api/attendance/submit/`.
9. Backend stores `scanned_at` and `submitted_at` timestamps.

Rules implemented:
- Past dates are history only and cannot be scanned.
- Today's QR expires exactly at `24:00`.
- A staff member can submit attendance only once per day.

## API

### `GET /api/calendar/today/`
Returns recent history plus today's date.

### `GET /api/attendance/qr/`
Returns today's attendance QR payload:
- `attendance_date`
- `qr_value`
- `opens_at`
- `expires_at`
- `is_open`

### `POST /api/attendance/validate/`
Request:

```json
{
  "qr_value": "ATTEND-2026-06-20-xxxxx"
}
```

### `POST /api/attendance/submit/`
Request:

```json
{
  "qr_value": "ATTEND-2026-06-20-xxxxx",
  "staff": {
    "staff_code": "STF001",
    "full_name": "Alice Example",
    "email": "alice@example.com"
  },
  "note": "Present"
}
```

Legacy flat request is also supported:

```json
{
  "qr_value": "ATTEND-2026-06-20-xxxxx",
  "staff_code": "STF001",
  "full_name": "Alice Example",
  "email": "alice@example.com",
  "note": "Present"
}
```

### `GET /api/attendance/history/`
Optional query params:
- `staff_code`
- `attendance_date`

### `GET /api/staff/`
List staff.

### `POST /api/staff/`
Create a staff member.

## Run locally

Install packages into `.deps`:

```bash
/usr/bin/python3 -m pip install --target .deps -r requirements.txt
```

Run migrations:

```bash
/usr/bin/python3 manage.py migrate
```

Run server:

```bash
/usr/bin/python3 manage.py runserver
```
