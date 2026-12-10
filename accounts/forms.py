from django import forms

from config.jalali import jalali_today

from .models import User
from .otp import OTP_LENGTH
from .validators import normalize_digits, normalize_phone, validate_iran_phone


class OTPPhoneForm(forms.Form):
    phone = forms.CharField(
        label='شماره موبایل',
        max_length=20,
        widget=forms.TextInput(
            attrs={
                'placeholder': '09123456789',
                'dir': 'ltr',
                'inputmode': 'tel',
                'autocomplete': 'tel',
                'autofocus': 'autofocus',
            }
        ),
    )

    def clean_phone(self):
        raw_phone = self.cleaned_data.get('phone', '')
        normalized = normalize_phone(raw_phone)
        validate_iran_phone(normalized)
        return normalized


class OTPVerifyForm(forms.Form):
    code = forms.CharField(
        label='کد تایید',
        max_length=12,
        widget=forms.TextInput(
            attrs={
                'placeholder': '------',
                'dir': 'ltr',
                'inputmode': 'numeric',
                'autocomplete': 'one-time-code',
                'maxlength': str(OTP_LENGTH),
                'class': 'otp-code-input',
                'autofocus': 'autofocus',
            }
        ),
    )
    full_name = forms.CharField(
        label='نام و نام خانوادگی (اختیاری)',
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'مثلاً سارا محمدی'}),
    )

    def __init__(self, *args, is_new_user: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        if not is_new_user:
            self.fields.pop('full_name', None)

    def clean_code(self):
        cleaned = normalize_digits(self.cleaned_data.get('code', ''))
        if not cleaned.isdigit() or len(cleaned) != OTP_LENGTH:
            raise forms.ValidationError(f'لطفاً کد تایید {OTP_LENGTH} رقمی را به صورت عددی وارد کنید.')
        return cleaned


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('full_name', 'birth_date', 'address')
        labels = {
            'full_name': 'نام و نام خانوادگی',
            'birth_date': 'تاریخ تولد',
            'address': 'آدرس کامل پستی',
        }
        help_texts = {
            'birth_date': 'به صورت شمسی وارد کنید (مثال: 1375/06/15)',
        }
        widgets = {
            'full_name': forms.TextInput(attrs={'placeholder': 'نام و نام خانوادگی خود را وارد کنید'}),
            'birth_date': forms.TextInput(
                attrs={
                    'dir': 'ltr',
                    'inputmode': 'numeric',
                    'placeholder': '1375/06/15',
                }
            ),
            'address': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'استان، شهر، خیابان، پلاک، واحد و کد پستی',
                }
            ),
        }

    def clean_birth_date(self):
        birth_date = self.cleaned_data.get('birth_date')
        if birth_date is not None:
            if birth_date > jalali_today():
                raise forms.ValidationError('تاریخ تولد نمی‌تواند در آینده باشد.')
            if birth_date.year < 1300:
                raise forms.ValidationError('لطفاً سال تولد شمسی را به درستی وارد کنید (مثال: 1375/06/15).')
        return birth_date
