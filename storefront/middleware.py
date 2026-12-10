from django.conf import settings


class RobotsHeaderMiddleware:
    """Attach X-Robots-Tag: noindex, nofollow to private, transactional, and admin paths."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if 'X-Robots-Tag' in response:
            return response

        admin_prefix = '/' + settings.ADMIN_URL.lstrip('/')
        noindex_prefixes = (
            admin_prefix,
            '/accounts/',
            '/cart/',
            '/orders/',
            '/healthz/',
        )
        if any(request.path.startswith(prefix) for prefix in noindex_prefixes):
            response['X-Robots-Tag'] = 'noindex, nofollow'
        return response
