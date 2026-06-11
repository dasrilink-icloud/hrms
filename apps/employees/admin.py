"""Admin configuration for employees app"""
from django.contrib import admin
from .models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['employee_id', 'first_name_en', 'last_name_en', 'nationality', 'department', 'job_title', 'total_salary', 'is_active']
    list_filter = ['nationality', 'department', 'job_title', 'is_active', 'has_medical_insurance', 'has_driving_licence', 'has_company_vehicle']
    search_fields = ['employee_id', 'first_name_en', 'last_name_en', 'first_name_ar', 'last_name_ar', 'email', 'contact_number', 'national_id', 'iqamah_number']
    readonly_fields = ['employee_id', 'total_salary', 'created_at', 'updated_at']
    date_hierarchy = 'joining_date'
    
    fieldsets = (
        ('Personal Information / المعلومات الشخصية', {
            'fields': ('employee_photo', 'employee_id', 'first_name_en', 'first_name_ar', 'middle_name_en', 'middle_name_ar', 'last_name_en', 'last_name_ar')
        }),
        ('Contact Information / معلومات الاتصال', {
            'fields': ('email', 'contact_number', 'relative_contact_number')
        }),
        ('Nationality / الجنسية', {
            'fields': ('nationality', 'country')
        }),
        ('Saudi ID (For Saudi Nationals) / رقم الهوية (للمواطنين)', {
            'fields': ('national_id',),
            'classes': ('collapse',)
        }),
        ('Iqamah (For Non-Saudi) / الإقامة (لغير المواطنين)', {
            'fields': ('iqamah_number', 'iqamah_expiry'),
            'classes': ('collapse',)
        }),
        ('Medical Insurance / التأمين الصحي', {
            'fields': ('has_medical_insurance', 'medical_insurance_number', 'medical_insurance_expiry')
        }),
        ('Driving Licence / رخصة القيادة', {
            'fields': ('has_driving_licence', 'driving_licence_type', 'driving_licence_expiry')
        }),
        ('Job Description / الوصف الوظيفي', {
            'fields': ('department', 'job_title', 'timing_schedule', 'joining_date')
        }),
        ('Salary / الراتب', {
            'fields': ('basic_salary', 'house_allowance', 'other_allowances', 'total_salary')
        }),
        ('Vehicle / المركبة', {
            'fields': ('has_company_vehicle', 'vehicle')
        }),
        ('Status / الحالة', {
            'fields': ('is_active',)
        }),
    )