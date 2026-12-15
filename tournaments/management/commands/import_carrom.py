"""Idempotent importer for Carrom groups, round-robin fixtures, and knockouts."""

import json
from datetime import date, datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from players.models import Player
from tournaments.models import Category, Competitor, Match, Season, Sport


class Command(BaseCommand):
    help = 'Import Carrom groups, fixtures, and knockouts from a JSON file.'

    def add_arguments(self, parser):
        parser.add_argument('json_path', type=str, help='Path to the Carrom JSON file.')

    @transaction.atomic
    def handle(self, *args, **options):
        data_file = Path(options['json_path'])
        if not data_file.is_file():
            raise CommandError(f'File not found: {data_file}')

        payload = json.loads(data_file.read_text(encoding='utf-8'))

        season, _ = Season.objects.get_or_create(
            name=payload.get('season', '2026-27'),
            defaults={'is_active': True, 'start_date': date(2026, 12, 16)},
        )
        sport, _ = Sport.objects.get_or_create(
            name=payload.get('sport', 'Carrom'),
            defaults={
                'scoring_format': Sport.ScoringFormat.POINTS,
                'display_order': 3,
            },
        )
        category, _ = Category.objects.get_or_create(
            season=season,
            sport=sport,
            name=payload.get('category', 'Singles'),
            defaults={
                'age_group': Category.AgeGroup.OPEN,
                'gender': Category.GenderDivision.OPEN,
                'event_format': Category.EventFormat.SINGLES,
                'display_order': 1,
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
                    player = Player.objects.create(
                        full_name=clean_name,
                        is_minor=False,
                        is_public_profile=True,
                    )
                    players_created += 1
                else:
                    players_reused += 1

                competitor, _ = Competitor.objects.update_or_create(
                    category=category,
                    name=player.full_name,
                    defaults={'group_name': group_name},
                )
                competitor.players.add(player)
                competitors_by_name[clean_name.lower()] = competitor

        created_matches = 0
        updated_matches = 0

        for item in payload.get('fixtures', []):
            c1 = competitors_by_name.get(item['p1'].strip().lower())
            c2 = competitors_by_name.get(item['p2'].strip().lower())
            if c1 is None or c2 is None:
                raise CommandError(f"Unknown competitor in fixture {item['code']}: {item['p1']} vs {item['p2']}")

            _, created = Match.objects.update_or_create(
                category=category,
                match_code=item['code'],
                defaults={
                    'stage': Match.Stage.GROUP,
                    'group_name': item['group'],
                    'venue': item['venue'],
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
            _, created = Match.objects.update_or_create(
                category=category,
                match_code=item['code'],
                defaults={
                    'stage': item['stage'],
                    'group_name': item['group'],
                    'venue': item['venue'],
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
                f'Carrom import complete: {players_reused} existing players reused, '
                f'{players_created} new players created, {len(competitors_by_name)} competitors, '
                f'{created_matches} matches created ({updated_matches} updated).'
            )
        )

