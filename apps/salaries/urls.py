"""Salary URL patterns"""
from django.urls import path
from . import views

app_name = 'salaries'

urlpatterns = [
    path('', views.salary_list, name='salary_list'),
    path('create/', views.salary_create, name='salary_create'),
    path('<int:pk>/', views.salary_detail, name='salary_detail'),
    path('<int:pk>/edit/', views.salary_edit, name='salary_edit'),
    path('<int:pk>/delete/', views.salary_delete, name='salary_delete'),
]