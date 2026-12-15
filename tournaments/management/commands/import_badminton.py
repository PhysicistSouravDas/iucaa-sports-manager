"""Idempotent importer for Badminton categories, groups, doubles teams, and matches."""

import json
from datetime import date, datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from players.models import Player
from tournaments.models import Category, Competitor, Match, Season, Sport


class Command(BaseCommand):
    help = 'Import Badminton categories, groups, doubles teams, and fixtures from JSON.'

    def add_arguments(self, parser):
        parser.add_argument('json_path', type=str, help='Path to the Badminton JSON file.')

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
            name=payload.get('sport', 'Badminton'),
            defaults={
                'scoring_format': Sport.ScoringFormat.SETS,
                'display_order': 1,
            },
        )

        seen_players: set[int] = set()
        players_reused = 0
        players_created = 0

        def get_or_create_player(raw_name: str) -> Player:
            nonlocal players_reused, players_created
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
                seen_players.add(player.pk)
            elif player.pk not in seen_players:
                players_reused += 1
                seen_players.add(player.pk)
            return player

        categories_by_name: dict[str, Category] = {}
        competitors_by_key: dict[tuple[str, str], Competitor] = {}

        for cat_cfg in payload.get('categories', []):
            category, _ = Category.objects.update_or_create(
                season=season,
                sport=sport,
                name=cat_cfg['name'],
                defaults={
                    'age_group': cat_cfg['age_group'],
                    'gender': cat_cfg['gender'],
                    'event_format': cat_cfg['event_format'],
                    'display_order': cat_cfg['display_order'],
                },
            )
            categories_by_name[cat_cfg['name']] = category

            for group_name, names in cat_cfg.get('groups', {}).items():
                for raw_name in names:
                    player = get_or_create_player(raw_name)
                    comp, _ = Competitor.objects.update_or_create(
                        category=category,
                        name=player.full_name,
                        defaults={'group_name': group_name},
                    )
                    comp.players.set([player])
                    competitors_by_key[(cat_cfg['name'], comp.name.lower())] = comp

            for team in cat_cfg.get('teams', []):
                team_players = [get_or_create_player(n) for n in team['players']]
                comp, _ = Competitor.objects.update_or_create(
                    category=category,
                    name=team['name'],
                    defaults={'group_name': team.get('group', 'Round Robin')},
                )
                comp.players.set(team_players)
                competitors_by_key[(cat_cfg['name'], comp.name.lower())] = comp

        created_matches = 0
        updated_matches = 0

        for item in payload.get('fixtures', []):
            cat_name = item['cat']
            category = categories_by_name[cat_name]
            c1 = competitors_by_key.get((cat_name, item['p1'].strip().lower()))
            c2 = competitors_by_key.get((cat_name, item['p2'].strip().lower()))
            if c1 is None or c2 is None:
                raise CommandError(f"Unknown competitor in {item['code']} ({cat_name}): {item['p1']} vs {item['p2']}")

            _, created = Match.objects.update_or_create(
                category=category,
                match_code=item['code'],
                defaults={
                    'stage': Match.Stage.GROUP,
                    'group_name': c1.group_name,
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
            category = categories_by_name[item['cat']]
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
                f'Badminton import complete: {players_reused} existing players reused, '
                f'{players_created} new players created, {len(competitors_by_key)} competitors, '
                f'{created_matches} matches created ({updated_matches} updated).'
            )
        )

