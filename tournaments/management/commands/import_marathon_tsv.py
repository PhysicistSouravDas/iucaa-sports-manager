"""Idempotent importer for IASE 2026-27 Marathon participants TSV."""

import csv
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from players.models import Player
from tournaments.models import Category, MarathonEntry, Season, Sport

CATEGORY_ALIASES = {
    'rising protostars': ('Rising Protostars', 1),
    'terrific tauris': ('Terrific Tauris', 2),
    'amazing alpha': ('Amazing Alpha Centauris', 3),
    'amazing alpha centauris': ('Amazing Alpha Centauris', 3),
    'charismatic cepheids': ('Charismatic Cepheids', 4),
    'majestic miras': ('Majestic Miras', 5),
}

GENDER_MAP = {
    'male': Player.Gender.MALE,
    'm': Player.Gender.MALE,
    'female': Player.Gender.FEMALE,
    'f': Player.Gender.FEMALE,
    'other': Player.Gender.OTHER,
    'o': Player.Gender.OTHER,
}

AGE_REFERENCE_DATE = date(2026, 12, 31)


def normalize_name(raw: str) -> str:
    """Collapse whitespace, space out initials like 'M.Krisvanth', and title-case."""
    cleaned = ' '.join((raw or '').strip().split())
    cleaned = re.sub(r'\.([A-Za-z])', r'. \1', cleaned)
    return re.sub(
        r'[A-Za-z]+',
        lambda m: m.group(0)[0].upper() + m.group(0)[1:].lower(),
        cleaned,
    )


def normalize_email(raw: str) -> str:
    """Lowercase email and repair known domain typos."""
    email = (raw or '').strip().lower()
    if email.endswith('@incaa.in'):
        email = email[:-len('@incaa.in')] + '@iucaa.in'
    return email


class Command(BaseCommand):
    help = 'Import 2026-27 Marathon participants from a tab-separated file.'

    def add_arguments(self, parser):
        parser.add_argument('tsv_path', type=str, help='Path to the Marathon TSV file.')
        parser.add_argument('--season', default='2026-27', help='Season name (default: 2026-27).')

    @transaction.atomic
    def handle(self, *args, **options):
        tsv_file = Path(options['tsv_path'])
        if not tsv_file.is_file():
            raise CommandError(f'File not found: {tsv_file}')

        season, _ = Season.objects.get_or_create(
            name=options['season'],
            defaults={'is_active': True, 'start_date': date(2026, 12, 16)},
        )
        sport, _ = Sport.objects.get_or_create(
            name='Marathon',
            defaults={
                'scoring_format': Sport.ScoringFormat.TIMED_RACE,
                'display_order': 6,
            },
        )

        current_category = None
        players_created = 0
        entries_created = 0
        entries_updated = 0

        with tsv_file.open('r', encoding='utf-8-sig', newline='') as fh:
            reader = csv.reader(fh, delimiter='\t')
            for line_no, row in enumerate(reader, start=1):
                cells = [c.strip() for c in row]
                if not any(cells):
                    continue

                # Detect category banner rows (typically in column 2 when col 1 is blank)
                col0 = cells[0] if len(cells) > 0 else ''
                col1 = cells[1] if len(cells) > 1 else ''
                col2 = cells[2] if len(cells) > 2 else ''

                header_probe = (col1 or col0).lower()
                if header_probe in CATEGORY_ALIASES and not col0.isdigit():
                    cat_name, order = CATEGORY_ALIASES[header_probe]
                    current_category, _ = Category.objects.get_or_create(
                        season=season,
                        sport=sport,
                        name=cat_name,
                        defaults={
                            'age_group': Category.AgeGroup.CUSTOM,
                            'gender': Category.GenderDivision.OPEN,
                            'event_format': Category.EventFormat.INDIVIDUAL_RACE,
                            'display_order': order,
                        },
                    )
                    if current_category.display_order != order:
                        current_category.display_order = order
                        current_category.save(update_fields=['display_order'])
                    continue

                # Skip title / column header rows
                if not col0.isdigit():
                    continue

                if current_category is None:
                    raise CommandError(f'Line {line_no}: participant found before any category header.')

                email = normalize_email(col1)
                full_name = normalize_name(col2)
                age_raw = cells[3] if len(cells) > 3 else ''
                gender_raw = (cells[4] if len(cells) > 4 else '').lower()
                parent_raw = cells[5] if len(cells) > 5 else ''
                phone = re.sub(r'\D+', '', cells[6] if len(cells) > 6 else '')

                try:
                    reported_age = Decimal(age_raw) if age_raw else None
                except InvalidOperation as exc:
                    raise CommandError(f'Line {line_no}: invalid age "{age_raw}"') from exc

                guardian_name = ''
                if parent_raw and parent_raw.upper() not in {'NA', 'N/A', '-'}:
                    guardian_name = normalize_name(parent_raw)

                is_minor = bool((reported_age is not None and reported_age < Decimal('18')) or guardian_name)
                gender = GENDER_MAP.get(gender_raw, '')

                # Match existing player using our (full_name, contact_email) identity rule
                player = Player.objects.filter(
                    full_name__iexact=full_name,
                    contact_email__iexact=email,
                ).first()

                if player is None:
                    player = Player.objects.create(
                        full_name=full_name,
                        contact_email=email,
                        gender=gender,
                        phone=phone,
                        guardian_name=guardian_name,
                        reported_age=reported_age,
                        age_reference_date=AGE_REFERENCE_DATE,
                        is_minor=is_minor,
                        is_public_profile=not is_minor,
                    )
                    players_created += 1
                else:
                    player.gender = gender or player.gender
                    player.phone = phone or player.phone
                    player.guardian_name = guardian_name or player.guardian_name
                    player.reported_age = reported_age if reported_age is not None else player.reported_age
                    player.age_reference_date = AGE_REFERENCE_DATE
                    player.is_minor = is_minor
                    player.save()

                _, created = MarathonEntry.objects.get_or_create(
                    category=current_category,
                    player=player,
                    defaults={'status': MarathonEntry.Status.REGISTERED},
                )
                if created:
                    entries_created += 1
                else:
                    entries_updated += 1

        total = MarathonEntry.objects.filter(category__season=season, category__sport=sport).count()
        self.stdout.write(
            self.style.SUCCESS(
                f'Import complete: {players_created} new players, '
                f'{entries_created} new marathon entries ({entries_updated} existing). '
                f'Total registered for {season.name}: {total}.'
            )
        )

