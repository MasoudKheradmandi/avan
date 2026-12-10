from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'variant', 'product_name', 'variant_label', 'unit_price', 'quantity', 'line_total')
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'user', 'recipient_name', 'phone', 'province', 'city', 'postal_code', 'status', 'shipping_cost', 'total_amount', 'created_at')
    list_filter = ('status', 'province', 'created_at')
    search_fields = ('order_number', 'first_name', 'last_name', 'recipient_name', 'phone', 'province', 'city', 'postal_code', 'address', 'shipping_address')
    readonly_fields = ('order_number', 'shipping_cost', 'total_amount', 'created_at', 'updated_at')
    inlines = [OrderItemInline]
    list_editable = ('status',)
