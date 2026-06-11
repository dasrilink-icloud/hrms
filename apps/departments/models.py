"""Department and JobTitle models"""
from django.db import models
from django.utils.translation import gettext_lazy as _


class Department(models.Model):
    """Department model"""
    name_en = models.CharField(max_length=100, verbose_name=_('Department Name (English)'))
    name_ar = models.CharField(max_length=100, verbose_name=_('Department Name (Arabic)'))
    code = models.CharField(max_length=20, unique=True, verbose_name=_('Department Code'))
    manager = models.CharField(max_length=100, blank=True, verbose_name=_('Manager Name'))
    description = models.TextField(blank=True, verbose_name=_('Description'))
    is_active = models.BooleanField(default=True, verbose_name=_('Active'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Department')
        verbose_name_plural = _('Departments')
        ordering = ['name_en']
    
    def __str__(self):
        return f"{self.name_en} ({self.name_ar})"
    
    @property
    def manager_display(self):
        """Return manager name localized to current language when possible.

        Attempts to resolve `self.manager` to an Employee (by employee_id or by first/last name).
        If an Employee is found, returns the Arabic or English full name depending on current language.
        Otherwise returns the raw stored manager string.
        """
        if not self.manager:
            return ''

        manager_value = self.manager.strip()
        try:
            from apps.employees.models import Employee
        except ImportError:
            return manager_value

        # Try to find by employee id first
        employee = Employee.objects.filter(employee_id__iexact=manager_value).first()

        # Try matching English/Arabic name parts
        if not employee:
            parts = manager_value.split()
            if len(parts) >= 2:
                first = parts[0]
                last = ' '.join(parts[1:])
                employee = Employee.objects.filter(first_name_en__iexact=first, last_name_en__iexact=last).first()
                if not employee:
                    employee = Employee.objects.filter(first_name_ar__iexact=first, last_name_ar__iexact=last).first()

        # Determine language and return localized name if employee found
        if employee:
            from django.utils import translation
            lang = translation.get_language()
            if lang and str(lang).startswith('ar'):
                return employee.get_full_name_ar()
            return employee.get_full_name_en()

        # Fallback: return stored value
        return manager_value

    def _resolve_manager_employee(self):
        """Return resolved Employee instance for stored manager string or None."""
        if not self.manager:
            return None
        manager_value = self.manager.strip()
        try:
            from apps.employees.models import Employee
        except ImportError:
            return None

        employee = Employee.objects.filter(employee_id__iexact=manager_value).first()
        if employee:
            return employee

        parts = manager_value.split()
        if len(parts) >= 2:
            first = parts[0]
            last = ' '.join(parts[1:])
            employee = Employee.objects.filter(first_name_en__iexact=first, last_name_en__iexact=last).first()
            if employee:
                return employee
            employee = Employee.objects.filter(first_name_ar__iexact=first, last_name_ar__iexact=last).first()
            if employee:
                return employee

        # Fallback: try substring matching against employee full names (handles extra titles/formatting)
        for emp in Employee.objects.filter(is_active=True):
            try:
                if manager_value.lower() in emp.get_full_name_ar().lower() or manager_value.lower() in emp.get_full_name_en().lower():
                    return emp
            except Exception:
                continue

        return None

    @property
    def manager_display_en(self):
        """Manager name in English when available, otherwise stored value."""
        if not self.manager:
            return ''
        emp = self._resolve_manager_employee()
        if emp:
            return emp.get_full_name_en()
        return self.manager

    @property
    def manager_display_ar(self):
        """Manager name in Arabic when available, otherwise stored value."""
        if not self.manager:
            return ''
        emp = self._resolve_manager_employee()
        if emp:
            return emp.get_full_name_ar()
        return self.manager

    def get_name(self, lang=None):
        """Get name based on language"""
        if lang is None:
            from django.utils import translation
            lang = translation.get_language()
        return self.name_ar if lang == 'ar' else self.name_en


class JobTitle(models.Model):
    """Job Title model"""
    name_en = models.CharField(max_length=100, verbose_name=_('Job Title (English)'))
    name_ar = models.CharField(max_length=100, verbose_name=_('Job Title (Arabic)'))
    code = models.CharField(max_length=20, unique=True, verbose_name=_('Job Code'))
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='job_titles', verbose_name=_('Department'))
    description = models.TextField(blank=True, verbose_name=_('Description'))
    is_active = models.BooleanField(default=True, verbose_name=_('Active'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Job Title')
        verbose_name_plural = _('Job Titles')
        ordering = ['department', 'name_en']
    
    def __str__(self):
        return f"{self.name_en} ({self.name_ar})"
    
    def get_name(self, lang=None):
        """Get name based on language"""
        if lang is None:
            from django.utils import translation
            lang = translation.get_language()
        return self.name_ar if lang == 'ar' else self.name_en