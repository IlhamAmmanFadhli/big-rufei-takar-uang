
from urllib.parse import urlsplit

from django.conf import settings
from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin


class ForcePasswordChangeMiddleware(MiddlewareMixin):

    def process_view(
        self,
        request,
        view_func,
        view_args,
        view_kwargs
    ):

        user = getattr(request, 'user', None)

        if not user or not user.is_authenticated:
            return None

        if not user.must_change_password:
            return None

        # Pengguna tetap boleh mengganti password
        # atau keluar dari akun.
        allowed_urls = {
            'password_change',
            'logout',
        }

        resolver_match = getattr(
            request,
            'resolver_match',
            None
        )

        if (
            resolver_match
            and resolver_match.url_name in allowed_urls
        ):
            return None

        # Izinkan akses file statis dan media.
        for setting_name in ('STATIC_URL', 'MEDIA_URL'):

            url = getattr(settings, setting_name, None)

            if url:

                prefix = '/' + urlsplit(url).path.lstrip('/')

                if (
                    prefix != '/'
                    and request.path_info.startswith(prefix)
                ):
                    return None

        # Paksa pengguna mengganti password.
        return redirect('password_change')
