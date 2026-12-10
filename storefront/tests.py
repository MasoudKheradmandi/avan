import tempfile

from django.contrib import admin
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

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


class StorefrontDynamicCMSTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_store')

    def test_storefront_models_registered_in_admin_and_story_table_name(self):
        for model in (SiteSettings, HeaderMenuItem, FooterColumn, HeroBanner, PromoMediaBanner, StoryHighlight, Story):
            self.assertIn(model, admin.site._registry)
        self.assertEqual(Story._meta.db_table, 'story')

    def test_dynamic_site_settings_header_footer_banners_and_stories(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            local_storages = {
                'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
            }
            with override_settings(MEDIA_ROOT=tmp_media, MEDIA_URL='/media/', STORAGES=local_storages):
                self._run_dynamic_cms_assertions()

    def _run_dynamic_cms_assertions(self):
        settings_obj = SiteSettings.objects.first()
        settings_obj.brand_name = 'AVAN TEST'
        settings_obj.announcement_text = 'تخفیف ویژه تست'
        settings_obj.announcement_bg_color = '#541212'
        settings_obj.announcement_text_color = '#FFFEFC'
        settings_obj.footer_copyright = 'کپی‌رایت سفارشی تست'
        settings_obj.save()

        HeaderMenuItem.objects.create(title='لینک سفارشی هدر', url='/custom-header/', sort_order=99)
        col = FooterColumn.objects.create(title='ستون تست فوتر', sort_order=99)
        FooterLink.objects.create(column=col, title='لینک تست فوتر', url='/custom-footer/', sort_order=1)

        HeroBanner.objects.create(
            placement=HeroBanner.Placement.HERO,
            title='بنر جدید ادمین',
            primary_cta_text='مشاهده بنر',
            primary_cta_url='/products/',
            sort_order=2,
        )

        active_highlight = StoryHighlight.objects.create(
            title='هایلایت ویدیویی',
            ring_style=StoryHighlight.RingStyle.TEAL,
            sort_order=99,
            is_active=True,
        )
        Story.objects.create(
            highlight=active_highlight,
            caption='استوری اول تصویر',
            media_type=Story.MediaType.IMAGE,
            sort_order=1,
            is_active=True,
        )
        Story.objects.create(
            highlight=active_highlight,
            caption='استوری دوم ویدیو',
            media_type=Story.MediaType.VIDEO,
            video=SimpleUploadedFile('clip.mp4', b'fake-mp4-data', content_type='video/mp4'),
            sort_order=2,
            is_active=True,
        )
        inactive_highlight = StoryHighlight.objects.create(
            title='هایلایت غیرفعال',
            is_active=False,
            sort_order=100,
        )
        Story.objects.create(highlight=inactive_highlight, caption='نباید دیده شود', is_active=True)

        PromoMediaBanner.objects.create(
            title='گیف تبلیغاتی تست',
            media_file=SimpleUploadedFile('promo.gif', b'GIF89a', content_type='image/gif'),
            target_url='/products/',
            is_active=True,
        )

        res = self.client.get(reverse('catalog:home'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'AVAN TEST')
        self.assertContains(res, 'تخفیف ویژه تست')
        self.assertContains(res, 'background-color: #541212;')
        self.assertContains(res, 'color: #FFFEFC;')
        self.assertContains(res, 'کپی‌رایت سفارشی تست')
        self.assertContains(res, 'لینک سفارشی هدر')
        self.assertContains(res, 'ستون تست فوتر')
        self.assertContains(res, 'لینک تست فوتر')
        self.assertContains(res, 'بنر جدید ادمین')
        self.assertContains(res, 'data-hero-dot')
        self.assertContains(res, 'هایلایت ویدیویی')
        self.assertContains(res, 'گیف تبلیغاتی تست')
        self.assertContains(res, 'promo-media-img')
        self.assertContains(res, 'story-highlights-data')
        self.assertContains(res, 'data-story-modal')
        self.assertNotContains(res, 'هایلایت غیرفعال')

        highlights_payload = res.context['story_highlights_data']
        highlight_entry = next(h for h in highlights_payload if h['title'] == 'هایلایت ویدیویی')
        self.assertEqual(len(highlight_entry['stories']), 2)
        self.assertEqual(highlight_entry['stories'][0]['caption'], 'استوری اول تصویر')
        self.assertEqual(highlight_entry['stories'][0]['media_type'], 'image')
        self.assertEqual(highlight_entry['stories'][1]['caption'], 'استوری دوم ویدیو')
        self.assertEqual(highlight_entry['stories'][1]['media_type'], 'video')
        self.assertIn('clip', highlight_entry['stories'][1]['media_url'])
