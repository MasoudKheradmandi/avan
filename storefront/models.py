from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, RegexValidator
from django.db import models
from django.templatetags.static import static

from catalog.models import PLACEHOLDER_STATIC_PATH
from config.jalali import JalaliDateTimeField

_HEX_COLOR_VALIDATOR = RegexValidator(
    regex=r'^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$',
    message='Enter a valid hex color code (e.g. #541212).',
)


class SiteSettings(models.Model):
    """Storefront brand identity, logo, announcement bar, promo banner, and footer texts."""

    brand_name = models.CharField(max_length=80, default='LIVENA')
    brand_tagline = models.CharField(max_length=120, blank=True, default='پوشاک و اکسسوری')
    logo = models.ImageField(upload_to='site/logos/', blank=True, null=True)
    logo_alt = models.CharField(max_length=120, blank=True, default='LIVENA')
    show_announcement = models.BooleanField(default=True)
    announcement_text = models.CharField(
        max_length=250,
        blank=True,
        default='ارسال رایگان برای خریدهای بالای ۲,۰۰۰,۰۰۰ تومان • جدیدترین کالکشن پوشاک و اکسسوری • پشتیبانی ۲۴/۷',
    )
    announcement_bg_color = models.CharField(
        max_length=20,
        default='#E9E8E5',
        validators=[_HEX_COLOR_VALIDATOR],
        help_text='Hex background color for top announcement bar (e.g. #541212 or #E9E8E5)',
    )
    announcement_text_color = models.CharField(
        max_length=20,
        default='#292524',
        validators=[_HEX_COLOR_VALIDATOR],
        help_text='Hex text color for top announcement bar (e.g. #FFFEFC or #292524)',
    )
    search_placeholder = models.CharField(
        max_length=120,
        default='جستجو در محصولات (لباس، کیف، شال...)',
    )
    show_promo_banner = models.BooleanField(default=True)
    promo_eyebrow = models.CharField(max_length=100, blank=True, default='باشگاه مشتریان LIVENA')
    promo_title = models.CharField(max_length=160, blank=True, default='ثبت‌نام سریع با شماره موبایل')
    promo_description = models.TextField(
        blank=True,
        default='با ساخت پروفایل، آدرس خود را ذخیره کنید و گزارش کامل سفارش‌هایتان را در هر زمان ببینید.',
    )
    promo_cta_text = models.CharField(max_length=80, blank=True, default='عضویت با شماره موبایل')
    promo_cta_url = models.CharField(max_length=255, blank=True, default='/accounts/register/')
    footer_about = models.TextField(
        blank=True,
        default='انتخابی مینیمال و شیک برای کسانی که به کیفیت، سادگی و زیبایی اهمیت می‌دهند. ثبت‌نام با شماره موبایل و پیگیری سفارش در پروفایل.',
    )
    footer_copyright = models.CharField(
        max_length=220,
        blank=True,
        default='کلیه حقوق این سایت متعلق به فروشگاه LIVENA می‌باشد.',
    )
    footer_note = models.CharField(
        max_length=160,
        blank=True,
        default='ثبت‌نام و پیگیری سفارش با شماره موبایل',
    )
    shipping_cost = models.PositiveIntegerField(
        default=0,
        verbose_name='هزینه ارسال (تومان)',
        help_text='هزینه ارسال سفارش به تومان (برای ارسال رایگان عدد 0 را وارد کنید)',
    )
    seo_title = models.CharField(
        max_length=160,
        blank=True,
        help_text='Optional homepage SEO title (overrides Brand Name | Tagline)',
    )
    seo_description = models.TextField(
        max_length=320,
        blank=True,
        help_text='Default site-wide SEO meta description',
    )
    og_image = models.ImageField(
        upload_to='site/seo/',
        blank=True,
        null=True,
        help_text='Default Open Graph sharing image (recommended 1200x630)',
    )
    google_site_verification = models.CharField(
        max_length=120,
        blank=True,
        help_text='Google Search Console verification meta tag token',
    )
    is_active = models.BooleanField(default=True)
    updated_at = JalaliDateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'
        ordering = ('-updated_at',)

    def __str__(self):
        return f'{self.brand_name} Settings'

    @property
    def logo_url(self):
        if self.logo:
            return self.logo.url
        return ''

    @property
    def og_image_url(self):
        if self.og_image:
            return self.og_image.url
        if self.logo:
            return self.logo.url
        return ''

    @classmethod
    def get_active(cls):
        obj = cls.objects.filter(is_active=True).first()
        if obj is not None:
            return obj
        return cls()


class HeaderMenuItem(models.Model):
    """Dynamic navigation link shown in the header."""

    title = models.CharField(max_length=80)
    url = models.CharField(max_length=255, help_text='Relative path (e.g. /clothing/) or full URL')
    open_in_new_tab = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return f'{self.title} -> {self.url}'


class FooterColumn(models.Model):
    """Dynamic column of links in the storefront footer."""

    title = models.CharField(max_length=80)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return self.title


