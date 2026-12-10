from django.db.models import Prefetch

from .models import FooterColumn, FooterLink, HeaderMenuItem, SiteSettings
from .seo import build_absolute_url, clean_meta_text, default_og_image_url


def storefront_context(request):
    """Expose editable SiteSettings, navigation, and default SEO metadata to all templates."""
    site_settings = SiteSettings.get_active()
    header_menu_items = list(HeaderMenuItem.objects.filter(is_active=True))
    footer_columns = list(
        FooterColumn.objects.filter(is_active=True).prefetch_related(
            Prefetch('links', queryset=FooterLink.objects.filter(is_active=True))
        )
    )
    default_title = site_settings.seo_title or (
        f'{site_settings.brand_name} | {site_settings.brand_tagline}'
        if site_settings.brand_tagline
        else site_settings.brand_name
    )
    default_description = clean_meta_text(
        site_settings.seo_description
        or site_settings.footer_about
        or f'{site_settings.brand_name} - {site_settings.brand_tagline}',
        160,
    )
    return {
        'site_settings': site_settings,
        'header_menu_items': header_menu_items,
        'footer_columns': footer_columns,
        'seo_title': default_title,
        'seo_description': default_description,
        'seo_canonical': build_absolute_url(request, request.path),
        'seo_og_image': default_og_image_url(request, site_settings),
        'seo_og_type': 'website',
        'seo_robots': 'index, follow',
    }
