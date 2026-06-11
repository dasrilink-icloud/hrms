"""Salary views"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.utils import translation
from django.core.paginator import Paginator
from django import forms
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.db.models import Sum
from datetime import datetime, date
import calendar
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
import csv
from .models import Salary
from .services import get_active_salary_cycle, get_salary_cycle_period, get_salary_cycle_period_for_date
from apps.employees.models import Employee
from apps.departments.models import Department
from apps.attendance.attendance import generate_attendance_summary
from django.contrib.auth.decorators import login_required, permission_required


ARABIC_MONTH_NAMES = [
    '', 'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
    'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
]


def get_month_options(lang=None):
    current_lang = lang or translation.get_language() or ''
    month_names = ARABIC_MONTH_NAMES if current_lang.startswith('ar') else calendar.month_name
    return [(i, month_names[i]) for i in range(1, 13)]

ARABIC_DECIMAL_TRANSLATION = str.maketrans(
    '٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬',
    '01234567890123456789.,'
)


def normalize_arabic_input(value):
    if not isinstance(value, str):
        return value
    return value.translate(ARABIC_DECIMAL_TRANSLATION).strip()


class SalaryForm(forms.ModelForm):
    overtime_hours = forms.CharField(required=False)

    # Display employee choices as "id-name" in the select list
    class EmployeeModelChoiceField(forms.ModelChoiceField):
        def label_from_instance(self, obj):
            try:
                eid = getattr(obj, 'employee_id', None) or getattr(obj, 'id', '')
                return f"{eid}-{obj.full_name}"
            except Exception:
                return str(obj)

    employee = EmployeeModelChoiceField(queryset=Employee.objects.filter(is_active=True))

    class Meta:
        model = Salary
        fields = ['employee', 'from_date', 'to_date', 'basic_salary', 'house_allowance', 'transport_allowance', 'other_allowances',
                  'deductions', 'late_deductions', 'absent_deductions', 'half_day_deductions', 'early_leave_deductions', 'overtime_hours', 
                  'overtime_rate', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
            'from_date': forms.DateInput(attrs={'class': 'form-control datepicker', 'autocomplete': 'off'}, format='%d/%m/%Y'),
            'to_date': forms.DateInput(attrs={'class': 'form-control datepicker', 'autocomplete': 'off'}, format='%d/%m/%Y'),
            'overtime_hours': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0h,0m'}),
        }

    def __init__(self, *args, **kwargs):
        data = None
        if 'data' in kwargs and kwargs['data'] is not None:
            data = kwargs['data']
        elif args:
            data = args[0]

        if data is not None and hasattr(data, 'copy'):
            data = data.copy()
            for field_name in ['from_date', 'to_date']:
                raw_value = data.get(field_name)
                if raw_value:
                    data[field_name] = normalize_arabic_input(raw_value)
            for field_name in ['basic_salary', 'house_allowance', 'transport_allowance',
                               'other_allowances', 'deductions', 'late_deductions',
                               'absent_deductions', 'half_day_deductions',
                               'early_leave_deductions', 'overtime_rate']:
                raw_value = data.get(field_name)
                if raw_value:
                    normalized = normalize_arabic_input(raw_value)
                    data[field_name] = normalized.replace(',', '')
            overtime_value = data.get('overtime_hours')
            if overtime_value:
                data['overtime_hours'] = normalize_arabic_input(overtime_value)

            if 'data' in kwargs:
                kwargs['data'] = data
            else:
                args = (data,) + args[1:]

        super().__init__(*args, **kwargs)
        numeric_fields = [
            'basic_salary', 'house_allowance', 'transport_allowance', 'other_allowances',
            'deductions', 'late_deductions', 'absent_deductions', 'half_day_deductions',
            'early_leave_deductions', 'overtime_rate'
        ]
        for field_name in numeric_fields:
            if field_name in self.fields:
                self.fields[field_name].localize = False
        if 'overtime_hours' in self.fields:
            self.fields['overtime_hours'].localize = False
        self.fields['from_date'].input_formats = ['%d/%m/%Y', '%Y-%m-%d']
        self.fields['to_date'].input_formats = ['%d/%m/%Y', '%Y-%m-%d']
        self.fields['deductions'].required = False
        self.fields['deductions'].empty_value = Decimal('0')

    def clean_deductions(self):
        value = self.cleaned_data.get('deductions')
        if value in [None, '']:
            return Decimal('0')
        return value

    def clean_overtime_hours(self):
        value = self.cleaned_data.get('overtime_hours')
        if value in [None, '']:
            return Decimal('0')

        if isinstance(value, Decimal):
            cleaned = value
        else:
            value = normalize_arabic_input(str(value)).strip().lower()
            hours = Decimal('0')
            minutes = Decimal('0')

            hour_match = re.search(r'(?P<h>\d+(?:\.\d+)?)\s*h', value)
            minute_match = re.search(r'(?P<m>\d+)\s*m', value)
            if hour_match:
                hours = Decimal(hour_match.group('h'))
            if minute_match:
                minutes = Decimal(minute_match.group('m'))

            if hour_match or minute_match:
                if minutes < 0 or minutes >= 60:
                    raise ValidationError(_('Enter overtime minutes between 0 and 59.'))
                cleaned = hours + (minutes / Decimal('60'))
            else:
                try:
                    cleaned = Decimal(value)
                except InvalidOperation:
                    raise ValidationError(_('Enter overtime as 0h,0m or decimal hours.'))

        try:
            cleaned = cleaned.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        except InvalidOperation:
            raise ValidationError(_('Enter overtime as 0h,0m or decimal hours.'))

        if len(cleaned.as_tuple().digits) > 5:
            raise ValidationError(_('Enter overtime hours with no more than 5 digits.'))

        return cleaned

    def clean(self):
        cleaned = super().clean()
        employee = cleaned.get('employee')
        from_date = cleaned.get('from_date')
        to_date = cleaned.get('to_date')

        if employee and from_date and to_date:
            qs = Salary.objects.filter(employee=employee, from_date=from_date, to_date=to_date)
            if self.instance and getattr(self.instance, 'pk', None):
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                lang = translation.get_language() or ''
                if lang.startswith('ar'):
                    msg = 'سجل راتب لهذا الموظف ونفس الفترة موجود بالفعل.'
                else:
                    msg = 'A salary record for this employee and date range already exists.'
                raise ValidationError(msg)

        return cleaned


def parse_date_string(date_str):
    if not date_str:
        return None
    date_str = normalize_arabic_input(date_str)
    for fmt in ('%d/%m/%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    return None
    

def calculate_attendance_deductions(employee, summary):
    if not summary:
        return {
            'absent_deductions': 0,
            'late_deductions': 0,
            'half_day_deductions': 0,
            'early_leave_deductions': 0,
        }

    totals = summary.get('totals', {})
    salary_base = float(employee.total_salary or employee.basic_salary or 0)
    
    # Use fixed 30 days per month for absent and half day deductions
    rate_per_day = salary_base / 30
    absent_days = totals.get('absent_with_leave', totals.get('absent', 0))
    absent_days_for_deduction = min(absent_days, 30)
    absent_deductions = round(rate_per_day * absent_days_for_deduction, 2)
    half_day_deductions = round((rate_per_day / 2) * totals.get('half_day', 0), 2)
    
    # For late and early leave deductions, use fixed 30-day month with per-minute calculation
    daily_salary = salary_base / 30
    working_hours = employee.timing_schedule.total_work_hours_decimal if employee.timing_schedule else 8.0
    hourly_rate = daily_salary / working_hours
    per_minute_rate = hourly_rate / 60
    
    late_deductions = round(per_minute_rate * totals.get('late_minutes', 0), 2)
    early_leave_deductions = round(per_minute_rate * totals.get('early_leave_minutes', 0), 2)

    return {
        'absent_deductions': absent_deductions,
        'late_deductions': late_deductions,
        'half_day_deductions': half_day_deductions,
        'early_leave_deductions': early_leave_deductions,
    }


def format_duration(hours):
    try:
        total_minutes = int(round(float(hours) * 60))
    except (TypeError, ValueError):
        total_minutes = 0

    h = total_minutes // 60
    m = total_minutes % 60
    return f"{h}h,{m}m"


@login_required(login_url='accounts:login')
@permission_required(
    'salaries.view_salary',
    raise_exception=True
)
def salary_list(request):
    """List all salary records"""
    salaries = Salary.objects.select_related('employee').all().order_by('-from_date', '-to_date', '-id')
    departments = Department.objects.all()
    employees = Employee.objects.filter(is_active=True)

    department_id = request.GET.get('department')
    employee_id = request.GET.get('employee')
    month = request.GET.get('month')
    year = request.GET.get('year')
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    selected_department_name = None
    selected_employee_name = None

    if department_id:
        salaries = salaries.filter(employee__department_id=department_id)
        employees = employees.filter(department_id=department_id)
        try:
            selected_department = departments.get(pk=department_id)
            language_code = getattr(request, 'LANGUAGE_CODE', 'en')
            selected_department_name = selected_department.name_ar if language_code == 'ar' else selected_department.name_en
        except Department.DoesNotExist:
            selected_department_name = None
    if employee_id:
        salaries = salaries.filter(employee_id=employee_id)
        try:
            selected_employee = Employee.objects.get(pk=employee_id)
            selected_employee_name = selected_employee.full_name
        except Employee.DoesNotExist:
            selected_employee_name = None
    # Support Month/Year filtering (use salary cycle if available, otherwise calendar month)
    if month and year:
        try:
            month_int = int(month)
            year_int = int(year)
            if 1 <= month_int <= 12:
                period = get_salary_cycle_period_for_date(date(year_int, month_int, 1))
                if period:
                    start_date, end_date = period
                else:
                    last_day = calendar.monthrange(year_int, month_int)[1]
                    start_date = date(year_int, month_int, 1)
                    end_date = date(year_int, month_int, last_day)
                # Filter salaries that overlap with the selected period
                salaries = salaries.filter(from_date__lte=end_date, to_date__gte=start_date)
        except Exception:
            pass
    else:
        if from_date:
            salaries = salaries.filter(from_date__gte=from_date)
        if to_date:
            salaries = salaries.filter(to_date__lte=to_date)

    totals = salaries.aggregate(
        total_salary=Sum('gross_salary'),
        deductions_sum=Sum('deductions'),
        late_sum=Sum('late_deductions'),
        absent_sum=Sum('absent_deductions'),
        half_day_sum=Sum('half_day_deductions'),
        early_leave_sum=Sum('early_leave_deductions'),
        total_net=Sum('net_salary'),
    )
    totals = {
        'total_salary': totals.get('total_salary') or Decimal('0'),
        'total_deductions': (
            (totals.get('deductions_sum') or Decimal('0'))
            + (totals.get('late_sum') or Decimal('0'))
            + (totals.get('absent_sum') or Decimal('0'))
            + (totals.get('half_day_sum') or Decimal('0'))
            + (totals.get('early_leave_sum') or Decimal('0'))
        ),
        'total_net': totals.get('total_net') or Decimal('0'),
    }

    if request.GET.get('export') == 'excel':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="salary_records.csv"'

        writer = csv.writer(response)
        writer.writerow([
            _('Employee Name'),
            _('IBAN'),
            _('From Date'),
            _('To Date'),
            _('Basic Salary'),
            _('Total Salary'),
            _('Deductions'),
            _('Net Salary'),
        ])

        for sal in salaries:
            writer.writerow([
                sal.employee.full_name,
                sal.employee.iban or '-',
                sal.from_date,
                sal.to_date,
                f"{sal.basic_salary:.2f}",
                f"{sal.total_allowances:.2f}",
                f"{sal.total_deductions:.2f}",
                f"{sal.net_salary:.2f}",
            ])
        return response

    paginator = Paginator(salaries, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    current_year = datetime.now().year
    month_options = get_month_options()
    year_options = [current_year - 1, current_year, current_year + 1]

    selected_month_name = None
    if month:
        try:
            selected_month_int = int(month)
            selected_month_name = dict(month_options).get(selected_month_int)
        except (ValueError, TypeError):
            selected_month_name = None

    context = {
        'page_obj': page_obj,
        'salaries': page_obj,
        'totals': totals,
        'title': _('Salaries'),
        'departments': departments,
        'employees': employees,
        'month_options': month_options,
        'year_options': year_options,
        'selected_month': month,
        'selected_month_name': selected_month_name,
        'selected_year': year,
        'selected_department_name': selected_department_name,
        'selected_employee_name': selected_employee_name,
    }
    return render(request, 'salaries/salary_list.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'salaries.add_salary',
    raise_exception=True
)
def salary_create(request):
    """Create new salary record"""
    employees = Employee.objects.filter(is_active=True)
    active_cycle = get_active_salary_cycle()
    cycle_period = None
    if active_cycle:
        cycle_period = get_salary_cycle_period_for_date()

    attendance_summary = {
        'totals': {
            'absent': 0,
            'absent_with_leave': 0,
            'half_day': 0,
            'late_minutes': 0,
            'early_leave_minutes': 0,
            'overtime_hours': 0,
            'present': 0,
            'leave': 0,
        }
    }
    deduction_suggestions = {
        'absent_deductions': 0,
        'late_deductions': 0,
        'half_day_deductions': 0,
        'early_leave_deductions': 0,
    }

    attendance_overtime_display = '0h,0m'

    current_year = datetime.now().year
    month_options = get_month_options()
    year_options = [current_year - 1, current_year, current_year + 1]

    selected_month = None
    selected_year = None
    salary_cycle_period = cycle_period

    if request.method == 'POST':
        if 'search' in request.POST:
            search_data = request.POST.copy()
            # If month/year supplied, convert to from_date/to_date strings for the search
            selected_month = search_data.get('month')
            selected_year = search_data.get('year')
            month = selected_month
            year = selected_year
            if month and year:
                try:
                    m = int(month)
                    y = int(year)
                    # Show the salary cycle for the selected month/year in the card
                    if active_cycle:
                        salary_cycle_period = get_salary_cycle_period(active_cycle, y, m)
                    # Use salary cycle period for search if available
                    period = get_salary_cycle_period_for_date(date(y, m, 1))
                    if period:
                        search_data['from_date'] = period[0].strftime('%d/%m/%Y')
                        search_data['to_date'] = period[1].strftime('%d/%m/%Y')
                    else:
                        # Fallback to calendar month if no active salary cycle
                        last_day = calendar.monthrange(y, m)[1]
                        search_data['from_date'] = date(y, m, 1).strftime('%d/%m/%Y')
                        search_data['to_date'] = date(y, m, last_day).strftime('%d/%m/%Y')
                except Exception:
                    salary_cycle_period = cycle_period

            employee_id = search_data.get('employee')
            employee = Employee.objects.filter(pk=employee_id).first() if employee_id else None
            from_date = parse_date_string(search_data.get('from_date'))
            to_date = parse_date_string(search_data.get('to_date'))

            if employee:
                if not search_data.get('basic_salary'):
                    search_data['basic_salary'] = str(employee.basic_salary or 0)
                if not search_data.get('house_allowance'):
                    search_data['house_allowance'] = str(employee.house_allowance or 0)
                if not search_data.get('transport_allowance'):
                    search_data['transport_allowance'] = str(employee.transport_allowance or 0)
                if not search_data.get('other_allowances'):
                    search_data['other_allowances'] = str(employee.other_allowances or 0)

            if employee and from_date and to_date:
                attendance_summary = generate_attendance_summary(employee, from_date.isoformat(), to_date.isoformat())
                deduction_suggestions = calculate_attendance_deductions(employee, attendance_summary)
                search_data['absent_deductions'] = str(deduction_suggestions['absent_deductions'])
                search_data['late_deductions'] = str(deduction_suggestions['late_deductions'])
                search_data['half_day_deductions'] = str(deduction_suggestions['half_day_deductions'])
                search_data['early_leave_deductions'] = str(deduction_suggestions['early_leave_deductions'])
                attendance_overtime_display = format_duration(attendance_summary.get('totals', {}).get('overtime_hours', 0))
                search_data['overtime_hours'] = attendance_overtime_display

            form = SalaryForm(search_data)
            form.fields['employee'].queryset = employees
        else:
            form = SalaryForm(request.POST)
            form.fields['employee'].queryset = employees
            if form.is_valid():
                form.save()
                messages.success(request, _('Salary record created successfully'))
                return redirect('salaries:salary_list')
    else:
        initial = {}
        if cycle_period:
            initial['from_date'] = cycle_period[0]
            initial['to_date'] = cycle_period[1]
        form = SalaryForm(initial=initial)
        form.fields['employee'].queryset = employees

    context = {
        'form': form,
        'title': _('Add Salary'),
        'employees': employees,
        'attendance_summary': attendance_summary,
        'deduction_suggestions': deduction_suggestions,
        'attendance_overtime_display': attendance_overtime_display,
        'active_salary_cycle': active_cycle,
        'salary_cycle_period': salary_cycle_period,
        'month_options': month_options,
        'year_options': year_options,
        'selected_month': selected_month,
        'selected_year': selected_year,
    }
    return render(request, 'salaries/salary_form.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'salaries.change_salary',
    raise_exception=True
)
def salary_edit(request, pk):
    """Edit salary record"""
    salary = get_object_or_404(Salary, pk=pk)
    employees = Employee.objects.filter(is_active=True)
    attendance_summary = {
        'totals': {
            'absent': 0,
            'absent_with_leave': 0,
            'half_day': 0,
            'late_minutes': 0,
            'early_leave_minutes': 0,
            'overtime_hours': 0,
            'present': 0,
            'leave': 0,
        }
    }
    deduction_suggestions = {
        'absent_deductions': 0,
        'late_deductions': 0,
        'half_day_deductions': 0,
        'early_leave_deductions': 0,
    }

    attendance_overtime_display = '0h,0m'

    if request.method == 'POST':
        form = SalaryForm(request.POST, instance=salary)
        form.fields['employee'].queryset = employees
        if form.is_valid():
            form.save()
            messages.success(request, _('Salary record updated successfully'))
            return redirect('salaries:salary_list')
        else:
            # Recalculate attendance data for form display even on validation error
            employee = form.cleaned_data.get('employee') if hasattr(form, 'cleaned_data') else salary.employee
            from_date = form.cleaned_data.get('from_date') if hasattr(form, 'cleaned_data') else salary.from_date
            to_date = form.cleaned_data.get('to_date') if hasattr(form, 'cleaned_data') else salary.to_date
            
            if employee and from_date and to_date:
                attendance_summary = generate_attendance_summary(
                    employee,
                    from_date.isoformat() if hasattr(from_date, 'isoformat') else from_date,
                    to_date.isoformat() if hasattr(to_date, 'isoformat') else to_date,
                )
                deduction_suggestions = calculate_attendance_deductions(employee, attendance_summary)
                attendance_overtime_display = format_duration(attendance_summary.get('totals', {}).get('overtime_hours', 0))
    else:
        # Handle GET requests with optional filter parameters (support month/year)
        employee_id = request.GET.get('employee')
        month = request.GET.get('month')
        year = request.GET.get('year')
        from_date = request.GET.get('from_date')
        to_date = request.GET.get('to_date')

        # If month/year provided, convert to from_date/to_date
        if month and year and not (from_date and to_date):
            try:
                m = int(month)
                y = int(year)
                # Use salary cycle period, not calendar month
                period = get_salary_cycle_period_for_date(date(y, m, 1))
                if period:
                    from_date_str = period[0].strftime('%d/%m/%Y')
                    to_date_str = period[1].strftime('%d/%m/%Y')
                else:
                    # Fallback to calendar month if no active salary cycle
                    last_day = calendar.monthrange(y, m)[1]
                    from_date_str = date(y, m, 1).strftime('%d/%m/%Y')
                    to_date_str = date(y, m, last_day).strftime('%d/%m/%Y')
                # create string values but also keep parsed dates
                from_date = from_date_str
                to_date = to_date_str
                parsed_from = parse_date_string(from_date_str)
                parsed_to = parse_date_string(to_date_str)
            except Exception:
                from_date = None
                to_date = None
                parsed_from = None
                parsed_to = None

        # Use provided GET parameters if available, otherwise use salary instance data
        if employee_id and from_date and to_date:
            try:
                employee = Employee.objects.get(pk=employee_id)
                # If we parsed dates, prefer isoformat; otherwise try parsing strings
                if 'parsed_from' in locals() and parsed_from and parsed_to:
                    attendance_summary = generate_attendance_summary(employee, parsed_from.isoformat(), parsed_to.isoformat())
                else:
                    # try parsing any provided strings
                    pf = parse_date_string(from_date) if from_date else None
                    pt = parse_date_string(to_date) if to_date else None
                    if pf and pt:
                        attendance_summary = generate_attendance_summary(employee, pf.isoformat(), pt.isoformat())
                    else:
                        attendance_summary = None

                if attendance_summary:
                    deduction_suggestions = calculate_attendance_deductions(employee, attendance_summary)
                    attendance_overtime_display = format_duration(attendance_summary.get('totals', {}).get('overtime_hours', 0))

                # Pre-fill the form fields with parsed dates when available
                initial_data = {'employee': employee}
                if 'parsed_from' in locals() and parsed_from:
                    initial_data['from_date'] = parsed_from
                else:
                    initial_data['from_date'] = parse_date_string(from_date)
                if 'parsed_to' in locals() and parsed_to:
                    initial_data['to_date'] = parsed_to
                else:
                    initial_data['to_date'] = parse_date_string(to_date)

                form = SalaryForm(instance=salary, initial=initial_data)
            except Employee.DoesNotExist:
                form = SalaryForm(instance=salary)
        else:
            form = SalaryForm(instance=salary)
            if salary.employee and salary.from_date and salary.to_date:
                attendance_summary = generate_attendance_summary(
                    salary.employee,
                    salary.from_date.isoformat(),
                    salary.to_date.isoformat(),
                )
                deduction_suggestions = calculate_attendance_deductions(salary.employee, attendance_summary)
                attendance_overtime_display = format_duration(attendance_summary.get('totals', {}).get('overtime_hours', 0))
        
        form.fields['employee'].queryset = employees
    
    context = {
        'form': form,
        'salary': salary,
        'title': _('Edit Salary'),
        'employees': employees,
        'attendance_summary': attendance_summary,
        'deduction_suggestions': deduction_suggestions,
        'attendance_overtime_display': attendance_overtime_display,
        'month_options': get_month_options(),
        'year_options': [datetime.now().year - 1, datetime.now().year, datetime.now().year + 1],
        'selected_month': month if 'month' in locals() else None,
        'selected_year': year if 'year' in locals() else None,
    }
    return render(request, 'salaries/salary_form.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'salaries.view_salary',
    raise_exception=True
)
def salary_detail(request, pk):
    """View salary record details"""
    salary = get_object_or_404(Salary, pk=pk)
    context = {'salary': salary, 'title': _('Salary Details')}
    return render(request, 'salaries/salary_detail.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'salaries.delete_salary',
    raise_exception=True
)
def salary_delete(request, pk):
    """Delete salary record"""
    salary = get_object_or_404(Salary, pk=pk)
    
    if request.method == 'POST':
        salary.delete()
        messages.success(request, _('Salary record deleted successfully'))
        return redirect('salaries:salary_list')
    
    context = {'salary': salary, 'title': _('Delete Salary')}
    return render(request, 'salaries/salary_confirm_delete.html', context)