# apps/attendance/services.py

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from apps.employees.models import Employee
from .models import (
    RawAttendancePunch,
    AttendancePunch,
    DailyAttendance,
    TimingSchedule,
    Attendance,
    Holiday,
)

# ---------------------------------------------------------
# 1. RAW IMPORT
# ---------------------------------------------------------

def import_raw_punches(file):
    try:
        raw_data = file.read().decode("utf-8")
    except UnicodeDecodeError:
        file.seek(0)
        raw_data = file.read().decode("latin-1")

    for line in raw_data.splitlines():
        line = line.strip()
        if not line:
            continue

        # Accept common separators: whitespace, commas, tabs
        normalized = line.replace(',', ' ').replace('\t', ' ')
        parts = [part for part in normalized.split() if part]
        if len(parts) < 3:
            continue

        employee_id = parts[0].strip()
        timestamp_str = f"{parts[1]} {parts[2]}"

        punch_time_naive = None
        for fmt in ["%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"]:
            try:
                punch_time_naive = datetime.strptime(timestamp_str, fmt)
                break
            except ValueError:
                continue

        if not punch_time_naive:
            continue

        local_tz = ZoneInfo(settings.TIME_ZONE)
        punch_time = timezone.make_aware(punch_time_naive, local_tz)

        try:
            flags = [int(x) for x in parts[3:]]
        except ValueError:
            flags = []

        flags = (flags + [None] * 4)[:4]

        RawAttendancePunch.objects.create(
            employee_id=employee_id,
            punch_time=punch_time,
            flag_1=flags[0],
            flag_2=flags[1],
            flag_3=flags[2],
            flag_4=flags[3],
        )

# ---------------------------------------------------------
# 2. NORMALIZATION (RAW → AttendancePunch)
# ---------------------------------------------------------

def normalize_punches(employee_id, work_date):
    raw = (
        RawAttendancePunch.objects
        .filter(employee_id=str(employee_id), punch_time__date=work_date)
        .order_by("punch_time")
    )

    if not raw.exists():
        return

    employee = Employee.objects.filter(employee_id=str(employee_id)).first()
    if not employee:
        return

    AttendancePunch.objects.filter(
        employee=employee,
        punch_time__date=work_date
    ).delete()

    current_type = "IN"
    for rp in raw:
        local_punch_time = timezone.localtime(rp.punch_time)
        AttendancePunch.objects.create(
            employee=employee,
            punch_time=local_punch_time,
            punch_type=current_type,
        )
        current_type = "OUT" if current_type == "IN" else "IN"

# ---------------------------------------------------------
# 3. HELPERS
# ---------------------------------------------------------

def _find_shift_punches(punches, shift_window):
    """
    Find all punches within a shift window.
    Returns list of punches in chronological order.
    """
    if shift_window[0] is None or shift_window[1] is None:
        return []
    
    return [p for p in punches if shift_window[0] <= p.punch_time <= shift_window[1]]


def _closest_punch_to_time(punches, target_time):
    """Find the punch closest to a target time."""
    if not punches:
        return None
    return min(punches, key=lambda p: abs((p.punch_time - target_time).total_seconds()))


def _intelligently_pair_shift_punches(shift_punches, shift_start, shift_end):
    """
    Intelligently pair punches for a shift using closest-to-boundary logic.
    Returns (check_in, check_out, requires_manual_check).
    """
    if not shift_punches:
        return None, None, False

    if len(shift_punches) == 1:
        # Single punch: can't determine if check-in or check-out
        # Return it as check-in but mark for manual verification
        return shift_punches[0], None, True

    check_in_candidates = [p for p in shift_punches if p.punch_time <= shift_end] or shift_punches
    check_in = _closest_punch_to_time(check_in_candidates, shift_start)

    check_out_candidates = [p for p in shift_punches if p.punch_time > check_in.punch_time]
    check_out = _closest_punch_to_time(check_out_candidates, shift_end) if check_out_candidates else None

    return check_in, check_out, False


def _aware(dt):
    """Ensure datetime is timezone-aware."""
    if timezone.is_aware(dt):
        return dt
    return timezone.make_aware(dt)


