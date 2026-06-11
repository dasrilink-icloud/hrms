"""Employee URL patterns"""
from django.urls import path
from . import views

app_name = 'employees'

urlpatterns = [
    path('', views.employee_list, name='employee_list'),
    path('create/', views.employee_create, name='employee_create'),
    path('<int:pk>/', views.employee_detail, name='employee_detail'),
    path('<int:pk>/edit/', views.employee_edit, name='employee_edit'),
    path('<int:pk>/delete/', views.employee_delete, name='employee_delete'),
    # API
    path('api/job-titles/', views.get_job_titles, name='get_job_titles'),
    path('api/vehicles/', views.get_vehicles, name='get_vehicles'),
    path('api/<int:pk>/check-driving-license/', views.check_driving_license, name='check_driving_license'),
]