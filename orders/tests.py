import jdatetime
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.urls import reverse

from catalog.models import Category, Product, ProductVariant, Section
from config.jalali import jalali_now
from orders.models import Order
from storefront.models import PromoMediaBanner, SiteSettings, Story, StoryHighlight

User = get_user_model()


class CartAndOrderFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(phone='09127778899', password='Password123!')
        self.section, _ = Section.objects.get_or_create(
            slug='accessory',
            defaults={'name': 'اکسسوری', 'tone': Section.Tone.ROSE},
        )
        self.category = Category.objects.create(
            name='کیف',
            slug='bags-test',
            section=self.section,
        )
        self.product = Product.objects.create(
            category=self.category,
            name='کیف چرم تست',
            slug='test-leather-bag',
            sku='TST-01',
            price=900000,
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            size='Free Size',
            color='مشکی',
            stock=3,
        )

    def test_add_to_cart_and_checkout_decrements_stock_and_updates_profile(self):
        add_res = self.client.post(
            reverse('cart:add'),
            {'variant_id': self.variant.id, 'quantity': 2},
            follow=True,
        )
        self.assertEqual(add_res.status_code, 200)
        self.assertContains(add_res, 'کیف چرم تست')

        self.client.force_login(self.user)
        checkout_res = self.client.post(
            reverse('orders:checkout'),
            {
                'first_name': 'مریم',
                'last_name': 'نوری',
                'province': 'اصفهان',
                'city': 'اصفهان',
                'address': 'خیابان چهارباغ، پلاک ۱۵',
                'postal_code': '8134567890',
                'note': 'لطفاً قبل از ارسال تماس بگیرید',
                'save_to_profile': 'on',
            },
            follow=True,
        )
        self.assertEqual(checkout_res.status_code, 200)

        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 1)

        order = Order.objects.get(user=self.user)
        self.assertEqual(order.first_name, 'مریم')
        self.assertEqual(order.last_name, 'نوری')
        self.assertEqual(order.recipient_name, 'مریم نوری')
        self.assertEqual(order.phone, '09127778899')
        self.assertEqual(order.province, 'اصفهان')
        self.assertEqual(order.city, 'اصفهان')
        self.assertEqual(order.address, 'خیابان چهارباغ، پلاک ۱۵')
        self.assertEqual(order.postal_code, '8134567890')
        self.assertEqual(order.note, 'لطفاً قبل از ارسال تماس بگیرید')
        self.assertEqual(order.total_amount, 1800000)
        self.assertContains(checkout_res, order.order_number)
        self.assertContains(checkout_res, 'اصفهان')

        self.user.refresh_from_db()
        self.assertEqual(self.user.full_name, 'مریم نوری')
        self.assertEqual(
            self.user.address,
            'اصفهان، اصفهان، خیابان چهارباغ، پلاک ۱۵ - کد پستی: 8134567890',
        )

        self.assertIsInstance(order.created_at, jdatetime.datetime)
        self.assertIsInstance(order.updated_at, jdatetime.datetime)
        jalali_prefix = f"AVN-{jalali_now().strftime('%y%m%d')}-"
        self.assertTrue(order.order_number.startswith(jalali_prefix))

        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT created_at, updated_at FROM orders_order WHERE id = %s',
                [order.id],
            )
            raw_created, raw_updated = cursor.fetchone()
        self.assertTrue(raw_created.startswith(str(jalali_now().year)))
        self.assertTrue(raw_updated.startswith(str(jalali_now().year)))

    def test_jalali_31st_day_months_and_storefront_models_and_admin_filters(self):
        # 1405-02-31 and 1405-04-31 do not exist in Gregorian (Feb/Apr have < 31 days)
        order_ordibehesht = Order.objects.create(
            user=self.user,
            recipient_name='سارا احمدی',
            phone='09127778899',
            shipping_address='تهران',
            total_amount=500000,
        )
        ordibehesht_31 = jdatetime.datetime(1405, 2, 31, 14, 30, 0)
        Order.objects.filter(pk=order_ordibehesht.pk).update(created_at=ordibehesht_31)
        order_ordibehesht.refresh_from_db()
        self.assertEqual(order_ordibehesht.created_at, ordibehesht_31)

        matched = Order.objects.filter(
            created_at__gte=jdatetime.datetime(1405, 2, 31, 0, 0, 0),
            created_at__lt=jdatetime.datetime(1405, 3, 1, 0, 0, 0),
        )
        self.assertEqual(list(matched), [order_ordibehesht])

        self.client.force_login(self.user)
        detail_res = self.client.get(order_ordibehesht.get_absolute_url())
        self.assertEqual(detail_res.status_code, 200)
        self.assertContains(detail_res, '۱۴۰۵/۰۲/۳۱ - ۱۴:۳۰')

        profile_res = self.client.get(reverse('accounts:profile'))
        self.assertEqual(profile_res.status_code, 200)
        self.assertContains(profile_res, '۱۴۰۵/۰۲/۳۱ - ۱۴:۳۰')

        site_settings = SiteSettings.objects.create(brand_name='TEST')
        highlight = StoryHighlight.objects.create(title='تست')
        story = Story.objects.create(highlight=highlight, caption='کپشن')
        promo = PromoMediaBanner.objects.create(title='بنر')
        self.assertIsInstance(self.product.created_at, jdatetime.datetime)
        self.assertIsInstance(self.product.updated_at, jdatetime.datetime)
        self.assertIsInstance(site_settings.updated_at, jdatetime.datetime)
        self.assertIsInstance(highlight.created_at, jdatetime.datetime)
        self.assertIsInstance(story.created_at, jdatetime.datetime)
        self.assertIsInstance(promo.created_at, jdatetime.datetime)

        admin_user = User.objects.create_superuser(phone='09128887766', password='Password123!')
        self.client.force_login(admin_user)
        for url in (
            reverse('admin:orders_order_changelist'),
            reverse('admin:orders_order_change', args=[order_ordibehesht.id]),
            reverse('admin:catalog_product_changelist'),
            reverse('admin:storefront_sitesettings_changelist'),
        ):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200)

    def test_checkout_form_fields_and_required_validation(self):
        self.client.post(reverse('cart:add'), {'variant_id': self.variant.id, 'quantity': 1})
        self.client.force_login(self.user)

        get_res = self.client.get(reverse('orders:checkout'))
        self.assertEqual(get_res.status_code, 200)
        for label in ('نام', 'نام خانوادگی', 'استان', 'شهر', 'آدرس دقیق', 'کد پستی', 'توضیحات اضافه'):
            self.assertContains(get_res, label)

        bad_res = self.client.post(
            reverse('orders:checkout'),
            {
                'first_name': 'سارا',
                'last_name': 'محمدی',
                'province': 'تهران',
                'city': 'تهران',
                'address': 'خیابان ولیعصر، پلاک ۱۰',
                'postal_code': '',
                'note': '',
            },
        )
        self.assertEqual(bad_res.status_code, 200)
        self.assertContains(bad_res, 'لطفاً کد پستی ۱۰ رقمی را وارد کنید.')
        self.assertFalse(Order.objects.filter(user=self.user).exists())
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 3)

    def test_site_settings_shipping_cost_applied_on_cart_and_checkout(self):
        SiteSettings.objects.create(brand_name='LIVENA', shipping_cost=65000, is_active=True)

        self.client.post(reverse('cart:add'), {'variant_id': self.variant.id, 'quantity': 2})

        cart_res = self.client.get(reverse('cart:detail'))
        self.assertEqual(cart_res.status_code, 200)
        self.assertContains(cart_res, '۶۵,۰۰۰ تومان')
        self.assertContains(cart_res, '۱,۸۶۵,۰۰۰ تومان')

        self.client.force_login(self.user)
        checkout_get = self.client.get(reverse('orders:checkout'))
        self.assertEqual(checkout_get.status_code, 200)
        self.assertContains(checkout_get, '۶۵,۰۰۰ تومان')
        self.assertContains(checkout_get, '۱,۸۶۵,۰۰۰ تومان')

        checkout_post = self.client.post(
            reverse('orders:checkout'),
            {
                'first_name': 'نازنین',
                'last_name': 'کریمی',
                'province': 'تهران',
                'city': 'تهران',
                'address': 'خیابان شریعتی، پلاک ۲۵',
                'postal_code': '1939512345',
                'note': '',
            },
            follow=True,
        )
        self.assertEqual(checkout_post.status_code, 200)
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.shipping_cost, 65000)
        self.assertEqual(order.total_amount, 1865000)
        self.assertContains(checkout_post, '۶۵,۰۰۰ تومان')
        self.assertContains(checkout_post, '۱,۸۶۵,۰۰۰ تومان')
