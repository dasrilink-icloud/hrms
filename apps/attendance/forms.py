"""Attendance forms with consistent styling and Arabic/English support."""
# Force reload
from django import forms
from django.utils.translation import gettext_lazy as _
from django.forms import inlineformset_factory
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset
from .models import TimingSchedule, Attendance, Holiday
from apps.employees.models import Employee


class TimingScheduleForm(forms.ModelForm):
    working_days = forms.MultipleChoiceField(
        choices=TimingSchedule.WORKING_DAYS_CHOICES,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input me-2'}),
        label=_('Working Days'),
        required=True,
        help_text=_('Select one or more working days. Select all days for a 7-day schedule.')
    )
    break_time = forms.CharField(
        label=_('Break Time'),
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'readonly': True, 'disabled': True})
    )
    
    class Meta:
        model = TimingSchedule
        fields = [
            'name_en',
            'name_ar',
            'description',
            'working_days',
            'first_check_in',
            'first_check_out',
            'second_check_in',
            'second_check_out',
            'grace_period_minutes',
            'is_active',
        ]
        labels = {
            'name_en': _('Schedule Name (English)'),
            'name_ar': _('Schedule Name (Arabic)'),
            'description': _('Description'),
            'first_check_in': _('First Check In'),
            'first_check_out': _('First Check Out'),
            'second_check_in': _('Second Check In'),
            'second_check_out': _('Second Check Out'),
            'grace_period_minutes': _('Grace Period (minutes)'),
            'is_active': _('Active'),
        }
        widgets = {
            'name_en': forms.TextInput(attrs={'class': 'form-control'}),
            'name_ar': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'first_check_in': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'first_check_out': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'second_check_in': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'second_check_out': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'grace_period_minutes': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 120}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set initial value for working_days as list
        if self.instance and self.instance.pk:
            working_days_initial = [str(d) for d in self.instance.get_working_days_list()]
            self.initial['working_days'] = working_days_initial
            self.fields['working_days'].initial = working_days_initial
            break_minutes = self.instance.break_duration_minutes
            break_time_initial = self._format_break_time(break_minutes)
            self.initial['break_time'] = break_time_initial
            self.fields['break_time'].initial = break_time_initial
        else:
            default_days = ['5', '6', '0', '1', '2', '3', '4']  # Default Sat-Fri
            self.initial['working_days'] = default_days
            self.fields['working_days'].initial = default_days
            self.initial['break_time'] = "0h 0m"
            self.fields['break_time'].initial = "0h 0m"

        self.fields['break_time'].disabled = True

        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.CheckboxInput, forms.CheckboxSelectMultiple)):
                field.widget.attrs.update({'class': 'form-check-input'})
            elif isinstance(field.widget, (forms.Select, forms.SelectMultiple)):
                field.widget.attrs.update({'class': 'form-select'})
            else:
                field.widget.attrs.update({'class': 'form-control'})

    def _calculate_break_minutes(self, first_out, second_in):
        if first_out and second_in:
            from datetime import datetime, timedelta
            dummy_date = datetime.today().date()
            start = datetime.combine(dummy_date, first_out)
            end = datetime.combine(dummy_date, second_in)
            if end < start:
                end += timedelta(days=1)
            return int((end - start).total_seconds() / 60)
        return 0

    def _format_break_time(self, minutes):
        hours = minutes // 60
        mins = minutes % 60
        return f"{hours}h {mins}m"

    def clean(self):
        cleaned_data = super().clean()
        working_days = cleaned_data.get('working_days')
        if working_days:
            # Convert list to comma-separated string
            cleaned_data['working_days'] = ','.join(working_days)
        
        # Validate times
        first_in = cleaned_data.get('first_check_in')
        first_out = cleaned_data.get('first_check_out')
        second_in = cleaned_data.get('second_check_in')
        second_out = cleaned_data.get('second_check_out')
        
        if first_in and first_out and first_out <= first_in:
            self.add_error('first_check_out', _('First check out must be after first check in and before second check in.'))
        
        if second_in and second_out:
            if second_out <= second_in:
                self.add_error('second_check_out', _('Second check out must be after second check in.'))
            if first_out and second_in <= first_out:
                self.add_error('second_check_in', _('Second check in must be after first check out and before second check out.'))

        break_minutes = self._calculate_break_minutes(first_out, second_in)
        formatted_break = self._format_break_time(break_minutes)
        self.fields['break_time'].initial = formatted_break
        cleaned_data['break_time'] = formatted_break
        return cleaned_data


