"""Admin configuration for salaries app"""
from django.contrib import admin
from .models import Salary, SalaryCycle


@admin.register(SalaryCycle)
class SalaryCycleAdmin(admin.ModelAdmin):
    list_display = ['name', 'start_day', 'end_day', 'is_active', 'effective_from', 'effective_to']
    list_filter = ['is_active']
    search_fields = ['name']


@admin.register(Salary)
class SalaryAdmin(admin.ModelAdmin):
    list_display = ['employee', 'from_date', 'to_date', 'basic_salary', 'gross_salary', 'net_salary', 'is_paid']
    list_filter = ['from_date', 'to_date', 'is_paid']
    search_fields = ['employee__first_name_en', 'employee__last_name_en', 'employee__employee_id']
    readonly_fields = ['created_at', 'updated_at', 'gross_salary', 'net_salary']
    date_hierarchy = 'payment_date'