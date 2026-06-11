"""Vehicle views"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
from .models import Vehicle
from django import forms
from django.contrib.auth.decorators import login_required, permission_required


class VehicleForm(forms.ModelForm):
    status = forms.ChoiceField(label=_('Status'), required=True)

    class Meta:
        model = Vehicle
        fields = ['owner_id_number', 'plate_number', 'sequence_number', 'maker', 'model', 'vehicle_type', 
                  'color', 'insurance_expiry', 'inspection_expiry', 'registration_expiry', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
            'insurance_expiry': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control datepicker', 'placeholder': 'dd/mm/yyyy'}),
            'inspection_expiry': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control datepicker', 'placeholder': 'dd/mm/yyyy'}),
            'registration_expiry': forms.DateInput(format='%d/%m/%Y', attrs={'type': 'text', 'class': 'form-control datepicker', 'placeholder': 'dd/mm/yyyy'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ['insurance_expiry', 'inspection_expiry', 'registration_expiry']:
            if field_name in self.fields:
                self.fields[field_name].input_formats = ['%d/%m/%Y', '%Y-%m-%d']
                self.fields[field_name].required = True
                self.fields[field_name].widget.attrs.update({'required': 'required'})
        from apps.employees.models import Employee
        employees = Employee.objects.all().order_by('first_name_en', 'last_name_en')
        choices = [('available', _('Available'))] + [
            (str(emp.pk), emp.get_assignment_label()) for emp in employees
        ]
        self.fields['status'].choices = choices
        self.fields['status'].widget.attrs.update({'class': 'form-select'})
        if self.instance and self.instance.pk:
            assigned = self.instance.assigned_employees.first()
            self.initial['status'] = str(assigned.pk) if assigned else 'available'
        else:
            self.initial['status'] = 'available'

    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        
        # Validate that assigned employee has driving license
        if status and status != 'available':
            from apps.employees.models import Employee
            try:
                employee = Employee.objects.get(pk=int(status))
                if not employee.has_driving_licence:
                    raise ValidationError(
                        {'status': _('Employee must have a driving license to be assigned a vehicle')}
                    )
            except (Employee.DoesNotExist, ValueError):
                pass
        
        return cleaned_data

    def save(self, commit=True):
        from datetime import date
        status = self.cleaned_data.pop('status', 'available')
        vehicle = super().save(commit=False)
        if commit:
            vehicle.save()
        if status == 'available':
            assigned = vehicle.assigned_employees.first() if vehicle.pk else None
            if assigned:
                assigned.vehicle = None
                assigned.has_company_vehicle = False
                assigned.vehicle_assignment_date = None
                assigned.save()
            vehicle.is_available = True
            if commit:
                vehicle.save(update_fields=['is_available'])
        else:
            from apps.employees.models import Employee
            employee = Employee.objects.filter(pk=int(status)).first()
            if employee:
                if employee.vehicle_id and employee.vehicle_id != vehicle.pk:
                    old_vehicle = employee.vehicle
                    employee.vehicle = None
                    employee.has_company_vehicle = False
                    employee.vehicle_assignment_date = None
                    employee.save()
                    if old_vehicle:
                        old_vehicle.is_available = True
                        old_vehicle.save(update_fields=['is_available'])
                assigned = vehicle.assigned_employees.first()
                if assigned and assigned.pk != employee.pk:
                    assigned.vehicle = None
                    assigned.has_company_vehicle = False
                    assigned.vehicle_assignment_date = None
                    assigned.save()
                employee.vehicle = vehicle
                employee.has_company_vehicle = True
                employee.vehicle_assignment_date = date.today()
                employee.save()
            vehicle.is_available = False if employee else True
            if commit:
                vehicle.save(update_fields=['is_available'])
        return vehicle


@login_required(login_url='accounts:login')
@permission_required(
    'vehicles.view_vehicle',
    raise_exception=True
)
def vehicle_list(request):
    """List all vehicles"""
    from django.db.models import Prefetch
    from apps.employees.models import Employee
    
    # Prefetch related employees to avoid N+1 queries
    employee_prefetch = Prefetch('assigned_employees', Employee.objects.all())
    vehicles = Vehicle.objects.prefetch_related(employee_prefetch).order_by('id')
    paginator = Paginator(vehicles, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'vehicles': page_obj,
        'title': _('Vehicles'),
    }
    return render(request, 'vehicles/vehicle_list.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'vehicles.add_vehicle',
    raise_exception=True
)
def vehicle_create(request):
    """Create new vehicle"""
    if request.method == 'POST':
        form = VehicleForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, _('Vehicle created successfully'))
            return redirect('vehicles:vehicle_list')
    else:
        form = VehicleForm()
    
    context = {'form': form, 'title': _('Add Vehicle')}
    return render(request, 'vehicles/vehicle_form.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'vehicles.change_vehicle',
    raise_exception=True
)
def vehicle_edit(request, pk):
    """Edit vehicle"""
    vehicle = get_object_or_404(Vehicle, pk=pk)
    
    if request.method == 'POST':
        form = VehicleForm(request.POST, instance=vehicle)
        if form.is_valid():
            form.save()
            messages.success(request, _('Vehicle updated successfully'))
            return redirect('vehicles:vehicle_list')
    else:
        form = VehicleForm(instance=vehicle)
    
    context = {'form': form, 'vehicle': vehicle, 'title': _('Edit Vehicle')}
    return render(request, 'vehicles/vehicle_form.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'vehicles.delete_vehicle',
    raise_exception=True
)
def vehicle_delete(request, pk):
    """Delete vehicle"""
    vehicle = get_object_or_404(Vehicle, pk=pk)
    
    if request.method == 'POST':
        vehicle.delete()
        messages.success(request, _('Vehicle deleted successfully'))
        return redirect('vehicles:vehicle_list')
    
    context = {'vehicle': vehicle, 'title': _('Delete Vehicle')}
    return render(request, 'vehicles/vehicle_confirm_delete.html', context)