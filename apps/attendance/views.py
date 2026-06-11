# apps/attendance/views.py

import calendar
from datetime import datetime, date, timedelta
from django.db.models import Q, Sum, Count, Min, Max, F
from django.db.models import ExpressionWrapper, IntegerField, DecimalField
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils.translation import gettext_lazy as _
from django.utils import translation
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from .models import TimingSchedule, Attendance, Holiday
from apps.employees.models import Employee
from .forms import TimingScheduleForm, AttendanceForm, AttendanceUploadForm
from .attendance import generate_attendance_summary
from .models import RawAttendancePunch, AttendancePunch
from .services import (
    import_raw_punches,
    normalize_punches,
    process_daily_attendance,
    create_empty_attendance_for_date,
)
from apps.salaries.services import get_salary_cycle_period_for_date
from django.contrib.auth.decorators import login_required, permission_required

ARABIC_MONTH_NAMES = [
    '', 'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
    'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
]


def get_month_options(lang=None):
    current_lang = lang or translation.get_language() or ''
    month_names = ARABIC_MONTH_NAMES if current_lang.startswith('ar') else calendar.month_name
    return [(i, month_names[i]) for i in range(1, 13)]

# -------------------------
# Timing Schedule Views
# -------------------------
@login_required(login_url='accounts:login')
@permission_required(
    'attendance.view_timingschedule',
    raise_exception=True
)
def timing_schedule_list(request):
    schedules = TimingSchedule.objects.all().order_by('name_en')
    holidays = Holiday.objects.filter(is_active=True).order_by('-start_date')[:10]  # Show recent 10 holidays
    paginator = Paginator(schedules, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'attendance/timing_schedule_list.html', {
        'timing_schedules': page_obj,
        'page_obj': page_obj,
        'holidays': holidays,
    })

@login_required(login_url='accounts:login')
@permission_required(
    'attendance.add_timingschedule',
    raise_exception=True
)
def timing_schedule_create(request):
    form = TimingScheduleForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, _('Timing schedule created'))
        return redirect('attendance:timing_schedule_list')
    return render(request, 'attendance/timing_schedule_form.html', {
        'title': _('Add Timing Schedule'),
        'form': form,
    })

@login_required(login_url='accounts:login')
@permission_required(
    'attendance.change_timingschedule',
    raise_exception=True
)
def timing_schedule_edit(request, pk):
    schedule = get_object_or_404(TimingSchedule, pk=pk)

    if request.method == "POST":
        form = TimingScheduleForm(request.POST, instance=schedule)
        if form.is_valid():
            form.save()
            return redirect('attendance:timing_schedule_list')
    else:
        form = TimingScheduleForm(instance=schedule)

    return render(request, "attendance/timing_schedule_form.html", {
        "title": "Edit Timing Schedule",
        "schedule": schedule,
        "form": form,
    })

@login_required(login_url='accounts:login')
@permission_required(
    'attendance.delete_timingschedule',
    raise_exception=True
)
def timing_schedule_delete(request, pk):
    schedule = get_object_or_404(TimingSchedule, pk=pk)
    if request.method == 'POST':
        schedule.delete()
        messages.success(request, _('Timing schedule deleted'))
        return redirect('attendance:timing_schedule_list')
    return render(request, 'attendance/timing_schedule_confirm_delete.html', {'schedule': schedule})


