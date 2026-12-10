from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Category, Product, ProductImage, ProductVariant, Section
from storefront.models import (
    FooterColumn,
    FooterLink,
    HeaderMenuItem,
    HeroBanner,
    SiteSettings,
    Story,
    StoryHighlight,
)

SEED_SECTIONS = [
    {
        'slug': 'clothing',
        'name': 'لباس و پوشاک',
        'description': 'شومیز، کت و مانتو، شلوار، تیشرت و هودی',
        'tone': Section.Tone.NEUTRAL,
        'sort_order': 1,
    },
    {
        'slug': 'accessory',
        'name': 'اکسسوری',
        'description': 'کیف، کمربند، شال، زیورآلات و عینک',
        'tone': Section.Tone.ROSE,
        'sort_order': 2,
    },
]

SEED_CATEGORIES = [
    # Clothing categories
    {
        'name': 'پیراهن و شومیز',
        'slug': 'shirts-blouses',
        'section_slug': 'clothing',
        'description': 'انواع پیراهن و شومیزهای روزمره و مجلسی با پارچه‌های لطیف.',
        'sort_order': 1,
    },
    {
        'name': 'کت و مانتو',
        'slug': 'coats-mantos',
        'section_slug': 'clothing',
        'description': 'کت‌های تک و مانتوهای خوش‌فرم برای استایل شهری.',
        'sort_order': 2,
    },
    {
        'name': 'شلوار و جین',
        'slug': 'pants-jeans',
        'section_slug': 'clothing',
        'description': 'شلوارهای کتان، پارچه‌ای و جین در قواره‌های متنوع.',
        'sort_order': 3,
    },
    {
        'name': 'تیشرت و هودی',
        'slug': 'tshirts-hoodies',
        'section_slug': 'clothing',
        'description': 'تیشرت‌های نخ‌پنبه و هودی‌های راحت برای استفاده روزانه.',
        'sort_order': 4,
    },
    # Accessory categories
    {
        'name': 'کیف و کوله',
        'slug': 'bags',
        'section_slug': 'accessory',
        'description': 'کیف‌های دوشی، دستی و مینیمال برای تکمیل استایل.',
        'sort_order': 1,
    },
    {
        'name': 'کمربند و شال',
        'slug': 'belts-scarves',
        'section_slug': 'accessory',
        'description': 'کمربندهای چرمی و شال‌های نخی و ابریشمی.',
        'sort_order': 2,
    },
    {
        'name': 'زیورآلات و ساعت',
        'slug': 'jewelry-watches',
        'section_slug': 'accessory',
        'description': 'گردنبند، دستبند و ساعت‌های ظریف و روزمره.',
        'sort_order': 3,
    },
    {
        'name': 'عینک و کلاه',
        'slug': 'sunglasses-hats',
        'section_slug': 'accessory',
        'description': 'عینک‌های آفتابی استاندارد و کلاه‌های فصلی.',
        'sort_order': 4,
    },
]

