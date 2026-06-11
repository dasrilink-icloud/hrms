"""Admin configuration for core app"""
from django.contrib import admin
from django.contrib.auth.models import Group
from django.contrib.auth.admin import GroupAdmin
from django.contrib.admin.models import LogEntry


# Unregister and re-register Group admin only
admin.site.unregister(Group)


@admin.register(Group)
class GroupAdmin(GroupAdmin):
    pass

admin.site.register(LogEntry)

# Admin site customization
admin.site.site_title = 'HRMS Saudi Arabia'
admin.site.site_header = 'HRMS - Saudi Arabia / نظام إدارة الموارد البشرية'
admin.site.index_title = 'Dashboard / لوحة التحكم'