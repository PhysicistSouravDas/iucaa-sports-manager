"""Dynamic group standings calculator for all match-based sports."""

from collections import defaultdict

from players.utils import build_competitor_segments
from tournaments.models import Category, Competitor, Match, Season, Sport


def _fmt_diff(val: int) -> str:
    if val > 0:
        return f'+{val}'
    return str(val)


def _qualify_slots(sport_slug: str, category: Category) -> int:
    """Return how many top entries qualify from each group in this category."""
    cat_slug = category.slug.lower()
    if sport_slug == 'badminton':
        if 'doubles' in cat_slug:
            return 4
        if 'rising-protostars' in cat_slug:
            return 1
        return 2
    if sport_slug in ('carrom', 'table-tennis'):
        return 2
    return 2


def _qualify_note(sport_slug: str, category: Category, slots: int) -> str:
    cat_slug = category.slug.lower()
    if sport_slug == 'badminton':
        if 'doubles' in cat_slug:
            return 'Top 4 advance to Semifinals'
        if 'rising-protostars' in cat_slug:
            return 'Group winner advances to Final'
        if 'terrific-tauris' in cat_slug:
            return 'Top 2 advance to Final'
        return 'Top 2 advance to Semifinals'
    if sport_slug == 'carrom':
        return 'Top 2 qualify (Group A/B -> SF, Group C -> Final)'
    if sport_slug == 'table-tennis':
        if 'singles' in cat_slug:
            return 'Top 2 advance to Quarter-finals'
        return 'Top 2 advance to Semifinals'
    return f'Top {slots} advance'


def sport_rules_legend(sport: Sport) -> str:
    """Return a concise scoring & tie-breaker legend for the sport header."""
    if sport.slug == 'table-tennis':
        return 'Win = 2 pts, Loss = 0 · Tie-breaker: Point Difference (PF − PA), then Set Difference'
    if sport.scoring_format == Sport.ScoringFormat.SETS:
        return 'Win = 2 pts, Loss = 0 · Tie-breaker: Set Difference, then Point Difference'
    if sport.scoring_format == Sport.ScoringFormat.POINTS:
        return 'Win = 2 pts, Loss = 0 · Tie-breaker: Board-Point Difference (PF − PA)'
    if sport.scoring_format == Sport.ScoringFormat.GOALS:
        return 'Win = 3 pts, Draw = 1 pt, Loss = 0 · Tie-breaker: Goal Difference, then Goals For'
    if sport.scoring_format == Sport.ScoringFormat.RESULT_ONLY:
        return 'Win = 1 pt, Draw = 0.5 pt, Loss = 0'
    return 'Win = 2 pts, Loss = 0'


