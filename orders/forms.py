from django import forms


IRAN_PROVINCES = (
    'آذربایجان شرقی',
    'آذربایجان غربی',
    'اردبیل',
    'اصفهان',
    'البرز',
    'ایلام',
    'بوشهر',
    'تهران',
    'چهارمحال و بختیاری',
    'خراسان جنوبی',
    'خراسان رضوی',
    'خراسان شمالی',
    'خوزستان',
    'زنجان',
    'سمنان',
    'سیستان و بلوچستان',
    'فارس',
    'قزوین',
    'قم',
    'کردستان',
    'کرمان',
    'کرمانشاه',
    'کهگیلویه و بختیاری',
    'گلستان',
    'گیلان',
    'لرستان',
    'مازندران',
    'مرکزی',
    'هرمزگان',
    'همدان',
    'یزد',
)


class CheckoutForm(forms.Form):
    first_name = forms.CharField(
        label='نام',
        max_length=60,
        widget=forms.TextInput(
            attrs={
                'placeholder': 'نام',
                'autocomplete': 'given-name',
            }
        ),
        error_messages={'required': 'لطفاً نام خود را وارد کنید.'},
    )
    last_name = forms.CharField(
        label='نام خانوادگی',
        max_length=60,
        widget=forms.TextInput(
            attrs={
                'placeholder': 'نام خانوادگی',
                'autocomplete': 'family-name',
            }
        ),
        error_messages={'required': 'لطفاً نام خانوادگی خود را وارد کنید.'},
    )
    province = forms.ChoiceField(
        label='استان',
        choices=[('', 'انتخاب استان')] + [(p, p) for p in IRAN_PROVINCES],
        error_messages={'required': 'لطفاً استان را انتخاب کنید.'},
    )
    city = forms.CharField(
        label='شهر',
        max_length=60,
        widget=forms.TextInput(
            attrs={
                'placeholder': 'نام شهر (مثلاً تهران، اصفهان، شیراز)',
                'autocomplete': 'address-level2',
            }
        ),
        error_messages={'required': 'لطفاً نام شهر را وارد کنید.'},
    )
    address = forms.CharField(
        label='آدرس دقیق',
        widget=forms.Textarea(
            attrs={
                'rows': 3,
                'placeholder': 'خیابان، کوچه، پلاک، طبقه و واحد',
                'autocomplete': 'street-address',
            }
        ),
        error_messages={'required': 'لطفاً آدرس دقیق را وارد کنید.'},
    )
    postal_code = forms.CharField(
        label='کد پستی',
        max_length=20,
        widget=forms.TextInput(
            attrs={
                'dir': 'ltr',
                'inputmode': 'numeric',
                'placeholder': '1234567890',
                'autocomplete': 'postal-code',
            }
        ),
        error_messages={'required': 'لطفاً کد پستی ۱۰ رقمی را وارد کنید.'},
    )
    note = forms.CharField(
        label='توضیحات اضافه',
        required=False,
        widget=forms.Textarea(
            attrs={
                'rows': 2,
                'placeholder': 'توضیحات اضافه برای ارسال سفارش (اختیاری)',
            }
        ),
    )
    save_to_profile = forms.BooleanField(
        label='ذخیره نام و آدرس در پروفایل کاربری',
        required=False,
        initial=True,
    )

    def clean_first_name(self):
        return self.cleaned_data['first_name'].strip()

    def clean_last_name(self):
        return self.cleaned_data['last_name'].strip()

    def clean_city(self):
        return self.cleaned_data['city'].strip()

    def clean_address(self):
        return self.cleaned_data['address'].strip()