# -------------------------
# Attendance CRUD
# -------------------------
@login_required(login_url='accounts:login')
@permission_required(
    'attendance.view_attendance',
    raise_exception=True
)
def attendance_list(request):
    employees = Employee.objects.filter(is_active=True)

    attendances_qs = Attendance.objects.select_related("employee").order_by("-date")

    employee_id = request.GET.get("employee")
    month = request.GET.get("month")
    year = request.GET.get("year")
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")

    # -------------------------
    # Apply Filters
    # -------------------------
    if employee_id:
        attendances_qs = attendances_qs.filter(employee_id=employee_id)

    start_date = None
    end_date = None

    if month and year:
        try:
            month_int = int(month)
            year_int = int(year)
            if 1 <= month_int <= 12:
                period = get_salary_cycle_period_for_date(date(year_int, month_int, 1))
                if period:
                    start_date, end_date = period
                else:
                    last_day = calendar.monthrange(year_int, month_int)[1]
                    start_date = date(year_int, month_int, 1)
                    end_date = date(year_int, month_int, last_day)
                attendances_qs = attendances_qs.filter(date__gte=start_date, date__lte=end_date)
        except (ValueError, OverflowError):
            month = None
            year = None

    elif date_from:
        try:
            start_date = datetime.strptime(date_from, '%d/%m/%Y').date()
            attendances_qs = attendances_qs.filter(date__gte=start_date)
        except ValueError:
            start_date = None

    if date_to and not (month and year):
        try:
            end_date = datetime.strptime(date_to, '%d/%m/%Y').date()
            attendances_qs = attendances_qs.filter(date__lte=end_date)
        except ValueError:
            end_date = None

    if employee_id and start_date and end_date:
        if start_date > end_date:
            start_date, end_date = end_date, start_date

        if start_date and end_date:
            if start_date > end_date:
                start_date, end_date = end_date, start_date

            employee = employees.get(pk=employee_id)
            current_date = start_date
            while current_date <= end_date:
                if not Attendance.objects.filter(employee=employee, date=current_date).exists():
                    create_empty_attendance_for_date(employee, current_date)
                current_date += timedelta(days=1)

    # -------------------------
    # Summary Section
    # -------------------------
    summary_data = None
    summary_totals = None
    effective_status_by_date = {}
    if employee_id and start_date and end_date:
        if start_date > end_date:
            start_date, end_date = end_date, start_date

        emp = employees.get(pk=employee_id)

        # Generate summary using the attendance engine so weekend-to-absent rules apply
        summary = generate_attendance_summary(emp, start_date.isoformat(), end_date.isoformat())
        if summary:
            totals = summary['totals']
            summary_data = [{
                "employee_id": emp.employee_id,
                "employee_name": emp.full_name,
                "days_recorded": len(summary['daily_records']),
                "absent_days": totals.get('absent_with_leave', totals.get('absent', 0)),
                "half_days": totals.get('half_day', 0),
                "late_minutes": totals.get('late_minutes', 0),
                "early_minutes": totals.get('early_leave_minutes', 0),
                "overtime_hours": totals.get('overtime_hours', 0),
            }]
            summary_totals = {
                "late_minutes": totals.get('late_minutes', 0),
                "early_minutes": totals.get('early_leave_minutes', 0),
                "overtime_hours": totals.get('overtime_hours', 0),
            }

            effective_status_by_date = {
                att.date: getattr(att, 'effective_status', att.status)
                for att in summary['daily_records']
            }

    # -------------------------
    # Pagination
    # -------------------------
    paginator = Paginator(attendances_qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    if effective_status_by_date:
        for attendance in page_obj.object_list:
            if attendance.date in effective_status_by_date:
                attendance.effective_status = effective_status_by_date[attendance.date]

    current_year = date.today().year
    month_options = get_month_options()
    year_options = [current_year - 1, current_year, current_year + 1]

    return render(
        request,
        "attendance/attendance_list.html",
        {
            "attendances": page_obj,
            "page_obj": page_obj,
            "employees": employees,
            "summary_data": summary_data,
            "summary_totals": summary_totals,
            "month_options": month_options,
            "year_options": year_options,
            "selected_month": month,
            "selected_year": year,
        },
    )

@login_required(login_url='accounts:login')
@permission_required(
    'attendance.add_attendance',
    raise_exception=True
)
def attendance_create(request):
    form = AttendanceForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, _('Attendance created'))
        return redirect(f"{reverse('attendance:attendance_list')}?{request.GET.urlencode()}")
    return render(request, 'attendance/attendance_form.html', {
        'title': _('Add Attendance'),
        'form': form,
    })

@login_required(login_url='accounts:login')
@permission_required(
    'attendance.change_attendance',
    raise_exception=True
)
def attendance_edit(request, pk):
    attendance = get_object_or_404(Attendance, pk=pk)
    form = AttendanceForm(request.POST or None, instance=attendance)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, _('Attendance updated'))
        return redirect(f"{reverse('attendance:attendance_list')}?{request.GET.urlencode()}")
    return render(request, 'attendance/attendance_form.html', {
        'title': _('Edit Attendance'),
        'form': form,
    })

@login_required(login_url='accounts:login')
@permission_required(
    'attendance.delete_attendance',
    raise_exception=True
)
def attendance_delete(request, pk):
    attendance = get_object_or_404(Attendance, pk=pk)
    if request.method == 'POST':
        attendance.delete()
        messages.success(request, _('Attendance deleted'))
        return redirect(f"{reverse('attendance:attendance_list')}?{request.GET.urlencode()}")
    return render(request, 'attendance/attendance_confirm_delete.html', {'attendance': attendance})


