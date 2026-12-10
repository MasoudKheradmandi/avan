import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse

from config.jalali import JalaliDateTimeField, jalali_now


class Order(models.Model):
    """Customer order recorded in user's profile order report."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSING = 'processing', 'Processing'
        SHIPPED = 'shipped', 'Shipped'
        DELIVERED = 'delivered', 'Delivered'
        CANCELLED = 'cancelled', 'Cancelled'

    _PERSIAN_STATUS_MAP = {
        Status.PENDING: 'ثبت شده (در انتظار بررسی)',
        Status.PROCESSING: 'در حال آماده‌سازی',
        Status.SHIPPED: 'ارسال شده',
        Status.DELIVERED: 'تحویل داده شده',
        Status.CANCELLED: 'لغو شده',
    }

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='orders',
    )
    order_number = models.CharField(max_length=24, unique=True, editable=False)
    first_name = models.CharField(max_length=60, blank=True, default='')
    last_name = models.CharField(max_length=60, blank=True, default='')
    recipient_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=15)
    province = models.CharField(max_length=60, blank=True, default='')
    city = models.CharField(max_length=60, blank=True, default='')
    address = models.TextField(blank=True, default='')
    postal_code = models.CharField(max_length=10, blank=True, default='')
    shipping_address = models.TextField()
    note = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    shipping_cost = models.PositiveIntegerField(default=0)
    total_amount = models.PositiveIntegerField(default=0)
    created_at = JalaliDateTimeField(auto_now_add=True)
    updated_at = JalaliDateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)

    def save(self, *args, **kwargs):
        if not self.order_number:
            stamp = jalali_now().strftime('%y%m%d')
            suffix = uuid.uuid4().hex[:6].upper()
            self.order_number = f'AVN-{stamp}-{suffix}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.order_number} ({self.phone})'

    def get_absolute_url(self):
        return reverse('orders:detail', kwargs={'order_number': self.order_number})

    @property
    def persian_status(self):
        return self._PERSIAN_STATUS_MAP.get(self.status, self.status)


class OrderItem(models.Model):
    """Line item snapshot inside an Order."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(
        'catalog.Product',
        on_delete=models.PROTECT,
        related_name='order_items',
    )
    variant = models.ForeignKey(
        'catalog.ProductVariant',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    product_name = models.CharField(max_length=200)
    variant_label = models.CharField(max_length=100, blank=True)
    unit_price = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField()
    line_total = models.PositiveIntegerField()

    def __str__(self):
        return f'{self.product_name} x{self.quantity}'
