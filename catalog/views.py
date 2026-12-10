from django.core.paginator import Paginator
from django.db.models import Count, Prefetch, Q, Sum
from django.shortcuts import get_object_or_404, render

from storefront.models import HeroBanner, PromoMediaBanner, Story, StoryHighlight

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

    if active_category:
        page_title = active_category.name
    elif active_section:
        page_title = active_section.name
    else:
        page_title = 'همه محصولات'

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

    return render(
        request,
        'catalog/product_detail.html',
        {
            'product': product,
            'variants': active_variants,
            'in_stock_variants': in_stock_variants,
            'gallery_items': gallery_items,
            'related_products': related_products,
        },
    )
