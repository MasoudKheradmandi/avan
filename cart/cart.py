from django.conf import settings

from catalog.models import ProductVariant


class Cart:
    """Session-backed shopping cart storing ProductVariant quantities."""

    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(settings.CART_SESSION_ID)
        if cart is None:
            cart = {}
            self.session[settings.CART_SESSION_ID] = cart
        self.cart = cart

    def save(self):
        self.session[settings.CART_SESSION_ID] = self.cart
        self.session.modified = True

    def add(self, variant: ProductVariant, quantity: int = 1, override_quantity: bool = False):
        variant_id = str(variant.id)
        if not variant.is_active or not variant.product.is_active or variant.stock <= 0:
            return 0, True

        current_qty = self.cart.get(variant_id, {}).get('quantity', 0)
        desired_qty = quantity if override_quantity else current_qty + quantity
        if desired_qty <= 0:
            self.remove(variant.id)
            return 0, False

        clamped = desired_qty > variant.stock
        final_qty = min(desired_qty, variant.stock)
        self.cart[variant_id] = {'quantity': final_qty}
        self.save()
        return final_qty, clamped

    def remove(self, variant_id):
        key = str(variant_id)
        if key in self.cart:
            del self.cart[key]
            self.save()

    def clear(self):
        if settings.CART_SESSION_ID in self.session:
            del self.session[settings.CART_SESSION_ID]
            self.session.modified = True

    def get_items(self):
        if not self.cart:
            return []

        variant_ids = [int(vid) for vid in self.cart.keys() if vid.isdigit()]
        variants = (
            ProductVariant.objects.filter(
                id__in=variant_ids,
                is_active=True,
                product__is_active=True,
            )
            .select_related('product', 'product__category')
        )
        variant_map = {str(v.id): v for v in variants}

        items = []
        stale_keys = []
        for vid, entry in self.cart.items():
            variant = variant_map.get(vid)
            if variant is None or variant.stock <= 0:
                stale_keys.append(vid)
                continue
            qty = min(int(entry.get('quantity', 1)), variant.stock)
            if qty <= 0:
                stale_keys.append(vid)
                continue
            unit_price = variant.product.price
            items.append(
                {
                    'variant': variant,
                    'product': variant.product,
                    'quantity': qty,
                    'unit_price': unit_price,
                    'line_total': unit_price * qty,
                }
            )

        if stale_keys:
            for vid in stale_keys:
                self.cart.pop(vid, None)
            self.save()

        return items

    def __iter__(self):
        return iter(self.get_items())

    def __len__(self):
        return sum(item['quantity'] for item in self.get_items())

    def get_total_price(self):
        return sum(item['line_total'] for item in self.get_items())
