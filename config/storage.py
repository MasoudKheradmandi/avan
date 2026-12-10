import os

import boto3
from botocore.config import Config
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from storages.backends.s3 import S3Storage


ARVAN_REGIONAL_ENDPOINTS = {
    'ir-thr-at1': 'https://s3.ir-thr-at1.arvanstorage.ir',
    'ir-pym-hd1': 'https://hot.ir-central1.arvanstorage.ir',
    'ir-tbz-sh1': 'https://s3.ir-tbz-sh1.arvanstorage.ir',
    'eu-west1': 'https://s3.eu-west1.arvanstorage.ir',
}

ARVAN_MANAGEMENT_API_BASE = 'https://storage.arvanapis.ir/v1'


def build_arvan_botocore_config(
    addressing_style: str = 'path',
    signature_version: str = 's3v4',
    proxies: dict | None = None,
) -> Config:
    """Return botocore Config tuned for ArvanCloud Object Storage (S3-compatible).

    Explicitly sets ``request_checksum_calculation='when_required'`` and
    ``response_checksum_validation='when_required'`` to prevent boto3 >= 1.36
    from sending AWS-only CRC checksum headers rejected by S3-compatible providers.
    """
    return Config(
        s3={'addressing_style': addressing_style or 'path'},
        signature_version=signature_version or 's3v4',
        proxies=proxies,
        request_checksum_calculation='when_required',
        response_checksum_validation='when_required',
    )


class ArvanCloudS3Storage(S3Storage):
    """Django default storage backend configured for ArvanCloud Object Storage (S3)."""

    def __init__(self, **settings_kwargs):
        super().__init__(**settings_kwargs)
        self._validate_arvan_config()
        self.client_config = build_arvan_botocore_config(
            addressing_style=self.addressing_style or 'path',
            signature_version=self.signature_version or 's3v4',
            proxies=self.proxies,
        )

    def _validate_arvan_config(self) -> None:
        missing = []
        if not self.access_key:
            missing.append('AWS_ACCESS_KEY_ID')
        if not self.secret_key:
            missing.append('AWS_SECRET_ACCESS_KEY')
        if not self.bucket_name:
            missing.append('AWS_STORAGE_BUCKET_NAME')
        if not self.endpoint_url:
            missing.append('AWS_S3_ENDPOINT_URL')
        if missing:
            raise ImproperlyConfigured(
                'ArvanCloud S3 storage is enabled (USE_S3=True) but required environment '
                f'variables are missing: {", ".join(missing)}. Check your .env file.'
            )


def get_arvan_s3_client():
    """Return a configured boto3 S3 client for direct ArvanCloud operations."""
    endpoint_url = getattr(settings, 'AWS_S3_ENDPOINT_URL', None) or os.environ.get(
        'AWS_S3_ENDPOINT_URL', ARVAN_REGIONAL_ENDPOINTS['ir-thr-at1']
    )
    access_key = getattr(settings, 'AWS_ACCESS_KEY_ID', '') or os.environ.get('AWS_ACCESS_KEY_ID', '')
    secret_key = getattr(settings, 'AWS_SECRET_ACCESS_KEY', '') or os.environ.get('AWS_SECRET_ACCESS_KEY', '')
    region_name = getattr(settings, 'AWS_S3_REGION_NAME', '') or os.environ.get('AWS_S3_REGION_NAME', 'ir-thr-at1')
    addressing_style = getattr(settings, 'AWS_S3_ADDRESSING_STYLE', 'path')
    signature_version = getattr(settings, 'AWS_S3_SIGNATURE_VERSION', 's3v4')

    return boto3.client(
        's3',
        endpoint_url=endpoint_url,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=region_name,
        config=build_arvan_botocore_config(
            addressing_style=addressing_style,
            signature_version=signature_version,
        ),
    )
