from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import OTPPhoneForm, OTPVerifyForm, ProfileForm
from .otp import (
    OTP_LENGTH,
    clear_otp_session,
    get_expiry_remaining,
    get_otp_state,
    get_resend_remaining,
    issue_otp,
    verify_otp,
)

User = get_user_model()


def _extract_safe_next_url(request):
    next_url = (request.POST.get('next') or request.GET.get('next') or '').strip()
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return next_url
    return ''


def _login_redirect_with_next(next_url: str):
    url = reverse('accounts:login')
    if next_url:
        url = f'{url}?{urlencode({"next": next_url})}'
    return redirect(url)


def _get_or_create_otp_user(phone: str, full_name: str = ''):
    """Fetch existing user by phone or create a passwordless OTP-authenticated user."""
    try:
        return User.objects.get(phone=phone), False
    except User.DoesNotExist:
        try:
            with transaction.atomic():
                user = User.objects.create_user(phone=phone, full_name=full_name.strip())
                return user, True
        except IntegrityError:
            return User.objects.get(phone=phone), False


def _render_verify_step(request, state: dict, verify_form: OTPVerifyForm, next_url: str):
    return render(
        request,
        'accounts/login.html',
        {
            'step': 'verify',
            'verify_form': verify_form,
            'otp_phone': state['phone'],
            'is_new_user': bool(state.get('is_new_user', False)),
            'resend_remaining': get_resend_remaining(state),
            'expiry_remaining': get_expiry_remaining(state),
            'otp_length': OTP_LENGTH,
            'next': next_url,
        },
    )


def register_view(request):
    """Redirect legacy registration route to the unified OTP login/register page."""
    if request.user.is_authenticated:
        return redirect('accounts:profile')
    return _login_redirect_with_next(_extract_safe_next_url(request))


def login_view(request):
    """Single-page phone + OTP authentication supporting both login and registration."""
    next_url = _extract_safe_next_url(request)

    if request.user.is_authenticated:
        return redirect(next_url or 'accounts:profile')

    if request.method == 'POST':
        action = request.POST.get('action', 'send_otp')

        if action == 'change_phone':
            clear_otp_session(request)
            return _login_redirect_with_next(next_url)

        if action == 'resend_otp':
            state = get_otp_state(request)
            if not state:
                messages.warning(request, 'نشست تایید منقضی شده است. شماره موبایل خود را دوباره وارد کنید.')
                return _login_redirect_with_next(next_url)

            phone = state['phone']
            existing_user = User.objects.filter(phone=phone).first()
            if existing_user and not existing_user.is_active:
                clear_otp_session(request)
                messages.error(request, 'حساب کاربری شما غیرفعال است.')
                return _login_redirect_with_next(next_url)

            sent, remaining = issue_otp(request, phone, is_new_user=existing_user is None)
            if sent:
                messages.success(request, 'کد تایید جدید ارسال شد (در ترمینال چاپ شده است).')
            else:
                messages.warning(request, f'لطفاً {remaining} ثانیه دیگر برای ارسال مجدد کد صبر کنید.')
            return _login_redirect_with_next(next_url)

        if action == 'verify_otp':
            state = get_otp_state(request)
            if not state:
                messages.warning(request, 'نشست تایید یافت نشد. لطفاً شماره موبایل خود را وارد کنید.')
                return _login_redirect_with_next(next_url)

            is_new_user = bool(state.get('is_new_user', False))
            verify_form = OTPVerifyForm(request.POST, is_new_user=is_new_user)
            if verify_form.is_valid():
                result = verify_otp(request, verify_form.cleaned_data['code'])
                if result.ok:
                    user, created = _get_or_create_otp_user(
                        result.phone,
                        full_name=verify_form.cleaned_data.get('full_name', ''),
                    )
                    if not user.is_active:
                        messages.error(request, 'حساب کاربری شما غیرفعال است.')
                        return _login_redirect_with_next(next_url)

                    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                    if created:
                        messages.success(request, 'ثبت‌نام شما با موفقیت انجام شد. خوش آمدید!')
                    else:
                        messages.success(request, 'با موفقیت وارد حساب خود شدید.')
                    return redirect(next_url or 'accounts:profile')

                verify_form.add_error('code', result.error)
                state = get_otp_state(request) or state

            return _render_verify_step(request, state, verify_form, next_url)

        # Default action: send_otp
        phone_form = OTPPhoneForm(request.POST)
        if phone_form.is_valid():
            phone = phone_form.cleaned_data['phone']
            existing_user = User.objects.filter(phone=phone).first()
            if existing_user and not existing_user.is_active:
                phone_form.add_error('phone', 'حساب کاربری شما غیرفعال است.')
            else:
                sent, remaining = issue_otp(request, phone, is_new_user=existing_user is None)
                if sent:
                    messages.info(request, f'کد تایید به شماره {phone} ارسال شد (در ترمینال چاپ شده است).')
                else:
                    messages.info(request, f'کد قبلی همچنان معتبر است ({remaining} ثانیه تا ارسال مجدد).')
                return _login_redirect_with_next(next_url)

        return render(
            request,
            'accounts/login.html',
            {'step': 'phone', 'phone_form': phone_form, 'next': next_url},
        )

    # GET request: resume verify step if an OTP is active in session, otherwise show phone step.
    state = get_otp_state(request)
    if state:
        verify_form = OTPVerifyForm(is_new_user=bool(state.get('is_new_user', False)))
        return _render_verify_step(request, state, verify_form, next_url)

    return render(
        request,
        'accounts/login.html',
        {'step': 'phone', 'phone_form': OTPPhoneForm(), 'next': next_url},
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'از حساب کاربری خارج شدید.')
    return redirect('catalog:home')


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'مشخصات پروفایل شما ذخیره شد.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)

    orders = request.user.orders.prefetch_related('items__product', 'items__variant').all()
    total_spent = orders.aggregate(total=Sum('total_amount'))['total'] or 0
    active_orders_count = orders.filter(status__in=('pending', 'processing', 'shipped')).count()

    return render(
        request,
        'accounts/profile.html',
        {
            'form': form,
            'orders': orders,
            'orders_count': orders.count(),
            'total_spent': total_spent,
            'active_orders_count': active_orders_count,
        },
    )