@require_GET
def employee_last_attendance(request, employee_id):
    attendances = Attendance.objects.filter(employee_id=employee_id).order_by('-date')

    exclude_id = request.GET.get('exclude_attendance_id')
    if exclude_id:
        try:
            exclude_id = int(exclude_id)
            attendances = attendances.exclude(pk=exclude_id)
        except (TypeError, ValueError):
            pass

    last = attendances.first()
    if not last:
        return JsonResponse({'found': False})

    return JsonResponse({
        'found': True,
        'date': last.date.strftime('%d/%m/%Y'),
        'status': last.status,
        'check_in_first': last.check_in_first.strftime('%H:%M') if last.check_in_first else None,
        'check_out_first': last.check_out_first.strftime('%H:%M') if last.check_out_first else None,
        'check_in_second': last.check_in_second.strftime('%H:%M') if last.check_in_second else None,
        'check_out_second': last.check_out_second.strftime('%H:%M') if last.check_out_second else None,
        'paid': bool(last.paid),
        'itinerary': bool(last.itinerary),
        'notes': last.notes,
    })


# -------------------------
# Attendance Import
# -------------------------
@login_required(login_url='accounts:login')
@permission_required(
    'attendance.add_attendance',
    raise_exception=True
)
def attendance_import(request):
    if request.method == "POST":
        form = AttendanceUploadForm(request.POST, request.FILES)
        if form.is_valid():
            file = form.cleaned_data["attendance_file"]

            try:
                # Clear existing raw punches to avoid duplicates
                RawAttendancePunch.objects.all().delete()

                # Import punches into RawAttendancePunch
                import_raw_punches(file)

                # Get the full imported date range based on the attendance file
                date_range_values = RawAttendancePunch.objects.aggregate(
                    min_date=Min('punch_time__date'),
                    max_date=Max('punch_time__date')
                )
                start_date = date_range_values['min_date']
                end_date = date_range_values['max_date']

                if start_date is None or end_date is None:
                    raise ValueError(_('Attendance file does not contain any valid punch dates.'))

                processed_count = 0
                error_count = 0
                employees_missing_schedule = []

                imported_employee_ids = set(
                    RawAttendancePunch.objects.values_list('employee_id', flat=True).distinct()
                )

                # Process only employees that have punches in the imported data
                for emp_id in imported_employee_ids:
                    try:
                        emp = Employee.objects.get(employee_id=str(emp_id).strip())
                        if not emp.timing_schedule:
                            employees_missing_schedule.append(emp.employee_id)

                        current_date = start_date

                        while current_date <= end_date:
                            AttendancePunch.objects.filter(
                                employee=emp, punch_time__date=current_date
                            ).delete()
                            Attendance.objects.filter(employee=emp, date=current_date).delete()

                            if RawAttendancePunch.objects.filter(
                                employee_id=str(emp_id).strip(),
                                punch_time__date=current_date
                            ).exists():
                                normalize_punches(str(emp_id).strip(), current_date)
                                process_daily_attendance(emp, current_date)
                            else:
                                create_empty_attendance_for_date(emp, current_date)

                            current_date += timedelta(days=1)

                        processed_count += 1

                    except Employee.DoesNotExist:
                        error_count += 1
                        messages.warning(
                            request,
                            _("Employee with ID %(emp_id)s not found in database. Skipped %(count)d records.") % {
                                "emp_id": emp_id,
                                "count": RawAttendancePunch.objects.filter(employee_id=str(emp_id).strip()).count()
                            }
                        )
                    except Exception as e:
                        error_count += 1
                        messages.error(
                            request,
                            _("Error processing employee %(emp_id)s: %(error)s") % {
                                "emp_id": emp_id,
                                "error": str(e)
                            }
                        )

                # Success message
                total_punches = RawAttendancePunch.objects.count()
                messages.success(
                    request,
                    _("Successfully imported %(punches)d attendance punches for %(employees)d employees.") % {
                        "punches": total_punches,
                        "employees": processed_count
                    }
                )

                if employees_missing_schedule:
                    messages.warning(
                        request,
                        _(
                            "The following employees were imported without an assigned timing schedule: %(employees)s. "
                            "Attendance records were created, but schedule-based calculations may be incomplete."
                        ) % {
                            "employees": ", ".join(employees_missing_schedule)
                        }
                    )

                if error_count > 0:
                    messages.warning(
                        request,
                        _("Completed with %(errors)d errors. Check messages above.") % {"errors": error_count}
                    )

                return redirect("attendance:attendance_list")

            except Exception as e:
                messages.error(request, _("Error importing attendance file: %(error)s") % {"error": str(e)})
                return redirect("attendance:attendance_import")

    else:
        form = AttendanceUploadForm()

    return render(
        request,
        "attendance/attendance_import.html",
        {"form": form, "title": _("Import Attendance")},
    )


