"""
Public page views for IASE 2026-27.
"""

from pathlib import Path
from urllib.parse import quote

from django.conf import settings
from django.db.models import Prefetch
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from tournaments.models import Category, MarathonEntry, Season


def _format_file_size(size_bytes: int) -> str:
    """Format byte size into a compact human-readable string."""
    if size_bytes >= 1024 * 1024:
        return f'{size_bytes / (1024 * 1024):.1f} MB'
    return f'{max(1, round(size_bytes / 1024))} KB'


def _format_rule_title(stem: str) -> str:
    """Turn a filename stem like 'table-tennis-rules' into 'Table Tennis'."""
    cleaned = stem.replace('_', '-').strip('-')
    if cleaned.lower().endswith('-rules'):
        cleaned = cleaned[:-6]
    words = [w for w in cleaned.split('-') if w]
    if not words:
        return 'Rules'
    if words[0].lower() == 'general':
        return 'General Rules & Guidelines'
    return ' '.join(w.capitalize() for w in words)


def _get_rules_documents(season_slug: str) -> tuple[list[dict], list[dict]]:
    """Scan media/<season>/rules/ for PDFs, separating general and sport rules."""
    rules_dir = Path(settings.MEDIA_ROOT) / season_slug / 'rules'
    if not rules_dir.is_dir():
        return [], []

    general_docs = []
    sport_docs = []

    for pdf_path in sorted(rules_dir.iterdir(), key=lambda p: p.name.lower()):
        if not pdf_path.is_file() or pdf_path.suffix.lower() != '.pdf':
            continue

        item = {
            'title': _format_rule_title(pdf_path.stem),
            'filename': pdf_path.name,
            'url': f'{settings.MEDIA_URL}{season_slug}/rules/{quote(pdf_path.name)}',
            'size_display': _format_file_size(pdf_path.stat().st_size),
        }
        if pdf_path.stem.lower().startswith('general'):
            general_docs.append(item)
        else:
            sport_docs.append(item)

    return general_docs, sport_docs


def home(request: HttpRequest) -> HttpResponse:
    """Render the IASE 2026-27 landing and archive portal page."""
    active_season = Season.objects.filter(is_active=True).first()
    season_slug = active_season.slug if active_season else '2026-27'

    marathon_count = 0
    if active_season is not None:
        marathon_count = MarathonEntry.objects.filter(
            category__season=active_season,
            category__sport__slug='marathon',
        ).count()

    general_docs, sport_docs = _get_rules_documents(season_slug)
    rules_count = len(general_docs) + len(sport_docs)

    return render(
        request,
        'pages/index.html',
        {
            'season': active_season,
            'marathon_count': marathon_count,
            'rules_count': rules_count,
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


def rules(request: HttpRequest) -> HttpResponse:
    """Display general and sport-specific rules PDFs for the active season."""
    active_season = Season.objects.filter(is_active=True).first()
    season_slug = active_season.slug if active_season else '2026-27'
    general_docs, sport_docs = _get_rules_documents(season_slug)

    return render(
        request,
        'pages/rules.html',
        {
            'season': active_season,
            'general_docs': general_docs,
            'sport_docs': sport_docs,
            'total_docs': len(general_docs) + len(sport_docs),
        },
    )

