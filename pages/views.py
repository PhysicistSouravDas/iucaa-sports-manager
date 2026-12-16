"""
Public page views for IASE 2026-27.
"""

from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
from urllib.parse import quote

from django.conf import settings
from django.db.models import Count, Min, Prefetch
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from players.utils import build_competitor_segments, player_public_slug
from tournaments.models import Category, MarathonEntry, Match, Season, Sport
from tournaments.standings import build_sport_standings, sport_rules_legend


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


def _get_standings_sports(active_season: Season | None) -> list[Sport]:
    """Return sports that have registered competitors in the active season."""
    if active_season is None:
        return []
    return list(
        Sport.objects.filter(
            categories__season=active_season,
            categories__competitors__isnull=False,
        )
        .exclude(scoring_format=Sport.ScoringFormat.TIMED_RACE)
        .distinct()
        .order_by('display_order', 'name')
    )


def _day_bounds(target_date: date) -> tuple[datetime, datetime]:
    """Return timezone-aware [start, next_day_start) bounds in the active timezone."""
    tz = timezone.get_current_timezone()
    start_dt = datetime.combine(target_date, time.min, tzinfo=tz)
    return start_dt, start_dt + timedelta(days=1)


def _serialize_match(m: Match) -> dict:
    """Normalize a Match instance into a template-friendly dict."""
    local_dt = timezone.localtime(m.scheduled_at) if m.scheduled_at else None
    s1_name = m.side1.display_name if m.side1 else (m.side1_label or 'TBD')
    s2_name = m.side2.display_name if m.side2 else (m.side2_label or 'TBD')
    s1_badge = m.side1_label if (m.side1 and m.side1_label) else ''
    s2_badge = m.side2_label if (m.side2 and m.side2_label) else ''

    is_done = m.status in (Match.Status.COMPLETED, Match.Status.WALKOVER)
    return {
        'id': m.pk,
        'code': m.match_code,
        'sport_slug': m.category.sport.slug,
        'sport_name': m.category.sport.name,
        'category_name': m.category.name,
        'category_slug': m.category.slug,
        'stage': m.stage,
        'stage_display': m.get_stage_display(),
        'is_knockout': m.stage != Match.Stage.GROUP,
        'is_final': m.stage == Match.Stage.FINAL,
        'group_name': m.group_name,
        'venue': m.venue,
        'local_dt': local_dt,
        's1_name': s1_name,
        's2_name': s2_name,
        's1_segments': build_competitor_segments(m.side1, m.side1_label or 'TBD'),
        's2_segments': build_competitor_segments(m.side2, m.side2_label or 'TBD'),
        's1_badge': s1_badge,
        's2_badge': s2_badge,
        's1_winner': is_done and m.winner_side == Match.WinnerSide.SIDE_1,
        's2_winner': is_done and m.winner_side == Match.WinnerSide.SIDE_2,
        'is_draw': is_done and m.winner_side == Match.WinnerSide.DRAW,
        'status': m.status,
        'status_reason': m.status_reason,
        'score': m.score_summary,
    }


def _group_carrom_slots(matches: list[dict]) -> list[dict]:
    """Group Carrom matches by time slot into Board-1 / Board-2 pairs."""
    slots: dict[datetime, dict] = {}
    for m in matches:
        key = m['local_dt']
        if key not in slots:
            slots[key] = {'time': key, 'b1': None, 'b2': None}
        venue_norm = (m['venue'] or '').lower().replace(' ', '')
        if '1' in venue_norm and slots[key]['b1'] is None:
            slots[key]['b1'] = m
        elif '2' in venue_norm and slots[key]['b2'] is None:
            slots[key]['b2'] = m
        elif slots[key]['b1'] is None:
            slots[key]['b1'] = m
        else:
            slots[key]['b2'] = m
    return [slots[k] for k in sorted(slots.keys())]


def _partition_day_matches(qs) -> dict:
    """Split a day's Match queryset into badminton, carrom slots, and table tennis."""
    badminton = []
    carrom = []
    tt = []
    other = []

    for m in qs:
        item = _serialize_match(m)
        slug = item['sport_slug']
        if slug == 'badminton':
            badminton.append(item)
        elif slug == 'carrom':
            carrom.append(item)
        elif slug == 'table-tennis':
            tt.append(item)
        else:
            other.append(item)

    return {
        'badminton': badminton,
        'carrom_slots': _group_carrom_slots(carrom),
        'tt': tt,
        'other': other,
        'has_any': bool(badminton or carrom or tt or other),
    }