# -------------------------
# Attendance Summary
# -------------------------
@login_required(login_url='accounts:login')
@permission_required(
    'attendance.view_attendance',
    raise_exception=True
)
def attendance_print_report(request):
    """Generate a professional attendance report for printing/PDF."""
    employees = Employee.objects.filter(is_active=True)
    
    employee_id = request.GET.get("employee")
    month = request.GET.get("month")
    year = request.GET.get("year")
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")
    
    attendances = []
    employee = None
    summary_data = None
    start_date = None
    end_date = None
    period_label = None
    
    if employee_id:
        try:
            employee = employees.get(pk=employee_id)
            if month and year:
                month_int = int(month)
                year_int = int(year)
                if 1 <= month_int <= 12:
                    period = get_salary_cycle_period_for_date(date(year_int, month_int, 1))
                    if period:
                        start_date, end_date = period
                    else:
                        last_day = calendar.monthrange(year_int, month_int)[1]
                        start_date = date(year_int, month_int, 1)
                        end_date = date(year_int, month_int, last_day)
                    period_label = f"{month}/{year}"
            elif date_from and date_to:
                start_date = datetime.strptime(date_from, '%d/%m/%Y').date()
                end_date = datetime.strptime(date_to, '%d/%m/%Y').date()
                period_label = f"{date_from} to {date_to}"

            if start_date and end_date:
                summary = generate_attendance_summary(
                    employee,
                    start_date.isoformat(),
                    end_date.isoformat(),
                )

                if summary:
                    attendances = summary['daily_records']
                    totals = summary['totals']

                    summary_data = {
                        "employee_id": employee.employee_id,
                        "employee_name": employee.full_name,
                        "department": employee.department.name_en if employee.department else "N/A",
                        "job_title": employee.job_title.name_en if employee.job_title else "N/A",
                        "period": period_label,
                        "days_recorded": len(attendances),
                        "present_days": totals.get('present', 0),
                        "absent_days": totals.get('absent_with_leave', totals.get('absent', 0)),
                        "half_days": totals.get('half_day', 0),
                        "leave_days": totals.get('leave', 0),
                        "holiday_days": totals.get('holiday', 0),
                        "weekend_days": totals.get('weekend', 0),
                        "late_minutes": totals.get('late_minutes', 0),
                        "early_minutes": totals.get('early_leave_minutes', 0),
                        "overtime_hours": totals.get('overtime_hours', 0),
                        "total_work_hours": totals.get('total_work_hours', 0),
                    }
        except (ValueError, Employee.DoesNotExist):
            pass
    
    return render(request, "attendance/attendance_print_report.html", {
        "employees": employees,
        "attendances": attendances,
        "summary_data": summary_data,
        "employee": employee,
        "start_date": start_date,
        "end_date": end_date,
    })

@login_required(login_url='accounts:login')
@permission_required(
    'attendance_summary.view_attendance_summary',
    raise_exception=True
)
def attendance_summary(request):
    employees = Employee.objects.filter(is_active=True)
    summary = None

    employee_id = request.GET.get("employee")
    date_from = request.GET.get("from")
    date_to = request.GET.get("to")

    if employee_id and date_from and date_to:
        employee = Employee.objects.get(pk=employee_id)
        summary = generate_attendance_summary(employee, date_from, date_to)

    return render(request, "attendance/attendance_summary.html", {
        "employees": employees,
        "summary": summary,
    })


# ------------------------- 
# Holiday Views
# -------------------------

def holiday_list(request):
    holidays = Holiday.objects.all().order_by('-start_date')
    paginator = Paginator(holidays, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'attendance/holiday_list.html', {
        'holidays': page_obj,
        'page_obj': page_obj,
    })


def holiday_create(request):
    from .forms import HolidayForm
    form = HolidayForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, _('Holiday created'))
        return redirect('attendance:holiday_list')
    return render(request, 'attendance/holiday_form.html', {
        'title': _('Add Holiday'),
        'form': form,
    })


def holiday_edit(request, pk):
    holiday = get_object_or_404(Holiday, pk=pk)
    from .forms import HolidayForm
    if request.method == 'POST':
        form = HolidayForm(request.POST, instance=holiday)
        if form.is_valid():
            form.save()
            messages.success(request, _('Holiday updated'))
            return redirect('attendance:holiday_list')
    else:
        form = HolidayForm(instance=holiday)
    return render(request, 'attendance/holiday_form.html', {
        'title': _('Edit Holiday'),
        'form': form,
        'holiday': holiday,
    })


def holiday_delete(request, pk):
    holiday = get_object_or_404(Holiday, pk=pk)
    if request.method == 'POST':
        holiday.delete()
        messages.success(request, _('Holiday deleted'))
        return redirect('attendance:holiday_list')
    return render(request, 'attendance/holiday_confirm_delete.html', {'holiday': holiday})
