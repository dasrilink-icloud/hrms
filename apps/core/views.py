"""Core views for HRMS"""
from datetime import date, timedelta
from urllib.parse import urlparse, urlunparse

from django.shortcuts import render, redirect
from django.utils import translation
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.db import models
from django.contrib.auth.decorators import (
    login_required,
    permission_required
)

from apps.employees.models import Employee
from apps.departments.models import Department
from apps.vehicles.models import Vehicle


def set_language(request, lang_code):
    """Set language and redirect back"""
    if lang_code in [code for code, name in settings.LANGUAGES]:
        translation.activate(lang_code)
        request.session['django_language'] = lang_code

    next_url = request.POST.get('next') or request.GET.get('next') or '/'
    parsed = urlparse(next_url)
    path = parsed.path or '/'
    supported_codes = [code for code, _ in settings.LANGUAGES]

    path_parts = path.split('/')
    if len(path_parts) > 1 and path_parts[1] in supported_codes:
        path_parts[1] = lang_code
        new_path = '/'.join(path_parts)
    else:
        if path == '/':
            new_path = f'/{lang_code}/'
        else:
            new_path = f'/{lang_code}{path if path.startswith('/') else '/' + path}'

    redirect_url = urlunparse(parsed._replace(path=new_path))
    return redirect(redirect_url)


@login_required(login_url='accounts:login')
def dashboard(request):
    """Main dashboard view"""
    today = date.today()
    soon_threshold = today + timedelta(days=30)
    contract_threshold = today + timedelta(days=70)
    expiry_fields = [
        ('iqamah_expiry', _('Iqamah Expiry')),
        ('medical_insurance_expiry', _('Medical Insurance Expiry')),
        ('driving_licence_expiry', _('Driving Licence Expiry')),
    ]

    expiring_contracts = []
    contracts_with_expiry = Employee.objects.select_related('department').filter(
        contract_end_date__lte=contract_threshold
    )
    for employee in contracts_with_expiry:
        contract_date = employee.contract_end_date
        if contract_date:
            days_left = (contract_date - today).days
            expiring_contracts.append({
                'employee': employee,
                'expiry_date': contract_date,
                'days_left': days_left,
                'elapsed_days': abs(days_left),
                'is_expiring_soon': contract_date <= contract_threshold,
            })

    employees_with_expiry = Employee.objects.select_related('department').filter(
        models.Q(iqamah_expiry__lte=soon_threshold) |
        models.Q(medical_insurance_expiry__lte=soon_threshold) |
        models.Q(driving_licence_expiry__lte=soon_threshold)
    )

    expiring_employee_documents = []
    expiring_vehicle_documents = []

    for employee in employees_with_expiry:
        for field_name, label in expiry_fields:
            expiry_date = getattr(employee, field_name)
            if expiry_date and expiry_date <= soon_threshold:
                days_left = (expiry_date - today).days
                expiring_employee_documents.append({
                    'employee': employee,
                    'document_type': label,
                    'expiry_date': expiry_date,
                    'days_left': days_left,
                    'elapsed_days': abs(days_left),
                    'is_expiring_soon': expiry_date <= soon_threshold,
                })

    vehicle_expiry_fields = [
        ('insurance_expiry', _('Insurance Expiry')),
        ('inspection_expiry', _('Inspection Expiry')),
        ('registration_expiry', _('Registration Expiry')),
    ]

    vehicles_with_expiry = Vehicle.objects.filter(
        models.Q(insurance_expiry__lte=soon_threshold) |
        models.Q(inspection_expiry__lte=soon_threshold) |
        models.Q(registration_expiry__lte=soon_threshold)
    )

    for vehicle in vehicles_with_expiry:
        for field_name, label in vehicle_expiry_fields:
            expiry_date = getattr(vehicle, field_name)
            if expiry_date and expiry_date <= soon_threshold:
                days_left = (expiry_date - today).days
                expiring_vehicle_documents.append({
                    'vehicle': vehicle,
                    'document_type': label,
                    'expiry_date': expiry_date,
                    'days_left': days_left,
                    'elapsed_days': abs(days_left),
                    'is_expiring_soon': expiry_date <= soon_threshold,
                })

    expiring_employee_documents = sorted(expiring_employee_documents, key=lambda item: item['expiry_date'])[:4]
    expiring_vehicle_documents = sorted(expiring_vehicle_documents, key=lambda item: item['expiry_date'])[:4]

    recent_employees = Employee.objects.select_related('department').order_by('-id')[:5]

    expiring_contracts = sorted(expiring_contracts, key=lambda item: item['expiry_date'])[:4]
    context = {
        'title': _('Dashboard'),
        'total_employees': Employee.objects.count(),
        'saudi_employees': Employee.objects.filter(nationality='saudi').count(),
        'non_saudi_employees': Employee.objects.filter(nationality='non_saudi').count(),
        'total_vehicles': Vehicle.objects.count(),
        'recent_employees': recent_employees,
        'expiring_employee_documents': expiring_employee_documents,
        'expiring_vehicle_documents': expiring_vehicle_documents,
        'expiring_contracts': expiring_contracts,
    }
    return render(request, 'core/dashboard.html', context)


