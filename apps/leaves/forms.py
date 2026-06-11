from django import forms
from django.db import models
from django.utils.translation import gettext_lazy as _
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, Submit

from apps.employees.models import Employee
from .models import Leave


class LeaveForm(forms.ModelForm):
    first_approval = forms.CharField(
        label=_('First Approval'),
        required=False,
        disabled=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'})
    )
    final_approval = forms.ModelChoiceField(
        label=_('Final Approval'),
        queryset=Employee.objects.none(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    paid_leave = forms.TypedChoiceField(
        label=_('Paid Leave'),
        required=False,
        choices=[('', _('Select')), ('True', _('Yes')), ('False', _('No'))],
        coerce=lambda value: value == 'True',
        empty_value=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    itinerary = forms.TypedChoiceField(
        label=_('Itinerary'),
        required=False,
        choices=[('', _('Select')), ('True', _('Yes')), ('False', _('No'))],
        coerce=lambda value: value == 'True',
        empty_value=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = Leave
        fields = [
            'employee', 'leave_type', 'substitute', 'start_date', 'end_date',
            'reason', 'status', 'paid_leave', 'itinerary',
            'first_approval', 'final_approval',
            'attachment', 'approved_on',
        ]
        widgets = {
            'start_date': forms.DateInput(format='%d/%m/%Y', attrs={
                'type': 'text',
                'class': 'form-control datepicker',
                'placeholder': 'dd/mm/yyyy',
                'autocomplete': 'off',
            }),
            'end_date': forms.DateInput(format='%d/%m/%Y', attrs={
                'type': 'text',
                'class': 'form-control datepicker',
                'placeholder': 'dd/mm/yyyy',
                'autocomplete': 'off',
            }),
            'reason': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'employee': forms.Select(attrs={'class': 'form-select'}),
            'leave_type': forms.Select(attrs={'class': 'form-select'}),
            'substitute': forms.Select(attrs={'class': 'form-select'}),
            'approved_on': forms.DateInput(format='%d/%m/%Y', attrs={
                'type': 'text',
                'class': 'form-control datepicker',
                'placeholder': 'dd/mm/yyyy',
                'autocomplete': 'off',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_class = 'form-horizontal'
        self.helper.layout = Layout(
            Row(
                Column('employee', css_class='col-md-4'),
                Column('leave_type', css_class='col-md-4'),
                Column('substitute', css_class='col-md-4'),
            ),
            Row(
                Column('start_date', css_class='col-md-6'),
                Column('end_date', css_class='col-md-6'),
            ),
            'reason',
            Row(
                Column('status', css_class='col-md-4'),
                Column('paid_leave', css_class='col-md-2'),
                Column('itinerary', css_class='col-md-2'),
            ),
            Row(
                Column('first_approval', css_class='col-md-4'),
                Column('final_approval', css_class='col-md-4'),
            ),
            Row(
                Column('approved_on', css_class='col-md-6'),
            ),
            'attachment',
            Submit('submit', _('Save')),
        )

        # Accept common input formats (dd/mm/YYYY and ISO) for date fields
        date_input_formats = ['%d/%m/%Y', '%Y-%m-%d']
        for fname in ('start_date', 'end_date', 'approved_on'):
            if fname in self.fields:
                self.fields[fname].input_formats = date_input_formats

        director_filters = (
            models.Q(job_title__name_en__icontains='director') |
            models.Q(job_title__name_en__icontains='ceo') |
            models.Q(job_title__code__icontains='director') |
            models.Q(job_title__code__icontains='ceo')
        )
        self.fields['final_approval'].queryset = Employee.objects.filter(director_filters, is_active=True)
        self.fields['final_approval'].label_from_instance = lambda obj: f"{obj.full_name} - {obj.job_title.get_name() if obj.job_title else _('No Job Title')}"
        self.fields['employee'].label_from_instance = lambda obj: f"{obj.employee_id} - {obj.full_name}"
        self.fields['substitute'].label_from_instance = lambda obj: f"{obj.employee_id} - {obj.full_name}"

        if self.instance and self.instance.pk and self.instance.first_approval:
            self.initial['first_approval'] = self.instance.first_approval
        elif not self.instance.pk:
            self.fields['status'].initial = 'pending'

        # Adjust labels and choice texts when Arabic interface is active
        from django.utils import translation
        lang = translation.get_language()
        if lang == 'ar':
            self.fields['employee'].label = 'الموظف'
            self.fields['leave_type'].label = 'نوع الطلب'
            self.fields['substitute'].label = 'الموظف البديل'
            self.fields['start_date'].label = 'تاريخ البدء'
            self.fields['end_date'].label = 'تاريخ الانتهاء'
            self.fields['reason'].label = 'السبب'
            self.fields['paid_leave'].label = 'إجازة مدفوعة'
            self.fields['itinerary'].label = 'خط السير'
            self.fields['first_approval'].label = 'الموافقة الأولى'
            self.fields['final_approval'].label = 'الموافقة النهائية'
            self.fields['status'].label = 'الحالة'
            self.fields['approved_on'].label = 'تاريخ الاستجابة'
            self.fields['attachment'].label = 'المرفق'

            # override choices with Arabic labels
            self.fields['paid_leave'].choices = [('', 'اختيار'), ('True', 'نعم'), ('False', 'لا')]
            self.fields['itinerary'].choices = [('', 'اختيار'), ('True', 'نعم'), ('False', 'لا')]

            # status choices
            self.fields['status'].choices = [
                ('pending', 'قيد الانتظار'),
                ('approved', 'معتمد'),
                ('rejected', 'مرفوض'),
            ]
            # leave type choices in Arabic
            self.fields['leave_type'].choices = [
                ('annual', 'إجازة سنوية'),
                ('sick', 'إجازة مرضية'),
                ('emergency', 'إجازة طارئة'),
                ('maternity', 'إجازة وضع'),
                ('paternity', 'إجازة أبوة'),
                ('hajj', 'إجازة الحج'),
                ('iternity', 'طلب خط سير'),
            ]

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        leave_type = cleaned_data.get('leave_type')

        # If this is an itinerary request, start/end dates are not required
        if leave_type == 'iternity':
            cleaned_data['start_date'] = None
            cleaned_data['end_date'] = None
            # ensure paid_leave is False for itinerary payment request unless explicitly set elsewhere
            cleaned_data['paid_leave'] = False
            # mark this as an itinerary request so model saves the flag
            cleaned_data['itinerary'] = True
            return cleaned_data

        # For non-itinerary requests, both dates are required and must be valid
        if not start_date:
            self.add_error('start_date', _('This field is required.'))
        if not end_date:
            self.add_error('end_date', _('This field is required.'))

        if start_date and end_date and end_date < start_date:
            self.add_error('end_date', _('End date must be on or after the start date'))

        return cleaned_data


class LeaveSearchForm(forms.Form):
    search = forms.CharField(
        label=_('Search'),
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Search by employee name, ID, or reason'),
        })
    )
    leave_type = forms.ChoiceField(
        label=_('Leave Type'),
        choices=[('', _('All'))] + list(Leave.LEAVE_TYPE_CHOICES),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    status = forms.ChoiceField(
        label=_('Status'),
        choices=[('', _('All'))] + list(Leave.STATUS_CHOICES),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