SEED_PRODUCTS = [
    # Clothing products
    {
        'category_slug': 'shirts-blouses',
        'name': 'شومیز لینن یقه دیپلمات',
        'slug': 'linen-diplomat-shirt',
        'sku': 'AVN-CL-101',
        'material': 'لینن طبیعی نخ‌پنبه',
        'price': 1280000,
        'compare_at_price': 1490000,
        'description': 'شومیز خنک و تنفس‌پذیر با برش آزاد، مناسب استفاده روزمره و محیط کار.',
        'is_featured': True,
        'variants': [
            ('S', 'سفید شیری', 8),
            ('M', 'سفید شیری', 12),
            ('L', 'نسکافه‌ای', 6),
        ],
    },
    {
        'category_slug': 'coats-mantos',
        'name': 'کت تک کتان مینیمال',
        'slug': 'minimal-cotton-blazer',
        'sku': 'AVN-CL-102',
        'material': 'کتان سنگشور',
        'price': 2650000,
        'compare_at_price': None,
        'description': 'کت خوش‌فرم با آستر سبک و جیب‌های کاربردی برای استایل اسمارت‌کژوال.',
        'is_featured': True,
        'variants': [
            ('M', 'ذغالی', 5),
            ('L', 'ذغالی', 7),
            ('XL', 'کرم', 4),
        ],
    },
    {
        'category_slug': 'pants-jeans',
        'name': 'شلوار واید لگ کتان',
        'slug': 'wide-leg-cotton-pants',
        'sku': 'AVN-CL-103',
        'material': 'کتان کشی',
        'price': 1590000,
        'compare_at_price': 1850000,
        'description': 'شلوار فاق بلند با تن‌خور راحت و ایستایی زیبا در طول روز.',
        'is_featured': True,
        'variants': [
            ('38', 'مشکی', 9),
            ('40', 'مشکی', 10),
            ('42', 'بژ', 6),
        ],
    },
    {
        'category_slug': 'tshirts-hoodies',
        'name': 'تیشرت اورسایز نخ‌پنبه سوپر',
        'slug': 'oversize-cotton-tshirt',
        'sku': 'AVN-CL-104',
        'material': 'نخ‌پنبه ۱۰۰٪',
        'price': 740000,
        'compare_at_price': None,
        'description': 'تیشرت با دوخت تمیز و بافت نرم بدون آبرفت برای استفاده روزانه.',
        'is_featured': False,
        'variants': [
            ('M', 'سفید', 15),
            ('L', 'زیتونی', 11),
            ('XL', 'مشکی', 9),
        ],
    },
    {
        'category_slug': 'tshirts-hoodies',
        'name': 'هودی دورس سه‌نخ کلاسیک',
        'slug': 'classic-fleece-hoodie',
        'sku': 'AVN-CL-105',
        'material': 'دورس پنبه سه‌نخ',
        'price': 1890000,
        'compare_at_price': 2150000,
        'description': 'هودی گرم و نرم با کلاه دولایه و جیب کانگورویی.',
        'is_featured': True,
        'variants': [
            ('M', 'طوسی ملانژ', 7),
            ('L', 'سرمه‌ای', 8),
        ],
    },
    {
        'category_slug': 'coats-mantos',
        'name': 'مانتو عبایی الیاف طبیعی',
        'slug': 'natural-fiber-manto',
        'sku': 'AVN-CL-106',
        'material': 'الیاف ویسکوز و لینن',
        'price': 2190000,
        'compare_at_price': None,
        'description': 'طراحی آزاد و سبک با برش مدرن مناسب چهارفصل.',
        'is_featured': False,
        'variants': [
            ('Free Size', 'خاکی', 10),
            ('Free Size', 'مشکی', 8),
        ],
    },
    # Accessory products (separate category section)
    {
        'category_slug': 'bags',
        'name': 'کیف دوشی چرم مصنوعی مینیمال',
        'slug': 'minimal-crossbody-bag',
        'sku': 'AVN-AC-201',
        'material': 'چرم گیاهی با یراق فلزی',
        'price': 1350000,
        'compare_at_price': 1550000,
        'description': 'کیف سبک با بند قابل تنظیم و محفظه داخلی زیپ‌دار.',
        'is_featured': True,
        'variants': [
            ('Free Size', 'قهوه‌ای سوخته', 10),
            ('Free Size', 'مشکی', 14),
        ],
    },
    {
        'category_slug': 'belts-scarves',
        'name': 'کمربند چرمی سگک مات',
        'slug': 'matte-buckle-leather-belt',
        'sku': 'AVN-AC-202',
        'material': 'چرم طبیعی گاوی',
        'price': 690000,
        'compare_at_price': None,
        'description': 'کمربند کلاسیک مناسب شلوار جین و پارچه‌ای با سگک ضدزنگ.',
        'is_featured': False,
        'variants': [
            ('105 cm', 'مشکی', 12),
            ('115 cm', 'عسلی', 9),
        ],
    },
    {
        'category_slug': 'jewelry-watches',
        'name': 'گردنبند زنجیری استیل طلایی',
        'slug': 'gold-steel-chain-necklace',
        'sku': 'AVN-AC-203',
        'material': 'استیل ۳۱۶ ضدحساسیت',
        'price': 540000,
        'compare_at_price': 650000,
        'description': 'گردنبند ظریف با آبکاری ماندگار و مقاوم در برابر تغییر رنگ.',
        'is_featured': True,
        'variants': [
            ('Free Size', 'طلایی', 18),
            ('Free Size', 'نقره‌ای', 12),
        ],
    },
    {
        'category_slug': 'sunglasses-hats',
        'name': 'عینک آفتابی فریم استات UV400',
        'slug': 'acetate-uv400-sunglasses',
        'sku': 'AVN-AC-204',
        'material': 'استات دست‌ساز با عدسی پلاریزه',
        'price': 1120000,
        'compare_at_price': None,
        'description': 'محافظت کامل در برابر اشعه UV به همراه قاب محافظ.',
        'is_featured': False,
        'variants': [
            ('Free Size', 'لاکی قهوه‌ای', 7),
            ('Free Size', 'مشکی', 9),
        ],
    },
    {
        'category_slug': 'belts-scarves',
        'name': 'شال نخی بافت وال هندسی',
        'slug': 'geometric-voile-scarf',
        'sku': 'AVN-AC-205',
        'material': 'نخ وال سبک',
        'price': 480000,
        'compare_at_price': 590000,
        'description': 'شال ایستاده و خوش‌فرم با رنگ‌بندی ملایم و بدون سر خوردن.',
        'is_featured': False,
        'variants': [
            ('Free Size', 'کرم کاراملی', 16),
            ('Free Size', 'سبز سدر', 11),
        ],
    },
]


