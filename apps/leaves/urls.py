"""Leave URL patterns"""
from django.urls import path
from . import views

app_name = 'leaves'

urlpatterns = [
    path('', views.leave_list, name='leave_list'),
    path('create/', views.leave_create, name='leave_create'),
    path('employee/<int:employee_id>/last-vacation/', views.employee_last_vacation, name='employee_last_vacation'),
    path('<int:pk>/', views.leave_detail, name='leave_detail'),
    path('<int:pk>/edit/', views.leave_edit, name='leave_edit'),
    path('<int:pk>/delete/', views.leave_delete, name='leave_delete'),
]