def _build_daily_board_context(active_season: Season | None) -> dict:
    """Build IST Today's Fixtures and Yesterday's Results context."""
    today = timezone.localdate()
    yesterday = today - timedelta(days=1)

    empty = {
        'badminton': [],
        'carrom_slots': [],
        'tt': [],
        'other': [],
        'has_any': False,
    }
    if active_season is None:
        return {
            'today_date': today,
            'yesterday_date': yesterday,
            'today_board': empty,
            'yesterday_board': empty,
            'next_match_date': None,
            'first_match_iso': None,
            'has_live_match': False,
        }

    today_start, today_end = _day_bounds(today)
    yest_start, yest_end = _day_bounds(yesterday)

    base_qs = Match.objects.filter(category__season=active_season).select_related(
        'category',
        'category__sport',
        'side1',
        'side2',
    ).prefetch_related('side1__players', 'side2__players')

    today_qs = list(
        base_qs.filter(scheduled_at__gte=today_start, scheduled_at__lt=today_end).order_by(
            'scheduled_at',
            'match_code',
            'pk',
        )
    )
    yest_qs = list(
        base_qs.filter(scheduled_at__gte=yest_start, scheduled_at__lt=yest_end).order_by(
            'scheduled_at',
            'match_code',
            'pk',
        )
    )

    today_board = _partition_day_matches(today_qs)
    yesterday_board = _partition_day_matches(yest_qs)

    next_match_date = None
    if not today_board['has_any']:
        next_match = (
            base_qs.filter(scheduled_at__gte=today_end)
            .exclude(status=Match.Status.CANCELLED)
            .order_by('scheduled_at')
            .first()
        )
        if next_match and next_match.scheduled_at:
            next_match_date = timezone.localtime(next_match.scheduled_at).date()

    active_today = [m for m in today_qs if m.status != Match.Status.CANCELLED and m.scheduled_at]
    first_match_iso = timezone.localtime(active_today[0].scheduled_at).isoformat() if active_today else None
    has_live_match = any(m.status == Match.Status.LIVE for m in today_qs)

    return {
        'today_date': today,
        'yesterday_date': yesterday,
        'today_board': today_board,
        'yesterday_board': yesterday_board,
        'next_match_date': next_match_date,
        'first_match_iso': first_match_iso,
        'has_live_match': has_live_match,
    }


def home(request: HttpRequest) -> HttpResponse:
    """Render the IASE 2026-27 homepage with live fixtures and results."""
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

    context = {
        'season': active_season,
        'marathon_count': marathon_count,
        'rules_count': rules_count,
        'standings_sports': _get_standings_sports(active_season),
    }
    context.update(_build_daily_board_context(active_season))
    return render(request, 'pages/index.html', context)


def live_board(request: HttpRequest) -> HttpResponse:
    """Return the server-rendered daily match board partial for 30s auto-refresh."""
    active_season = Season.objects.filter(is_active=True).first()
    context = _build_daily_board_context(active_season)
    return render(request, 'pages/_daily_board.html', context)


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
                        'player_slug': player_public_slug(entry.player),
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


def match_hub(request: HttpRequest) -> HttpResponse:
    """Hub listing all sports with published match schedules."""
    active_season = Season.objects.filter(is_active=True).first()
    sports_list = []

    if active_season is not None:
        now = timezone.now()
        sports = (
            Sport.objects.filter(categories__season=active_season, categories__matches__isnull=False)
            .exclude(scoring_format=Sport.ScoringFormat.TIMED_RACE)
            .annotate(
                total_matches=Count('categories__matches', distinct=True),
                first_match=Min('categories__matches__scheduled_at'),
            )
            .order_by('display_order', 'name')
        )
        for sp in sports:
            next_m = (
                Match.objects.filter(
                    category__season=active_season,
                    category__sport=sp,
                    scheduled_at__gte=now,
                )
                .exclude(status__in=[Match.Status.COMPLETED, Match.Status.WALKOVER, Match.Status.CANCELLED])
                .order_by('scheduled_at')
                .first()
            )
            sports_list.append(
                {
                    'name': sp.name,
                    'slug': sp.slug,
                    'total_matches': sp.total_matches,
                    'next_dt': timezone.localtime(next_m.scheduled_at) if (next_m and next_m.scheduled_at) else None,
                }
            )

    return render(
        request,
        'pages/match.html',
        {
            'season': active_season,
            'sports_list': sports_list,
        },
    )


