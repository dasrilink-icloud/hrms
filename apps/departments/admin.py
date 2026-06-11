"""Admin configuration for departments app"""
from django.contrib import admin
from .models import Department, JobTitle


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['code', 'name_en', 'name_ar', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['code', 'name_en', 'name_ar']


@admin.register(JobTitle)
class JobTitleAdmin(admin.ModelAdmin):
    list_display = ['code', 'name_en', 'name_ar', 'department', 'is_active']
    list_filter = ['department', 'is_active']
    search_fields = ['code', 'name_en', 'name_ar']