class FooterLink(models.Model):
    """Link belonging to a FooterColumn."""

    column = models.ForeignKey(FooterColumn, on_delete=models.CASCADE, related_name='links')
    title = models.CharField(max_length=100)
    url = models.CharField(max_length=255)
    open_in_new_tab = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return f'{self.column.title}: {self.title}'


class HeroBanner(models.Model):
    """Manageable hero slider and dual section showcase banners."""

    class Placement(models.TextChoices):
        HERO = 'hero', 'Main Hero Slider'
        SECTION_SHOWCASE = 'section_showcase', 'Dual Section Showcase'

    class Tone(models.TextChoices):
        NEUTRAL = 'neutral', 'Neutral Ivory'
        ROSE = 'rose', 'Dusty Rose Tint'

    placement = models.CharField(max_length=30, choices=Placement.choices, default=Placement.HERO)
    tone = models.CharField(max_length=20, choices=Tone.choices, default=Tone.NEUTRAL)
    eyebrow = models.CharField(max_length=80, blank=True)
    title = models.CharField(max_length=160)
    subtitle = models.TextField(blank=True)
    image = models.ImageField(upload_to='site/banners/', blank=True, null=True)
    primary_cta_text = models.CharField(max_length=80, blank=True)
    primary_cta_url = models.CharField(max_length=255, blank=True, default='/products/')
    secondary_cta_text = models.CharField(max_length=80, blank=True)
    secondary_cta_url = models.CharField(max_length=255, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('placement', 'sort_order', 'id')

    def __str__(self):
        return f'[{self.get_placement_display()}] {self.title}'

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        return static(PLACEHOLDER_STATIC_PATH)


class StoryHighlight(models.Model):
    """Instagram-style circular story highlight on the homepage."""

    class RingStyle(models.TextChoices):
        BURGUNDY = 'burgundy', 'Deep Burgundy'
        TEAL = 'teal', 'Muted Teal'

    title = models.CharField(max_length=60)
    background_image = models.ImageField(
        upload_to='stories/highlights/',
        blank=True,
        null=True,
        help_text='Cover/background image for the highlight circle',
    )
    ring_style = models.CharField(
        max_length=20,
        choices=RingStyle.choices,
        default=RingStyle.BURGUNDY,
    )
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = JalaliDateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return self.title

    @property
    def background_url(self):
        if self.background_image:
            return self.background_image.url
        return static(PLACEHOLDER_STATIC_PATH)


class Story(models.Model):
    """Individual image or video story inside a StoryHighlight (stored in table 'story')."""

    class MediaType(models.TextChoices):
        IMAGE = 'image', 'Image'
        VIDEO = 'video', 'Video'

    highlight = models.ForeignKey(
        StoryHighlight,
        on_delete=models.CASCADE,
        related_name='stories',
    )
    caption = models.CharField(max_length=180, blank=True)
    media_type = models.CharField(
        max_length=10,
        choices=MediaType.choices,
        default=MediaType.IMAGE,
    )
    image = models.ImageField(upload_to='stories/images/', blank=True, null=True)
    video = models.FileField(
        upload_to='stories/videos/',
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=['mp4', 'webm', 'mov', 'm4v'])],
    )
    duration_seconds = models.PositiveSmallIntegerField(
        default=5,
        help_text='Display duration in seconds for image stories',
    )
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = JalaliDateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'story'
        ordering = ('sort_order', 'id')
        verbose_name = 'Story'
        verbose_name_plural = 'Stories'

    def __str__(self):
        return f'{self.highlight.title} - Story #{self.sort_order or self.id}'

    def clean(self):
        super().clean()
        if self.video and not self.image:
            self.media_type = self.MediaType.VIDEO
        if self.media_type == self.MediaType.VIDEO and not self.video:
            raise ValidationError({'video': 'Please upload a video file when Media Type is Video.'})

    def save(self, *args, **kwargs):
        if self.video and not self.image:
            self.media_type = self.MediaType.VIDEO
        super().save(*args, **kwargs)

    @property
    def resolved_media_type(self):
        if self.media_type == self.MediaType.VIDEO and self.video:
            return self.MediaType.VIDEO
        return self.MediaType.IMAGE

    @property
    def media_url(self):
        if self.resolved_media_type == self.MediaType.VIDEO:
            return self.video.url
        if self.image:
            return self.image.url
        return static(PLACEHOLDER_STATIC_PATH)


class PromoMediaBanner(models.Model):
    """Middle-of-homepage promotional GIF or image banner."""

    title = models.CharField(max_length=140)
    media_file = models.FileField(
        upload_to='site/promos/',
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=['gif', 'webp', 'png', 'jpg', 'jpeg', 'avif'])],
        help_text='Upload promotional GIF or image (GIF, WebP, PNG, JPG, AVIF)',
    )
    target_url = models.CharField(
        max_length=255,
        blank=True,
        help_text='Optional URL when banner is clicked',
    )
    open_in_new_tab = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = JalaliDateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return self.title

    @property
    def media_url(self):
        if self.media_file:
            return self.media_file.url
        return static(PLACEHOLDER_STATIC_PATH)
