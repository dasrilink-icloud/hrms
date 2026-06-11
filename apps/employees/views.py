"""Employee views"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.db import models
from .models import Employee
from .forms import EmployeeForm, EmployeeSearchForm
from apps.departments.models import Department, JobTitle
from apps.vehicles.models import Vehicle
from apps.attendance.models import TimingSchedule
from django.contrib.auth.decorators import login_required, permission_required

@login_required(login_url='accounts:login')
@permission_required('employees.view_employee', raise_exception=True)
def employee_list(request):
    """List all employees with search and filter"""
    employees = Employee.objects.select_related('department', 'job_title', 'vehicle').order_by('first_name_en', 'last_name_en')
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        employees = employees.filter(
            models.Q(employee_id__icontains=search_query) |
            models.Q(first_name_en__icontains=search_query) |
            models.Q(last_name_en__icontains=search_query) |
            models.Q(first_name_ar__icontains=search_query) |
            models.Q(last_name_ar__icontains=search_query) |
            models.Q(email__icontains=search_query) |
            models.Q(contact_number__icontains=search_query) |
            models.Q(national_id__icontains=search_query) |
            models.Q(iqamah_number__icontains=search_query)
        )
    
    # Filters
    nationality = request.GET.get('nationality')
    if nationality:
        employees = employees.filter(nationality=nationality)
    
    department_id = request.GET.get('department')
    if department_id:
        employees = employees.filter(department_id=department_id)
    
    is_active = request.GET.get('is_active')
    if is_active:
        employees = employees.filter(is_active=is_active == 'true')
    
    # Pagination
    paginator = Paginator(employees, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_form': EmployeeSearchForm(),
        'title': _('Employees') if request.LANGUAGE_CODE != 'ar' else _('الموظفون'),
    }
    return render(request, 'employees/employee_list.html', context)

@login_required(login_url='accounts:login')
@permission_required('employees.add_employee', raise_exception=True)
def employee_create(request):
    """Create new employee"""
    if request.method == 'POST':
        form = EmployeeForm(request.POST, request.FILES)
        if form.is_valid():
            # Validate vehicle assignment requires driving license
            if form.cleaned_data.get('vehicle') and not form.cleaned_data.get('has_driving_licence'):
                form.add_error('vehicle', _('Employee must have a driving license to be assigned a vehicle'))
                context = {
                    'form': form,
                    'title': _('Add Employee') if request.LANGUAGE_CODE != 'ar' else _('إضافة موظف'),
                    'departments': Department.objects.filter(is_active=True),
                    'job_titles': JobTitle.objects.filter(is_active=True),
                    'vehicles': Vehicle.objects.filter(is_available=True),
                }
                return render(request, 'employees/employee_form.html', context)
            
            try:
                employee = form.save(commit=False)
                # Set vehicle assignment date if vehicle is assigned
                if employee.vehicle and employee.has_company_vehicle:
                    from datetime import date
                    if not employee.vehicle_assignment_date:
                        employee.vehicle_assignment_date = date.today()
                employee.save()
            except ValidationError as e:
                for field, errors in e.message_dict.items():
                    form.add_error(field, errors)
                context = {
                    'form': form,
                    'title': _('Add Employee') if request.LANGUAGE_CODE != 'ar' else _('إضافة موظف'),
                    'departments': Department.objects.filter(is_active=True),
                    'job_titles': JobTitle.objects.filter(is_active=True),
                    'vehicles': Vehicle.objects.filter(is_available=True),
                }
                return render(request, 'employees/employee_form.html', context)
            
            messages.success(request, _('Employee created successfully') if request.LANGUAGE_CODE != 'ar' else _('تم إنشاء الموظف بنجاح'))
            return redirect('employees:employee_detail', pk=employee.pk)
    else:
        form = EmployeeForm()
    
    context = {
        'form': form,
        'title': _('Add Employee') if request.LANGUAGE_CODE != 'ar' else _('إضافة موظف'),
        'departments': Department.objects.filter(is_active=True),
        'job_titles': JobTitle.objects.filter(is_active=True),
        'vehicles': Vehicle.objects.filter(is_available=True),
        'timing_schedules': TimingSchedule.objects.filter(is_active=True),
    }
    return render(request, 'employees/employee_form.html', context)

@login_required(login_url='accounts:login')
@permission_required(
    'employees.view_employee',
    raise_exception=True
)
def employee_detail(request, pk):
    """View employee details"""
    employee = get_object_or_404(Employee.objects.select_related('department', 'job_title', 'vehicle', 'timing_schedule'), pk=pk)
    
    context = {
        'employee': employee,
        'title': employee.full_name,
    }
    return render(request, 'employees/employee_detail.html', context)

@login_required(login_url='accounts:login')
@permission_required('employees.change_employee', raise_exception=True)
def employee_edit(request, pk):
    """Edit employee"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        form = EmployeeForm(request.POST, request.FILES, instance=employee)
        if form.is_valid():
            # Validate vehicle assignment requires driving license
            if form.cleaned_data.get('vehicle') and not form.cleaned_data.get('has_driving_licence'):
                form.add_error('vehicle', _('Employee must have a driving license to be assigned a vehicle'))
                vehicles = Vehicle.objects.filter(models.Q(is_available=True) | models.Q(pk=employee.vehicle_id))
                context = {
                    'form': form,
                    'employee': employee,
                    'title': _('Edit Employee') if request.LANGUAGE_CODE != 'ar' else _('تعديل الموظف'),
                    'departments': Department.objects.filter(is_active=True),
                    'job_titles': JobTitle.objects.filter(is_active=True),
                    'vehicles': vehicles,
                    'timing_schedules': TimingSchedule.objects.filter(is_active=True),
                }
                return render(request, 'employees/employee_form.html', context)
            
            try:
                employee = form.save(commit=False)
                # Handle vehicle assignment date
                new_vehicle = form.cleaned_data.get('vehicle')
                if new_vehicle and employee.has_company_vehicle:
                    # If vehicle changed or no assignment date, set it to today
                    if not employee.vehicle_assignment_date or employee.vehicle_id != new_vehicle.pk:
                        from datetime import date
                        employee.vehicle_assignment_date = date.today()
                elif not new_vehicle or not employee.has_company_vehicle:
                    # Clear assignment date if vehicle is unassigned
                    employee.vehicle_assignment_date = None
                employee.save()
            except ValidationError as e:
                for field, errors in e.message_dict.items():
                    form.add_error(field, errors)
                vehicles = Vehicle.objects.filter(models.Q(is_available=True) | models.Q(pk=employee.vehicle_id))
                context = {
                    'form': form,
                    'employee': employee,
                    'title': _('Edit Employee') if request.LANGUAGE_CODE != 'ar' else _('تعديل الموظف'),
                    'departments': Department.objects.filter(is_active=True),
                    'job_titles': JobTitle.objects.filter(is_active=True),
                    'vehicles': vehicles,
                    'timing_schedules': TimingSchedule.objects.filter(is_active=True),
                }
                return render(request, 'employees/employee_form.html', context)
            
            messages.success(request, _('Employee updated successfully') if request.LANGUAGE_CODE != 'ar' else _('تم تحديث الموظف بنجاح'))
            return redirect('employees:employee_detail', pk=employee.pk)
    else:
        form = EmployeeForm(instance=employee)
    
    vehicles = Vehicle.objects.filter(models.Q(is_available=True) | models.Q(pk=employee.vehicle_id))
    context = {
        'form': form,
        'employee': employee,
        'title': _('Edit Employee') if request.LANGUAGE_CODE != 'ar' else _('تعديل الموظف'),
        'departments': Department.objects.filter(is_active=True),
        'job_titles': JobTitle.objects.filter(is_active=True),
        'vehicles': vehicles,
        'timing_schedules': TimingSchedule.objects.filter(is_active=True),
    }
    return render(request, 'employees/employee_form.html', context)

