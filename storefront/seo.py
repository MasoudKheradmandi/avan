from urllib.parse import urlencode

from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse

from catalog.models import PLACEHOLDER_STATIC_PATH


def build_absolute_url(request, path_or_url: str = '/') -> str:
    """Build an absolute URL using DJANGO_SITE_URL when configured, else the current request."""
    if not path_or_url:
        path_or_url = '/'
    if path_or_url.startswith(('http://', 'https://')):
        return path_or_url
    site_url = getattr(settings, 'SITE_URL', '').rstrip('/')
    if site_url:
        if not path_or_url.startswith('/'):
            path_or_url = '/' + path_or_url
        return f'{site_url}{path_or_url}'
    return request.build_absolute_uri(path_or_url)


def clean_meta_text(text: str, max_length: int = 160) -> str:
    """Normalize whitespace and truncate at a word boundary for meta tags."""
    if not text:
        return ''
    normalized = ' '.join(str(text).split())
    if len(normalized) <= max_length:
        return normalized
    clipped = normalized[: max_length - 1].rsplit(' ', 1)[0].strip()
    if not clipped:
        clipped = normalized[: max_length - 1].strip()
    return f'{clipped}…'


def default_og_image_url(request, site_settings) -> str:
    """Return an absolute fallback Open Graph image URL."""
    if getattr(site_settings, 'og_image_url', ''):
        return build_absolute_url(request, site_settings.og_image_url)
    return build_absolute_url(request, static(PLACEHOLDER_STATIC_PATH))


def build_home_schemas(request, site_settings) -> list[dict]:
    """Return Organization/OnlineStore and WebSite (with SearchAction) JSON-LD objects."""
    home_url = build_absolute_url(request, reverse('catalog:home'))
    search_base = build_absolute_url(request, reverse('catalog:product_list'))

    org_schema = {
        '@context': 'https://schema.org',
        '@type': 'OnlineStore',
        'name': site_settings.brand_name,
        'url': home_url,
        'description': clean_meta_text(
            site_settings.seo_description or site_settings.footer_about or site_settings.brand_tagline,
            300,
        ),
    }
    if site_settings.logo_url:
        org_schema['logo'] = build_absolute_url(request, site_settings.logo_url)

    website_schema = {
        '@context': 'https://schema.org',
        '@type': 'WebSite',
        'name': site_settings.brand_name,
        'url': home_url,
        'inLanguage': 'fa-IR',
        'potentialAction': {
            '@type': 'SearchAction',
            'target': {
                '@type': 'EntryPoint',
                'urlTemplate': f'{search_base}?q={{search_term_string}}',
            },
            'query-input': 'required name=search_term_string',
        },
    }
    return [org_schema, website_schema]


def build_breadcrumb_schema(request, crumbs: list[tuple[str, str]]) -> dict:
    """Build a Schema.org BreadcrumbList from (name, relative_or_absolute_url) pairs."""
    return {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {
                '@type': 'ListItem',
                'position': index,
                'name': name,
                'item': build_absolute_url(request, url),
            }
            for index, (name, url) in enumerate(crumbs, start=1)
        ],
    }


def build_product_schema(request, product, site_settings, gallery_items, canonical_url: str) -> dict:
    """Build Schema.org Product JSON-LD with Offer in ISO-4217 IRR (Toman * 10)."""
    images = [build_absolute_url(request, item['url']) for item in gallery_items if item.get('url')]
    if not images:
        images = [build_absolute_url(request, product.image_url)]

    description = clean_meta_text(
        product.meta_description
        or product.description
        or f'خرید اینترنتی {product.name} از دسته‌بندی {product.category.name} در فروشگاه {site_settings.brand_name}',
        300,
    )

    schema = {
        '@context': 'https://schema.org',
        '@type': 'Product',
        'name': product.name,
        'sku': product.sku,
        'url': canonical_url,
        'image': images,
        'description': description,
        'category': f'{product.category.section.name} / {product.category.name}',
        'brand': {
            '@type': 'Brand',
            'name': site_settings.brand_name,
        },
        'offers': {
            '@type': 'Offer',
            'url': canonical_url,
            'priceCurrency': 'IRR',
            'price': int(product.price) * 10,
            'availability': (
                'https://schema.org/InStock' if product.in_stock else 'https://schema.org/OutOfStock'
            ),
            'itemCondition': 'https://schema.org/NewCondition',
        },
    }
    if product.material:
        schema['material'] = product.material
    return schema


def build_collection_schema(request, title: str, description: str, canonical_url: str, products) -> dict:
    """Build Schema.org CollectionPage + ItemList JSON-LD for catalog/section/category pages."""
    return {
        '@context': 'https://schema.org',
        '@type': 'CollectionPage',
        'name': title,
        'description': description,
        'url': canonical_url,
        'inLanguage': 'fa-IR',
        'mainEntity': {
            '@type': 'ItemList',
            'itemListElement': [
                {
                    '@type': 'ListItem',
                    'position': idx,
                    'name': product.name,
                    'url': build_absolute_url(request, product.get_absolute_url()),
                }
                for idx, product in enumerate(products, start=1)
            ],
        },
    }


def build_paginated_url(base_url: str, page_number: int) -> str:
    """Return canonical/prev/next URL for clean pagination (page 1 has no ?page= query)."""
    if page_number <= 1:
        return base_url
    separator = '&' if '?' in base_url else '?'
    return f'{base_url}{separator}{urlencode({"page": page_number})}'
