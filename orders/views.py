from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from cart.cart import Cart
from catalog.models import ProductVariant
from storefront.models import SiteSettings

from .forms import CheckoutForm
from .models import Order, OrderItem


def _build_checkout_initial(user):
    """Build initial checkout form values from the user's profile and latest order."""
    full_name = (user.full_name or '').strip()
    parts = full_name.split(None, 1)
    first_name = parts[0] if parts else ''
    last_name = parts[1] if len(parts) > 1 else ''

    user_address = (user.address or '').strip()
    last_order = user.orders.exclude(province='').first()

    if last_order and (not user_address or user_address == last_order.shipping_address.strip()):
        return {
            'first_name': first_name or last_order.first_name,
            'last_name': last_name or last_order.last_name,
            'province': last_order.province,
            'city': last_order.city,
            'address': last_order.address,
            'postal_code': last_order.postal_code,
            'save_to_profile': True,
        }

    return {
        'first_name': first_name,
        'last_name': last_name,
        'province': '',
        'city': '',
        'address': user_address,
        'postal_code': '',
        'save_to_profile': True,
    }


@login_required
def checkout_view(request):
    cart = Cart(request)
    items = cart.get_items()
    if not items:
        messages.warning(request, 'سبد خرید شما خالی است.')
        return redirect('catalog:product_list')

    initial = _build_checkout_initial(request.user)
    shipping_cost = SiteSettings.get_active().shipping_cost

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                variant_ids = [item['variant'].id for item in items]
                locked_variants = {
                    v.id: v
                    for v in ProductVariant.objects.select_for_update()
                    .select_related('product')
                    .filter(id__in=variant_ids, is_active=True, product__is_active=True)
                }

                insufficient = False
                for item in items:
                    v = locked_variants.get(item['variant'].id)
                    if v is None or v.stock < item['quantity']:
                        insufficient = True
                        break

                if insufficient:
                    messages.error(
                        request,
                        'موجودی یکی از کالاهای سبد خرید تغییر کرده است. لطفاً سبد خرید را بررسی کنید.',
                    )
                    return redirect('cart:detail')

                first_name = form.cleaned_data['first_name']
                last_name = form.cleaned_data['last_name']
                province = form.cleaned_data['province']
                city = form.cleaned_data['city']
                address = form.cleaned_data['address']
                postal_code = form.cleaned_data['postal_code']
                recipient_name = f'{first_name} {last_name}'.strip()
                shipping_address = f'{province}، {city}، {address} - کد پستی: {postal_code}'

                order = Order.objects.create(
                    user=request.user,
                    first_name=first_name,
                    last_name=last_name,
                    recipient_name=recipient_name,
                    phone=request.user.phone,
                    province=province,
                    city=city,
                    address=address,
                    postal_code=postal_code,
                    shipping_address=shipping_address,
                    note=form.cleaned_data['note'],
                    shipping_cost=shipping_cost,
                    total_amount=0,
                )

                total = 0
                for item in items:
                    v = locked_variants[item['variant'].id]
                    qty = item['quantity']
                    unit_price = v.product.price
                    line_total = unit_price * qty
                    OrderItem.objects.create(
                        order=order,
                        product=v.product,
                        variant=v,
                        product_name=v.product.name,
                        variant_label=v.label,
                        unit_price=unit_price,
                        quantity=qty,
                        line_total=line_total,
                    )
                    v.stock -= qty
                    v.save(update_fields=['stock'])
                    total += line_total

                order.total_amount = total + shipping_cost
                order.save(update_fields=['total_amount'])

                if form.cleaned_data.get('save_to_profile'):
                    request.user.full_name = recipient_name
                    request.user.address = shipping_address
                    request.user.save(update_fields=['full_name', 'address'])

            cart.clear()
            messages.success(
                request,
                f'سفارش شما با کد {order.order_number} با موفقیت ثبت شد.',
            )
            return redirect('orders:detail', order_number=order.order_number)
    else:
        form = CheckoutForm(initial=initial)

    subtotal = sum(item['line_total'] for item in items)
    return render(
        request,
        'orders/checkout.html',
        {
            'form': form,
            'cart_items': items,
            'cart_subtotal': subtotal,
            'shipping_cost': shipping_cost,
            'order_total': subtotal + shipping_cost,
        },
    )


@login_required
def order_detail_view(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product', 'items__variant'),
        order_number=order_number,
        user=request.user,
    )
    return render(request, 'orders/order_detail.html', {'order': order})