class AttendanceForm(forms.ModelForm):
    date = forms.DateField(
        input_formats=['%d/%m/%Y'],
        widget=forms.DateInput(format='%d/%m/%Y', attrs={
            'type': 'text',
            'class': 'form-control',
            'placeholder': 'dd/mm/yyyy'
        }),
        label=_('Date')
    )

    class Meta:
        model = Attendance
        fields = [
            'employee',
            'timing_schedule',
            'date',
            'status',
            'paid',
            'itinerary',
            'check_in_first',
            'check_out_first',
            'check_in_second',
            'check_out_second',
            'notes',
        ]
        labels = {
            'employee': _('Employee'),
            'timing_schedule': _('Timing Schedule'),
            'date': _('Date'),
            'status': _('Status'),
            'paid': _('Paid'),
            'itinerary': _('Itinerary'),
            'check_in_first': _('First Duty Check In'),
            'check_out_first': _('First Duty Check Out'),
            'check_in_second': _('Second Duty Check In'),
            'check_out_second': _('Second Duty Check Out'),
            'notes': _('Notes'),
        }
        widgets = {
            'employee': forms.Select(attrs={'class': 'form-select'}),
            'timing_schedule': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control', 'placeholder': 'dd/mm/yyyy'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'paid': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'itinerary': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'check_in_first': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'check_out_first': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'check_in_second': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'check_out_second': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 1, 'style': 'resize:none;'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['employee'].queryset = Employee.objects.filter(is_active=True)

        if 'status' in self.fields:
            self.fields['status'].disabled = True
            self.fields['status'].initial = self.instance.status or 'present'

        if 'timing_schedule' in self.fields:
            self.fields['timing_schedule'].required = False
            self.fields['timing_schedule'].disabled = True
            self.fields['timing_schedule'].widget.attrs.update({
                'class': 'form-select',
                'disabled': 'disabled',
                'style': 'background-color: #e9ecef;'
            })

        for field_name, field in self.fields.items():
            if field_name == 'timing_schedule':
                continue
            widget_type = getattr(field.widget, 'input_type', None)
            if widget_type == 'select':
                field.widget.attrs.update({'class': 'form-select'})
            elif widget_type == 'checkbox':
                field.widget.attrs.update({'class': 'form-check-input'})
            else:
                field.widget.attrs.update({'class': 'form-control'})

    def clean(self):
        cleaned_data = super().clean()
        employee = cleaned_data.get('employee')
        if employee:
            cleaned_data['timing_schedule'] = employee.timing_schedule
        else:
            cleaned_data['timing_schedule'] = None
        return cleaned_data


class AttendanceUploadForm(forms.Form):
    attendance_file = forms.FileField(
        label=_('Attendance File (.dat)'),
        help_text=_('Upload the .dat file exported from the attendance device. The file should contain lines like employee_id, timestamp, and optional raw punch flags.'),
    )

    def clean_attendance_file(self):
        file = self.cleaned_data['attendance_file']
        if not file.name.lower().endswith('.dat'):
            raise forms.ValidationError(_('File must have .dat extension'))
        return file

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from crispy_forms.helper import FormHelper
        from crispy_forms.layout import Layout, Fieldset
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_class = 'form-horizontal'
        self.helper.label_class = 'col-sm-4'
        self.helper.field_class = 'col-sm-8'
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset(
                _('Upload Attendance File'),
                'attendance_file',
            ),
        )
        self.fields['attendance_file'].widget.attrs.update({'class': 'form-control'})


class HolidayForm(forms.ModelForm):
    departments = forms.ModelMultipleChoiceField(
        queryset=None,
        widget=forms.SelectMultiple(attrs={'class': 'form-select'}),
        required=False,
        label=_('Departments'),
        help_text=_('Select departments to apply this holiday. Leave empty to apply to all.')
    )
    job_titles = forms.ModelMultipleChoiceField(
        queryset=None,
        widget=forms.SelectMultiple(attrs={'class': 'form-select'}),
        required=False,
        label=_('Job Titles'),
        help_text=_('Select job titles to apply this holiday. Leave empty to apply to all.')
    )
    employees = forms.ModelMultipleChoiceField(
        queryset=None,
        widget=forms.SelectMultiple(attrs={'class': 'form-select'}),
        required=False,
        label=_('Employees'),
        help_text=_('Select specific employees to apply this holiday. Leave empty to apply based on departments/job titles.')
    )

    class Meta:
        model = Holiday
        fields = [
            'name_en',
            'name_ar',
            'description',
            'start_date',
            'end_date',
            'departments',
            'job_titles',
            'employees',
            'is_active',
        ]
        widgets = {
            'name_en': forms.TextInput(attrs={'class': 'form-control'}),
            'name_ar': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.departments.models import Department, JobTitle
        from apps.employees.models import Employee
        self.fields['departments'].queryset = Department.objects.all()
        self.fields['job_titles'].queryset = JobTitle.objects.all()
        self.fields['employees'].queryset = Employee.objects.filter(is_active=True)

        self.fields['departments'].widget.attrs.update({'size': 8})
        self.fields['job_titles'].widget.attrs.update({'size': 8})
        self.fields['employees'].widget.attrs.update({'size': 8})

        # Crispy forms helper
        from crispy_forms.helper import FormHelper
        from crispy_forms.layout import Layout, Fieldset, Row, Column, Submit
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_class = 'form-horizontal'
        self.helper.label_class = 'col-sm-3'
        self.helper.field_class = 'col-sm-9'
        self.helper.layout = Layout(
            Fieldset(
                _('Holiday Information'),
                Row(
                    Column('name_en', css_class='col-md-6'),
                    Column('name_ar', css_class='col-md-6'),
                ),
                'description',
                Row(
                    Column('start_date', css_class='col-md-6'),
                    Column('end_date', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                _('Application Scope'),
                'departments',
                'job_titles',
                'employees',
                'is_active',
            ),
        )

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        if start_date and end_date and end_date < start_date:
            self.add_error('end_date', _('End date must be the same as or after the start date.'))
        return cleaned_data



