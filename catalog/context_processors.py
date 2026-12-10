from django.db.models import Prefetch

from .models import Category, Section


def store_navigation(request):
    """Expose active sections with their active categories to all templates."""
    sections = list(
        Section.objects.filter(is_active=True).prefetch_related(
            Prefetch('categories', queryset=Category.objects.filter(is_active=True))
        )
    )
    return {
        'nav_sections': sections,
    }
