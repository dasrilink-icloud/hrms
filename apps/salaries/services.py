import calendar
from datetime import date

from django.db import models

from .models import SalaryCycle


def get_active_salary_cycle(reference_date=None):
    reference_date = reference_date or date.today()
    return SalaryCycle.objects.filter(
        is_active=True,
    ).filter(
        models.Q(effective_from__isnull=True) | models.Q(effective_from__lte=reference_date),
        models.Q(effective_to__isnull=True) | models.Q(effective_to__gte=reference_date),
    ).order_by('-effective_from').first()


def get_salary_cycle_period(cycle, year, month):
    if cycle is None:
        return None

    if cycle.start_day <= cycle.end_day:
        start_year = year
        start_month = month
        end_year = year
        end_month = month
    else:
        # The selected month represents the cycle end month for spanning cycles.
        if month == 1:
            start_year = year - 1
            start_month = 12
            end_year = year
            end_month = 1
        else:
            start_year = year
            start_month = month - 1
            end_year = year
            end_month = month

    start_day = min(cycle.start_day, calendar.monthrange(start_year, start_month)[1])
    end_day = min(cycle.end_day, calendar.monthrange(end_year, end_month)[1])

    return date(start_year, start_month, start_day), date(end_year, end_month, end_day)


def get_salary_period_for_date(cycle, reference_date=None):
    if cycle is None:
        return None

    reference_date = reference_date or date.today()
    if cycle.start_day <= cycle.end_day:
        if reference_date.day < cycle.start_day:
            if reference_date.month == 1:
                period_year = reference_date.year - 1
                period_month = 12
            else:
                period_year = reference_date.year
                period_month = reference_date.month - 1
        else:
            period_year = reference_date.year
            period_month = reference_date.month
    else:
        if reference_date.day < cycle.start_day:
            # Date belongs to the cycle that ends in the current month.
            period_year = reference_date.year
            period_month = reference_date.month
        else:
            # Date belongs to the cycle that ends in the next month.
            if reference_date.month == 12:
                period_year = reference_date.year + 1
                period_month = 1
            else:
                period_year = reference_date.year
                period_month = reference_date.month + 1

    return get_salary_cycle_period(cycle, period_year, period_month)


def get_salary_cycle_period_for_date(reference_date=None):
    cycle = get_active_salary_cycle(reference_date)
    return get_salary_period_for_date(cycle, reference_date)
