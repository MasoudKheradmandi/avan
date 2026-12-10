from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET

from .models import SiteSettings
from .seo import build_absolute_url


@require_GET
@cache_control(public=True, max_age=86400)
def favicon_view(request):
    """Redirect /favicon.ico to the static SVG brand icon without import-time resolution."""
    return redirect(static('images/favicon.svg'))


@require_GET
@cache_control(public=True, max_age=3600)
def robots_txt_view(request):
    """Serve dynamic robots.txt with admin/private disallows and absolute Sitemap URL."""
    admin_path = '/' + settings.ADMIN_URL.lstrip('/')
    sitemap_url = build_absolute_url(request, reverse('sitemap'))
    lines = [
        'User-agent: *',
        'Allow: /',
        f'Disallow: {admin_path}',
        'Disallow: /accounts/',
        'Disallow: /cart/',
        'Disallow: /orders/',
        'Disallow: /healthz/',
        'Disallow: /*?q=',
        'Disallow: /*?*sort=',
        'Disallow: /*?*in_stock=',
        f'Sitemap: {sitemap_url}',
    ]
    return HttpResponse('\n'.join(lines) + '\n', content_type='text/plain; charset=utf-8')


@require_GET
@cache_control(public=True, max_age=3600)
def web_manifest_view(request):
    """Serve dynamic Web App Manifest for browser/mobile integration and SEO."""
    site_settings = SiteSettings.get_active()
    payload = {
        'name': f'{site_settings.brand_name} | {site_settings.brand_tagline}'.strip(' |'),
        'short_name': site_settings.brand_name,
        'description': site_settings.seo_description or site_settings.footer_about or site_settings.brand_tagline,
        'start_url': '/',
        'display': 'standalone',
        'dir': 'rtl',
        'lang': 'fa',
        'background_color': '#f5f4f1',
        'theme_color': '#541212',
        'icons': [
            {
                'src': static('images/favicon.svg'),
                'sizes': 'any',
                'type': 'image/svg+xml',
                'purpose': 'any',
            }
        ],
    }
    return JsonResponse(payload, content_type='application/manifest+json; charset=utf-8')
