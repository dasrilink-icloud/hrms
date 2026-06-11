"""Context processor for language settings"""
from django.utils import translation


def language_context(request):
    """Add language direction to context"""
    lang = translation.get_language() or 'en'
    return {
        'LANGUAGE_CODE': lang,
        'LANGUAGE_DIR': 'rtl' if lang == 'ar' else 'ltr',
        'LANGUAGES': [
            ('en', 'English' if lang == 'en' else 'الإنجليزية'),
            ('ar', 'العربية' if lang == 'ar' else 'Arabic'),
        ],
    }