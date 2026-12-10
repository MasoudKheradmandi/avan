from django.core.paginator import Paginator
from django.db.models import Count, Prefetch, Q, Sum
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from storefront.models import HeroBanner, PromoMediaBanner, SiteSettings, Story, StoryHighlight
from storefront.seo import (
    build_absolute_url,
    build_breadcrumb_schema,
    build_collection_schema,
    build_home_schemas,
    build_paginated_url,
    build_product_schema,
    clean_meta_text,
    default_og_image_url,
)

from .models import Category, Product, Section


def home_view(request):
    base_qs = (
        Product.objects.filter(
            is_active=True,
            category__is_active=True,
            category__section__is_active=True,
        )
        .select_related('category', 'category__section')
        .prefetch_related('variants')
    )
    featured_products = base_qs.filter(is_featured=True)[:8]

    sections = list(
        Section.objects.filter(is_active=True).prefetch_related(
            Prefetch(
                'categories',
                queryset=Category.objects.filter(is_active=True).annotate(
                    active_product_count=Count('products', filter=Q(products__is_active=True))
                ),
            )
        )
    )
    section_blocks = [
        {
            'section': sec,
            'categories': list(sec.categories.all()),
            'products': list(base_qs.filter(category__section=sec)[:4]),
        }
        for sec in sections
    ]

    all_banners = list(HeroBanner.objects.filter(is_active=True))
    hero_banners = [b for b in all_banners if b.placement == HeroBanner.Placement.HERO]
    showcase_banners = [b for b in all_banners if b.placement == HeroBanner.Placement.SECTION_SHOWCASE]
    promo_media_banners = list(PromoMediaBanner.objects.filter(is_active=True))

    story_highlights_qs = StoryHighlight.objects.filter(is_active=True).prefetch_related(
        Prefetch('stories', queryset=Story.objects.filter(is_active=True))
    )
    story_highlights = [h for h in story_highlights_qs if h.stories.all()]
    story_highlights_data = [
        {
            'id': h.id,
            'title': h.title,
            'background_url': h.background_url,
            'stories': [
                {
                    'id': s.id,
                    'media_type': s.resolved_media_type,
                    'media_url': s.media_url,
                    'caption': s.caption,
                    'duration': max(1, s.duration_seconds),
                }
                for s in h.stories.all()
            ],
        }
        for h in story_highlights
    ]

    site_settings = SiteSettings.get_active()
    seo_og_image = default_og_image_url(request, site_settings)
    if hero_banners and hero_banners[0].image:
        seo_og_image = build_absolute_url(request, hero_banners[0].image_url)

    return render(
        request,
        'catalog/home.html',
        {
            'featured_products': featured_products,
            'sections': sections,
            'section_blocks': section_blocks,
            'hero_banners': hero_banners,
            'showcase_banners': showcase_banners,
            'promo_media_banners': promo_media_banners,
            'story_highlights': story_highlights,
            'story_highlights_data': story_highlights_data,
            'seo_canonical': build_absolute_url(request, reverse('catalog:home')),
            'seo_og_image': seo_og_image,
            'seo_schemas': build_home_schemas(request, site_settings),
        },
    )


