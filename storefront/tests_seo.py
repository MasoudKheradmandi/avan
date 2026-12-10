import json
import re
import xml.etree.ElementTree as ET

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from catalog.models import Category, Product, Section
from storefront.models import SiteSettings


class StorefrontSEOTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_store')

    def test_robots_txt_includes_disallows_and_absolute_sitemap(self):
        res = self.client.get('/robots.txt')
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res['Content-Type'].startswith('text/plain'))
        body = res.content.decode('utf-8')
        self.assertIn('User-agent: *', body)
        self.assertIn('Allow: /', body)
        self.assertIn('Disallow: /admin/', body)
        self.assertIn('Disallow: /accounts/', body)
        self.assertIn('Disallow: /cart/', body)
        self.assertIn('Disallow: /orders/', body)
        self.assertIn('Disallow: /*?q=', body)
        self.assertIn('Sitemap: http://testserver/sitemap.xml', body)

        with override_settings(SITE_URL='https://livena.ir', ADMIN_URL='secret-panel/'):
            custom_res = self.client.get('/robots.txt')
        custom_body = custom_res.content.decode('utf-8')
        self.assertIn('Disallow: /secret-panel/', custom_body)
        self.assertIn('Sitemap: https://livena.ir/sitemap.xml', custom_body)

    def test_sitemap_xml_contains_only_active_canonical_urls(self):
        inactive_product = Product.objects.create(
            category=Category.objects.first(),
            name='محصول غیرفعال تست',
            slug='inactive-seo-product',
            sku='SEO-INACTIVE-1',
            price=100000,
            is_active=False,
        )
        inactive_cat = Category.objects.create(
            name='دسته غیرفعال',
            slug='inactive-seo-cat',
            section=Section.objects.first(),
            is_active=False,
        )

        with override_settings(SITE_URL='https://livena.ir'):
            res = self.client.get('/sitemap.xml')
        self.assertEqual(res.status_code, 200)
        self.assertIn('xml', res['Content-Type'])

        root = ET.fromstring(res.content)
        ns = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        locs = [el.text for el in root.findall('.//sm:loc', ns)]

        self.assertIn('https://livena.ir/', locs)
        self.assertIn('https://livena.ir/products/', locs)
        self.assertIn('https://livena.ir/section/clothing/', locs)
        self.assertIn('https://livena.ir/category/coats-mantos/', locs)
        self.assertIn('https://livena.ir/product/linen-diplomat-shirt/', locs)

        self.assertNotIn('https://livena.ir/clothing/', locs)
        self.assertNotIn('https://livena.ir/accessories/', locs)
        self.assertNotIn(f'https://livena.ir{inactive_product.get_absolute_url()}', locs)
        self.assertNotIn(f'https://livena.ir{inactive_cat.get_absolute_url()}', locs)

    def test_manifest_and_favicon_endpoints(self):
        manifest_res = self.client.get('/manifest.webmanifest')
        self.assertEqual(manifest_res.status_code, 200)
        self.assertIn('application/manifest+json', manifest_res['Content-Type'])
        data = json.loads(manifest_res.content.decode('utf-8'))
        self.assertEqual(data['lang'], 'fa')
        self.assertEqual(data['dir'], 'rtl')
        self.assertEqual(data['start_url'], '/')

        favicon_res = self.client.get('/favicon.ico')
        self.assertEqual(favicon_res.status_code, 302)
        self.assertIn('images/favicon.svg', favicon_res['Location'])

    def test_home_seo_meta_tags_and_json_ld(self):
        settings_obj = SiteSettings.objects.first()
        settings_obj.seo_title = 'لیونا | فروشگاه آنلاین پوشاک و اکسسوری'
        settings_obj.seo_description = 'خرید آنلاین پوشاک و اکسسوری مینیمال از فروشگاه لیونا.'
        settings_obj.google_site_verification = 'verify-token-123'
        settings_obj.save()

        with override_settings(SITE_URL='https://livena.ir'):
            res = self.client.get(reverse('catalog:home'))
        self.assertEqual(res.status_code, 200)
        html = res.content.decode('utf-8')

        self.assertIn('<title>لیونا | فروشگاه آنلاین پوشاک و اکسسوری</title>', html)
        self.assertIn('<meta name="description" content="خرید آنلاین پوشاک و اکسسوری مینیمال از فروشگاه لیونا.">', html)
        self.assertIn('<meta name="robots" content="index, follow">', html)
        self.assertIn('<meta name="google-site-verification" content="verify-token-123">', html)
        self.assertIn('<link rel="canonical" href="https://livena.ir/">', html)
        self.assertIn('<meta property="og:locale" content="fa_IR">', html)
        self.assertIn('<meta property="og:url" content="https://livena.ir/">', html)
        self.assertIn('<h1 class="sr-only">', html)

        schemas = self._extract_json_ld(html)
        schema_types = {s.get('@type') for s in schemas}
        self.assertIn('OnlineStore', schema_types)
        self.assertIn('WebSite', schema_types)
        website = next(s for s in schemas if s.get('@type') == 'WebSite')
        self.assertEqual(website['potentialAction']['@type'], 'SearchAction')
        self.assertIn('?q={search_term_string}', website['potentialAction']['target']['urlTemplate'])

    def test_section_alias_canonical_and_filtered_pages_noindex(self):
        with override_settings(SITE_URL='https://livena.ir'):
            alias_res = self.client.get(reverse('catalog:clothing_list'))
            filtered_res = self.client.get(reverse('catalog:product_list'), {'q': 'کمربند'})
            sorted_res = self.client.get(
                reverse('catalog:category_detail', kwargs={'category_slug': 'coats-mantos'}),
                {'sort': 'price_asc'},
            )

        alias_html = alias_res.content.decode('utf-8')
        self.assertIn('<link rel="canonical" href="https://livena.ir/section/clothing/">', alias_html)
        self.assertIn('<meta name="robots" content="index, follow">', alias_html)

        filtered_html = filtered_res.content.decode('utf-8')
        self.assertIn('<meta name="robots" content="noindex, follow">', filtered_html)
        self.assertIn('<link rel="canonical" href="https://livena.ir/products/">', filtered_html)

        sorted_html = sorted_res.content.decode('utf-8')
        self.assertIn('<meta name="robots" content="noindex, follow">', sorted_html)
        self.assertIn('<link rel="canonical" href="https://livena.ir/category/coats-mantos/">', sorted_html)

    def test_product_detail_seo_meta_breadcrumb_and_product_schema(self):
        product = Product.objects.get(slug='linen-diplomat-shirt')
        product.meta_title = 'خرید شومیز لینن یقه دیپلمات | لیونا'
        product.meta_description = 'شومیز لینن خنک و باکیفیت مناسب استایل روزمره.'
        product.save()

        with override_settings(SITE_URL='https://livena.ir'):
            res = self.client.get(product.get_absolute_url())
        self.assertEqual(res.status_code, 200)
        html = res.content.decode('utf-8')

        self.assertIn('<title>خرید شومیز لینن یقه دیپلمات | لیونا</title>', html)
        self.assertIn('<meta name="description" content="شومیز لینن خنک و باکیفیت مناسب استایل روزمره.">', html)
        self.assertIn('<meta property="og:type" content="product">', html)
        self.assertIn(f'<meta property="product:price:amount" content="{product.price}">', html)
        self.assertIn('<link rel="canonical" href="https://livena.ir/product/linen-diplomat-shirt/">', html)
        self.assertIn('class="breadcrumb"', html)

        schemas = self._extract_json_ld(html)
        schema_types = {s.get('@type') for s in schemas}
        self.assertEqual(schema_types, {'BreadcrumbList', 'Product'})
        prod_schema = next(s for s in schemas if s.get('@type') == 'Product')
        self.assertEqual(prod_schema['sku'], product.sku)
        self.assertEqual(prod_schema['offers']['priceCurrency'], 'IRR')
        self.assertEqual(prod_schema['offers']['price'], product.price * 10)
        self.assertEqual(prod_schema['offers']['availability'], 'https://schema.org/InStock')

    def test_private_routes_return_noindex_headers_and_meta(self):
        login_res = self.client.get(reverse('accounts:login'))
        self.assertEqual(login_res.status_code, 200)
        self.assertEqual(login_res.headers.get('X-Robots-Tag'), 'noindex, nofollow')
        self.assertIn('<meta name="robots" content="noindex, nofollow">', login_res.content.decode('utf-8'))

        cart_res = self.client.get(reverse('cart:detail'))
        self.assertEqual(cart_res.status_code, 200)
        self.assertEqual(cart_res.headers.get('X-Robots-Tag'), 'noindex, nofollow')
        self.assertIn('<meta name="robots" content="noindex, nofollow">', cart_res.content.decode('utf-8'))

        admin_res = self.client.get('/admin/login/')
        self.assertEqual(admin_res.status_code, 200)
        self.assertEqual(admin_res.headers.get('X-Robots-Tag'), 'noindex, nofollow')

    def test_404_page_renders_with_noindex(self):
        res = self.client.get('/product/non-existent-slug-xyz/')
        self.assertEqual(res.status_code, 404)
        html = res.content.decode('utf-8')
        self.assertIn('صفحه مورد نظر پیدا نشد', html)
        self.assertIn('<meta name="robots" content="noindex, follow">', html)

    @staticmethod
    def _extract_json_ld(html: str) -> list[dict]:
        matches = re.findall(
            r'<script type="application/ld\+json">(.*?)</script>',
            html,
            flags=re.DOTALL,
        )
        return [json.loads(m) for m in matches]
