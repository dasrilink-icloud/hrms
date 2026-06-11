from django.contrib import messages
from django.core.paginator import Paginator
from django.db import models
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_GET
from django.contrib.auth.decorators import login_required, permission_required
from .forms import LeaveForm, LeaveSearchForm
from .models import Leave


@login_required(login_url='accounts:login')
@permission_required(
    'leaves.view_leave',
    raise_exception=True
)
def leave_list(request):
    leaves = Leave.objects.select_related('employee').all().order_by('-applied_on', '-id')

    search_query = request.GET.get('search', '').strip()
    if search_query:
        leaves = leaves.filter(
            models.Q(employee__employee_id__icontains=search_query) |
            models.Q(employee__first_name_en__icontains=search_query) |
            models.Q(employee__last_name_en__icontains=search_query) |
            models.Q(reason__icontains=search_query)
        )

    leave_type = request.GET.get('leave_type')
    if leave_type:
        leaves = leaves.filter(leave_type=leave_type)

    status = request.GET.get('status')
    if status:
        leaves = leaves.filter(status=status)

    paginator = Paginator(leaves, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'leave_types': Leave.LEAVE_TYPE_CHOICES,
        'statuses': Leave.STATUS_CHOICES,
        'title': _('Requests'),
    }
    return render(request, 'leaves/leave_list.html', context)


@login_required(login_url='accounts:login')
@permission_required(
    'leaves.add_leave',
    raise_exception=True
)
def leave_create(request):
    if request.method == 'POST':
        form = LeaveForm(request.POST, request.FILES)
        if form.is_valid():
            leave = form.save(commit=False)
            if not leave.first_approval and leave.employee and leave.employee.department:
                leave.first_approval = leave.employee.department.manager
            leave.save()
            messages.success(request, _('Request created successfully'))
            return redirect('leaves:leave_detail', pk=leave.pk)
        else:
            messages.error(request, _('Please fix the highlighted errors and try again.'))
    else:
        form = LeaveForm()

    return render(request, 'leaves/leave_form.html', {
        'form': form,
        'title': _('Create Request'),
    })


@login_required(login_url='accounts:login')
@permission_required(
    'leaves.view_leave',
    raise_exception=True
)
def leave_detail(request, pk):
    leave = get_object_or_404(Leave.objects.select_related('employee', 'final_approval'), pk=pk)
    last_request = Leave.objects.select_related('employee', 'final_approval').filter(
        employee=leave.employee,
        applied_on__lt=leave.applied_on,
    ).order_by('-applied_on').first()
    return render(request, 'leaves/leave_detail.html', {
        'leave': leave,
        'last_request': last_request,
        'title': _('Request Detail'),
    })


@login_required(login_url='accounts:login')
@permission_required(
    'leaves.change_leave',
    raise_exception=True
)
def leave_edit(request, pk):
    leave = get_object_or_404(Leave, pk=pk)

    if request.method == 'POST':
        form = LeaveForm(request.POST, request.FILES, instance=leave)
        if form.is_valid():
            leave = form.save(commit=False)
            if not leave.first_approval and leave.employee and leave.employee.department:
                leave.first_approval = leave.employee.department.manager
            leave.save()
            messages.success(request, _('Request updated successfully'))
            return redirect('leaves:leave_detail', pk=leave.pk)
        else:
            messages.error(request, _('Please fix the highlighted errors and try again.'))
    else:
        form = LeaveForm(instance=leave)

    return render(request, 'leaves/leave_form.html', {
        'form': form,
        'title': _('Edit Request'),
        'leave': leave,
    })


@login_required(login_url='accounts:login')
@permission_required(
    'leaves.delete_leave',
    raise_exception=True
)
def leave_delete(request, pk):
    leave = get_object_or_404(Leave, pk=pk)

    if request.method == 'POST':
        leave.delete()
        messages.success(request, _('Request deleted successfully'))
        return redirect('leaves:leave_list')

    return render(request, 'leaves/leave_confirm_delete.html', {
        'leave': leave,
        'title': _('Delete Request'),
    })

@require_GET
def employee_last_vacation(request, employee_id):
    leaves = Leave.objects.filter(employee_id=employee_id, status='approved')

    exclude_leave_id = request.GET.get('exclude_leave_id')
    if exclude_leave_id:
        try:
            exclude_leave_id = int(exclude_leave_id)
            leaves = leaves.exclude(pk=exclude_leave_id)
        except (TypeError, ValueError):
            pass

    recent_leaves = leaves.order_by('-end_date', '-applied_on')[:3]

    if not recent_leaves:
        return JsonResponse({'found': False})

    return JsonResponse({
        'found': True,
        'recent_vacations': [
            {
                'start_date': leave.start_date.strftime('%d/%m/%Y') if leave.start_date else None,
                'end_date': leave.end_date.strftime('%d/%m/%Y') if leave.end_date else None,
                'duration': leave.duration,
                'leave_type': leave.leave_type,
                'leave_type_display': leave.get_leave_type_display(),
                'status': leave.status,
                'status_display': leave.get_status_display(),
                'paid': bool(getattr(leave, 'paid_leave', False)),
                'itinerary': bool(getattr(leave, 'itinerary', False)),
                'approved_on': leave.approved_on.strftime('%d/%m/%Y') if leave.approved_on else None,
            }
            for leave in recent_leaves
        ]
    })
