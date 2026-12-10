from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.core.files.base import File
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError

from catalog.models import Category, Product, ProductImage, Section
from config.storage import ARVAN_MANAGEMENT_API_BASE, ArvanCloudS3Storage, get_arvan_s3_client
from storefront.models import HeroBanner, PromoMediaBanner, SiteSettings, Story, StoryHighlight

MEDIA_MODEL_FIELDS = (
    (Section, 'image'),
    (Category, 'image'),
    (Product, 'image'),
    (ProductImage, 'image'),
    (SiteSettings, 'logo'),
    (HeroBanner, 'image'),
    (StoryHighlight, 'background_image'),
    (Story, 'image'),
    (Story, 'video'),
    (PromoMediaBanner, 'media_file'),
)


def _collect_db_media_names() -> set[str]:
    names: set[str] = set()
    for model, field_name in MEDIA_MODEL_FIELDS:
        qs = model.objects.exclude(**{field_name: ''}).exclude(**{f'{field_name}__isnull': True})
        for val in qs.values_list(field_name, flat=True):
            if val:
                names.add(str(val).lstrip('/'))
    return names


def _collect_local_media_files(media_root: Path) -> dict[str, Path]:
    if not media_root.exists():
        return {}
    return {
        path.relative_to(media_root).as_posix(): path
        for path in sorted(media_root.rglob('*'))
        if path.is_file()
    }


class Command(BaseCommand):
    help = 'Verify ArvanCloud Object Storage (S3) connection and sync existing local media files.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--check',
            action='store_true',
            help='Only check ArvanCloud S3 bucket connectivity (and Management API if ARVAN_API_KEY is set).',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show which local media files would be uploaded without modifying ArvanCloud.',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Re-upload files even if they already exist in the ArvanCloud bucket.',
        )

    def handle(self, *args, **options):
        if not settings.USE_S3:
            raise CommandError('USE_S3 is False. Set USE_S3=True and ArvanCloud keys in .env first.')

        # Force LazyObject evaluation before checking backend type.
        _ = default_storage.bucket_name
        storage = getattr(default_storage, '_wrapped', default_storage)
        if not isinstance(storage, ArvanCloudS3Storage):
            raise CommandError('Default storage is not ArvanCloudS3Storage.')

        self._check_s3_bucket()
        if options['check']:
            self._check_management_api()
            return

        media_root = Path(settings.MEDIA_ROOT)
        local_files = _collect_local_media_files(media_root)
        db_names = _collect_db_media_names()

        missing_locally = sorted(db_names - set(local_files.keys()))
        if missing_locally:
            self.stdout.write(
                self.style.WARNING(
                    f'DB references {len(missing_locally)} file(s) not present in {media_root}: '
                    + ', '.join(missing_locally[:5])
                )
            )

        uploaded = 0
        skipped = 0
        dry_run = options['dry_run']
        force = options['force']

        for rel_name, local_path in local_files.items():
            exists = storage.exists(rel_name)
            if exists and not force:
                skipped += 1
                continue

            if dry_run:
                action = 'overwrite' if exists else 'upload'
                self.stdout.write(f'[dry-run] Would {action}: {rel_name}')
                uploaded += 1
                continue

            if exists and force:
                storage.delete(rel_name)

            with local_path.open('rb') as fh:
                storage.save(rel_name, File(fh, name=local_path.name))
            self.stdout.write(self.style.SUCCESS(f'Uploaded: {rel_name}'))
            uploaded += 1

        self.stdout.write(
            self.style.SUCCESS(f'Sync complete: {uploaded} uploaded, {skipped} skipped.')
        )

    def _check_s3_bucket(self) -> None:
        client = get_arvan_s3_client()
        bucket = settings.AWS_STORAGE_BUCKET_NAME
        try:
            client.head_bucket(Bucket=bucket)
        except (ClientError, BotoCoreError) as exc:
            raise CommandError(
                f'Failed to access ArvanCloud S3 bucket "{bucket}" at '
                f'{settings.AWS_S3_ENDPOINT_URL}: {exc}'
            ) from exc
        self.stdout.write(
            self.style.SUCCESS(
                f'ArvanCloud S3 OK: bucket="{bucket}" endpoint="{settings.AWS_S3_ENDPOINT_URL}"'
            )
        )

    def _check_management_api(self) -> None:
        api_key = getattr(settings, 'ARVAN_API_KEY', '')
        if not api_key:
            return
        bucket = settings.AWS_STORAGE_BUCKET_NAME
        req = Request(
            f'{ARVAN_MANAGEMENT_API_BASE}/buckets/{bucket}',
            headers={
                'Authorization': f'Apikey {api_key}',
                'Accept': 'application/json',
            },
        )
        try:
            with urlopen(req, timeout=10) as resp:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'ArvanCloud Management API v1.0.0 OK (HTTP {resp.status}) for bucket "{bucket}".'
                    )
                )
        except (HTTPError, URLError) as exc:
            self.stdout.write(
                self.style.WARNING(f'ArvanCloud Management API check failed: {exc}')
            )