def _work_minutes_with_schedule(work_date, in_dt, out_dt, sched_start_time=None):
    in_dt = _aware(in_dt)
    out_dt = _aware(out_dt)

    if sched_start_time:
        sched_start = _aware(datetime.combine(work_date, sched_start_time))
        if in_dt < sched_start:
            in_dt = sched_start

    if out_dt <= in_dt:
        return 0

    return int((out_dt - in_dt).total_seconds() // 60)


def _scheduled_minutes(start_time, end_time):
    if not start_time or not end_time:
        return 0
    today = datetime.today().date()
    start = _aware(datetime.combine(today, start_time))
    end = _aware(datetime.combine(today, end_time))
    if end <= start:
        end += timedelta(days=1)
    return int((end - start).total_seconds() // 60)


def _shift_windows(work_date, schedule):
    if not schedule:
        return (None, None), (None, None)

    def make_window(start, end):
        if not start or not end:
            return None, None
        start_dt = _aware(datetime.combine(work_date, start))
        end_dt = _aware(datetime.combine(work_date, end))
        if end_dt <= start_dt:
            end_dt += timedelta(days=1)
        window_start = start_dt - timedelta(hours=2)
        window_end = end_dt + timedelta(hours=2)
        return window_start, window_end

    first = make_window(schedule.first_check_in, schedule.first_check_out)
    second = make_window(schedule.second_check_in, schedule.second_check_out)

    if first[0] is not None and first[1] is not None and second[0] is not None:
        first = (first[0], min(first[1], second[0] - timedelta(seconds=1)))

    return first, second


def _get_holiday_for_employee_date(employee, work_date):
    return Holiday.objects.filter(
        is_active=True,
        start_date__lte=work_date,
        end_date__gte=work_date,
    ).filter(
        Q(employees=employee) | Q(employees__isnull=True)
    ).first()


def create_empty_attendance_for_date(employee, work_date):
    schedule = employee.timing_schedule
    is_weekend = False
    if schedule:
        is_weekend = str(work_date.weekday()) not in schedule.get_working_days_list()

    holiday_event = _get_holiday_for_employee_date(employee, work_date)
    status = 'weekend' if is_weekend else ('holiday' if holiday_event else 'absent')
    second_shift_exists = bool(schedule and schedule.second_check_in and schedule.second_check_out)

    Attendance.objects.update_or_create(
        employee=employee,
        date=work_date,
        defaults={
            'timing_schedule': schedule,
            'status': status,
            'check_in_first': None,
            'check_out_first': None,
            'check_in_second': None,
            'check_out_second': None,
            'late_minutes_first': 0,
            'early_leave_minutes_first': 0,
            'late_minutes_second': 0,
            'early_leave_minutes_second': 0,
            'missing_in_first': False if is_weekend or holiday_event else True,
            'missing_out_first': False if is_weekend or holiday_event else True,
            'missing_in_second': False if is_weekend or holiday_event else second_shift_exists,
            'missing_out_second': False if is_weekend or holiday_event else second_shift_exists,
            'overtime_hours': 0,
            'total_work_hours': 0,
        },
    )

    DailyAttendance.objects.update_or_create(
        employee=employee,
        date=work_date,
        defaults={
            'check_in': None,
            'check_out': None,
            'late_minutes': 0,
            'early_minutes': 0,
            'worked_minutes': 0,
            'overtime_minutes': 0,
        },
    )

# ---------------------------------------------------------
# 4. DAILY PROCESSING
# ---------------------------------------------------------

def process_daily_attendance(employee, work_date):
    punches = list(
        AttendancePunch.objects.filter(
            employee=employee,
            punch_time__date=work_date
        ).order_by("punch_time")
    )

    punches = [
        AttendancePunch(
            employee=p.employee,
            punch_time=timezone.localtime(p.punch_time),
            punch_type=p.punch_type,
        )
        for p in punches
    ]

    schedule = employee.timing_schedule
    holiday_event = _get_holiday_for_employee_date(employee, work_date)

    is_weekend = False
    if schedule:
        is_weekend = str(work_date.weekday()) not in schedule.get_working_days_list()

    sched_in_1 = schedule.first_check_in if schedule else None
    sched_out_1 = schedule.first_check_out if schedule else None
    sched_in_2 = schedule.second_check_in if schedule else None
    sched_out_2 = schedule.second_check_out if schedule else None

    first_window, second_window = _shift_windows(work_date, schedule)
    
    # Intelligently find punches for each shift
    first_shift_punches = _find_shift_punches(punches, first_window)
    second_shift_punches = _find_shift_punches(punches, second_window)
    
    first_in, first_out, first_requires_manual = None, None, False
    second_in, second_out, second_requires_manual = None, None, False
    
    if first_window[0] is not None and first_shift_punches:
        first_in, first_out, first_requires_manual = _intelligently_pair_shift_punches(
            first_shift_punches, first_window[0], first_window[1]
        )
    
    if second_window[0] is not None and second_shift_punches:
        second_in, second_out, second_requires_manual = _intelligently_pair_shift_punches(
            second_shift_punches, second_window[0], second_window[1]
        )

    # -------------------------
    # Late / Early (Shift 1)
    # -------------------------
    late_first = 0
    early_first = 0
    if first_in and first_out and sched_in_1 and sched_out_1:
        sched_in_1_dt = _aware(datetime.combine(work_date, sched_in_1))
        sched_out_1_dt = _aware(datetime.combine(work_date, sched_out_1))
        allowed_first_dt = sched_in_1_dt + timedelta(minutes=schedule.grace_period_minutes)

        if first_in.punch_time > allowed_first_dt:
            late_first = int((first_in.punch_time - sched_in_1_dt).total_seconds() // 60)

        if first_out.punch_time < sched_out_1_dt:
            early_first = int((sched_out_1_dt - first_out.punch_time).total_seconds() // 60)

    # -------------------------
    # Late / Early (Shift 2)
    # -------------------------
    late_second = 0
    early_second = 0
    if second_in and second_out and sched_in_2 and sched_out_2:
        sched_in_2_dt = _aware(datetime.combine(work_date, sched_in_2))
        sched_out_2_dt = _aware(datetime.combine(work_date, sched_out_2))
        allowed_second_dt = sched_in_2_dt + timedelta(minutes=schedule.grace_period_minutes)

        if second_in.punch_time > allowed_second_dt:
            late_second = int((second_in.punch_time - sched_in_2_dt).total_seconds() // 60)

        if second_out.punch_time < sched_out_2_dt:
            early_second = int((sched_out_2_dt - second_out.punch_time).total_seconds() // 60)

    # -------------------------
    # Worked Minutes
    # -------------------------
    worked_first = 0
    if first_in and first_out:
        worked_first = _work_minutes_with_schedule(
            work_date,
            first_in.punch_time,
            first_out.punch_time,
            sched_in_1,
        )

    worked_second = 0
    if second_in and second_out:
        worked_second = _work_minutes_with_schedule(
            work_date,
            second_in.punch_time,
            second_out.punch_time,
            sched_in_2,
        )

    worked_total = worked_first + worked_second

    # -------------------------
    # Overtime
    # -------------------------
    scheduled_total = _scheduled_minutes(sched_in_1, sched_out_1) + _scheduled_minutes(sched_in_2, sched_out_2)
    overtime_minutes = max(0, worked_total - scheduled_total)

    first_check_in_dt = first_in.punch_time if first_in else None
    first_check_out_dt = first_out.punch_time if first_out else None
    second_check_in_dt = second_in.punch_time if second_in else None
    second_check_out_dt = second_out.punch_time if second_out else None

    DailyAttendance.objects.update_or_create(
        employee=employee,
        date=work_date,
        defaults={
            "check_in": first_check_in_dt or second_check_in_dt,
            "check_out": first_check_out_dt or second_check_out_dt,
            "late_minutes": late_first + late_second,
            "early_minutes": early_first + early_second,
            "worked_minutes": worked_total,
            "overtime_minutes": overtime_minutes,
        },
    )

    status = 'weekend' if is_weekend else ('holiday' if holiday_event else 'present')
    if status == 'present':
        first_complete = bool(first_check_in_dt and first_check_out_dt)
        second_complete = bool(second_check_in_dt and second_check_out_dt)
        if schedule and schedule.second_check_in and schedule.second_check_out:
            if first_complete and not second_complete:
                status = 'half_day'
            elif second_complete and not first_complete:
                status = 'half_day'

    # Mark attendance as needing manual verification if any shift has only one punch
    notes_suffix = ""
    if first_requires_manual or second_requires_manual:
        notes_suffix = "[Manual verification required: single punch detected]"

    Attendance.objects.update_or_create(
        employee=employee,
        date=work_date,
        defaults={
            "timing_schedule": schedule,
            "status": status,

            "check_in_first": first_check_in_dt.time() if first_check_in_dt else None,
            "check_out_first": first_check_out_dt.time() if first_check_out_dt else None,
            "check_in_second": second_check_in_dt.time() if second_check_in_dt else None,
            "check_out_second": second_check_out_dt.time() if second_check_out_dt else None,

            "late_minutes_first": late_first,
            "early_leave_minutes_first": early_first,
            "late_minutes_second": late_second,
            "early_leave_minutes_second": early_second,

            "missing_in_first": False,
            "missing_out_first": False,
            "missing_in_second": False if is_weekend or holiday_event else (second_check_in_dt is None),
            "missing_out_second": False if is_weekend or holiday_event else (second_check_out_dt is None),

            "overtime_hours": overtime_minutes / 60,
            "total_work_hours": worked_total / 60,
            "notes": notes_suffix,
        },
    )
