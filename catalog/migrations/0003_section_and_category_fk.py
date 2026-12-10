import django.db.models.deletion
from django.db import migrations, models


def migrate_category_sections_forward(apps, schema_editor):
    Section = apps.get_model('catalog', 'Section')
    Category = apps.get_model('catalog', 'Category')

    defaults = {
        'clothing': {
            'name': 'لباس و پوشاک',
            'description': 'شومیز، کت و مانتو، شلوار، تیشرت و هودی',
            'tone': 'neutral',
            'sort_order': 1,
        },
        'accessory': {
            'name': 'اکسسوری',
            'description': 'کیف، کمربند، شال، زیورآلات و عینک',
            'tone': 'rose',
            'sort_order': 2,
        },
    }

    section_cache = {}
    for slug, data in defaults.items():
        sec, _ = Section.objects.get_or_create(slug=slug, defaults=data)
        section_cache[slug] = sec

    for category in Category.objects.order_by('id'):
        code = category.section_code or 'clothing'
        if code not in section_cache:
            sec, _ = Section.objects.get_or_create(
                slug=code,
                defaults={'name': code, 'tone': 'neutral', 'sort_order': 99},
            )
            section_cache[code] = sec
        category.section_fk = section_cache[code]
        category.save(update_fields=['section_fk'])


def migrate_category_sections_backward(apps, schema_editor):
    Category = apps.get_model('catalog', 'Category')
    for category in Category.objects.select_related('section_fk').order_by('id'):
        category.section_code = category.section_fk.slug if category.section_fk else 'clothing'
        category.save(update_fields=['section_code'])


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0002_productimage'),
    ]

    operations = [
        migrations.CreateModel(
            name='Section',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120)),
                ('slug', models.SlugField(allow_unicode=True, max_length=140, unique=True)),
                ('description', models.TextField(blank=True)),
                ('image', models.ImageField(blank=True, null=True, upload_to='sections/')),
                ('tone', models.CharField(choices=[('neutral', 'Neutral Ivory'), ('rose', 'Dusty Rose / Teal')], default='neutral', max_length=20)),
                ('sort_order', models.PositiveSmallIntegerField(default=0)),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={
                'ordering': ('sort_order', 'name', 'id'),
            },
        ),
        migrations.RenameField(
            model_name='category',
            old_name='section',
            new_name='section_code',
        ),
        migrations.AddField(
            model_name='category',
            name='section_fk',
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='categories',
                to='catalog.section',
            ),
        ),
        migrations.RunPython(migrate_category_sections_forward, migrate_category_sections_backward),
        migrations.RemoveField(
            model_name='category',
            name='section_code',
        ),
        migrations.RenameField(
            model_name='category',
            old_name='section_fk',
            new_name='section',
        ),
        migrations.AlterField(
            model_name='category',
            name='section',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='categories',
                to='catalog.section',
            ),
        ),
        migrations.AlterModelOptions(
            name='category',
            options={'ordering': ('section__sort_order', 'sort_order', 'name'), 'verbose_name_plural': 'Categories'},
        ),
    ]
