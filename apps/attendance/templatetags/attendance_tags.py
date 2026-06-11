from django import template
from django.utils import translation

register = template.Library()

DAY_NAMES = {
    'en': [
        'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'
    ],
    'ar': [
        'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد'
    ],
}

@register.filter
def format_time_minutes(minutes):
    """Format minutes as '0h, 0m' or '0س, 0د' based on language"""
    if minutes is None or minutes == 0:
        lang = translation.get_language() or 'en'
        lang = lang.split('-')[0]
        if lang == 'ar':
            return "0س, 0د"
        else:
            return "0h, 0m"
    
    hours = minutes // 60
    mins = minutes % 60
    
    lang = translation.get_language() or 'en'
    lang = lang.split('-')[0]
    if lang == 'ar':
        return f"{hours}س, {mins}د"
    else:
        return f"{hours}h, {mins}m"

@register.filter
def format_decimal_hours(hours_value):
    """Format decimal hours as '0h, 0m' or '0س, 0د' based on language"""
    if hours_value is None:
        hours_value = 0

    try:
        total_minutes = int(round(float(hours_value) * 60))
    except (ValueError, TypeError):
        total_minutes = 0

    if total_minutes <= 0:
        lang = translation.get_language() or 'en'
        lang = lang.split('-')[0]
        if lang == 'ar':
            return "0س, 0د"
        return "0h, 0m"

    hours = total_minutes // 60
    mins = total_minutes % 60

    lang = translation.get_language() or 'en'
    lang = lang.split('-')[0]
    if lang == 'ar':
        return f"{hours}س, {mins}د"
    return f"{hours}h, {mins}m"


@register.filter
def localized_day(date_value):
    if date_value is None:
        return ''
    lang = translation.get_language() or 'en'
    lang = lang.split('-')[0]
    day_index = date_value.weekday()
    return DAY_NAMES.get(lang, DAY_NAMES['en'])[day_index]


@register.filter
def attendance_status_label(status):
    if status is None:
        return ''

    lang = translation.get_language() or 'en'
    lang = lang.split('-')[0]

    labels_en = {
        'present': 'Present',
        'absent': 'Absent',
        'half_day': 'Half Day',
        'leave': 'On Leave',
        'holiday': 'Holiday',
        'weekend': 'Weekend',
    }

    labels_ar = {
        'present': 'حاضر',
        'absent': 'غائب',
        'half_day': 'نصف يوم',
        'leave': 'في إجازة',
        'holiday': 'عطلة',
        'weekend': 'نهاية أسبوع',
    }

    if lang == 'ar':
        return labels_ar.get(status, status)
    return labels_en.get(status, status)
