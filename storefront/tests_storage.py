import io
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from django.core.exceptions import ImproperlyConfigured
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from catalog.models import Category, Product, ProductImage, Section
from config.storage import ArvanCloudS3Storage, get_arvan_s3_client
from storefront.models import HeroBanner, PromoMediaBanner, SiteSettings, Story, StoryHighlight

ARVAN_TEST_STORAGES = {
    'default': {'BACKEND': 'config.storage.ArvanCloudS3Storage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}

ARVAN_TEST_SETTINGS = {
    'USE_S3': True,
    'AWS_ACCESS_KEY_ID': 'test-arvan-access-key',
    'AWS_SECRET_ACCESS_KEY': 'test-arvan-secret-key',
    'AWS_STORAGE_BUCKET_NAME': 'avan-media-bucket',
    'AWS_S3_REGION_NAME': 'ir-thr-at1',
    'AWS_S3_ENDPOINT_URL': 'https://s3.ir-thr-at1.arvanstorage.ir',
    'AWS_S3_CUSTOM_DOMAIN': None,
    'AWS_LOCATION': 'media',
    'AWS_DEFAULT_ACL': 'public-read',
    'AWS_QUERYSTRING_AUTH': False,
    'AWS_S3_ADDRESSING_STYLE': 'path',
    'AWS_S3_SIGNATURE_VERSION': 's3v4',
    'AWS_S3_FILE_OVERWRITE': False,
    'STORAGES': ARVAN_TEST_STORAGES,
}


def _make_test_png(name: str = 'sample.png') -> SimpleUploadedFile:
    buf = io.BytesIO()
    Image.new('RGB', (2, 2), color=(180, 120, 100)).save(buf, format='PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


class ArvanCloudS3StorageTests(TestCase):
    @override_settings(
        USE_S3=True,
        AWS_ACCESS_KEY_ID='',
        AWS_SECRET_ACCESS_KEY='',
        AWS_STORAGE_BUCKET_NAME='',
        AWS_S3_ENDPOINT_URL='https://s3.ir-thr-at1.arvanstorage.ir',
        STORAGES=ARVAN_TEST_STORAGES,
    )
    def test_missing_arvan_credentials_raise_improperly_configured(self):
        with self.assertRaises(ImproperlyConfigured) as ctx:
            ArvanCloudS3Storage()
        msg = str(ctx.exception)
        self.assertIn('AWS_ACCESS_KEY_ID', msg)
        self.assertIn('AWS_SECRET_ACCESS_KEY', msg)
        self.assertIn('AWS_STORAGE_BUCKET_NAME', msg)

    @override_settings(**ARVAN_TEST_SETTINGS)
    def test_arvan_client_config_and_url_generation(self):
        storage = ArvanCloudS3Storage()
        self.assertEqual(storage.client_config.s3.get('addressing_style'), 'path')
        self.assertEqual(storage.client_config.signature_version, 's3v4')
        self.assertEqual(storage.client_config.request_checksum_calculation, 'when_required')
        self.assertEqual(storage.client_config.response_checksum_validation, 'when_required')
        self.assertEqual(storage.default_acl, 'public-read')
        self.assertFalse(storage.querystring_auth)
        self.assertFalse(storage.file_overwrite)

        url = storage.url('products/dress.png')
        self.assertEqual(
            url,
            'https://s3.ir-thr-at1.arvanstorage.ir/avan-media-bucket/media/products/dress.png',
        )

    @override_settings(**{**ARVAN_TEST_SETTINGS, 'AWS_S3_CUSTOM_DOMAIN': 'cdn.livena.ir'})
    def test_custom_domain_url_generation(self):
        storage = ArvanCloudS3Storage()
        self.assertEqual(
            storage.url('stories/videos/reel.mp4'),
            'https://cdn.livena.ir/media/stories/videos/reel.mp4',
        )

    @override_settings(**ARVAN_TEST_SETTINGS)
    def test_get_arvan_s3_client_uses_arvan_endpoint_and_config(self):
        client = get_arvan_s3_client()
        self.assertEqual(client.meta.endpoint_url, 'https://s3.ir-thr-at1.arvanstorage.ir')
        self.assertEqual(client.meta.config.s3.get('addressing_style'), 'path')
        self.assertEqual(client.meta.config.signature_version, 's3v4')

    @override_settings(**ARVAN_TEST_SETTINGS)
    def test_all_admin_media_models_save_to_arvan_s3_and_resolve_urls(self):
        uploaded_objects = []

        def fake_save(storage_self, name, content):
            cleaned = name.replace('\\', '/').lstrip('/')
            params = storage_self._get_write_parameters(cleaned, content)
            uploaded_objects.append((cleaned, params, content.read()))
            return cleaned

        with patch.object(ArvanCloudS3Storage, '_save', new=fake_save), patch.object(
            ArvanCloudS3Storage, 'exists', return_value=False
        ):
            sec = Section.objects.create(
                name='پوشاک',
                slug='clothing-arvan',
                image=_make_test_png('sec.png'),
            )
            cat = Category.objects.create(
                name='شومیز',
                slug='shirt-arvan',
                section=sec,
                image=_make_test_png('cat.png'),
            )
            prod = Product.objects.create(
                category=cat,
                name='شومیز آروان',
                slug='arvan-shirt',
                sku='ARV-01',
                price=1500000,
                image=_make_test_png('prod.png'),
            )
            prod_img = ProductImage.objects.create(
                product=prod,
                image=_make_test_png('gallery.png'),
            )
            site = SiteSettings.objects.create(
                brand_name='LIVENA',
                logo=_make_test_png('logo.png'),
                is_active=True,
            )
            banner = HeroBanner.objects.create(
                title='بنر تست',
                image=_make_test_png('banner.png'),
            )
            highlight = StoryHighlight.objects.create(
                title='هایلایت تست',
                background_image=_make_test_png('hl.png'),
            )
            story_img = Story.objects.create(
                highlight=highlight,
                caption='استوری تصویر',
                media_type=Story.MediaType.IMAGE,
                image=_make_test_png('story.png'),
            )
            story_vid = Story.objects.create(
                highlight=highlight,
                caption='استوری ویدیو',
                media_type=Story.MediaType.VIDEO,
                video=SimpleUploadedFile('story.mp4', b'mp4bytes', content_type='video/mp4'),
            )
            promo = PromoMediaBanner.objects.create(
                title='بنر گیف',
                media_file=SimpleUploadedFile('promo.gif', b'GIF89a', content_type='image/gif'),
            )

        self.assertEqual(len(uploaded_objects), 10)
        uploaded_keys = {key for key, _, _ in uploaded_objects}
        self.assertEqual(
            uploaded_keys,
            {
                'sections/sec.png',
                'categories/cat.png',
                'products/prod.png',
                'products/gallery/gallery.png',
                'site/logos/logo.png',
                'site/banners/banner.png',
                'stories/highlights/hl.png',
                'stories/images/story.png',
                'stories/videos/story.mp4',
                'site/promos/promo.gif',
            },
        )
        for key, params, payload in uploaded_objects:
            self.assertEqual(params.get('ACL'), 'public-read')
            self.assertEqual(params.get('CacheControl'), 'max-age=86400')
            self.assertTrue(len(payload) > 0, f'Empty payload for {key}')

        base = 'https://s3.ir-thr-at1.arvanstorage.ir/avan-media-bucket/media/'
        self.assertEqual(sec.image_url, base + 'sections/sec.png')
        self.assertEqual(cat.image_url, base + 'categories/cat.png')
        self.assertEqual(prod.image_url, base + 'products/prod.png')
        self.assertEqual(prod_img.image_url, base + 'products/gallery/gallery.png')
        self.assertEqual(site.logo_url, base + 'site/logos/logo.png')
        self.assertEqual(banner.image_url, base + 'site/banners/banner.png')
        self.assertEqual(highlight.background_url, base + 'stories/highlights/hl.png')
        self.assertEqual(story_img.media_url, base + 'stories/images/story.png')
        self.assertEqual(story_vid.media_url, base + 'stories/videos/story.mp4')
        self.assertEqual(promo.media_url, base + 'site/promos/promo.gif')

    @override_settings(**ARVAN_TEST_SETTINGS)
    def test_sync_media_to_arvan_command(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            sample_dir = Path(tmp_media) / 'products'
            sample_dir.mkdir(parents=True)
            (sample_dir / 'existing.png').write_bytes(b'png-bytes')

            mock_client = MagicMock()
            saved_names = []

            def fake_save(storage_self, name, content):
                saved_names.append((name, content.read()))
                return name

            with override_settings(MEDIA_ROOT=tmp_media):
                with patch('storefront.management.commands.sync_media_to_arvan.get_arvan_s3_client', return_value=mock_client):
                    with patch.object(ArvanCloudS3Storage, 'exists', return_value=False):
                        with patch.object(ArvanCloudS3Storage, '_save', new=fake_save):
                            call_command('sync_media_to_arvan')

            mock_client.head_bucket.assert_called_once_with(Bucket='avan-media-bucket')
            self.assertEqual(saved_names, [('products/existing.png', b'png-bytes')])
