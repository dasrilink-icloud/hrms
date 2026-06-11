"""Core URL patterns"""
from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('language/<str:lang_code>/', views.set_language, name='set_language'),
    path('expiring-employee-documents/', views.expiring_employee_documents, name='expiring_employee_documents'),
    path('expiring-employee-contracts/', views.expiring_employee_contracts, name='expiring_employee_contracts'),
    path('expiring-vehicle-documents/', views.expiring_vehicle_documents, name='expiring_vehicle_documents'),
]