def build_sport_standings(season: Season | None, sport: Sport) -> list[dict]:
    """Compute category -> group standings tables for a sport in a season."""
    if season is None:
        return []

    scoring = sport.scoring_format
    categories = list(
        Category.objects.filter(season=season, sport=sport)
        .prefetch_related('competitors__players')
        .order_by('display_order', 'name')
    )
    if not categories:
        return []

    completed_matches = list(
        Match.objects.filter(
            category__in=categories,
            stage=Match.Stage.GROUP,
            status__in=[Match.Status.COMPLETED, Match.Status.WALKOVER],
        ).select_related('category', 'side1', 'side2')
    )

    matches_by_cat: dict[int, list[Match]] = defaultdict(list)
    for m in completed_matches:
        matches_by_cat[m.category_id].append(m)

    category_blocks = []

    for cat in categories:
        competitors = list(cat.competitors.all().order_by('group_name', 'name'))
        if not competitors:
            continue

        rows_by_id: dict[int, dict] = {}
        groups_map: dict[str, list[dict]] = defaultdict(list)

        for comp in competitors:
            gname = comp.group_name or 'Standings'
            row = {
                'competitor_id': comp.pk,
                'name': comp.display_name,
                'segments': build_competitor_segments(comp),
                'group_name': gname,
                'played': 0,
                'won': 0,
                'drawn': 0,
                'lost': 0,
                'points': 0,
                'sets_won': 0,
                'sets_lost': 0,
                'pf': 0,
                'pa': 0,
            }
            rows_by_id[comp.pk] = row
            groups_map[gname].append(row)

        for m in matches_by_cat.get(cat.pk, []):
            if not (m.side1_id and m.side2_id):
                continue
            r1 = rows_by_id.get(m.side1_id)
            r2 = rows_by_id.get(m.side2_id)
            if r1 is None or r2 is None:
                continue

            r1['played'] += 1
            r2['played'] += 1

            win_pts = 3 if scoring == Sport.ScoringFormat.GOALS else (1 if scoring == Sport.ScoringFormat.RESULT_ONLY else 2)
            draw_pts = 1 if scoring == Sport.ScoringFormat.GOALS else (0.5 if scoring == Sport.ScoringFormat.RESULT_ONLY else 1)

            if m.winner_side == Match.WinnerSide.SIDE_1:
                r1['won'] += 1
                r1['points'] += win_pts
                r2['lost'] += 1
            elif m.winner_side == Match.WinnerSide.SIDE_2:
                r2['won'] += 1
                r2['points'] += win_pts
                r1['lost'] += 1
            elif m.winner_side == Match.WinnerSide.DRAW:
                r1['drawn'] += 1
                r2['drawn'] += 1
                r1['points'] += draw_pts
                r2['points'] += draw_pts

            data = m.score_data if isinstance(m.score_data, dict) else {}

            if scoring == Sport.ScoringFormat.SETS:
                for pair in data.get('sets') or []:
                    if isinstance(pair, (list, tuple)) and len(pair) == 2:
                        a, b = int(pair[0]), int(pair[1])
                        r1['pf'] += a
                        r1['pa'] += b
                        r2['pf'] += b
                        r2['pa'] += a
                        if a > b:
                            r1['sets_won'] += 1
                            r2['sets_lost'] += 1
                        elif b > a:
                            r2['sets_won'] += 1
                            r1['sets_lost'] += 1

            elif scoring == Sport.ScoringFormat.POINTS:
                if data.get('p1') is not None and data.get('p2') is not None:
                    a, b = int(data['p1']), int(data['p2'])
                    r1['pf'] += a
                    r1['pa'] += b
                    r2['pf'] += b
                    r2['pa'] += a

            elif scoring == Sport.ScoringFormat.GOALS:
                if data.get('goals_1') is not None and data.get('goals_2') is not None:
                    a, b = int(data['goals_1']), int(data['goals_2'])
                    r1['pf'] += a
                    r1['pa'] += b
                    r2['pf'] += b
                    r2['pa'] += a

        slots = _qualify_slots(sport.slug, cat)
        note = _qualify_note(sport.slug, cat, slots)

        group_tables = []
        for gname in sorted(groups_map.keys()):
            g_rows = groups_map[gname]
            has_results = any(r['played'] > 0 for r in g_rows)

            for r in g_rows:
                r['sd'] = r['sets_won'] - r['sets_lost']
                r['pd'] = r['pf'] - r['pa']
                r['sd_display'] = _fmt_diff(r['sd'])
                r['pd_display'] = _fmt_diff(r['pd'])
                if isinstance(r['points'], float) and r['points'].is_integer():
                    r['points_display'] = str(int(r['points']))
                else:
                    r['points_display'] = str(r['points'])

            if sport.slug == 'table-tennis':
                # TT Doubles official rule: Wins/Points -> Point Diff -> Set Diff -> PF
                g_rows.sort(key=lambda r: (-r['points'], -r['won'], -r['pd'], -r['sd'], -r['pf'], r['name'].lower()))
            elif scoring == Sport.ScoringFormat.SETS:
                # Badminton: Points -> Wins -> Set Diff -> Point Diff -> PF
                g_rows.sort(key=lambda r: (-r['points'], -r['won'], -r['sd'], -r['pd'], -r['pf'], r['name'].lower()))
            elif scoring == Sport.ScoringFormat.POINTS:
                # Carrom: Points -> Wins -> Board-Point Diff -> PF
                g_rows.sort(key=lambda r: (-r['points'], -r['won'], -r['pd'], -r['pf'], r['name'].lower()))
            elif scoring == Sport.ScoringFormat.GOALS:
                g_rows.sort(key=lambda r: (-r['points'], -r['pd'], -r['pf'], r['name'].lower()))
            else:
                g_rows.sort(key=lambda r: (-r['points'], -r['won'], r['name'].lower()))

            for idx, r in enumerate(g_rows, start=1):
                r['rank'] = idx
                r['qualifies'] = has_results and idx <= slots

            group_tables.append(
                {
                    'group_name': gname,
                    'rows': g_rows,
                    'has_results': has_results,
                    'qualify_slots': slots,
                }
            )

        category_blocks.append(
            {
                'name': cat.name,
                'slug': cat.slug,
                'qualify_note': note,
                'groups': group_tables,
            }
        )

    return category_blocks

