from django import forms
from django.contrib import admin

from .models import (
    FooterColumn,
    FooterLink,
    HeaderMenuItem,
    HeroBanner,
    PromoMediaBanner,
    SiteSettings,
    Story,
    StoryHighlight,
)


class SiteSettingsAdminForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = '__all__'
        widgets = {
            'announcement_bg_color': forms.TextInput(
                attrs={'type': 'color', 'style': 'width: 72px; height: 36px; padding: 2px; cursor: pointer;'}
            ),
            'announcement_text_color': forms.TextInput(
                attrs={'type': 'color', 'style': 'width: 72px; height: 36px; padding: 2px; cursor: pointer;'}
            ),
        }


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    form = SiteSettingsAdminForm
    list_display = (
        'brand_name',
        'brand_tagline',
        'shipping_cost',
        'show_announcement',
        'announcement_bg_color',
        'show_promo_banner',
        'is_active',
        'updated_at',
    )
    list_filter = ('is_active', 'show_announcement', 'show_promo_banner')
    fieldsets = (
        ('Brand & Logo', {'fields': ('brand_name', 'brand_tagline', 'logo', 'logo_alt', 'is_active')}),
        ('Orders & Shipping', {'fields': ('shipping_cost',)}),
        (
            'Header & Search',
            {
                'fields': (
                    'show_announcement',
                    'announcement_text',
                    'announcement_bg_color',
                    'announcement_text_color',
                    'search_placeholder',
                )
            },
        ),
        (
            'Promo Banner',
            {
                'fields': (
                    'show_promo_banner',
                    'promo_eyebrow',
                    'promo_title',
                    'promo_description',
                    'promo_cta_text',
                    'promo_cta_url',
                )
            },
        ),
        ('Footer Texts', {'fields': ('footer_about', 'footer_copyright', 'footer_note')}),
        (
            'SEO & Social Sharing',
            {
                'fields': ('seo_title', 'seo_description', 'og_image', 'google_site_verification'),
                'classes': ('collapse',),
            },
        ),
    )


@admin.register(HeaderMenuItem)
class HeaderMenuItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'url', 'sort_order', 'open_in_new_tab', 'is_active')
    list_editable = ('url', 'sort_order', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('title', 'url')


class FooterLinkInline(admin.TabularInline):
    model = FooterLink
    extra = 2
    fields = ('title', 'url', 'sort_order', 'open_in_new_tab', 'is_active')


@admin.register(FooterColumn)
class FooterColumnAdmin(admin.ModelAdmin):
    list_display = ('title', 'sort_order', 'is_active')
    list_editable = ('sort_order', 'is_active')
    list_filter = ('is_active',)
    inlines = [FooterLinkInline]


@admin.register(HeroBanner)
class HeroBannerAdmin(admin.ModelAdmin):
    list_display = ('title', 'placement', 'tone', 'sort_order', 'is_active')
    list_filter = ('placement', 'tone', 'is_active')
    list_editable = ('sort_order', 'is_active')
    search_fields = ('title', 'eyebrow', 'subtitle')
    fieldsets = (
        (None, {'fields': ('placement', 'tone', 'eyebrow', 'title', 'subtitle', 'image')}),
        (
            'Actions & Ordering',
            {
                'fields': (
                    'primary_cta_text',
                    'primary_cta_url',
                    'secondary_cta_text',
                    'secondary_cta_url',
                    'sort_order',
                    'is_active',
                )
            },
        ),
    )


class StoryInline(admin.TabularInline):
    model = Story
    extra = 2
    fields = ('media_type', 'image', 'video', 'caption', 'duration_seconds', 'sort_order', 'is_active')


@admin.register(StoryHighlight)
class StoryHighlightAdmin(admin.ModelAdmin):
    list_display = ('title', 'ring_style', 'sort_order', 'is_active', 'story_count')
    list_editable = ('ring_style', 'sort_order', 'is_active')
    list_filter = ('ring_style', 'is_active')
    search_fields = ('title',)
    inlines = [StoryInline]

    def story_count(self, obj):
        return obj.stories.count()
    story_count.short_description = 'Stories'


@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    list_display = ('highlight', 'media_type', 'caption', 'sort_order', 'is_active')
    list_editable = ('sort_order', 'is_active')
    list_filter = ('highlight', 'media_type', 'is_active')
    search_fields = ('highlight__title', 'caption')


@admin.register(PromoMediaBanner)
class PromoMediaBannerAdmin(admin.ModelAdmin):
    list_display = ('title', 'media_file', 'target_url', 'sort_order', 'open_in_new_tab', 'is_active')
    list_editable = ('sort_order', 'is_active')
    list_filter = ('is_active', 'open_in_new_tab')
    search_fields = ('title', 'target_url')
