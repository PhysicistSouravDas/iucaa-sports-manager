import csv
import datetime
import os
from django.core.management.base import BaseCommand
from django.conf import settings
from scores.models import BadmintonMatch, Player, Sport

class Command(BaseCommand):
    help = 'Loads Badminton Fixtures from a CSV file'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to the CSV file')

    def handle(self, *args, **kwargs):
        csv_path = kwargs['csv_file']
        
        if not os.path.exists(csv_path):
            self.stdout.write(self.style.ERROR(f"File not found: {csv_path}"))
            return

        sport, _ = Sport.objects.get_or_create(code='BAD', defaults={'name': 'Badminton'})

        # Exact clean names mapping
        cat_map = {
            "Men's Singles": 'MS',
            "Women's Singles": 'WS',
            "Men's Doubles": 'MD',
            "Women's Doubles": 'WD',
            "Mixed Doubles": 'XD',
            "Boys' Singles": 'BS',
            "Girls' Singles": 'GS',
            "Veteran's Singles": 'VS',
        }

        self.stdout.write("Deleting old Badminton matches...")
        BadmintonMatch.objects.all().delete()

        count = 0
        current_date = None

        with open(csv_path, 'r') as f:
            reader = csv.reader(f)
            next(reader)  # Skip Header

            for row in reader:
                # Row format: [Date, Time, Category, Group, Match]
                raw_date = row[0].strip()
                time_str = row[1].strip()
                raw_category = row[2].strip()  # "Women's Singles (Semi-final 1)"
                group = row[3].strip()
                players_str = row[4].strip()

                # 1. Handle Date
                if raw_date:
                    date_part = raw_date.split('\n')[0].strip()
                    day = int(date_part.split()[0])
                    month_str = date_part.split()[1]
                    year = 2025 if month_str == "Dec" else 2026
                    month = 12 if month_str == "Dec" else 1
                    current_date = datetime.date(year, month, day)
                
                if not current_date: continue

                if time_str == "NA" or "NO MATCHES" in raw_category:
                    continue

                # 2. INTELLIGENT CATEGORY PARSING (Fix for Semi/Finals)
                clean_category = raw_category.split('(')[0].strip() # "Women's Singles"
                
                # Detect Round
                round_type = 'league'
                lower_raw = raw_category.lower()
                if 'semi' in lower_raw: round_type = 'semi'
                elif 'final' in lower_raw and 'semi' not in lower_raw: round_type = 'final'
                elif 'quarter' in lower_raw: round_type = 'quarter'

                # Get Code
                category_code = cat_map.get(clean_category)
                if not category_code:
                    self.stdout.write(self.style.ERROR(f"Unknown Category: {clean_category} (Raw: {raw_category})"))
                    continue

                try:
                    match_time = datetime.datetime.strptime(time_str, "%H:%M").time()
                except ValueError:
                    self.stdout.write(self.style.ERROR(f"Invalid Time: {time_str}"))
                    continue

                count += 1
                match_id = f"BAD-{category_code}-{count:03d}"

                match = BadmintonMatch(
                    match_id=match_id,
                    category=category_code,
                    group=group if group else None,
                    round=round_type,  # Set the detected round
                    scheduled_date=current_date,
                    scheduled_time=match_time,
                    venue="IUCAA Court"
                )

                # 3. Player Logic
                try:
                    p1_part, p2_part = players_str.split(" vs ")
                except ValueError:
                    p1_part = players_str
                    p2_part = "TBD"

                # Check if placeholder (A1, B2, 1st, Finalist)
                is_placeholder = any(x in p1_part for x in ["1st", "2nd", "3rd", "4th", "Finalist", "A1", "A2", "B1", "B2"])

                if is_placeholder:
                    match.player1_name = p1_part
                    match.player2_name = p2_part
                else:
                    def get_player(name):
                        name = name.strip()
                        if not name: return None
                        pid = f"P-{name[:3].upper()}-{abs(hash(name)) % 1000:03d}"
                        p, created = Player.objects.get_or_create(
                            name__iexact=name, 
                            defaults={'player_id': pid, 'name': name}
                        )
                        if created: p.sports.add(sport)
                        return p

                    if "/" in p1_part:
                        parts = p1_part.split("/")
                        match.player1_a = get_player(parts[0])
                        if len(parts) > 1: match.player1_b = get_player(parts[1])
                    else:
                        match.player1_a = get_player(p1_part)

                    if "/" in p2_part:
                        parts = p2_part.split("/")
                        match.player2_a = get_player(parts[0])
                        if len(parts) > 1: match.player2_b = get_player(parts[1])
                    else:
                        match.player2_a = get_player(p2_part)

                match.save()
                self.stdout.write(f"Created: {match_id} ({current_date}) - {round_type}")

        self.stdout.write(self.style.SUCCESS(f"Successfully loaded {count} matches."))
