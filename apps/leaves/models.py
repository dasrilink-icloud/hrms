from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.employees.models import Employee


class Leave(models.Model):
    """Request model for Saudi HRMS."""

    LEAVE_TYPE_CHOICES = [
        ('annual', _('Annual Leave')),
        ('sick', _('Sick Leave')),
        ('emergency', _('Emergency Leave')),
        ('maternity', _('Maternity Leave')),
        ('paternity', _('Paternity Leave')),
        ('hajj', _('Hajj Leave')),
        ('iternity', _('Itinerary Request')),
    ]

    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('approved', _('Approved')),
        ('rejected', _('Rejected')),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='leaves',
        verbose_name=_('Employee')
    )
    substitute = models.ForeignKey(
        Employee,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='substitute_for',
        verbose_name=_('Substitute Employee')
    )
    leave_type = models.CharField(
        max_length=20,
        choices=LEAVE_TYPE_CHOICES,
        verbose_name=_('Leave Type')
    )
    start_date = models.DateField(verbose_name=_('Start Date'), null=True, blank=True)
    end_date = models.DateField(verbose_name=_('End Date'), null=True, blank=True)
    duration = models.PositiveIntegerField(default=0, editable=False, verbose_name=_('Duration (days)'))
    reason = models.TextField(blank=True, verbose_name=_('Reason'))
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name=_('Status')
    )
    paid_leave = models.BooleanField(default=False, verbose_name=_('Paid Leave'))
    itinerary = models.BooleanField(default=False, verbose_name=_('Itinerary'))
    first_approval = models.CharField(max_length=150, blank=True, verbose_name=_('First Approval'))
    final_approval = models.ForeignKey(
        Employee,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='final_approval_leaves',
        verbose_name=_('Final Approval')
    )
    applied_on = models.DateTimeField(auto_now_add=True, verbose_name=_('Applied On'))
    approved_on = models.DateTimeField(null=True, blank=True, verbose_name=_('Approved On'))
    attachment = models.FileField(
        upload_to='leaves/attachments/',
        blank=True,
        null=True,
        verbose_name=_('Attachment')
    )

    class Meta:
        verbose_name = _('Request')
        verbose_name_plural = _('Requests')
        ordering = ['-applied_on']

    def __str__(self):
        start = self.start_date.strftime('%d/%m/%Y') if self.start_date else '-'
        end = self.end_date.strftime('%d/%m/%Y') if self.end_date else '-'
        return f"{self.employee.employee_id} - {self.get_leave_type_display()} ({start} to {end})"

    def clean(self):
        if self.end_date and self.start_date and self.end_date < self.start_date:
            raise ValidationError({'end_date': _('End date must be on or after the start date')})

    def save(self, *args, **kwargs):
        if self.employee and self.employee.department and not self.first_approval:
            self.first_approval = self.employee.department.manager

        if self.start_date and self.end_date:
            self.duration = (self.end_date - self.start_date).days + 1
        else:
            self.duration = 0
        super().save(*args, **kwargs)

    @property
    def leave_type_display_ar(self):
        return {
            'annual': 'إجازة سنوية',
            'sick': 'إجازة مرضية',
            'emergency': 'إجازة طارئة',
            'maternity': 'إجازة وضع',
            'paternity': 'إجازة أبوة',
            'hajj': 'إجازة الحج',
            'iternity': 'طلب خط سير',
        }.get(self.leave_type, self.get_leave_type_display())

    @property
    def status_display_ar(self):
        return {
            'pending': 'قيد الانتظار',
            'approved': 'معتمد',
            'rejected': 'مرفوض',
        }.get(self.status, self.get_status_display())