def sport_schedule(request: HttpRequest, sport_slug: str) -> HttpResponse:
    """Render Fixtures and Results tabs for a specific sport."""
    active_season = Season.objects.filter(is_active=True).first()
    sport = get_object_or_404(Sport, slug=sport_slug)

    today = timezone.localdate()
    today_start, _ = _day_bounds(today)

    upcoming_days = []
    completed_days = []
    categories = []

    if active_season is not None:
        categories = list(
            Category.objects.filter(season=active_season, sport=sport).order_by('display_order', 'name')
        )
        all_matches = list(
            Match.objects.filter(category__season=active_season, category__sport=sport)
            .select_related('category', 'category__sport', 'side1', 'side2')
            .prefetch_related('side1__players', 'side2__players')
            .order_by('scheduled_at', 'match_code', 'pk')
        )

        upcoming_by_date: dict[date, list[dict]] = defaultdict(list)
        completed_by_date: dict[date, list[dict]] = defaultdict(list)

        for m in all_matches:
            item = _serialize_match(m)
            local_date = item['local_dt'].date() if item['local_dt'] else today

            if m.scheduled_at is None or m.scheduled_at >= today_start:
                upcoming_by_date[local_date].append(item)

            if m.status in (Match.Status.COMPLETED, Match.Status.WALKOVER):
                completed_by_date[local_date].append(item)

        for d in sorted(upcoming_by_date.keys()):
            upcoming_days.append({'date': d, 'matches': upcoming_by_date[d]})

        for d in sorted(completed_by_date.keys(), reverse=True):
            completed_days.append({'date': d, 'matches': completed_by_date[d]})

    return render(
        request,
        'pages/sport_schedule.html',
        {
            'season': active_season,
            'sport': sport,
            'categories': categories,
            'upcoming_days': upcoming_days,
            'completed_days': completed_days,
            'has_upcoming': bool(upcoming_days),
            'has_results': bool(completed_days),
        },
    )


def standings_hub(request: HttpRequest) -> HttpResponse:
    """Hub listing all sports with live group standings."""
    active_season = Season.objects.filter(is_active=True).first()
    sports = _get_standings_sports(active_season)
    sport_cards = []

    for sp in sports:
        comp_count = (
            Category.objects.filter(season=active_season, sport=sp)
            .aggregate(total=Count('competitors', distinct=True))
            .get('total')
            or 0
        )
        done_count = Match.objects.filter(
            category__season=active_season,
            category__sport=sp,
            stage=Match.Stage.GROUP,
            status__in=[Match.Status.COMPLETED, Match.Status.WALKOVER],
        ).count()
        total_group = Match.objects.filter(
            category__season=active_season,
            category__sport=sp,
            stage=Match.Stage.GROUP,
        ).count()
        sport_cards.append(
            {
                'name': sp.name,
                'slug': sp.slug,
                'competitors': comp_count,
                'done_group': done_count,
                'total_group': total_group,
            }
        )

    return render(
        request,
        'pages/standings_hub.html',
        {
            'season': active_season,
            'sport_cards': sport_cards,
        },
    )


def sport_standings(request: HttpRequest, sport_slug: str) -> HttpResponse:
    """Render live group standings / points tables for a specific sport."""
    active_season = Season.objects.filter(is_active=True).first()
    sport = get_object_or_404(Sport, slug=sport_slug)
    category_blocks = build_sport_standings(active_season, sport)
    all_sports = _get_standings_sports(active_season)

    return render(
        request,
        'pages/standings.html',
        {
            'season': active_season,
            'sport': sport,
            'scoring_format': sport.scoring_format,
            'rules_legend': sport_rules_legend(sport),
            'category_blocks': category_blocks,
            'all_sports': all_sports,
        },
    )

