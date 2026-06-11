from django.contrib import admin

from .models import Leave


@admin.register(Leave)
class LeaveAdmin(admin.ModelAdmin):
    list_display = ['employee', 'leave_type', 'start_date', 'end_date', 'duration', 'status', 'first_approval', 'final_approval', 'applied_on']
    list_filter = ['leave_type', 'status', 'applied_on']
    search_fields = ['employee__employee_id', 'employee__first_name_en', 'employee__last_name_en', 'reason', 'first_approval']
    raw_id_fields = ['employee', 'final_approval']
    date_hierarchy = 'applied_on'
