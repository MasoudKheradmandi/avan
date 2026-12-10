from django.contrib import admin

from .models import Category, Product, ProductImage, ProductVariant, Section


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'tone', 'sort_order', 'is_active')
    list_filter = ('tone', 'is_active')
    list_editable = ('tone', 'sort_order', 'is_active')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('sort_order', 'name')
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'description', 'image', 'tone', 'sort_order', 'is_active')}),
        ('SEO', {'fields': ('meta_title', 'meta_description'), 'classes': ('collapse',)}),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'section', 'slug', 'sort_order', 'is_active')
    list_filter = ('section', 'is_active')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('section__sort_order', 'sort_order', 'name')
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'section', 'description', 'image', 'sort_order', 'is_active')}),
        ('SEO', {'fields': ('meta_title', 'meta_description'), 'classes': ('collapse',)}),
    )


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 2
    fields = ('image', 'alt_text', 'sort_order', 'is_active')


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ('size', 'color', 'stock', 'is_active')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'category', 'price', 'total_stock', 'is_featured', 'is_active')
    list_filter = ('category__section', 'category', 'is_featured', 'is_active', 'created_at')
    search_fields = ('name', 'sku', 'description')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline, ProductVariantInline]
    list_editable = ('price', 'is_featured', 'is_active')
    fieldsets = (
        (
            None,
            {
                'fields': (
                    'category',
                    'name',
                    'slug',
                    'sku',
                    'description',
                    'material',
                    'price',
                    'compare_at_price',
                    'image',
                    'is_featured',
                    'is_active',
                )
            },
        ),
        ('SEO', {'fields': ('meta_title', 'meta_description'), 'classes': ('collapse',)}),
    )
