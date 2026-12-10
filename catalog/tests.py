from django.conf import settings
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from catalog.models import Category, Product, ProductVariant, Section


class CatalogAndAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_store')

    def test_seeded_products_and_separate_accessory_category(self):
        clothing_count = Product.objects.filter(category__section__slug='clothing').count()
        accessory_count = Product.objects.filter(category__section__slug='accessory').count()
        self.assertGreater(clothing_count, 0)
        self.assertGreater(accessory_count, 0)

    def test_fixed_placeholder_image_used_when_no_image_uploaded(self):
        product = Product.objects.first()
        self.assertFalse(product.image)
        self.assertTrue(product.image_url.endswith('images/product-placeholder.svg'))

    def test_home_clothing_and_accessories_pages_render(self):
        home_res = self.client.get(reverse('catalog:home'))
        self.assertEqual(home_res.status_code, 200)
        self.assertContains(home_res, 'بخش پوشاک و لباس')
        self.assertContains(home_res, 'بخش اکسسوری')
        self.assertContains(home_res, 'cat-card-media')
        self.assertContains(home_res, 'images/product-placeholder.svg')
        self.assertContains(home_res, 'دسته‌بندی‌های لباس و پوشاک')
        self.assertContains(home_res, 'دسته‌بندی‌های اکسسوری')
        self.assertContains(home_res, 'Vazirmatn')
        self.assertContains(home_res, 'mobile-bottom-nav')
        self.assertContains(home_res, 'story-strip')
        self.assertContains(home_res, 'LIVENA')
        self.assertContains(home_res, 'hero-full-img')
        self.assertContains(home_res, 'trust-card-bar')
        self.assertEqual(home_res.content.decode().count('class="header-search"'), 1)

        clothing_res = self.client.get(reverse('catalog:clothing_list'))
        self.assertEqual(clothing_res.status_code, 200)
        self.assertContains(clothing_res, 'شومیز لینن یقه دیپلمات')
        self.assertNotContains(clothing_res, 'کیف دوشی چرم مصنوعی مینیمال')

        acc_res = self.client.get(reverse('catalog:accessory_list'))
        self.assertEqual(acc_res.status_code, 200)
        self.assertContains(acc_res, 'کیف دوشی چرم مصنوعی مینیمال')
        self.assertNotContains(acc_res, 'شومیز لینن یقه دیپلمات')

    def test_product_detail_and_search(self):
        product = Product.objects.get(slug='linen-diplomat-shirt')
        detail_res = self.client.get(product.get_absolute_url())
        self.assertEqual(detail_res.status_code, 200)
        self.assertContains(detail_res, product.name)
        self.assertContains(detail_res, 'data-product-gallery')
        self.assertContains(detail_res, 'detail-gallery-thumbs')
        self.assertEqual(detail_res.content.decode().count('data-gallery-thumb'), 3)

        search_res = self.client.get(reverse('catalog:product_list'), {'q': 'کمربند'})
        self.assertEqual(search_res.status_code, 200)
        self.assertContains(search_res, 'کمربند چرمی سگک مات')

    def test_category_custom_sort_dropdown_and_ordering(self):
        url = reverse('catalog:category_detail', kwargs={'category_slug': 'coats-mantos'})
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'data-sort-dropdown')
        self.assertContains(res, 'data-sort-option="newest"')
        self.assertContains(res, 'data-sort-option="price_asc"')
        self.assertContains(res, 'data-sort-option="price_desc"')

        asc_res = self.client.get(url, {'sort': 'price_asc'})
        self.assertEqual(asc_res.status_code, 200)
        asc_products = list(asc_res.context['products'])
        self.assertLessEqual(asc_products[0].price, asc_products[-1].price)

        desc_res = self.client.get(url, {'sort': 'price_desc'})
        self.assertEqual(desc_res.status_code, 200)
        desc_products = list(desc_res.context['products'])
        self.assertGreaterEqual(desc_products[0].price, desc_products[-1].price)

    def test_dynamic_new_section_renders_across_site_without_hardcoding(self):
        shoes_section = Section.objects.create(
            name='کفش و کتانی',
            slug='shoes',
            description='انواع کفش روزمره و رسمی',
            sort_order=3,
        )
        sneakers_cat = Category.objects.create(
            name='کتانی ورزشی',
            slug='sneakers',
            section=shoes_section,
        )
        shoe_product = Product.objects.create(
            category=sneakers_cat,
            name='کتانی سفید مینیمال',
            slug='minimal-white-sneaker',
            sku='SHOE-01',
            price=2400000,
        )
        ProductVariant.objects.create(product=shoe_product, size='40', color='سفید', stock=5)

        home_res = self.client.get(reverse('catalog:home'))
        self.assertEqual(home_res.status_code, 200)
        self.assertContains(home_res, 'دسته‌بندی‌های کفش و کتانی')
        self.assertContains(home_res, 'کتانی ورزشی')
        self.assertContains(home_res, 'تازه‌های کفش و کتانی')
        self.assertContains(home_res, 'کتانی سفید مینیمال')

        sec_res = self.client.get(shoes_section.get_absolute_url())
        self.assertEqual(sec_res.status_code, 200)
        self.assertContains(sec_res, 'کفش و کتانی')
        self.assertContains(sec_res, 'کتانی سفید مینیمال')
        self.assertNotContains(sec_res, 'شومیز لینن یقه دیپلمات')

    def test_django_admin_remains_english(self):
        self.assertEqual(settings.LANGUAGE_CODE, 'en-us')
        admin_login = self.client.get('/admin/login/')
        self.assertEqual(admin_login.status_code, 200)
        self.assertContains(admin_login, 'Django administration')
