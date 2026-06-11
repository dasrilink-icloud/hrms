# apps/attendance/models.py

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
import datetime
from datetime import timedelta
from django.contrib import admin
from apps.employees.models import Employee




# =========================
# TimingSchedule
# =========================

class TimingSchedule(models.Model):
    WORKING_DAYS_CHOICES = [
        ('5', _('Saturday')),
        ('6', _('Sunday')),
        ('0', _('Monday')),
        ('1', _('Tuesday')),
        ('2', _('Wednesday')),
        ('3', _('Thursday')),
        ('4', _('Friday')),
    ]

    name_en = models.CharField(max_length=100, unique=True)
    name_ar = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    working_days = models.CharField(max_length=50, default='0,1,2,3,4')

    first_check_in = models.TimeField()
    first_check_out = models.TimeField()
    second_check_in = models.TimeField(blank=True, null=True)
    second_check_out = models.TimeField(blank=True, null=True)

    grace_period_minutes = models.PositiveIntegerField(default=15)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name_en']
        
    

    def __str__(self):
        return self.name_en
    
    def get_working_days_display(self, lang=None):
        """Return working days in Arabic + English."""
        days_map = {
            '0': ('Monday', 'الاثنين'),
            '1': ('Tuesday', 'الثلاثاء'),
            '2': ('Wednesday', 'الأربعاء'),
            '3': ('Thursday', 'الخميس'),
            '4': ('Friday', 'الجمعة'),
            '5': ('Saturday', 'السبت'),
            '6': ('Sunday', 'الأحد'),
        }

        # Detect language if not passed
        if lang is None:
            from django.utils import translation
            lang = translation.get_language()

        working_days_list = self.get_working_days_list()

        if lang == 'ar':
            return '، '.join(days_map[d][1] for d in working_days_list)
        else:
            return ', '.join(days_map[d][0] for d in working_days_list)
        
    def get_working_days_list(self):
        """Return working days as a list of strings."""
        try:
            values = [d.strip() for d in self.working_days.split(',') if d.strip() != '']
            canonical = []
            for value in values:
                if value.isdigit():
                    canonical.append(str(int(value)))
                else:
                    canonical.append(value)
            return canonical if canonical else ['0', '1', '2', '3', '4', '5', '6']
        except Exception:
            return ['0', '1', '2', '3', '4', '5', '6']


    
    @admin.display(description="Total Hours")
    def get_total_work_hours(self):
        total_minutes = 0

        if self.first_check_in and self.first_check_out:
            start = datetime.datetime.combine(datetime.datetime.today().date(), self.first_check_in)
            end = datetime.datetime.combine(datetime.datetime.today().date(), self.first_check_out)
            if end <= start:
                end += timedelta(days=1)
            total_minutes += int((end - start).total_seconds() // 60)

        if self.second_check_in and self.second_check_out:
            start = datetime.datetime.combine(datetime.datetime.today().date(), self.second_check_in)
            end = datetime.datetime.combine(datetime.datetime.today().date(), self.second_check_out)
            if end <= start:
                end += timedelta(days=1)
            total_minutes += int((end - start).total_seconds() // 60)

        hours = total_minutes // 60
        minutes = total_minutes % 60
        return f"{hours}h {minutes}m"

    @property
    def total_work_hours_decimal(self):
        """Return total work hours as decimal for calculations."""
        total_minutes = 0

        if self.first_check_in and self.first_check_out:
            start = datetime.datetime.combine(datetime.datetime.today().date(), self.first_check_in)
            end = datetime.datetime.combine(datetime.datetime.today().date(), self.first_check_out)
            if end <= start:
                end += timedelta(days=1)
            total_minutes += int((end - start).total_seconds() // 60)

        if self.second_check_in and self.second_check_out:
            start = datetime.datetime.combine(datetime.datetime.today().date(), self.second_check_in)
            end = datetime.datetime.combine(datetime.datetime.today().date(), self.second_check_out)
            if end <= start:
                end += timedelta(days=1)
            total_minutes += int((end - start).total_seconds() // 60)

        return total_minutes / 60.0




    @property
    def break_duration_minutes(self):
        """Calculate break duration in minutes automatically (legacy, optional)"""
        if self.second_check_in and self.first_check_out:
            dummy_date = datetime.datetime.today().date()
            start = datetime.datetime.combine(dummy_date, self.first_check_out)
            end = datetime.datetime.combine(dummy_date, self.second_check_in)
            if end < start:
                end += timedelta(days=1)
            duration = end - start
            return int(duration.total_seconds() / 60)
        return 0



# =========================
# Attendance
# =========================

class Attendance(models.Model):
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('weekend', 'Weekend'),
        ('half_day', 'Half Day'),
        ('leave', 'Leave'),
        ('holiday', 'Holiday'),
    ]

    employee = models.ForeignKey(
        'employees.Employee',
        on_delete=models.CASCADE,
        related_name='attendances'
    )
    timing_schedule = models.ForeignKey(
        TimingSchedule,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)

    check_in_first = models.TimeField(null=True, blank=True)
    check_out_first = models.TimeField(null=True, blank=True)
    check_in_second = models.TimeField(null=True, blank=True)
    check_out_second = models.TimeField(null=True, blank=True)

    late_minutes_first = models.PositiveIntegerField(default=0)
    late_minutes_second = models.PositiveIntegerField(default=0)
    early_leave_minutes_first = models.PositiveIntegerField(default=0)
    early_leave_minutes_second = models.PositiveIntegerField(default=0)

    missing_in_first = models.BooleanField(default=False)
    missing_out_first = models.BooleanField(default=False)
    missing_in_second = models.BooleanField(default=False)
    missing_out_second = models.BooleanField(default=False)

    overtime_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    total_work_hours = models.FloatField(null=True, blank=True)

    notes = models.TextField(blank=True)
    paid = models.BooleanField(default=False, verbose_name=_('Paid'))
    itinerary = models.BooleanField(default=False, verbose_name=_('Itinerary'))


    class Meta:
        ordering = ['-date', 'employee']
        unique_together = ('employee', 'date')


    @property
    def total_work_hours_display(self):
        if self.total_work_hours is None:
            return "-"
        minutes = int(round(self.total_work_hours * 60))
        hours = minutes // 60
        mins = minutes % 60
        return f"{hours}h {mins}m"

    @property
    def total_late_time_display(self):
        schedule = self.timing_schedule or self.employee.timing_schedule
        if not schedule:
            return "0m"

        grace_period = schedule.grace_period_minutes or 0
        total_late_minutes = 0

        if self.check_in_first and schedule.first_check_in:
            scheduled_first = datetime.datetime.combine(self.date, schedule.first_check_in)
            actual_first = datetime.datetime.combine(self.date, self.check_in_first)
            if actual_first > scheduled_first + timedelta(minutes=grace_period):
                total_late_minutes += int((actual_first - scheduled_first).total_seconds() // 60)

        if self.check_in_second and schedule.second_check_in:
            scheduled_second = datetime.datetime.combine(self.date, schedule.second_check_in)
            actual_second = datetime.datetime.combine(self.date, self.check_in_second)
            if actual_second > scheduled_second + timedelta(minutes=grace_period):
                total_late_minutes += int((actual_second - scheduled_second).total_seconds() // 60)

        hours = total_late_minutes // 60
        mins = total_late_minutes % 60
        return f"{hours}h, {mins}m"

    @property
    def total_late_minutes(self):
        """Return total late minutes as integer for conditional checks."""
        schedule = self.timing_schedule or self.employee.timing_schedule
        if not schedule:
            return 0

        grace_period = schedule.grace_period_minutes or 0
        total_late_minutes = 0

        if self.check_in_first and schedule.first_check_in:
            scheduled_first = datetime.datetime.combine(self.date, schedule.first_check_in)
            actual_first = datetime.datetime.combine(self.date, self.check_in_first)
            if actual_first > scheduled_first + timedelta(minutes=grace_period):
                total_late_minutes += int((actual_first - scheduled_first).total_seconds() // 60)

        if self.check_in_second and schedule.second_check_in:
            scheduled_second = datetime.datetime.combine(self.date, schedule.second_check_in)
            actual_second = datetime.datetime.combine(self.date, self.check_in_second)
            if actual_second > scheduled_second + timedelta(minutes=grace_period):
                total_late_minutes += int((actual_second - scheduled_second).total_seconds() // 60)

        return total_late_minutes

    @property
    def total_early_time_display(self):
        schedule = self.timing_schedule or self.employee.timing_schedule
        if not schedule:
            return "0h, 0m"

        total_early_minutes = 0

        if self.check_out_first and schedule.first_check_out:
            scheduled_first = datetime.datetime.combine(self.date, schedule.first_check_out)
            actual_first = datetime.datetime.combine(self.date, self.check_out_first)
            if actual_first < scheduled_first:
                total_early_minutes += int((scheduled_first - actual_first).total_seconds() // 60)

        if self.check_out_second and schedule.second_check_out:
            scheduled_second = datetime.datetime.combine(self.date, schedule.second_check_out)
            actual_second = datetime.datetime.combine(self.date, self.check_out_second)
            if actual_second < scheduled_second:
                total_early_minutes += int((scheduled_second - actual_second).total_seconds() // 60)

        hours = total_early_minutes // 60
        mins = total_early_minutes % 60
        return f"{hours}h, {mins}m"

    @property
    def total_early_minutes(self):
        """Return total early leave minutes as integer for conditional checks."""
        schedule = self.timing_schedule or self.employee.timing_schedule
        if not schedule:
            return 0

        total_early_minutes = 0

        if self.check_out_first and schedule.first_check_out:
            scheduled_first = datetime.datetime.combine(self.date, schedule.first_check_out)
            actual_first = datetime.datetime.combine(self.date, self.check_out_first)
            if actual_first < scheduled_first:
                total_early_minutes += int((scheduled_first - actual_first).total_seconds() // 60)

        if self.check_out_second and schedule.second_check_out:
            scheduled_second = datetime.datetime.combine(self.date, schedule.second_check_out)
            actual_second = datetime.datetime.combine(self.date, self.check_out_second)
            if actual_second < scheduled_second:
                total_early_minutes += int((scheduled_second - actual_second).total_seconds() // 60)

        return total_early_minutes

    def __str__(self):
        return f"{self.employee.full_name} - {self.date}"

    # -------------------------
    # Engine Methods
    # -------------------------

    @staticmethod
    def _minutes_between(t1, t2):
        d = datetime.datetime.today().date()
        dt1 = datetime.datetime.combine(d, t1)
        dt2 = datetime.datetime.combine(d, t2)
        if dt2 < dt1:
            dt2 += timedelta(days=1)
        return int((dt2 - dt1).total_seconds() // 60)

    def is_weekend(self):
        if not self.timing_schedule:
            return False
        return str(self.date.weekday()) not in self.timing_schedule.get_working_days_list()

    def calculate_from_punches(self, punches):
        # (same logic you already have — unchanged)
        pass

    def get_holiday_event(self):
        return Holiday.objects.filter(
            is_active=True,
            start_date__lte=self.date,
            end_date__gte=self.date,
        ).filter(
            Q(employees=self.employee) | Q(employees__isnull=True)
        ).first()

    def _has_first_shift(self):
        return bool(self.check_in_first or self.check_out_first)

    def _has_second_shift(self):
        return bool(self.check_in_second or self.check_out_second)

    def _determine_status(self):
        if self.status == 'leave':
            return 'leave'

        if self.is_weekend():
            return 'weekend'

        holiday_event = self.get_holiday_event()
        if holiday_event:
            return 'holiday'

        first_complete = bool(self.check_in_first and self.check_out_first)
        second_complete = bool(self.check_in_second and self.check_out_second)
        has_second_shift = bool(self.timing_schedule and self.timing_schedule.second_check_in and self.timing_schedule.second_check_out)

        if not first_complete and not second_complete:
            return 'absent'

        if has_second_shift:
            if first_complete and not second_complete:
                return 'half_day'
            if second_complete and not first_complete:
                return 'half_day'
            return 'present'

        return 'present'

    def _apply_missing_flags(self):
        has_second_shift = bool(self.timing_schedule and self.timing_schedule.second_check_in and self.timing_schedule.second_check_out)
        if self.status == 'absent':
            self.missing_in_first = True
            self.missing_out_first = True
            self.missing_in_second = has_second_shift
            self.missing_out_second = has_second_shift
        elif self.status in ['weekend', 'holiday']:
            self.missing_in_first = False
            self.missing_out_first = False
            self.missing_in_second = False
            self.missing_out_second = False

    def auto_set_status(self, punches_exist):
        if self.status in ['leave', 'holiday']:
            return

        self.status = self._determine_status()

        if self.status == 'absent':
            self.missing_in_first = True
            self.missing_out_first = True
            self.missing_in_second = True
            self.missing_out_second = True
            return

    def save(self, *args, **kwargs):
        if not self.timing_schedule and self.employee.timing_schedule:
            self.timing_schedule = self.employee.timing_schedule

        if not self.status:
            self.status = 'present'

        self.status = self._determine_status()
        self._apply_missing_flags()

        worked_minutes = 0
        attendance_date = self.date or datetime.datetime.today().date()

        if self.check_in_first and self.check_out_first:
            dt1 = datetime.datetime.combine(attendance_date, self.check_in_first)
            dt2 = datetime.datetime.combine(attendance_date, self.check_out_first)
            if dt2 <= dt1:
                dt2 += timedelta(days=1)
            worked_minutes += max(0, int((dt2 - dt1).total_seconds() // 60))

        if self.check_in_second and self.check_out_second:
            dt3 = datetime.datetime.combine(attendance_date, self.check_in_second)
            dt4 = datetime.datetime.combine(attendance_date, self.check_out_second)
            if dt4 <= dt3:
                dt4 += timedelta(days=1)
            worked_minutes += max(0, int((dt4 - dt3).total_seconds() // 60))

        if worked_minutes > 0:
            self.total_work_hours = worked_minutes / 60

            if self.timing_schedule:
                scheduled = 0
                if self.timing_schedule.first_check_in and self.timing_schedule.first_check_out:
                    s = datetime.datetime.combine(attendance_date, self.timing_schedule.first_check_in)
                    e = datetime.datetime.combine(attendance_date, self.timing_schedule.first_check_out)
                    if e <= s:
                        e += timedelta(days=1)
                    scheduled += int((e - s).total_seconds() // 60)

                if self.timing_schedule.second_check_in and self.timing_schedule.second_check_out:
                    s = datetime.datetime.combine(attendance_date, self.timing_schedule.second_check_in)
                    e = datetime.datetime.combine(attendance_date, self.timing_schedule.second_check_out)
                    if e <= s:
                        e += timedelta(days=1)
                    scheduled += int((e - s).total_seconds() // 60)

                self.overtime_hours = max(0, (worked_minutes - scheduled) / 60)
        else:
            self.total_work_hours = 0
            self.overtime_hours = 0

        super().save(*args, **kwargs)


# =========================
# Holiday Events
# =========================

class Holiday(models.Model):
    name_en = models.CharField(max_length=150, verbose_name=_('Holiday Name (English)'))
    name_ar = models.CharField(max_length=150, blank=True, verbose_name=_('Holiday Name (Arabic)'))
    description = models.TextField(blank=True, verbose_name=_('Description'))
    start_date = models.DateField(verbose_name=_('Start Date'))
    end_date = models.DateField(verbose_name=_('End Date'))
    departments = models.ManyToManyField('departments.Department', blank=True, related_name='holidays', verbose_name=_('Departments'))
    job_titles = models.ManyToManyField('departments.JobTitle', blank=True, related_name='holidays', verbose_name=_('Job Titles'))
    employees = models.ManyToManyField('employees.Employee', blank=True, related_name='holidays', verbose_name=_('Employees'))
    is_active = models.BooleanField(default=True, verbose_name=_('Active'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return self.name_en

    def applies_to(self, employee):
        if not self.is_active:
            return False
        # If specific employees selected, check them
        if self.employees.exists():
            return self.employees.filter(pk=employee.pk).exists()
        # If departments selected, check if employee in those departments
        if self.departments.exists():
            if not self.departments.filter(pk=employee.department.pk).exists():
                return False
        # If job titles selected, check if employee has those job titles
        if self.job_titles.exists():
            if not self.job_titles.filter(pk=employee.job_title.pk).exists():
                return False
        # If no specific selections, apply to all
        return True

    def contains_date(self, date):
        return self.start_date <= date <= self.end_date



# =========================
#   Raw Attendance Import
# =========================
class RawAttendancePunch(models.Model):
    employee_id = models.CharField(max_length=20)
    punch_time = models.DateTimeField()
    flag_1 = models.IntegerField(null=True, blank=True)
    flag_2 = models.IntegerField(null=True, blank=True)
    flag_3 = models.IntegerField(null=True, blank=True)
    flag_4 = models.IntegerField(null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["punch_time"]
        
class AttendancePunch(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    punch_time = models.DateTimeField()
    punch_type = models.CharField(max_length=3, choices=[("IN", "IN"), ("OUT", "OUT")])
    
class DailyAttendance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    date = models.DateField()
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    late_minutes = models.IntegerField(default=0)
    early_minutes = models.IntegerField(default=0)
    worked_minutes = models.IntegerField(default=0)
    overtime_minutes = models.IntegerField(default=0)

    