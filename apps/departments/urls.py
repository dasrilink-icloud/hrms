"""Department URL patterns"""
from django.urls import path
from . import views

app_name = 'departments'

urlpatterns = [
    # Departments
    path('', views.department_list, name='department_list'),
    path('create/', views.department_create, name='department_create'),
    path('<int:pk>/edit/', views.department_edit, name='department_edit'),
    path('<int:pk>/delete/', views.department_delete, name='department_delete'),
    # Job Titles
    path('job-titles/', views.job_title_list, name='job_title_list'),
    path('job-titles/create/', views.job_title_create, name='job_title_create'),
    path('job-titles/<int:pk>/edit/', views.job_title_edit, name='job_title_edit'),
    path('job-titles/<int:pk>/delete/', views.job_title_delete, name='job_title_delete'),
]