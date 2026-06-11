"""Admin configuration for vehicles app"""
from django.contrib import admin
from .models import Vehicle


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ['plate_number', 'maker', 'vehicle_type', 'is_available']
    list_filter = ['maker', 'vehicle_type', 'is_available']
    search_fields = ['plate_number', 'chassis_number']
    readonly_fields = ['created_at', 'updated_at']