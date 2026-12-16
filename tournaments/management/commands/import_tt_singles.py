"""Idempotent importer for Table Tennis Singles groups, fixtures, and knockouts."""

import json
from datetime import date, datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from players.models import Player
from tournaments.models import Category, Competitor, Match, Season, Sport


def _resolve_stage(raw_stage: str) -> str:
    """Resolve stage codes like 'qf', 'sf', 'final' safely against Match.Stage."""
    if raw_stage in Match.Stage.values:
        return raw_stage
    if raw_stage == 'qf':
        for val, label in Match.Stage.choices:
            if 'quarter' in label.lower() or val.lower().startswith('qf'):
                return val
    raise CommandError(f'Unknown Match.Stage value "{raw_stage}". Available: {Match.Stage.values}')


class Command(BaseCommand):
    help = 'Import Table Tennis Singles groups, fixtures, and knockouts from JSON.'

    def add_arguments(self, parser):
        parser.add_argument('json_path', type=str, help='Path to the TT Singles JSON file.')

    @transaction.atomic
    def handle(self, *args, **options):
        data_file = Path(options['json_path'])
        if not data_file.is_file():
            raise CommandError(f'File not found: {data_file}')

        payload = json.loads(data_file.read_text(encoding='utf-8'))
        meta_map = {k.lower(): v for k, v in payload.get('new_players_meta', {}).items()}

        season, _ = Season.objects.get_or_create(
            name=payload.get('season', '2026-27'),
            defaults={'is_active': True, 'start_date': date(2026, 12, 16)},
        )
        sport, _ = Sport.objects.get_or_create(
            name=payload.get('sport', 'Table Tennis'),
            defaults={
                'scoring_format': Sport.ScoringFormat.SETS,
                'display_order': 2,
            },
        )
        category, _ = Category.objects.update_or_create(
            season=season,
            sport=sport,
            name=payload.get('category', 'Singles'),
            defaults={
                'age_group': Category.AgeGroup.OPEN,
                'gender': Category.GenderDivision.OPEN,
                'event_format': Category.EventFormat.SINGLES,
                'display_order': 2,
            },
        )

        players_reused = 0
        players_created = 0
        competitors_by_name: dict[str, Competitor] = {}

        for group_name, names in payload.get('groups', {}).items():
            for raw_name in names:
                clean_name = ' '.join(raw_name.split())
                player = Player.objects.filter(full_name__iexact=clean_name).first()
                if player is None:
                    info = meta_map.get(clean_name.lower(), {})
                    is_minor = bool(info.get('is_minor', False))
                    player = Player.objects.create(
                        full_name=clean_name,
                        gender=info.get('gender', ''),
                        is_minor=is_minor,
                        is_public_profile=not is_minor,
                    )
                    players_created += 1
                else:
                    players_reused += 1

                comp, _ = Competitor.objects.update_or_create(
                    category=category,
                    name=player.full_name,
                    defaults={'group_name': group_name},
                )
                comp.players.set([player])
                competitors_by_name[clean_name.lower()] = comp

        created_matches = 0
        updated_matches = 0

        for item in payload.get('fixtures', []):
            c1 = competitors_by_name.get(item['p1'].strip().lower())
            c2 = competitors_by_name.get(item['p2'].strip().lower())
            if c1 is None or c2 is None:
                raise CommandError(f"Unknown competitor in {item['code']}: {item['p1']} vs {item['p2']}")

            _, created = Match.objects.update_or_create(
                category=category,
                match_code=item['code'],
                defaults={
                    'stage': Match.Stage.GROUP,
                    'group_name': item['group'],
                    'venue': '',
                    'scheduled_at': datetime.fromisoformat(item['start']),
                    'side1': c1,
                    'side2': c2,
                    'side1_label': '',
                    'side2_label': '',
                },
            )
            if created:
                created_matches += 1
            else:
                updated_matches += 1

        for item in payload.get('knockouts', []):
            stage_val = _resolve_stage(item['stage'])
            _, created = Match.objects.update_or_create(
                category=category,
                match_code=item['code'],
                defaults={
                    'stage': stage_val,
                    'group_name': '',
                    'venue': '',
                    'scheduled_at': datetime.fromisoformat(item['start']),
                    'side1_label': item['p1_label'],
                    'side2_label': item['p2_label'],
                },
            )
            if created:
                created_matches += 1
            else:
                updated_matches += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'TT Singles import complete: {players_reused} existing players reused, '
                f'{players_created} new players created, {len(competitors_by_name)} competitors, '
                f'{created_matches} matches created ({updated_matches} updated).'
            )
        )

