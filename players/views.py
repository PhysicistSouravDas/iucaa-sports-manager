"""Public player profile views (strictly non-minor, zero PII exposed)."""

from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from players.models import Player
from players.utils import build_competitor_segments, player_public_slug
from tournaments.models import MarathonEntry, Match, Season


def _player_initials(full_name: str) -> str:
    parts = [p for p in full_name.replace('.', ' ').split() if p]
    if not parts:
        return 'P'
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _format_duration(td) -> str:
    if td is None:
        return ''
    total_sec = int(td.total_seconds())
    hrs, rem = divmod(total_sec, 3600)
    mins, secs = divmod(rem, 60)
    if hrs:
        return f'{hrs}:{mins:02d}:{secs:02d}'
    return f'{mins:02d}:{secs:02d}'


def player_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """Display an adult player's season registrations, schedule, results, and bio."""
    player = get_object_or_404(
        Player,
        slug=slug,
        is_minor=False,
        is_public_profile=True,
    )
    active_season = Season.objects.filter(is_active=True).first()

    competitors_qs = player.competitor_entries.select_related(
        'category',
        'category__sport',
    ).prefetch_related('players')
    if active_season is not None:
        competitors_qs = competitors_qs.filter(category__season=active_season)
    competitors = list(
        competitors_qs.order_by('category__sport__display_order', 'category__display_order')
    )
    comp_ids = {c.pk for c in competitors}

    marathon_entry = None
    if active_season is not None:
        marathon_entry = (
            MarathonEntry.objects.filter(player=player, category__season=active_season)
            .select_related('category', 'category__sport')
            .first()
        )

    # Event badges (deduplicated sports + categories)
    event_badges = []
    sports_set = set()
    for comp in competitors:
        sports_set.add(comp.category.sport.name)
        partners = [
            {'name': p.full_name, 'slug': player_public_slug(p)}
            for p in comp.players.all()
            if p.pk != player.pk
        ]
        event_badges.append(
            {
                'sport_name': comp.category.sport.name,
                'sport_slug': comp.category.sport.slug,
                'category_name': comp.category.name,
                'group_name': comp.group_name,
                'partners': partners,
                'is_marathon': False,
            }
        )

    if marathon_entry is not None:
        sports_set.add('Marathon')
        event_badges.append(
            {
                'sport_name': 'Marathon',
                'sport_slug': 'marathon',
                'category_name': marathon_entry.category.name,
                'group_name': marathon_entry.category.distance_label,
                'partners': [],
                'is_marathon': True,
            }
        )

    coordinated_sports = []
    if player.user_id:
        coordinated_sports = list(
            player.user.coordinated_sports.order_by('display_order', 'name').values_list(
                'name', flat=True
            )
        )

    upcoming_matches = []
    past_matches = []
    stats = {'played': 0, 'won': 0, 'lost': 0, 'drawn': 0, 'upcoming': 0}

    if comp_ids:
        matches_qs = (
            Match.objects.filter(Q(side1_id__in=comp_ids) | Q(side2_id__in=comp_ids))
            .select_related('category', 'category__sport', 'side1', 'side2')
            .prefetch_related('side1__players', 'side2__players')
            .order_by('scheduled_at', 'match_code', 'pk')
        )
        if active_season is not None:
            matches_qs = matches_qs.filter(category__season=active_season)

        for m in matches_qs:
            on_side1 = m.side1_id in comp_ids
            my_comp = m.side1 if on_side1 else m.side2
            opp_comp = m.side2 if on_side1 else m.side1
            opp_fallback = m.side2_label if on_side1 else m.side1_label

            local_dt = timezone.localtime(m.scheduled_at) if m.scheduled_at else None
            is_done = m.status in (Match.Status.COMPLETED, Match.Status.WALKOVER)

            outcome = None
            if is_done:
                stats['played'] += 1
                if m.winner_side == Match.WinnerSide.DRAW:
                    stats['drawn'] += 1
                    outcome = 'draw'
                elif (on_side1 and m.winner_side == Match.WinnerSide.SIDE_1) or (
                    not on_side1 and m.winner_side == Match.WinnerSide.SIDE_2
                ):
                    stats['won'] += 1
                    outcome = 'win'
                elif m.winner_side in (Match.WinnerSide.SIDE_1, Match.WinnerSide.SIDE_2):
                    stats['lost'] += 1
                    outcome = 'loss'

            partners = []
            if my_comp is not None:
                partners = [
                    {'name': p.full_name, 'slug': player_public_slug(p)}
                    for p in my_comp.players.all()
                    if p.pk != player.pk
                ]

            entry_dict = {
                'code': m.match_code,
                'sport_name': m.category.sport.name,
                'sport_slug': m.category.sport.slug,
                'category_name': m.category.name,
                'stage_display': m.get_stage_display(),
                'is_knockout': m.stage != Match.Stage.GROUP,
                'is_final': m.stage == Match.Stage.FINAL,
                'group_name': m.group_name,
                'venue': m.venue,
                'local_dt': local_dt,
                'opponent_segments': build_competitor_segments(opp_comp, opp_fallback or 'TBD'),
                'partners': partners,
                'status': m.status,
                'status_display': m.get_status_display(),
                'status_reason': m.status_reason,
                'score': m.score_summary,
                'outcome': outcome,
            }

            if m.status in (Match.Status.SCHEDULED, Match.Status.LIVE, Match.Status.RESCHEDULED):
                stats['upcoming'] += 1
                upcoming_matches.append(entry_dict)
            else:
                past_matches.append(entry_dict)

        past_matches.reverse()

    return render(
        request,
        'players/detail.html',
        {
            'player': player,
            'initials': _player_initials(player.full_name),
            'season': active_season,
            'event_badges': event_badges,
            'sports_count': len(sports_set),
            'coordinated_sports': coordinated_sports,
            'stats': stats,
            'upcoming_matches': upcoming_matches,
            'past_matches': past_matches,
            'marathon_entry': marathon_entry,
            'marathon_time': _format_duration(marathon_entry.finish_time) if marathon_entry else '',
        },
    )