class Command(BaseCommand):
    help = 'Seed initial clothing and accessory categories and products into SQLite.'

    @transaction.atomic
    def handle(self, *args, **options):
        section_map = {}
        for sec_data in SEED_SECTIONS:
            section, _ = Section.objects.update_or_create(
                slug=sec_data['slug'],
                defaults={
                    'name': sec_data['name'],
                    'description': sec_data['description'],
                    'tone': sec_data['tone'],
                    'sort_order': sec_data['sort_order'],
                    'is_active': True,
                },
            )
            section_map[section.slug] = section

        category_map = {}
        for cat_data in SEED_CATEGORIES:
            category, _ = Category.objects.update_or_create(
                slug=cat_data['slug'],
                defaults={
                    'name': cat_data['name'],
                    'section': section_map[cat_data['section_slug']],
                    'description': cat_data['description'],
                    'sort_order': cat_data['sort_order'],
                    'is_active': True,
                },
            )
            category_map[category.slug] = category

        created_products = 0
        for prod_data in SEED_PRODUCTS:
            category = category_map[prod_data['category_slug']]
            product, created = Product.objects.update_or_create(
                sku=prod_data['sku'],
                defaults={
                    'category': category,
                    'name': prod_data['name'],
                    'slug': prod_data['slug'],
                    'material': prod_data['material'],
                    'price': prod_data['price'],
                    'compare_at_price': prod_data['compare_at_price'],
                    'description': prod_data['description'],
                    'is_featured': prod_data['is_featured'],
                    'is_active': True,
                },
            )
            if created:
                created_products += 1

            for size, color, stock in prod_data['variants']:
                ProductVariant.objects.update_or_create(
                    product=product,
                    size=size,
                    color=color,
                    defaults={'stock': stock, 'is_active': True},
                )

            gallery_angles = [
                (1, 'نمای اصلی محصول'),
                (2, 'نمای جزئیات و بافت'),
                (3, 'نمای زاویه دوم'),
            ]
            for order_num, angle_caption in gallery_angles:
                ProductImage.objects.update_or_create(
                    product=product,
                    sort_order=order_num,
                    defaults={
                        'alt_text': f'{product.name} - {angle_caption}',
                        'is_active': True,
                    },
                )

        self._seed_storefront_defaults(category_map)

        self.stdout.write(
            self.style.SUCCESS(
                f'Seed complete: {Category.objects.count()} categories, '
                f'{Product.objects.count()} products ({created_products} newly created).'
            )
        )

    def _seed_storefront_defaults(self, category_map):
        if not SiteSettings.objects.exists():
            SiteSettings.objects.create()

        if not HeaderMenuItem.objects.exists():
            HeaderMenuItem.objects.bulk_create(
                [
                    HeaderMenuItem(title='خانه', url='/', sort_order=1),
                    HeaderMenuItem(title='لباس و پوشاک', url='/clothing/', sort_order=2),
                    HeaderMenuItem(title='اکسسوری', url='/accessories/', sort_order=3),
                    HeaderMenuItem(title='همه محصولات', url='/products/', sort_order=4),
                ]
            )

        if not FooterColumn.objects.exists():
            col_clothing = FooterColumn.objects.create(title='لباس و پوشاک', sort_order=1)
            FooterLink.objects.bulk_create(
                [
                    FooterLink(column=col_clothing, title='همه لباس‌ها', url='/clothing/', sort_order=1),
                    FooterLink(column=col_clothing, title='پیراهن و شومیز', url='/category/shirts-blouses/', sort_order=2),
                    FooterLink(column=col_clothing, title='کت و مانتو', url='/category/coats-mantos/', sort_order=3),
                    FooterLink(column=col_clothing, title='شلوار و جین', url='/category/pants-jeans/', sort_order=4),
                    FooterLink(column=col_clothing, title='تیشرت و هودی', url='/category/tshirts-hoodies/', sort_order=5),
                ]
            )
            col_acc = FooterColumn.objects.create(title='اکسسوری', sort_order=2)
            FooterLink.objects.bulk_create(
                [
                    FooterLink(column=col_acc, title='همه اکسسوری‌ها', url='/accessories/', sort_order=1),
                    FooterLink(column=col_acc, title='کیف و کوله', url='/category/bags/', sort_order=2),
                    FooterLink(column=col_acc, title='کمربند و شال', url='/category/belts-scarves/', sort_order=3),
                    FooterLink(column=col_acc, title='زیورآلات و ساعت', url='/category/jewelry-watches/', sort_order=4),
                    FooterLink(column=col_acc, title='عینک و کلاه', url='/category/sunglasses-hats/', sort_order=5),
                ]
            )

        if not HeroBanner.objects.exists():
            HeroBanner.objects.bulk_create(
                [
                    HeroBanner(
                        placement=HeroBanner.Placement.HERO,
                        tone=HeroBanner.Tone.NEUTRAL,
                        eyebrow='کالکشن جدید',
                        title='سادگی، همیشه ماندگار است',
                        subtitle='هر قطعه با دقت انتخاب شده تا استایلی منحصربه‌فرد، شیک و مینیمال را برای شما خلق کند.',
                        primary_cta_text='مشاهده کالکشن ←',
                        primary_cta_url='/clothing/',
                        secondary_cta_text='بخش اکسسوری',
                        secondary_cta_url='/accessories/',
                        sort_order=1,
                    ),
                    HeroBanner(
                        placement=HeroBanner.Placement.SECTION_SHOWCASE,
                        tone=HeroBanner.Tone.NEUTRAL,
                        eyebrow='بخش اصلی',
                        title='بخش پوشاک و لباس',
                        subtitle='شومیز، کت و مانتو، شلوار، تیشرت و هودی',
                        primary_cta_text='ورود به بخش لباس ←',
                        primary_cta_url='/clothing/',
                        sort_order=1,
                    ),
                    HeroBanner(
                        placement=HeroBanner.Placement.SECTION_SHOWCASE,
                        tone=HeroBanner.Tone.ROSE,
                        eyebrow='دسته‌بندی جداگانه',
                        title='بخش اکسسوری',
                        subtitle='کیف، کمربند، شال، زیورآلات و عینک',
                        primary_cta_text='ورود به بخش اکسسوری ←',
                        primary_cta_url='/accessories/',
                        sort_order=2,
                    ),
                ]
            )

        if not StoryHighlight.objects.exists():
            highlights_seed = [
                (
                    'کالکشن جدید',
                    StoryHighlight.RingStyle.BURGUNDY,
                    1,
                    [
                        ('معرفی کالکشن مینیمال فصل جدید', 1),
                        ('ترکیب رنگ‌های گرم و آیوری LIVENA', 2),
                    ],
                ),
                (
                    'اکسسوری‌ها',
                    StoryHighlight.RingStyle.TEAL,
                    2,
                    [
                        ('کیف، کمربند و شال‌های منتخب', 1),
                        ('جزئیات دوخت و متریال باکیفیت', 2),
                    ],
                ),
                (
                    'استایل روزمره',
                    StoryHighlight.RingStyle.BURGUNDY,
                    3,
                    [
                        ('ست شومیز لینن و شلوار واید لگ', 1),
                        ('پیشنهاد استایل مینیمال روزانه', 2),
                    ],
                ),
                (
                    'راهنمای خرید',
                    StoryHighlight.RingStyle.TEAL,
                    4,
                    [
                        ('ثبت سفارش سریع و پیگیری در پروفایل', 1),
                        ('ارسال به سراسر کشور با بسته‌بندی ویژه', 2),
                    ],
                ),
            ]
            for h_title, ring, order_idx, stories_list in highlights_seed:
                highlight = StoryHighlight.objects.create(
                    title=h_title,
                    ring_style=ring,
                    sort_order=order_idx,
                    is_active=True,
                )
                for caption, s_order in stories_list:
                    Story.objects.create(
                        highlight=highlight,
                        caption=caption,
                        media_type=Story.MediaType.IMAGE,
                        duration_seconds=5,
                        sort_order=s_order,
                        is_active=True,
                    )
