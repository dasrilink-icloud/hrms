"""Language and authentication middleware."""
from django.shortcuts import redirect
from django.utils import translation
from django.conf import settings
from django.urls import reverse


class LanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        supported_codes = [code for code, _ in settings.LANGUAGES]
        session_lang = request.session.get('django_language')
        cookie_lang = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)

        path_lang = None
        path_parts = request.path_info.split('/')
        if len(path_parts) > 1 and path_parts[1] in supported_codes:
            path_lang = path_parts[1]

        accept_lang = translation.get_language_from_request(request, check_path=False)
        if accept_lang and '-' in accept_lang:
            accept_lang = accept_lang.split('-')[0]
        if accept_lang not in supported_codes:
            accept_lang = None

        lang = session_lang or cookie_lang or path_lang or accept_lang or settings.LANGUAGE_CODE
        if lang not in supported_codes:
            lang = settings.LANGUAGE_CODE

        if path_lang and path_lang != lang and request.method != 'POST':
            path_parts[1] = lang
            redirect_path = '/'.join(path_parts)
            return redirect(redirect_path)

        translation.activate(lang)
        request.LANGUAGE_CODE = lang

        if lang == 'ar':
            request.LANGUAGE_DIR = 'rtl'
        else:
            request.LANGUAGE_DIR = 'ltr'

        response = self.get_response(request)

        response.set_cookie(
            settings.LANGUAGE_COOKIE_NAME,
            lang,
            max_age=60 * 60 * 24 * 365,
            path='/',
            domain=settings.LANGUAGE_COOKIE_DOMAIN if hasattr(settings, 'LANGUAGE_COOKIE_DOMAIN') else None,
            secure=settings.LANGUAGE_COOKIE_SECURE if hasattr(settings, 'LANGUAGE_COOKIE_SECURE') else False,
            httponly=True,
        )

        return response


class LoginRequiredMiddleware:
    """Require login for all pages except allowed auth, admin, and static/media routes."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            return self.get_response(request)

        path = request.path_info
        if self._is_exempt_path(path):
            return self.get_response(request)

        login_url = reverse('accounts:login')
        return redirect(f"{login_url}?next={request.path}")

    def _strip_language_prefix(self, path):
        supported_codes = [code for code, _ in settings.LANGUAGES]
        parts = path.split('/')
        if len(parts) > 1 and parts[1] in supported_codes:
            return '/' + '/'.join(parts[2:]) if len(parts) > 2 else '/'
        return path

    def _is_exempt_path(self, path):
        stripped_path = self._strip_language_prefix(path)
        login_path = reverse('accounts:login')
        logout_path = reverse('accounts:logout')
        admin_path = reverse('admin:index')

        allowed_prefixes = [
            login_path,
            logout_path,
            admin_path,
            '/accounts/login/',
            '/accounts/logout/',
            '/admin/',
            '/i18n/',
            settings.STATIC_URL if settings.STATIC_URL.startswith('/') else '/' + settings.STATIC_URL,
            settings.MEDIA_URL if settings.MEDIA_URL.startswith('/') else '/' + settings.MEDIA_URL,
        ]

        return any(stripped_path.startswith(prefix) for prefix in allowed_prefixes)
