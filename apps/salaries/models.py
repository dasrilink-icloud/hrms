"""Salary models for HRMS"""
import calendar
from datetime import date
from decimal import Decimal

from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _


class SalaryCycle(models.Model):
    """Defines a payroll salary cycle and its billing period."""

    name = models.CharField(max_length=100, unique=True, verbose_name=_('Cycle Name'))
    start_day = models.PositiveSmallIntegerField(
        verbose_name=_('Start Day'),
        validators=[MinValueValidator(1), MaxValueValidator(31)],
        help_text=_('Day of month when the salary cycle begins.'),
    )
    end_day = models.PositiveSmallIntegerField(
        verbose_name=_('End Day'),
        validators=[MinValueValidator(1), MaxValueValidator(31)],
        help_text=_('Day of month when the salary cycle ends.'),
    )
    is_active = models.BooleanField(default=True, verbose_name=_('Active'))
    effective_from = models.DateField(blank=True, null=True, verbose_name=_('Effective From'))
    effective_to = models.DateField(blank=True, null=True, verbose_name=_('Effective To'))

    class Meta:
        verbose_name = _('Salary Cycle')
        verbose_name_plural = _('Salary Cycles')
        ordering = ['-is_active', 'start_day', 'end_day']

    def __str__(self):
        return f"{self.name} ({self.start_day}-{self.end_day})"

    def _normalize_day(self, year, month, day):
        last_day = calendar.monthrange(year, month)[1]
        return min(day, last_day)

    def get_period_for_reference_date(self, reference_date):
        """Return the salary cycle period that contains the reference date."""
        if self.start_day <= self.end_day:
            if reference_date.day < self.start_day:
                year = reference_date.year
                month = reference_date.month - 1 or 12
                if reference_date.month == 1:
                    year -= 1
            else:
                year = reference_date.year
                month = reference_date.month

            start_date = date(year, month, self._normalize_day(year, month, self.start_day))
            end_date = date(year, month, self._normalize_day(year, month, self.end_day))
        else:
            if reference_date.day >= self.start_day:
                start_year = reference_date.year
                start_month = reference_date.month
                end_year = reference_date.year if reference_date.month < 12 else reference_date.year + 1
                end_month = reference_date.month + 1 if reference_date.month < 12 else 1
            else:
                start_year = reference_date.year - 1 if reference_date.month == 1 else reference_date.year
                start_month = 12 if reference_date.month == 1 else reference_date.month - 1
                end_year = reference_date.year
                end_month = reference_date.month

            start_date = date(start_year, start_month, self._normalize_day(start_year, start_month, self.start_day))
            end_date = date(end_year, end_month, self._normalize_day(end_year, end_month, self.end_day))

        return start_date, end_date


class Salary(models.Model):
    """Employee salary record"""

    employee = models.ForeignKey(
        'employees.Employee',
        on_delete=models.CASCADE,
        related_name='salaries',
        verbose_name=_('Employee')
    )
    from_date = models.DateField(verbose_name=_('From Date'))
    to_date = models.DateField(verbose_name=_('To Date'))
    
    # Salary components
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('Basic Salary'))
    house_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name=_('House Allowance'))
    transport_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name=_('Transport Allowance'))
    other_allowances = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name=_('Other Allowances'))
    
    # Deductions
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0, blank=True, verbose_name=_('Other Deductions'))
    late_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name=_('Late Deductions'))
    absent_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name=_('Absent Deductions'))
    half_day_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name=_('Half Day Deductions'))
    early_leave_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name=_('Early Leave Deductions'))

    # Overtime
    overtime_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name=_('Overtime Hours'))
    overtime_rate = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name=_('Overtime Rate'))
    overtime_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name=_('Overtime Amount'))
    
    # Calculated fields
    gross_salary = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('Gross Salary'))
    net_salary = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('Net Salary'))
    
    # Status
    is_paid = models.BooleanField(default=False, verbose_name=_('Paid'))
    payment_date = models.DateField(blank=True, null=True, verbose_name=_('Payment Date'))
    
    notes = models.TextField(blank=True, verbose_name=_('Notes'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Salary')
        verbose_name_plural = _('Salaries')
        ordering = ['-from_date', '-to_date', 'employee']
        unique_together = ['employee', 'from_date', 'to_date']
    
    def __str__(self):
        return f"{self.employee} - {self.from_date} to {self.to_date}"

    @property
    def overtime_pay(self):
        return self.overtime_amount

    @property
    def total_allowances(self):
        return (
            self.basic_salary
            + self.house_allowance
            + self.transport_allowance
            + self.other_allowances
            + self.overtime_amount
        )

    @property
    def total_deductions(self):
        return (
            self.deductions
            + self.late_deductions
            + self.absent_deductions
            + self.half_day_deductions
            + self.early_leave_deductions
        )
    
    def save(self, *args, **kwargs):
        # Calculate overtime amount from overtime hours and rate
        try:
            overtime_hours = self.overtime_hours or 0
            overtime_rate = self.overtime_rate or 0
            self.overtime_amount = overtime_hours * overtime_rate
        except Exception:
            self.overtime_amount = self.overtime_amount or 0

        # Calculate gross salary
        self.gross_salary = (
            self.basic_salary
            + self.house_allowance
            + self.transport_allowance
            + self.other_allowances
            + self.overtime_amount
        )
        
        # Calculate net salary, but do not allow total deductions to exceed gross salary.
        total_deductions = (
            (self.deductions or Decimal('0'))
            + (self.late_deductions or Decimal('0'))
            + (self.absent_deductions or Decimal('0'))
            + (self.half_day_deductions or Decimal('0'))
            + (self.early_leave_deductions or Decimal('0'))
        )
        if total_deductions > self.gross_salary:
            total_deductions = self.gross_salary

        self.net_salary = self.gross_salary - total_deductions
        
        super().save(*args, **kwargs)