from .cart import Cart


def cart_summary(request):
    """Expose cart item count and subtotal across all templates."""
    cart = Cart(request)
    items = cart.get_items()
    return {
        'cart_item_count': sum(item['quantity'] for item in items),
        'cart_subtotal': sum(item['line_total'] for item in items),
    }
