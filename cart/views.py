from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalog.models import ProductVariant
from storefront.models import SiteSettings

from .cart import Cart


def cart_detail_view(request):
    cart = Cart(request)
    items = cart.get_items()
    subtotal = sum(item['line_total'] for item in items)
    shipping_cost = SiteSettings.get_active().shipping_cost if items else 0
    return render(
        request,
        'cart/cart_detail.html',
        {
            'cart_items': items,
            'cart_subtotal': subtotal,
            'shipping_cost': shipping_cost,
            'cart_total': subtotal + shipping_cost,
        },
    )


@require_POST
def cart_add_view(request):
    variant_id = request.POST.get('variant_id')
    variant = get_object_or_404(
        ProductVariant.objects.select_related('product'),
        id=variant_id,
        is_active=True,
        product__is_active=True,
    )

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1
    quantity = max(1, quantity)

    if variant.stock <= 0:
        messages.error(request, 'متأسفانه موجودی این رنگ و سایز به اتمام رسیده است.')
        return redirect(variant.product.get_absolute_url())

    cart = Cart(request)
    _, clamped = cart.add(variant, quantity=quantity)
    if clamped:
        messages.warning(
            request,
            f'حداکثر موجودی انبار برای «{variant.product.name}» به سبد خرید اضافه شد.',
        )
    else:
        messages.success(
            request,
            f'«{variant.product.name}» ({variant.label}) به سبد خرید اضافه شد.',
        )

    next_url = request.POST.get('next')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect('cart:detail')


@require_POST
def cart_update_view(request, variant_id):
    variant = get_object_or_404(ProductVariant.objects.select_related('product'), id=variant_id)
    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    cart = Cart(request)
    if quantity <= 0:
        cart.remove(variant.id)
        messages.info(request, f'«{variant.product.name}» از سبد خرید حذف شد.')
    else:
        _, clamped = cart.add(variant, quantity=quantity, override_quantity=True)
        if clamped:
            messages.warning(request, 'تعداد درخواستی بیشتر از موجودی انبار بود و به حداکثر موجودی تنظیم شد.')
        else:
            messages.success(request, 'سبد خرید به‌روزرسانی شد.')
    return redirect('cart:detail')


@require_POST
def cart_remove_view(request, variant_id):
    cart = Cart(request)
    cart.remove(variant_id)
    messages.info(request, 'محصول از سبد خرید حذف شد.')
    return redirect('cart:detail')
