import os
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, override_settings


class ProductionSecurityConfigTests(SimpleTestCase):
    def test_healthz_endpoint_exempt_from_ssl_redirect(self):
        with override_settings(
            SECURE_SSL_REDIRECT=True,
            SECURE_REDIRECT_EXEMPT=[r'^healthz/?$'],
        ):
            response = self.client.get('/healthz/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'ok')

    def test_production_env_defaults_pass_deploy_checks(self):
        env = os.environ.copy()
        env['DJANGO_DEBUG'] = 'False'
        env['DJANGO_SECRET_KEY'] = 'a' * 10 + 'b' * 10 + 'c' * 10 + 'd' * 10 + 'e' * 15
        env['DJANGO_ALLOWED_HOSTS'] = 'example.com,localhost,127.0.0.1'
        env['DJANGO_SECURE_SSL_REDIRECT'] = ''
        env['DJANGO_SESSION_COOKIE_SECURE'] = ''
        env['DJANGO_CSRF_COOKIE_SECURE'] = ''
        env['DJANGO_SECURE_HSTS_SECONDS'] = ''
        env['DJANGO_SECURE_HSTS_PRELOAD'] = ''

        result = subprocess.run(
            [sys.executable, 'manage.py', 'check', '--deploy'],
            cwd=Path(settings.BASE_DIR),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            result.returncode,
            0,
            msg=f'check --deploy failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}',
        )

    def test_production_rejects_placeholder_secret_key(self):
        env = os.environ.copy()
        env['DJANGO_DEBUG'] = 'False'
        env['DJANGO_SECRET_KEY'] = 'change-me-in-production'

        result = subprocess.run(
            [sys.executable, 'manage.py', 'check'],
            cwd=Path(settings.BASE_DIR),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('DJANGO_SECRET_KEY', result.stderr)
