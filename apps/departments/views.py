"""Department views"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.db.models import Count
from django import forms
from django.contrib.auth.decorators import login_required, permission_required
from apps.employees.models import Employee
from .models import Department, JobTitle


class DepartmentForm(forms.ModelForm):
    manager = forms.ModelChoiceField(
        label=_('Manager Name'),
        queryset=Employee.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label=_('Select Manager')
    )

    class Meta:
        model = Department
        fields = ['name_en', 'name_ar', 'manager', 'description', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.manager:
            manager_value = str(self.instance.manager).strip()
            manager_obj = None
            if manager_value:
                manager_obj = Employee.objects.filter(employee_id__iexact=manager_value).first()
                if not manager_obj:
                    for employee in Employee.objects.filter(is_active=True):
                        if employee.full_name == manager_value or str(employee) == manager_value:
                            manager_obj = employee
                            break
            if manager_obj:
                self.initial['manager'] = manager_obj

    def clean_manager(self):
        manager = self.cleaned_data.get('manager')
        if manager:
            return manager.full_name
        return ''

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.code:  # Only generate if code is not set
            # Generate code like DEPT001, DEPT002, etc.
            last_dept = Department.objects.order_by('-id').first()
            if last_dept and last_dept.code.startswith('DEPT'):
                try:
                    last_num = int(last_dept.code[4:])  # Extract number after 'DEPT'
                    new_num = last_num + 1
                except ValueError:
                    new_num = 1
            else:
                new_num = 1
            instance.code = f'DEPT{new_num:03d}'
        if commit:
            instance.save()
        return instance


class JobTitleForm(forms.ModelForm):
    class Meta:
        model = JobTitle
        fields = ['name_en', 'name_ar', 'department', 'description', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
        }
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.code:  # Only generate if code is not set
            # Generate code like JOB001, JOB002, etc.
            last_job = JobTitle.objects.order_by('-id').first()
            if last_job and last_job.code.startswith('JOB'):
                try:
                    last_num = int(last_job.code[3:])  # Extract number after 'JOB'
                    new_num = last_num + 1
                except ValueError:
                    new_num = 1
            else:
                new_num = 1
            instance.code = f'JOB{new_num:03d}'
        if commit:
            instance.save()
        return instance


@login_required(login_url='accounts:login')
@permission_required(
    'departments.view_department',
    raise_exception=True
)
def department_list(request):
    """List all departments"""
    # Annotate each department with the number of active employees
    departments = Department.objects.annotate(employee_count=Count('employees')).order_by('name_en')
    paginator = Paginator(departments, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    from django.utils import translation
    lang = getattr(request, 'LANGUAGE_CODE', translation.get_language())
    context = {
        'page_obj': page_obj,
        'departments': page_obj,
        'title': _('Departments'),
    }
    return render(request, 'departments/department_list.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'departments.add_department',
    raise_exception=True
)
def department_create(request):
    """Create new department"""
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, _('Department created successfully'))
            return redirect('departments:department_list')
    else:
        form = DepartmentForm(initial={'is_active': True})
    
    context = {'form': form, 'title': _('Add Department')}
    return render(request, 'departments/department_form.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'departments.change_department',
    raise_exception=True
)
def department_edit(request, pk):
    """Edit department"""
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=department)
        if form.is_valid():
            form.save()
            messages.success(request, _('Department updated successfully'))
            return redirect('departments:department_list')
    else:
        form = DepartmentForm(instance=department)
    
    context = {'form': form, 'department': department, 'title': _('Edit Department')}
    return render(request, 'departments/department_form.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'departments.delete_department',
    raise_exception=True
)
def department_delete(request, pk):
    """Delete department"""
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        department.delete()
        messages.success(request, _('Department deleted successfully'))
        return redirect('departments:department_list')
    
    context = {'department': department, 'title': _('Delete Department')}
    return render(request, 'departments/department_confirm_delete.html', context)


# Job Titles
@login_required(login_url='accounts:login')
@permission_required(
    'departments.view_jobtitle',
    raise_exception=True
)
def job_title_list(request):
    """List all job titles"""
    job_titles = JobTitle.objects.select_related('department').order_by('name_en')
    paginator = Paginator(job_titles, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    from django.utils import translation
    lang = getattr(request, 'LANGUAGE_CODE', translation.get_language())
    context = {
        'job_titles': page_obj,
        'title': _('Job Titles'),
    }
    return render(request, 'departments/job_title_list.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'departments.add_jobtitle',
    raise_exception=True
)
def job_title_create(request):
    """Create new job title"""
    if request.method == 'POST':
        form = JobTitleForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, _('Job title created successfully'))
            return redirect('departments:job_title_list')
    else:
        form = JobTitleForm()
    
    context = {'form': form, 'title': _('Add Job Title'), 'departments': Department.objects.filter(is_active=True)}
    return render(request, 'departments/job_title_form.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'departments.change_jobtitle',
    raise_exception=True
)
def job_title_edit(request, pk):
    """Edit job title"""
    job_title = get_object_or_404(JobTitle, pk=pk)
    
    if request.method == 'POST':
        form = JobTitleForm(request.POST, instance=job_title)
        if form.is_valid():
            form.save()
            messages.success(request, _('Job title updated successfully'))
            return redirect('departments:job_title_list')
    else:
        form = JobTitleForm(instance=job_title)
    
    context = {'form': form, 'job_title': job_title, 'title': _('Edit Job Title'), 'departments': Department.objects.filter(is_active=True)}
    return render(request, 'departments/job_title_form.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'departments.delete_jobtitle',
    raise_exception=True
)
def job_title_delete(request, pk):
    """Delete job title"""
    job_title = get_object_or_404(JobTitle, pk=pk)
    
    if request.method == 'POST':
        job_title.delete()
        messages.success(request, _('Job title deleted successfully'))
        return redirect('departments:job_title_list')
    
    context = {'job_title': job_title, 'title': _('Delete Job Title')}
    return render(request, 'departments/job_title_confirm_delete.html', context)