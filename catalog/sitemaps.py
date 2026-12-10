from urllib.parse import urlparse

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Category, Product, Section


class _BaseSiteMixin:
    """Honor DJANGO_SITE_URL when configured, otherwise fall back to RequestSite."""

    def get_urls(self, page=1, site=None, protocol=None):
        site_url = getattr(settings, 'SITE_URL', '').strip()
        if site_url:
            parsed = urlparse(site_url)
            if parsed.netloc:
                class _ConfiguredSite:
                    domain = parsed.netloc
                    name = parsed.netloc

                site = _ConfiguredSite()
                protocol = parsed.scheme or protocol
        return super().get_urls(page=page, site=site, protocol=protocol)


class StaticViewSitemap(_BaseSiteMixin, Sitemap):
    changefreq = 'daily'

    def items(self):
        return ['catalog:home', 'catalog:product_list']

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return 1.0 if item == 'catalog:home' else 0.9


class SectionSitemap(_BaseSiteMixin, Sitemap):
    changefreq = 'weekly'
    priority = 0.8

    def items(self):
        return Section.objects.filter(is_active=True)


class CategorySitemap(_BaseSiteMixin, Sitemap):
    changefreq = 'weekly'
    priority = 0.8

    def items(self):
        return Category.objects.filter(is_active=True, section__is_active=True).select_related('section')


class ProductSitemap(_BaseSiteMixin, Sitemap):
    changefreq = 'daily'
    priority = 0.9

    def items(self):
        return Product.objects.filter(
            is_active=True,
            category__is_active=True,
            category__section__is_active=True,
        ).select_related('category', 'category__section')

    def lastmod(self, obj):
        return obj.updated_at


SITEMAPS = {
    'static': StaticViewSitemap,
    'sections': SectionSitemap,
    'categories': CategorySitemap,
    'products': ProductSitemap,
}