@login_required(login_url='accounts:login')
@permission_required('employees.delete_employee', raise_exception=True)
def employee_delete(request, pk):
    """Delete employee"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        employee.delete()
        messages.success(request, _('Employee deleted successfully') if request.LANGUAGE_CODE != 'ar' else _('تم حذف الموظف بنجاح'))
        return redirect('employees:employee_list')
    
    context = {
        'employee': employee,
        'title': _('Delete Employee') if request.LANGUAGE_CODE != 'ar' else _('حذف الموظف'),
    }
    return render(request, 'employees/employee_confirm_delete.html', context)


# API for dynamic fields
def get_job_titles(request):
    """Get job titles for a department"""
    department_id = request.GET.get('department_id')
    if department_id:
        job_titles = JobTitle.objects.filter(department_id=department_id, is_active=True)
    else:
        job_titles = JobTitle.objects.filter(is_active=True)
    
    data = [{'id': jt.id, 'name_en': jt.name_en, 'name_ar': jt.name_ar} for jt in job_titles]
    return JsonResponse(data, safe=False)


def get_vehicles(request):
    """Get available vehicles"""
    vehicles = Vehicle.objects.filter(is_available=True)
    data = [{'id': v.id, 'vehicle_number': v.vehicle_number, 'maker': v.get_maker_display()} for v in vehicles]
    return JsonResponse(data, safe=False)


def check_driving_license(request, pk):
    """Check if employee has driving license"""
    employee = get_object_or_404(Employee, pk=pk)
    return JsonResponse({'has_driving_licence': employee.has_driving_licence})