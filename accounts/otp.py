import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass

from django.conf import settings

from .validators import normalize_digits

OTP_LENGTH = 6
OTP_EXPIRY_SECONDS = 180
OTP_RESEND_COOLDOWN_SECONDS = 60
OTP_MAX_ATTEMPTS = 5
OTP_SESSION_KEY = 'accounts_otp_auth'


@dataclass
class OTPVerifyResult:
    """Outcome of an OTP verification attempt."""

    ok: bool
    phone: str = ''
    is_new_user: bool = False
    error: str = ''


def generate_otp_code(length: int = OTP_LENGTH) -> str:
    """Generate a cryptographically random numeric OTP code."""
    return f'{secrets.randbelow(10 ** length):0{length}d}'


def hash_otp_code(phone: str, code: str) -> str:
    """Hash an OTP code bound to a phone number using HMAC-SHA256."""
    secret = settings.SECRET_KEY.encode('utf-8')
    message = f'{phone}:{code}'.encode('utf-8')
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def send_otp_sms(phone: str, code: str) -> None:
    """Send an OTP SMS (prints to terminal until an SMS provider is integrated)."""
    print(
        f'\n{"=" * 46}\n'
        f'  [LIVENA OTP] Phone: {phone} | Code: {code}\n'
        f'{"=" * 46}\n',
        flush=True,
    )


def get_otp_state(request) -> dict | None:
    """Return the active OTP session payload if present and structurally valid."""
    state = request.session.get(OTP_SESSION_KEY)
    if not isinstance(state, dict) or not state.get('phone'):
        return None
    return state


def get_resend_remaining(state: dict | None, now: int | None = None) -> int:
    """Return remaining cooldown seconds before a new OTP can be sent."""
    if not state:
        return 0
    current = int(time.time()) if now is None else now
    return max(0, int(state.get('resend_at', 0)) - current)


def get_expiry_remaining(state: dict | None, now: int | None = None) -> int:
    """Return remaining validity seconds for the current OTP."""
    if not state:
        return 0
    current = int(time.time()) if now is None else now
    return max(0, int(state.get('expires_at', 0)) - current)


def issue_otp(request, phone: str, is_new_user: bool) -> tuple[bool, int]:
    """Issue and print a new OTP unless the resend cooldown for this phone is active.

    Returns ``(sent, cooldown_remaining_seconds)``.
    """
    now = int(time.time())
    existing = get_otp_state(request)
    if existing and existing.get('phone') == phone and existing.get('code_hash'):
        remaining = get_resend_remaining(existing, now=now)
        if remaining > 0:
            return False, remaining

    code = generate_otp_code()
    request.session[OTP_SESSION_KEY] = {
        'phone': phone,
        'code_hash': hash_otp_code(phone, code),
        'expires_at': now + OTP_EXPIRY_SECONDS,
        'resend_at': now + OTP_RESEND_COOLDOWN_SECONDS,
        'attempts': 0,
        'is_new_user': is_new_user,
    }
    request.session.modified = True
    send_otp_sms(phone, code)
    return True, OTP_RESEND_COOLDOWN_SECONDS


def verify_otp(request, raw_code: str) -> OTPVerifyResult:
    """Verify the submitted OTP code against the session state."""
    state = get_otp_state(request)
    if not state:
        return OTPVerifyResult(
            ok=False,
            error='نشست تایید یافت نشد. لطفاً دوباره شماره موبایل خود را وارد کنید.',
        )

    phone = state['phone']
    is_new_user = bool(state.get('is_new_user', False))
    code_hash = state.get('code_hash', '')
    if not code_hash:
        return OTPVerifyResult(
            ok=False,
            phone=phone,
            is_new_user=is_new_user,
            error='کد قبلی نامعتبر شده است. لطفاً درخواست ارسال مجدد کد بدهید.',
        )

    now = int(time.time())
    if now > int(state.get('expires_at', 0)):
        return OTPVerifyResult(
            ok=False,
            phone=phone,
            is_new_user=is_new_user,
            error='کد تایید منقضی شده است. لطفاً کد جدید دریافت کنید.',
        )

    attempts = int(state.get('attempts', 0))
    if attempts >= OTP_MAX_ATTEMPTS:
        state['code_hash'] = ''
        request.session[OTP_SESSION_KEY] = state
        request.session.modified = True
        return OTPVerifyResult(
            ok=False,
            phone=phone,
            is_new_user=is_new_user,
            error='تعداد تلاش‌های ناموفق بیش از حد مجاز است. لطفاً کد جدید دریافت کنید.',
        )

    cleaned_code = normalize_digits(raw_code)
    expected_hash = hash_otp_code(phone, cleaned_code)
    if not cleaned_code or not hmac.compare_digest(code_hash, expected_hash):
        attempts += 1
        state['attempts'] = attempts
        if attempts >= OTP_MAX_ATTEMPTS:
            state['code_hash'] = ''
            error = 'تعداد تلاش‌های ناموفق بیش از حد مجاز است. لطفاً کد جدید دریافت کنید.'
        else:
            error = 'کد تایید واردشده صحیح نیست.'
        request.session[OTP_SESSION_KEY] = state
        request.session.modified = True
        return OTPVerifyResult(
            ok=False,
            phone=phone,
            is_new_user=is_new_user,
            error=error,
        )

    clear_otp_session(request)
    return OTPVerifyResult(ok=True, phone=phone, is_new_user=is_new_user)


def clear_otp_session(request) -> None:
    """Remove any pending OTP state from the session."""
    if OTP_SESSION_KEY in request.session:
        request.session.pop(OTP_SESSION_KEY, None)
        request.session.modified = True