def product_list_view(request, section_slug=None, category_slug=None):
    products = (
        Product.objects.filter(
            is_active=True,
            category__is_active=True,
            category__section__is_active=True,
        )
        .select_related('category', 'category__section')
        .prefetch_related('variants')
    )

    active_category = None
    active_section = None
    requested_section_slug = section_slug or request.GET.get('section', '').strip()

    if category_slug:
        active_category = get_object_or_404(
            Category.objects.select_related('section'),
            slug=category_slug,
            is_active=True,
            section__is_active=True,
        )
        products = products.filter(category=active_category)
        active_section = active_category.section
    elif requested_section_slug:
        active_section = get_object_or_404(Section, slug=requested_section_slug, is_active=True)
        products = products.filter(category__section=active_section)

    query = request.GET.get('q', '').strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(material__icontains=query)
            | Q(category__name__icontains=query)
            | Q(category__section__name__icontains=query)
        )

    in_stock_only = request.GET.get('in_stock') == '1'
    if in_stock_only:
        products = products.annotate(
            active_stock=Sum('variants__stock', filter=Q(variants__is_active=True))
        ).filter(active_stock__gt=0)

    sort = request.GET.get('sort', 'newest')
    if sort == 'price_asc':
        products = products.order_by('price', '-created_at')
    elif sort == 'price_desc':
        products = products.order_by('-price', '-created_at')
    else:
        sort = 'newest'
        products = products.order_by('-created_at', 'id')

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    sidebar_sections = Section.objects.filter(is_active=True)
    categories_qs = Category.objects.filter(is_active=True, section__is_active=True).select_related('section')
    if active_section:
        sidebar_categories = categories_qs.filter(section=active_section)
    else:
        sidebar_categories = categories_qs

    site_settings = SiteSettings.get_active()
    home_url = reverse('catalog:home')
    if active_category:
        page_title = active_category.name
        base_path = active_category.get_absolute_url()
        seo_title = active_category.meta_title or f'{active_category.name} | {active_category.section.name} | {site_settings.brand_name}'
        seo_description = clean_meta_text(
            active_category.meta_description
            or active_category.description
            or f'خرید اینترنتی انواع {active_category.name} از فروشگاه {site_settings.brand_name}',
            160,
        )
        seo_og_image = (
            build_absolute_url(request, active_category.image_url)
            if active_category.image
            else default_og_image_url(request, site_settings)
        )
        breadcrumbs = [
            ('خانه', home_url),
            (active_category.section.name, active_category.section.get_absolute_url()),
            (active_category.name, active_category.get_absolute_url()),
        ]
    elif active_section:
        page_title = active_section.name
        base_path = active_section.get_absolute_url()
        seo_title = active_section.meta_title or f'{active_section.name} | {site_settings.brand_name}'
        seo_description = clean_meta_text(
            active_section.meta_description
            or active_section.description
            or f'مشاهده و خرید جدیدترین محصولات {active_section.name} در فروشگاه {site_settings.brand_name}',
            160,
        )
        seo_og_image = (
            build_absolute_url(request, active_section.image_url)
            if active_section.image
            else default_og_image_url(request, site_settings)
        )
        breadcrumbs = [
            ('خانه', home_url),
            (active_section.name, active_section.get_absolute_url()),
        ]
    else:
        page_title = 'همه محصولات'
        base_path = reverse('catalog:product_list')
        seo_title = (
            f'جستجو: {query} | {site_settings.brand_name}'
            if query
            else f'{page_title} | {site_settings.brand_name}'
        )
        seo_description = clean_meta_text(
            site_settings.seo_description or f'مشاهده و خرید آنلاین همه محصولات فروشگاه {site_settings.brand_name}',
            160,
        )
        seo_og_image = default_og_image_url(request, site_settings)
        breadcrumbs = [
            ('خانه', home_url),
            (page_title, base_path),
        ]

    has_query_filters = bool(
        query
        or in_stock_only
        or sort != 'newest'
        or (not section_slug and not category_slug and request.GET.get('section', '').strip())
    )
    if has_query_filters:
        seo_robots = 'noindex, follow'
        seo_canonical = build_absolute_url(request, base_path)
        seo_prev_url = ''
        seo_next_url = ''
    else:
        seo_robots = 'index, follow'
        seo_canonical = build_absolute_url(request, build_paginated_url(base_path, page_obj.number))
        seo_prev_url = (
            build_absolute_url(request, build_paginated_url(base_path, page_obj.previous_page_number()))
            if page_obj.has_previous()
            else ''
        )
        seo_next_url = (
            build_absolute_url(request, build_paginated_url(base_path, page_obj.next_page_number()))
            if page_obj.has_next()
            else ''
        )

    seo_schemas = [
        build_breadcrumb_schema(request, breadcrumbs),
        build_collection_schema(request, page_title, seo_description, seo_canonical, page_obj.object_list),
    ]

    return render(
        request,
        'catalog/product_list.html',
        {
            'page_title': page_title,
            'page_obj': page_obj,
            'products': page_obj.object_list,
            'active_category': active_category,
            'active_section': active_section,
            'sidebar_sections': sidebar_sections,
            'sidebar_categories': sidebar_categories,
            'query': query,
            'in_stock_only': in_stock_only,
            'sort': sort,
            'breadcrumbs': breadcrumbs,
            'seo_title': seo_title,
            'seo_description': seo_description,
            'seo_canonical': seo_canonical,
            'seo_prev_url': seo_prev_url,
            'seo_next_url': seo_next_url,
            'seo_robots': seo_robots,
            'seo_og_image': seo_og_image,
            'seo_schemas': seo_schemas,
        },
    )


def product_detail_view(request, slug):
    product = get_object_or_404(
        Product.objects.select_related('category', 'category__section').prefetch_related(
            'variants',
            'gallery_images',
        ),
        slug=slug,
        is_active=True,
        category__is_active=True,
        category__section__is_active=True,
    )
    active_variants = [v for v in product.variants.all() if v.is_active]
    in_stock_variants = [v for v in active_variants if v.stock > 0]
    gallery_items = product.get_gallery_items()

    related_products = (
        Product.objects.filter(
            is_active=True,
            category__is_active=True,
            category__section=product.category.section,
        )
        .exclude(pk=product.pk)
        .select_related('category', 'category__section')
        .prefetch_related('variants')[:4]
    )

    site_settings = SiteSettings.get_active()
    seo_title = product.meta_title or f'{product.name} | {product.category.name} | {site_settings.brand_name}'
    seo_description = clean_meta_text(
        product.meta_description
        or product.description
        or f'خرید اینترنتی {product.name} از دسته‌بندی {product.category.name} در فروشگاه {site_settings.brand_name}',
        160,
    )
    seo_canonical = build_absolute_url(request, product.get_absolute_url())
    seo_og_image = (
        build_absolute_url(request, gallery_items[0]['url'])
        if gallery_items
        else default_og_image_url(request, site_settings)
    )
    breadcrumbs = [
        ('خانه', reverse('catalog:home')),
        (product.category.section.name, product.category.section.get_absolute_url()),
        (product.category.name, product.category.get_absolute_url()),
        (product.name, product.get_absolute_url()),
    ]
    seo_schemas = [
        build_breadcrumb_schema(request, breadcrumbs),
        build_product_schema(request, product, site_settings, gallery_items, seo_canonical),
    ]

    return render(
        request,
        'catalog/product_detail.html',
        {
            'product': product,
            'variants': active_variants,
            'in_stock_variants': in_stock_variants,
            'gallery_items': gallery_items,
            'related_products': related_products,
            'breadcrumbs': breadcrumbs,
            'seo_title': seo_title,
            'seo_description': seo_description,
            'seo_canonical': seo_canonical,
            'seo_og_type': 'product',
            'seo_og_image': seo_og_image,
            'seo_schemas': seo_schemas,
        },
    )
