from django.db import models
from django.db.models import Sum
from django.templatetags.static import static
from django.urls import reverse

from config.jalali import JalaliDateTimeField


PLACEHOLDER_STATIC_PATH = 'images/product-placeholder.svg'


class Section(models.Model):
    """Top-level storefront section (e.g., Clothing, Accessories, Shoes, etc.)."""

    class Tone(models.TextChoices):
        NEUTRAL = 'neutral', 'Neutral Ivory'
        ROSE = 'rose', 'Dusty Rose / Teal'

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, allow_unicode=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='sections/', blank=True, null=True)
    tone = models.CharField(
        max_length=20,
        choices=Tone.choices,
        default=Tone.NEUTRAL,
    )
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    meta_title = models.CharField(max_length=160, blank=True, help_text='Optional custom SEO title')
    meta_description = models.TextField(max_length=320, blank=True, help_text='Optional custom SEO meta description')

    class Meta:
        ordering = ('sort_order', 'name', 'id')

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('catalog:section_detail', kwargs={'section_slug': self.slug})

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        return static(PLACEHOLDER_STATIC_PATH)


class Category(models.Model):
    """Product category linked to a dynamic Section."""

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, allow_unicode=True)
    section = models.ForeignKey(
        Section,
        on_delete=models.PROTECT,
        related_name='categories',
    )
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    meta_title = models.CharField(max_length=160, blank=True, help_text='Optional custom SEO title')
    meta_description = models.TextField(max_length=320, blank=True, help_text='Optional custom SEO meta description')

    class Meta:
        ordering = ('section__sort_order', 'sort_order', 'name')
        verbose_name_plural = 'Categories'

    def __str__(self):
        return f'{self.name} ({self.section.name})'

    def get_absolute_url(self):
        return reverse('catalog:category_detail', kwargs={'category_slug': self.slug})

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        return static(PLACEHOLDER_STATIC_PATH)

    @property
    def persian_section_label(self):
        return self.section.name


class Product(models.Model):
    """Storefront product belonging to a Category."""

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, allow_unicode=True)
    sku = models.CharField(max_length=40, unique=True)
    description = models.TextField(blank=True)
    material = models.CharField(max_length=120, blank=True)
    price = models.PositiveIntegerField(help_text='Price in Toman')
    compare_at_price = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text='Optional original price before discount (Toman)',
    )
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    meta_title = models.CharField(max_length=160, blank=True, help_text='Optional custom SEO title')
    meta_description = models.TextField(max_length=320, blank=True, help_text='Optional custom SEO meta description')
    created_at = JalaliDateTimeField(auto_now_add=True)
    updated_at = JalaliDateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at', 'id')

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('catalog:product_detail', kwargs={'slug': self.slug})

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        return static(PLACEHOLDER_STATIC_PATH)

    def get_gallery_items(self):
        """Return ordered gallery image dicts for the product detail view."""
        items = []
        if self.image:
            items.append(
                {
                    'url': self.image.url,
                    'alt': self.name,
                    'caption': 'نمای اصلی',
                }
            )

        if hasattr(self, '_prefetched_objects_cache') and 'gallery_images' in self._prefetched_objects_cache:
            gallery_qs = [img for img in self.gallery_images.all() if img.is_active]
        else:
            gallery_qs = self.gallery_images.filter(is_active=True)

        for idx, img in enumerate(gallery_qs, start=1):
            items.append(
                {
                    'url': img.image_url,
                    'alt': img.alt_text or f'{self.name} - تصویر {idx}',
                    'caption': img.alt_text or f'تصویر {idx}',
                }
            )

        if not items:
            items.append(
                {
                    'url': self.image_url,
                    'alt': self.name,
                    'caption': 'نمای اصلی',
                }
            )
        return items

    @property
    def total_stock(self):
        if hasattr(self, '_prefetched_objects_cache') and 'variants' in self._prefetched_objects_cache:
            return sum(v.stock for v in self.variants.all() if v.is_active)
        agg = self.variants.filter(is_active=True).aggregate(total=Sum('stock'))
        return agg['total'] or 0

    @property
    def in_stock(self):
        return self.total_stock > 0

    @property
    def discount_percent(self):
        if self.compare_at_price and self.compare_at_price > self.price:
            return round(((self.compare_at_price - self.price) / self.compare_at_price) * 100)
        return 0


class ProductVariant(models.Model):
    """Size and color variant for a product."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='variants',
    )
    size = models.CharField(max_length=30, default='Free Size')
    color = models.CharField(max_length=50, default='مشکی')
    stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('id',)
        unique_together = ('product', 'size', 'color')

    def __str__(self):
        return f'{self.product.name} - {self.size} / {self.color}'

    @property
    def label(self):
        return f'سایز {self.size} - رنگ {self.color}'


class ProductImage(models.Model):
    """Gallery image for a product detail page."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='gallery_images',
    )
    image = models.ImageField(upload_to='products/gallery/', blank=True, null=True)
    alt_text = models.CharField(max_length=160, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return f'{self.product.name} - Gallery #{self.sort_order or self.id}'

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        return static(PLACEHOLDER_STATIC_PATH)
