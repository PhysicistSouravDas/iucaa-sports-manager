"""Helpers for rendering privacy-safe clickable player names."""

from players.models import Player
from tournaments.models import Competitor


def player_public_slug(player: Player | None) -> str | None:
    """Return slug only for non-minor players with public profiles enabled."""
    if player is None or player.is_minor or not player.is_public_profile:
        return None
    return player.slug


def _pop_matching_player(token: str, remaining: list[Player]) -> Player | None:
    """Match a doubles display token (e.g. 'Parth', 'Rahul G') to a Player."""
    t_low = token.strip().lower()
    if not t_low or not remaining:
        return None

    for idx, p in enumerate(remaining):
        if p.full_name.lower() == t_low:
            return remaining.pop(idx)

    for idx, p in enumerate(remaining):
        if p.full_name.lower().startswith(t_low):
            return remaining.pop(idx)

    t_first = t_low.split()[0]
    for idx, p in enumerate(remaining):
        p_parts = p.full_name.lower().split()
        if p_parts and p_parts[0] == t_first:
            return remaining.pop(idx)

    return None


def build_competitor_segments(
    competitor: Competitor | None,
    fallback_label: str = 'TBD',
) -> list[dict]:
    """Return ordered inline segments: [{'sep': str, 'text': str, 'slug': str|None}]."""
    if competitor is None:
        return [{'sep': '', 'text': fallback_label or 'TBD', 'slug': None}]

    display = competitor.display_name
    players = list(competitor.players.all())

    if len(players) == 1:
        return [{'sep': '', 'text': display, 'slug': player_public_slug(players[0])}]

    if len(players) == 2:
        for delim in (' & ', ' + ', ', '):
            if delim in display:
                parts = [part.strip() for part in display.split(delim, 1)]
                if all(parts):
                    remaining = list(players)
                    segments = []
                    for idx, token in enumerate(parts):
                        matched = _pop_matching_player(token, remaining)
                        segments.append(
                            {
                                'sep': '' if idx == 0 else delim,
                                'text': token,
                                'slug': player_public_slug(matched),
                            }
                        )
                    return segments

    return [{'sep': '', 'text': display, 'slug': None}]

