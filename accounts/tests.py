import io
import re
from contextlib import redirect_stdout
from unittest.mock import patch

import jdatetime
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.urls import reverse

from accounts.otp import OTP_EXPIRY_SECONDS, OTP_MAX_ATTEMPTS, OTP_RESEND_COOLDOWN_SECONDS, OTP_SESSION_KEY
from accounts.validators import normalize_phone
from catalog.models import Category, Product, ProductVariant, Section
from config.jalali import jalali_now
from orders.models import Order, OrderItem

User = get_user_model()


class PhoneAuthAndProfileTests(TestCase):
    @staticmethod
    def _extract_printed_otp(output: str) -> str:
        match = re.search(r'Code:\s*(\d{6})', output)
        assert match, f'OTP code was not printed to stdout: {output!r}'
        return match.group(1)

    def test_phone_normalization(self):
        self.assertEqual(normalize_phone('+98 912 345 6789'), '09123456789')
        self.assertEqual(normalize_phone('۰۹۱۲۳۴۵۶۷۸۹'), '09123456789')
        self.assertEqual(normalize_phone('00989123456789'), '09123456789')

    def test_single_page_otp_register_and_login_flow(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            send_res = self.client.post(
                reverse('accounts:login'),
                {'action': 'send_otp', 'phone': '+989121112233'},
                follow=True,
            )
        self.assertEqual(send_res.status_code, 200)
        self.assertContains(send_res, '09121112233')
        self.assertContains(send_res, 'حساب جدید شما ساخته می‌شود')
        code = self._extract_printed_otp(buf.getvalue())

        # Verify using Persian digits to ensure Persian keyboard input works.
        persian_code = code.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
        verify_res = self.client.post(
            reverse('accounts:login'),
            {
                'action': 'verify_otp',
                'code': persian_code,
                'full_name': 'زهرا رضایی',
            },
            follow=True,
        )
        self.assertEqual(verify_res.status_code, 200)
        user = User.objects.get(phone='09121112233')
        self.assertEqual(user.full_name, 'زهرا رضایی')
        self.assertTrue(verify_res.wsgi_request.user.is_authenticated)

        # Logout and log back in as an existing user via the same single page.
        self.client.post(reverse('accounts:logout'))
        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            send_res_2 = self.client.post(
                reverse('accounts:login'),
                {'action': 'send_otp', 'phone': '۰۹۱۲۱۱۱۲۲۳۳', 'next': '/orders/checkout/'},
                follow=True,
            )
        self.assertEqual(send_res_2.status_code, 200)
        self.assertNotContains(send_res_2, 'حساب جدید شما ساخته می‌شود')
        code2 = self._extract_printed_otp(buf2.getvalue())

        verify_res_2 = self.client.post(
            reverse('accounts:login'),
            {'action': 'verify_otp', 'code': code2, 'next': '/orders/checkout/'},
            follow=False,
        )
        self.assertRedirects(verify_res_2, '/orders/checkout/', fetch_redirect_response=False)
        self.assertEqual(User.objects.filter(phone='09121112233').count(), 1)

    def test_otp_validation_attempts_expiry_and_change_phone(self):
        User.objects.create_user(phone='09120001122', password='Password123!')

        # Invalid phone stays on step 1 with validation error.
        bad_phone_res = self.client.post(
            reverse('accounts:login'),
            {'action': 'send_otp', 'phone': '12345'},
        )
        self.assertEqual(bad_phone_res.status_code, 200)
        self.assertContains(bad_phone_res, 'شماره موبایل معتبر نیست')

        buf = io.StringIO()
        with redirect_stdout(buf):
            self.client.post(
                reverse('accounts:login'),
                {'action': 'send_otp', 'phone': '09120001122'},
            )
        code = self._extract_printed_otp(buf.getvalue())
        wrong_code = '000000' if code != '000000' else '111111'

        # Exhaust max attempts.
        for _ in range(OTP_MAX_ATTEMPTS):
            res = self.client.post(
                reverse('accounts:login'),
                {'action': 'verify_otp', 'code': wrong_code},
            )
            self.assertEqual(res.status_code, 200)
            self.assertFalse(res.wsgi_request.user.is_authenticated)

        self.assertContains(res, 'تعداد تلاش‌های ناموفق بیش از حد مجاز است')

        # Correct code no longer works after max attempts exhausted.
        blocked_res = self.client.post(
            reverse('accounts:login'),
            {'action': 'verify_otp', 'code': code},
        )
        self.assertFalse(blocked_res.wsgi_request.user.is_authenticated)

        # Change phone clears OTP state and returns to phone entry.
        change_res = self.client.post(
            reverse('accounts:login'),
            {'action': 'change_phone'},
            follow=True,
        )
        self.assertEqual(change_res.status_code, 200)
        self.assertNotIn(OTP_SESSION_KEY, self.client.session)
        self.assertContains(change_res, 'دریافت کد تایید')

    def test_otp_expiry_and_resend_cooldown(self):
        with patch('accounts.otp.time.time', return_value=1000):
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.client.post(
                    reverse('accounts:login'),
                    {'action': 'send_otp', 'phone': '09125556677'},
                )
            first_code = self._extract_printed_otp(buf.getvalue())

        # Resend within cooldown is blocked.
        with patch('accounts.otp.time.time', return_value=1000 + OTP_RESEND_COOLDOWN_SECONDS - 10):
            cooldown_res = self.client.post(
                reverse('accounts:login'),
                {'action': 'resend_otp'},
                follow=True,
            )
            self.assertContains(cooldown_res, 'صبر کنید')

        # Expired code fails verification.
        with patch('accounts.otp.time.time', return_value=1000 + OTP_EXPIRY_SECONDS + 5):
            expired_res = self.client.post(
                reverse('accounts:login'),
                {'action': 'verify_otp', 'code': first_code},
            )
            self.assertContains(expired_res, 'منقضی شده است')
            self.assertFalse(expired_res.wsgi_request.user.is_authenticated)

            # Resend after cooldown succeeds and logs in with new code.
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                self.client.post(reverse('accounts:login'), {'action': 'resend_otp'})
            second_code = self._extract_printed_otp(buf2.getvalue())

            ok_res = self.client.post(
                reverse('accounts:login'),
                {'action': 'verify_otp', 'code': second_code},
                follow=True,
            )
            self.assertTrue(ok_res.wsgi_request.user.is_authenticated)

    def test_register_url_redirects_to_unified_login_and_inactive_user_rejected(self):
        reg_res = self.client.get(reverse('accounts:register') + '?next=/cart/')
        self.assertRedirects(reg_res, f"{reverse('accounts:login')}?next=/cart/")

        User.objects.create_user(phone='09128889900', password='Password123!', is_active=False)
        inactive_res = self.client.post(
            reverse('accounts:login'),
            {'action': 'send_otp', 'phone': '09128889900'},
        )
        self.assertContains(inactive_res, 'حساب کاربری شما غیرفعال است')
        self.assertNotIn(OTP_SESSION_KEY, self.client.session)

    def test_profile_updates_name_address_and_shows_order_report(self):
        user = User.objects.create_user(phone='09351112233', password='Password123!')
        sec, _ = Section.objects.get_or_create(slug='clothing', defaults={'name': 'لباس و پوشاک'})
        cat = Category.objects.create(name='تیشرت', slug='tshirts', section=sec)
        product = Product.objects.create(category=cat, name='تیشرت نخی', slug='cotton-tee', sku='SKU-1', price=500000)
        variant = ProductVariant.objects.create(product=product, size='L', color='مشکی', stock=5)
        order = Order.objects.create(
            user=user,
            recipient_name='علی کریمی',
            phone=user.phone,
            shipping_address='تهران، خیابان ولیعصر',
            total_amount=500000,
        )
        OrderItem.objects.create(
            order=order,
            product=product,
            variant=variant,
            product_name=product.name,
            variant_label=variant.label,
            unit_price=500000,
            quantity=1,
            line_total=500000,
        )

        self.client.force_login(user)
        res = self.client.post(
            reverse('accounts:profile'),
            {'full_name': 'علی کریمی', 'address': 'تهران، ونک، پلاک ۱۰'},
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.full_name, 'علی کریمی')
        self.assertEqual(user.address, 'تهران، ونک، پلاک ۱۰')
        self.assertContains(res, order.order_number)
        self.assertContains(res, 'تیشرت نخی')

    def test_user_dates_and_admin_store_jalali(self):
        admin_user = User.objects.create_superuser(phone='09129998877', password='Password123!')
        self.assertIsInstance(admin_user.date_joined, jdatetime.datetime)

        self.client.force_login(admin_user)
        # Normal login triggers update_last_login (which passes timezone.now() Gregorian datetime)
        self.client.logout()
        logged_in = self.client.login(phone='09129998877', password='Password123!')
        self.assertTrue(logged_in)

        admin_user.refresh_from_db()
        self.assertIsInstance(admin_user.date_joined, jdatetime.datetime)
        self.assertIsInstance(admin_user.last_login, jdatetime.datetime)
        expected_year = str(jalali_now().year)

        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT date_joined, last_login FROM accounts_user WHERE id = %s',
                [admin_user.id],
            )
            raw_joined, raw_login = cursor.fetchone()

        self.assertTrue(raw_joined.startswith(expected_year))
        self.assertTrue(raw_login.startswith(expected_year))

        user_list_res = self.client.get(reverse('admin:accounts_user_changelist'))
        self.assertEqual(user_list_res.status_code, 200)
        self.assertContains(user_list_res, expected_year)

        user_change_res = self.client.get(reverse('admin:accounts_user_change', args=[admin_user.id]))
        self.assertEqual(user_change_res.status_code, 200)
        self.assertContains(user_change_res, expected_year)

    def test_profile_birth_date_jalali_validation_and_persistence(self):
        user = User.objects.create_user(phone='09123334455', password='Password123!')
        self.client.force_login(user)

        res = self.client.post(
            reverse('accounts:profile'),
            {
                'full_name': 'مهسا رضایی',
                'birth_date': '۱۳۷۵/۰۲/۳۱',
                'address': 'تهران، سعادت‌آباد',
            },
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.birth_date, jdatetime.date(1375, 2, 31))
        self.assertContains(res, '1375/02/31')

        with connection.cursor() as cursor:
            cursor.execute('SELECT birth_date FROM accounts_user WHERE id = %s', [user.id])
            (raw_birth_date,) = cursor.fetchone()
        self.assertEqual(raw_birth_date, '1375-02-31')

        bad_month = self.client.post(
            reverse('accounts:profile'),
            {'full_name': 'مهسا رضایی', 'birth_date': '1375/13/01', 'address': ''},
        )
        self.assertEqual(bad_month.status_code, 200)
        self.assertContains(bad_month, 'معتبر نیست')

        future_year = jalali_now().year + 1
        future_res = self.client.post(
            reverse('accounts:profile'),
            {'full_name': 'مهسا رضایی', 'birth_date': f'{future_year}/01/01', 'address': ''},
        )
        self.assertEqual(future_res.status_code, 200)
        self.assertContains(future_res, 'تاریخ تولد نمی‌تواند در آینده باشد')
