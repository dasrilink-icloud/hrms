"""HRMS URL Configuration"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('i18n/', include('django.conf.urls.i18n')),
    path('favicon.ico', RedirectView.as_view(url=settings.STATIC_URL + 'favicon.ico', permanent=False)),
]

urlpatterns += i18n_patterns(
    path('', include('apps.core.urls')),
    path('employees/', include('apps.employees.urls')),
    path('departments/', include('apps.departments.urls')),
    path('accounts/', include('apps.accounts.urls')),
    path('vehicles/', include('apps.vehicles.urls')),
    path('attendance/', include('apps.attendance.urls')),
    path('salaries/', include('apps.salaries.urls')),
    path('leaves/', include('apps.leaves.urls')),
    prefix_default_language=True,
)

handler403 = 'apps.core.views.permission_denied_view'

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)