from django.db.models import Prefetch

from .models import FooterColumn, FooterLink, HeaderMenuItem, SiteSettings


def storefront_context(request):
    """Expose editable SiteSettings, HeaderMenuItem, and FooterColumn links to all templates."""
    site_settings = SiteSettings.get_active()
    header_menu_items = list(HeaderMenuItem.objects.filter(is_active=True))
    footer_columns = list(
        FooterColumn.objects.filter(is_active=True).prefetch_related(
            Prefetch('links', queryset=FooterLink.objects.filter(is_active=True))
        )
    )
    return {
        'site_settings': site_settings,
        'header_menu_items': header_menu_items,
        'footer_columns': footer_columns,
    }
