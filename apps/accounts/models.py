"""User accounts models"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model for HRMS"""
    employee = models.OneToOneField('employees.Employee', on_delete=models.SET_NULL, null=True, blank=True, 
                                     related_name='user', verbose_name='Employee / الموظف')
    phone = models.CharField(max_length=20, blank=True, verbose_name='Phone Number / رقم الهاتف')
    avatar = models.ImageField(upload_to='users/avatars/', blank=True, null=True, verbose_name='Avatar / الصورة')
    groups = models.ManyToManyField(
        'auth.Group',
        related_name='accounts_user_set',
        blank=True,
        help_text='The groups this user belongs to.',
        verbose_name='groups',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='accounts_user_set',
        blank=True,
        help_text='Specific permissions for this user.',
        verbose_name='user permissions',
    )
    # Preferences
    preferred_language = models.CharField(max_length=2, default='en', verbose_name='Preferred Language / اللغة المفضلة')
    
    class Meta:
        verbose_name = 'User / مستخدم'
        verbose_name_plural = 'Users / المستخدمون'
    
    def __str__(self):
        if self.employee:
            return self.employee.full_name
        return self.username