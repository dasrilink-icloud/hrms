"""Vehicle models for HRMS"""
from django.db import models
from django.utils.translation import gettext_lazy as _


# Vehicle makers/manufacturers
VEHICLE_MAKERS = [
    ('toyota', _('Toyota')),
    ('honda', _('Honda')),
    ('nissan', _('Nissan')),
    ('hyundai', _('Hyundai')),
    ('kia', _('Kia')),
    ('ford', _('Ford')),
    ('chevrolet', _('Chevrolet')),
    ('mitsubishi', _('Mitsubishi')),
    ('mercedes', _('Mercedes')),
    ('other', _('Other')),
]

# Vehicle types
VEHICLE_TYPES = [
    ('sedan', _('Sedan')),
    ('suv', _('SUV')),
    ('pickup', _('Pickup')),
    ('van', _('Van')),
    ('truck', _('Truck')),
    ('bus', _('Bus')),
    ('other', _('Other')),
]


class Vehicle(models.Model):
    """Vehicle model for company fleet"""
    owner_id_number = models.CharField(max_length=20, verbose_name=_('Owner ID Number'))
    plate_number = models.CharField(max_length=20, unique=True, verbose_name=_('Plate Number'))
    sequence_number = models.CharField(max_length=20, unique=True, verbose_name=_('Sequence Number'))
    maker = models.CharField(max_length=50, choices=VEHICLE_MAKERS, verbose_name=_('Maker'))
    model = models.CharField(max_length=50, verbose_name=_('Model'))
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_TYPES, verbose_name=_('Vehicle Type'))
    color = models.CharField(max_length=30, verbose_name=_('Color'))
    insurance_expiry = models.DateField(blank=True, null=True, verbose_name=_('Insurance Expiry'))
    inspection_expiry = models.DateField(blank=True, null=True, verbose_name=_('Inspection Expiry'))
    registration_expiry = models.DateField(blank=True, null=True, verbose_name=_('Registration Expiry'))
    is_available = models.BooleanField(default=True, verbose_name=_('Available'))
    notes = models.TextField(blank=True, verbose_name=_('Notes'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _('Vehicle')
        verbose_name_plural = _('Vehicles')
        ordering = ['plate_number']
    
    def __str__(self):
        return f"{self.plate_number} - {self.maker} {self.model}"

    @property
    def assigned_employee(self):
        return self.assigned_employees.first()

    def get_status_label(self):
        if self.is_available:
            return _('Available')
        assigned = self.assigned_employee
        if assigned:
            return assigned.get_assignment_label()
        return _('Assigned')

    def get_maker_display_ar(self):
        """Get maker name in Arabic"""
        for code, name in VEHICLE_MAKERS:
            if code == self.maker:
                return name.split('/')[1].strip() if '/' in name else name
        return self.maker