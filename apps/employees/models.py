"""Employee models for HRMS"""
from datetime import date

from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from apps.departments.models import Department, JobTitle
from apps.vehicles.models import Vehicle
from django.conf import settings



# Country list for non-Saudi employees
COUNTRIES = [
    
    ('BD', _('Bangladesh')),
    ('EG', _('Egypt')),
    ('IN', _('India')),
    ('JO', _('Jordan')),
    ('PK', _('Pakistan')),
    ('PH', _('Philippines')),
    ('LK', _('Sri Lanka')),
    ('SU', _('Sudan')),
    ('YE', _('Yemen')),
    ('OTHER', _('Other')),
]

# Nationality choices
NATIONALITY_CHOICES = [
    ('saudi', _('Saudi')),
    ('non_saudi', _('Non-Saudi')),
]

# Driving licence types in Saudi Arabia
DRIVING_LICENCE_TYPES = [
    ('private', _('Private')),
    ('heavytraffic', _('Heavy Traffic')),
]

GENDER_CHOICES = [
    ('male', _('Male')),
    ('female', _('Female')),
]


class Employee(models.Model):
    """Employee model with all Saudi-specific fields"""
    
    # Personal Information
    employee_id = models.CharField(max_length=50, unique=True)
    employee_photo = models.ImageField(upload_to='employees/photos/', blank=True, null=True)
    
    # Name fields - Arabic and English
    first_name_en = models.CharField(max_length=100, verbose_name=_('First Name (English)'))
    first_name_ar = models.CharField(max_length=100, verbose_name=_('First Name (Arabic)'))
    last_name_en = models.CharField(max_length=100, verbose_name=_('Last Name (English)'))
    last_name_ar = models.CharField(max_length=100, verbose_name=_('Last Name (Arabic)'))
    
    # Contact Information
    email = models.EmailField(verbose_name=_('Email'))
    contact_number = models.CharField(max_length=20, verbose_name=_('Contact Number'))
    relative_contact_number = models.CharField(max_length=20, blank=True, verbose_name=_('Relative Contact Number'))
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True, verbose_name=_('Gender'))
    date_of_birth = models.DateField(blank=True, null=True, verbose_name=_('Date of Birth'))
    iban = models.CharField(max_length=34, blank=True, verbose_name=_('IBAN'))
    
    # Nationality and ID
    nationality = models.CharField(max_length=20, choices=NATIONALITY_CHOICES, verbose_name=_('Nationality'))
    country = models.CharField(max_length=7, choices=COUNTRIES, blank=True, verbose_name=_('Country'))
    
    # Saudi ID (for Saudi nationals)
    national_id = models.CharField(max_length=10, blank=True, verbose_name=_('National ID'))
    
    # Iqamah (for non-Saudi)
    iqamah_number = models.CharField(max_length=12, blank=True, verbose_name=_('Iqamah Number'))
    iqamah_expiry = models.DateField(blank=True, null=True, verbose_name=_('Iqamah Expiry'))
    
    # Medical Insurance
    has_medical_insurance = models.BooleanField(default=False, verbose_name=_('Has Medical Insurance'))
    medical_insurance_number = models.CharField(max_length=50, blank=True, verbose_name=_('Medical Insurance Number'))
    medical_insurance_expiry = models.DateField(blank=True, null=True, verbose_name=_('Medical Insurance Expiry'))
    
    # Driving Licence
    has_driving_licence = models.BooleanField(default=False, verbose_name=_('Has Driving Licence'))
    driving_licence_type = models.CharField(max_length=20, choices=DRIVING_LICENCE_TYPES, blank=True, verbose_name=_('Driving Licence Type'))
    driving_licence_expiry = models.DateField(blank=True, null=True, verbose_name=_('Driving Licence Expiry'))
    
    # Job Description
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='employees', verbose_name=_('Department'))
    job_title = models.ForeignKey(JobTitle, on_delete=models.SET_NULL, null=True, blank=True, related_name='employees', verbose_name=_('Job Title'))
    timing_schedule = models.ForeignKey(
    'attendance.TimingSchedule',
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name='employees',
    verbose_name=_('Timing Schedule')
    )

    joining_date = models.DateField(verbose_name=_('Joining Date'))
    contract_end_date = models.DateField(blank=True, null=True, verbose_name=_('Contract Date'))
    
    # Benefits and Salary
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)], verbose_name=_('Basic Salary'))
    house_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)], verbose_name=_('House Allowance'))
    transport_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)], verbose_name=_('Transport Allowance'))
    other_allowances = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)], verbose_name=_('Other Allowances'))
    total_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0, editable=False, verbose_name=_('Total Salary'))
    
    # Vehicle
    has_company_vehicle = models.BooleanField(default=False, verbose_name='Has Company Vehicle / لديه مركبة الشركة')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_employees', verbose_name='Company Vehicle / مركبة الشركة')
    vehicle_assignment_date = models.DateField(null=True, blank=True, verbose_name=_('Vehicle Assignment Date'))
    
    # Status
    is_active = models.BooleanField(default=True, verbose_name='Active / نشط')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Employee')
        verbose_name_plural = _('Employees')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.employee_id} - {self.first_name_en} {self.last_name_en}"
    
    def clean(self):
        """Validate employee data"""
        if self.vehicle and not self.has_driving_licence:
            raise ValidationError({'vehicle': _('Employee must have a driving license to be assigned a vehicle')})

    
    def save(self, *args, **kwargs):
        # Preserve previous vehicle assignment so we can update availability
        previous_vehicle = None
        if self.pk:
            previous = Employee.objects.filter(pk=self.pk).first()
            if previous:
                previous_vehicle = previous.vehicle

        # Auto-generate employee ID if not provided
        if not self.employee_id:
            last_employee = Employee.objects.order_by('-id').first()
            if last_employee and last_employee.employee_id:
                try:
                    last_num = int(last_employee.employee_id.replace('EMP', ''))
                    self.employee_id = f"EMP{str(last_num + 1).zfill(5)}"
                except:
                    self.employee_id = "EMP00001"
            else:
                self.employee_id = "EMP00001"
        
        # If has_company_vehicle is unchecked, clear the vehicle
        if not self.has_company_vehicle:
            self.vehicle = None
        else:
            # Ensure vehicle assignment implies company vehicle ownership
            self.has_company_vehicle = bool(self.vehicle)

        # Calculate total salary
        self.total_salary = self.basic_salary + self.house_allowance + self.transport_allowance + self.other_allowances
        
        super().save(*args, **kwargs)

        # Release previous vehicle if assignment changed
        if previous_vehicle and previous_vehicle != self.vehicle:
            previous_vehicle.is_available = True
            previous_vehicle.save(update_fields=['is_available'])

        # Mark current vehicle as assigned
        if self.vehicle:
            if self.vehicle.is_available:
                self.vehicle.is_available = False
                self.vehicle.save(update_fields=['is_available'])
            elif previous_vehicle != self.vehicle:
                self.vehicle.is_available = False
                self.vehicle.save(update_fields=['is_available'])
    
    def get_full_name_en(self):
        """Get full name in English"""
        return f"{self.first_name_en} {self.last_name_en}"

    def get_assignment_label(self):
        """Get descriptive assignment label for vehicles"""
        dept_name = self.department.get_name() if self.department else _('No Department')
        job_title_name = self.job_title.get_name() if self.job_title else _('No Job Title')
        return f"{self.full_name} - {dept_name} - {job_title_name}"

    def get_full_name_ar(self):
        """Get full name in Arabic"""
        return f"{self.first_name_ar} {self.last_name_ar}"

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = date.today()
        years = today.year - self.date_of_birth.year
        if (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day):
            years -= 1
        return years
    
    @property
    def is_saudi(self):
        return self.nationality == 'saudi'
    
    @property
    def full_name(self):
        """Get name based on current language"""
        from django.utils import translation
        lang = translation.get_language()
        if lang == 'ar':
            return self.get_full_name_ar()
        return self.get_full_name_en()