"""Idempotent importer for Table Tennis Doubles teams, fixtures, and knockouts."""

import json
from datetime import date, datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from players.models import Player
from tournaments.models import Category, Competitor, Match, Season, Sport


class Command(BaseCommand):
    help = 'Import Table Tennis Doubles groups, teams, fixtures, and knockouts from JSON.'

    def add_arguments(self, parser):
        parser.add_argument('json_path', type=str, help='Path to the TT Doubles JSON file.')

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
            name=payload.get('category', 'Doubles'),
            defaults={
                'age_group': Category.AgeGroup.OPEN,
                'gender': Category.GenderDivision.OPEN,
                'event_format': Category.EventFormat.DOUBLES,
                'display_order': 1,
            },
        )

        players_reused = 0
        players_created = 0
        teams_by_code: dict[str, Competitor] = {}

        for team in payload.get('teams', []):
            team_players = []
            for raw_name in team['players']:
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
                team_players.append(player)

            comp, _ = Competitor.objects.update_or_create(
                category=category,
                name=team['name'],
                defaults={'group_name': team['group']},
            )
            comp.players.set(team_players)
            teams_by_code[team['team_code']] = comp

        created_matches = 0
        updated_matches = 0

        for item in payload.get('fixtures', []):
            c1 = teams_by_code.get(item['t1'])
            c2 = teams_by_code.get(item['t2'])
            if c1 is None or c2 is None:
                raise CommandError(f"Unknown team in fixture {item['code']}: {item['t1']} vs {item['t2']}")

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
                    'side1_label': item['t1'],
                    'side2_label': item['t2'],
                },
            )
            if created:
                created_matches += 1
            else:
                updated_matches += 1

        for item in payload.get('knockouts', []):
            _, created = Match.objects.update_or_create(
                category=category,
                match_code=item['code'],
                defaults={
                    'stage': item['stage'],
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
                f'TT Doubles import complete: {players_reused} existing players reused, '
                f'{players_created} new players created, {len(teams_by_code)} teams, '
                f'{created_matches} matches created ({updated_matches} updated).'
            )
        )

