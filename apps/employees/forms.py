"""Employee forms with Arabic/English support"""
from django import forms
from django.utils.translation import gettext_lazy as _
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, Row, Column, Div, Field, Submit, HTML, Button
from crispy_forms.bootstrap import FormActions, AppendedText
from .models import Employee, COUNTRIES, NATIONALITY_CHOICES, DRIVING_LICENCE_TYPES, GENDER_CHOICES


class EmployeeForm(forms.ModelForm):
    """Employee form with all required fields"""
    
    @staticmethod
    def _normalize_decimal_value(value):
        if not isinstance(value, str):
            return value
        translation_table = str.maketrans(
            '٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬',
            '01234567890123456789.,'
        )
        normalized = value.translate(translation_table)
        normalized = normalized.replace(',', '').strip()
        return normalized

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.is_bound:
            data = self.data.copy()
            for field_name in ['basic_salary', 'house_allowance', 'transport_allowance', 'other_allowances']:
                raw_value = data.get(field_name)
                if raw_value:
                    data[field_name] = self._normalize_decimal_value(raw_value)
            self.data = data
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_enctype = 'multipart/form-data'
        self.helper.form_class = 'form-horizontal'
        self.helper.label_class = 'col-sm-4'
        self.helper.field_class = 'col-sm-8'
        
        # Add date input class and prevent decimal localization for number inputs
        for field_name, field in self.fields.items():
            if isinstance(field, forms.DateField):
                field.widget.attrs.update({
                    'class': 'form-control datepicker',
                    'placeholder': 'dd/mm/yyyy',
                    'type': 'text',
                    'autocomplete': 'off',
                })
                field.input_formats = ['%d/%m/%Y', '%Y-%m-%d']
            elif isinstance(field, forms.DecimalField):
                field.localize = False
                field.widget.attrs.update({
                    'class': 'form-control',
                    'step': '1',
                    'inputmode': 'numeric',
                    'style': 'text-align: right;'
                })
            elif field.widget.input_type == 'select':
                field.widget.attrs.update({'class': 'form-select'})
            else:
                field.widget.attrs.update({'class': 'form-control'})
        
        # Make certain fields not required initially
        self.fields['country'].required = False
        self.fields['national_id'].required = False
        self.fields['iqamah_number'].required = False
        self.fields['iqamah_expiry'].required = False
        self.fields['driving_licence_type'].required = False
        self.fields['driving_licence_expiry'].required = False
        self.fields['vehicle'].required = False
        self.fields['vehicle_assignment_date'].required = False
        self.fields['gender'].required = True
        self.fields['date_of_birth'].required = True
        self.fields['joining_date'].required = True
        self.fields['contract_end_date'].required = True
        self.fields['iban'].required = True

        # Auto-enable vehicle fields when a vehicle is already assigned
        if self.instance and self.instance.pk and self.instance.vehicle and not self.is_bound:
            self.initial.setdefault('has_company_vehicle', True)
            self.initial.setdefault('vehicle', self.instance.vehicle.pk)
    
    class Meta:
        model = Employee
        fields = [
            # Personal Information
            'employee_photo', 'employee_id', 'first_name_en', 'first_name_ar',
            'last_name_en', 'last_name_ar',
            # Contact
            'email', 'contact_number', 'relative_contact_number',
            # Nationality
            'nationality', 'country',
            # Saudi ID
            'national_id',
            # Iqamah
            'iqamah_number', 'iqamah_expiry',
            # Medical Insurance
            'has_medical_insurance', 'medical_insurance_number', 'medical_insurance_expiry',
            # Personal Data
            'gender', 'date_of_birth', 'iban',
            # Driving Licence
            'has_driving_licence', 'driving_licence_type', 'driving_licence_expiry',
            # Job
            'department', 'job_title', 'timing_schedule', 'joining_date', 'contract_end_date',
            # Salary
            'basic_salary', 'house_allowance', 'transport_allowance', 'other_allowances',
            # Vehicle
            'has_company_vehicle', 'vehicle', 'vehicle_assignment_date',
            # Status
            'is_active',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control datepicker', 'placeholder': 'dd/mm/yyyy'}),
            'joining_date': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control datepicker', 'placeholder': 'dd/mm/yyyy'}),
            'iqamah_expiry': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control datepicker', 'placeholder': 'dd/mm/yyyy'}),
            'medical_insurance_expiry': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control datepicker', 'placeholder': 'dd/mm/yyyy'}),
            'driving_licence_expiry': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control datepicker', 'placeholder': 'dd/mm/yyyy'}),
            'vehicle_assignment_date': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control datepicker', 'placeholder': 'dd/mm/yyyy'}),
            'contract_end_date': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control datepicker', 'placeholder': 'dd/mm/yyyy'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        nationality = cleaned_data.get('nationality')
        
        # If Saudi, require national ID
        if nationality == 'saudi':
            if not cleaned_data.get('national_id'):
                self.add_error('national_id', _('National ID is required for Saudi nationals'))
        
        # If Non-Saudi, require country and iqamah
        if nationality == 'non_saudi':
            if not cleaned_data.get('country'):
                self.add_error('country', _('Country is required for non-Saudi employees'))
            if not cleaned_data.get('iqamah_number'):
                self.add_error('iqamah_number', _('Iqamah number is required for non-Saudi employees'))
            if not cleaned_data.get('iqamah_expiry'):
                self.add_error('iqamah_expiry', _('Iqamah expiry is required'))
        
        # If has driving licence, require type and expiry
        if cleaned_data.get('has_driving_licence'):
            if not cleaned_data.get('driving_licence_type'):
                self.add_error('driving_licence_type', _('Driving licence type is required'))
            if not cleaned_data.get('driving_licence_expiry'):
                self.add_error('driving_licence_expiry', _('Driving licence expiry is required'))
        
        # If vehicle was selected, ensure the company vehicle checkbox is enabled
        if cleaned_data.get('vehicle'):
            cleaned_data['has_company_vehicle'] = True

        # If has company vehicle, require vehicle selection
        if cleaned_data.get('has_company_vehicle'):
            if not cleaned_data.get('vehicle'):
                self.add_error('vehicle', _('Vehicle selection is required'))

        # Require gender and date of birth for every employee
        if not cleaned_data.get('gender'):
            self.add_error('gender', _('Gender is required  الجنس مطلوب'))
        if not cleaned_data.get('date_of_birth'):
            self.add_error('date_of_birth', _('Date of birth is required'))
        if not cleaned_data.get('contract_end_date'):
            self.add_error('contract_end_date', _('Contract date is required'))
        if not cleaned_data.get('iban'):
            self.add_error('iban', _('IBAN is required for salary transfer'))
        
        return cleaned_data


class EmployeeSearchForm(forms.Form):
    """Search form for employees"""
    search = forms.CharField(
        label=_('Search'),
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Search by name, ID, email or phone')
        })
    )
    nationality = forms.ChoiceField(
        label=_('Nationality'),
        choices=[('', _('All'))] + list(NATIONALITY_CHOICES),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    department = forms.ModelChoiceField(
        label=_('Department'),
        queryset=None,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    is_active = forms.ChoiceField(
        label=_('Status'),
        choices=[('', _('All')), ('true', _('Active')), ('false', _('Inactive'))],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    def __init__(self, *args, **kwargs):
        from apps.departments.models import Department
        super().__init__(*args, **kwargs)
        self.fields['department'].queryset = Department.objects.filter(is_active=True)