def home(request):
    """Home page redirect to login or dashboard"""
    if not request.user.is_authenticated:
        return redirect('accounts:login')
    return redirect('core:dashboard')


def permission_denied_view(request, exception=None):
    """Custom 403 permission denied handler."""
    return render(request, 'errors/403.html', status=403)


@login_required(login_url='accounts:login')
def expiring_employee_documents(request):
    """View all expiring employee documents"""
    today = date.today()
    soon_threshold = today + timedelta(days=30)
    expiring_documents = []

    expiry_fields = [
        ('iqamah_expiry', _('Iqamah Expiry')),
        ('medical_insurance_expiry', _('Medical Insurance Expiry')),
        ('driving_licence_expiry', _('Driving Licence Expiry')),
    ]

    employees_with_expiry = Employee.objects.select_related('department').filter(
        models.Q(iqamah_expiry__lte=soon_threshold) |
        models.Q(medical_insurance_expiry__lte=soon_threshold) |
        models.Q(driving_licence_expiry__lte=soon_threshold)
    )

    for employee in employees_with_expiry:
        for field_name, label in expiry_fields:
            expiry_date = getattr(employee, field_name)
            if expiry_date and expiry_date <= soon_threshold:
                days_left = (expiry_date - today).days
                expiring_documents.append({
                    'employee': employee,
                    'document_type': label,
                    'expiry_date': expiry_date,
                    'days_left': days_left,
                    'elapsed_days': abs(days_left),
                    'is_expiring_soon': expiry_date <= soon_threshold,
                })

    expiring_documents = sorted(expiring_documents, key=lambda item: item['expiry_date'])

    context = {
        'title': _('Expiring Employee Documents'),
        'expiring_documents': expiring_documents,
    }
    return render(request, 'core/expiring_employee_documents.html', context)

@login_required(login_url='accounts:login')
def expiring_employee_contracts(request):
    """View all expiring employee contracts"""
    today = date.today()
    contract_threshold = today + timedelta(days=70)
    expiring_documents = []

    employees = Employee.objects.select_related('department').filter(
        contract_end_date__lte=contract_threshold
    )

    for employee in employees:
        expiry_date = employee.contract_end_date
        if expiry_date and expiry_date <= contract_threshold:
            days_left = (expiry_date - today).days
            expiring_documents.append({
                'employee': employee,
                'document_type': _('Contract Date'),
                'expiry_date': expiry_date,
                'days_left': days_left,
                'elapsed_days': abs(days_left),
                'is_expiring_soon': expiry_date <= contract_threshold,
            })

    expiring_documents = sorted(expiring_documents, key=lambda item: item['expiry_date'])

    context = {
        'title': _('Expiring Employee Contracts'),
        'expiring_documents': expiring_documents,
    }
    return render(request, 'core/expiring_employee_contracts.html', context)

@login_required(login_url='accounts:login')
def expiring_vehicle_documents(request):
    """View all expiring vehicle documents"""
    today = date.today()
    soon_threshold = today + timedelta(days=30)
    expiring_documents = []

    vehicle_expiry_fields = [
        ('insurance_expiry', _('Insurance Expiry')),
        ('inspection_expiry', _('Inspection Expiry')),
        ('registration_expiry', _('Registration Expiry')),
    ]

    vehicles_with_expiry = Vehicle.objects.filter(
        models.Q(insurance_expiry__lte=soon_threshold) |
        models.Q(inspection_expiry__lte=soon_threshold) |
        models.Q(registration_expiry__lte=soon_threshold)
    )

    for vehicle in vehicles_with_expiry:
        for field_name, label in vehicle_expiry_fields:
            expiry_date = getattr(vehicle, field_name)
            if expiry_date and expiry_date <= soon_threshold:
                days_left = (expiry_date - today).days
                expiring_documents.append({
                    'vehicle': vehicle,
                    'document_type': label,
                    'expiry_date': expiry_date,
                    'days_left': days_left,
                    'elapsed_days': abs(days_left),
                    'is_expiring_soon': expiry_date <= soon_threshold,
                })

    expiring_documents = sorted(expiring_documents, key=lambda item: item['expiry_date'])

    context = {
        'title': _('Expiring Vehicle Documents'),
        'expiring_documents': expiring_documents,
    }
    return render(request, 'core/expiring_vehicle_documents.html', context)