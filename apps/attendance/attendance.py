# apps/attendance/attendance.py

from datetime import datetime, timedelta
from django.contrib import messages
from django.shortcuts import render, redirect
from .models import Attendance, TimingSchedule
from .services import create_empty_attendance_for_date
from apps.employees.models import Employee
from apps.leaves.models import Leave
from .forms import AttendanceUploadForm


# =========================
# Summary Engine
# =========================


def _apply_leave_status(employee, start_date, end_date, daily_records):
    """Convert approved leave date records to leave status."""
    leave_dates = set()
    approved_leaves = Leave.objects.filter(
        employee=employee,
        status='approved',
        start_date__lte=end_date,
        end_date__gte=start_date,
    )

    for leave in approved_leaves:
        if not leave.start_date or not leave.end_date:
            continue

        current_date = max(leave.start_date, start_date)
        last_date = min(leave.end_date, end_date)
        while current_date <= last_date:
            leave_dates.add(current_date)
            current_date += timedelta(days=1)

    for attendance in daily_records:
        if attendance.date in leave_dates:
            attendance.effective_status = 'leave'

    return daily_records


def _apply_weekend_absent_adjustment(daily_records):
    """Convert weekend days to absent when they fall inside a long absence streak."""
    if not daily_records:
        return daily_records

    for attendance in daily_records:
        attendance.effective_status = getattr(attendance, 'effective_status', attendance.status)

    current_segment = []
    for attendance in daily_records:
        status = getattr(attendance, 'effective_status', attendance.status)
        if status in ['absent', 'weekend']:
            if current_segment and (attendance.date - current_segment[-1].date).days == 1:
                current_segment.append(attendance)
            else:
                if len(current_segment) >= 7:
                    for segment_att in current_segment:
                        if getattr(segment_att, 'effective_status', segment_att.status) == 'weekend':
                            segment_att.effective_status = 'absent'
                current_segment = [attendance]
        else:
            if len(current_segment) >= 7:
                for segment_att in current_segment:
                    if getattr(segment_att, 'effective_status', segment_att.status) == 'weekend':
                        segment_att.effective_status = 'absent'
            current_segment = []

    if len(current_segment) >= 7:
        for segment_att in current_segment:
            if getattr(segment_att, 'effective_status', segment_att.status) == 'weekend':
                segment_att.effective_status = 'absent'

    return daily_records


def generate_attendance_summary(employee, date_from, date_to):
    if not employee or not date_from or not date_to:
        return None

    try:
        start_date = datetime.fromisoformat(date_from).date()
        end_date = datetime.fromisoformat(date_to).date()
    except ValueError:
        return None

    if start_date > end_date:
        start_date, end_date = end_date, start_date

    daily_records = []
    current_date = start_date
    while current_date <= end_date:
        attendance = Attendance.objects.filter(employee=employee, date=current_date).first()
        if not attendance:
            create_empty_attendance_for_date(employee, current_date)
            attendance = Attendance.objects.filter(employee=employee, date=current_date).first()

        if attendance:
            daily_records.append(attendance)
        current_date += timedelta(days=1)

    daily_records = _apply_leave_status(employee, start_date, end_date, daily_records)
    daily_records = _apply_weekend_absent_adjustment(daily_records)

    def effective_status(att):
        return getattr(att, 'effective_status', att.status)

    totals = {
        'present': sum(1 for att in daily_records if effective_status(att) == 'present'),
        'half_day': sum(1 for att in daily_records if effective_status(att) == 'half_day'),
        'absent': sum(1 for att in daily_records if effective_status(att) == 'absent'),
        'leave': sum(1 for att in daily_records if effective_status(att) == 'leave'),
        'absent_with_leave': sum(1 for att in daily_records if effective_status(att) in ['absent', 'leave']),
        'holiday': sum(1 for att in daily_records if effective_status(att) == 'holiday'),
        'weekend': sum(1 for att in daily_records if effective_status(att) == 'weekend'),
        'weekend_or_holiday': sum(1 for att in daily_records if effective_status(att) in ['holiday', 'weekend']),
        'late_minutes': sum(att.total_late_minutes for att in daily_records),
        'early_leave_minutes': sum(att.total_early_minutes for att in daily_records),
        'overtime_hours': sum(att.overtime_hours or 0 for att in daily_records),
        'total_work_hours': sum(att.total_work_hours or 0 for att in daily_records),
        'missing_punches': sum(
            (1 if att.missing_in_first else 0) +
            (1 if att.missing_out_first else 0) +
            (1 if att.missing_in_second else 0) +
            (1 if att.missing_out_second else 0)
            for att in daily_records
        ),
    }

    return {
        'employee': employee,
        'date_from': start_date,
        'date_to': end_date,
        'daily_records': daily_records,
        'totals': totals,
    }
