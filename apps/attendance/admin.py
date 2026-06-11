"""Admin configuration for attendance app"""
from django.contrib import admin
from .models import TimingSchedule, Attendance, Holiday


@admin.register(TimingSchedule)
class TimingScheduleAdmin(admin.ModelAdmin):
    list_display = ('name_en', 'name_ar', 'get_working_days_display', 'get_total_work_hours', 'is_active')
    search_fields = ('name_en', 'name_ar')
    list_filter = ('is_active',)


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = [
        'employee', 'date', 'status',
        'check_in_first', 'check_out_first',
        'check_in_second', 'check_out_second',
        'total_work_hours', 'late_minutes_first'
    ]
    list_filter = ['status', 'date', 'timing_schedule']
    search_fields = ['employee__first_name_en', 'employee__last_name_en', 'employee__employee_id']
    date_hierarchy = 'date'
    readonly_fields = ()

    fieldsets = (
        ('Employee Information', {
            'fields': ('employee', 'date', 'timing_schedule', 'status')
        }),
        ('First Duty', {
            'fields': ('check_in_first', 'check_out_first', 'late_minutes_first')
        }),
        ('Second Duty', {
            'fields': ('check_in_second', 'check_out_second', 'late_minutes_second'),
            'classes': ('collapse',)
        }),
        ('Summary', {
            'fields': ('total_work_hours', 'overtime_hours', 'notes')
        }),
    )


@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    list_display = ('name_en', 'start_date', 'end_date', 'is_active')
    list_filter = ('is_active', 'departments', 'job_titles')
    search_fields = ('name_en', 'name_ar', 'description')
    filter_horizontal = ('departments', 'job_titles', 'employees')
