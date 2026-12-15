"""
Public page views for IASE 2026-27.
"""

from django.db.models import Prefetch
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from tournaments.models import Category, MarathonEntry, Season


def home(request: HttpRequest) -> HttpResponse:
    """Render the IASE 2026-27 landing and archive portal page."""
    active_season = Season.objects.filter(is_active=True).first()
    marathon_count = 0
    if active_season is not None:
        marathon_count = MarathonEntry.objects.filter(
            category__season=active_season,
            category__sport__slug='marathon',
        ).count()

    return render(
        request,
        'pages/index.html',
        {
            'season': active_season,
            'marathon_count': marathon_count,
        },
    )


def marathon(request: HttpRequest) -> HttpResponse:
    """Display Marathon participants grouped by star category (no PII exposed)."""
    active_season = Season.objects.filter(is_active=True).first()
    grouped_categories = []
    total_runners = 0

    if active_season is not None:
        ordered_entries = MarathonEntry.objects.select_related('player').order_by(
            'player__reported_age',
            'player__full_name',
        )
        categories = (
            Category.objects.filter(
                season=active_season,
                sport__slug='marathon',
            )
            .prefetch_related(Prefetch('marathon_entries', queryset=ordered_entries))
            .order_by('display_order', 'name')
        )

        for cat in categories:
            runners = []
            for idx, entry in enumerate(cat.marathon_entries.all(), start=1):
                runners.append(
                    {
                        'order': idx,
                        'name': entry.player.full_name,
                        'sort_name': entry.player.full_name.lower(),
                        'gender_code': entry.player.gender,
                        'gender_label': entry.player.get_gender_display() or '—',
                    }
                )
            if runners:
                total_runners += len(runners)
                grouped_categories.append(
                    {
                        'name': cat.name,
                        'distance_label': cat.distance_label,
                        'runners': runners,
                        'count': len(runners),
                    }
                )

    return render(
        request,
        'pages/marathon.html',
        {
            'season': active_season,
            'grouped_categories': grouped_categories,
            'total_runners': total_runners,
        },
    )

