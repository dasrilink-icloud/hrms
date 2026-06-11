from django.urls import path
from .views import (
    timing_schedule_list,
    timing_schedule_create,
    timing_schedule_edit,
    timing_schedule_delete,
    attendance_list,
    attendance_create,
    attendance_edit,
    attendance_delete,
    attendance_import,
    attendance_print_report,
    attendance_summary,
    holiday_list,
    holiday_create,
    holiday_edit,
    holiday_delete,
    employee_last_attendance,
)

app_name = 'attendance'

urlpatterns = [
    path('', attendance_list, name='attendance_list'),
    path('create/', attendance_create, name='attendance_create'),
    path('employee/<int:employee_id>/last-attendance/', employee_last_attendance, name='employee_last_attendance'),
    path('edit/<int:pk>/', attendance_edit, name='attendance_edit'),
    path('delete/<int:pk>/', attendance_delete, name='attendance_delete'),

    path('import/', attendance_import, name='attendance_import'),
    path('report/', attendance_print_report, name='attendance_print_report'),
    path('summary/', attendance_summary, name='attendance_summary'),

    path('timing-schedules/', timing_schedule_list, name='timing_schedule_list'),
    path('timing-schedules/create/', timing_schedule_create, name='timing_schedule_create'),
    path('timing-schedules/edit/<int:pk>/', timing_schedule_edit, name='timing_schedule_edit'),
    path('timing-schedules/delete/<int:pk>/', timing_schedule_delete, name='timing_schedule_delete'),

    path('holidays/', holiday_list, name='holiday_list'),
    path('holidays/create/', holiday_create, name='holiday_create'),
    path('holidays/edit/<int:pk>/', holiday_edit, name='holiday_edit'),
    path('holidays/delete/<int:pk>/', holiday_delete, name='holiday_delete'),
]
