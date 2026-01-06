# load carrom, tt into database from csv
import csv
import random
from datetime import datetime
from django.core.management.base import BaseCommand
from scores.models import TableTennisMatch, CarromMatch, Player

class Command(BaseCommand):
    help = 'Load specific TT and Carrom CSV layouts respecting existing Models'

    def handle(self, *args, **kwargs):
        self.load_carrom()
        self.load_tt()

    def generate_player_id(self, name):
        """
        Generates ID in format: P-ABC-123
        """
        clean_name = name.strip().split(' ')[0]
        prefix = clean_name[:3].upper()
        if len(prefix) < 3:
            prefix = prefix.ljust(3, 'X')

        while True:
            rand_num = random.randint(100, 999)
            new_id = f"P-{prefix}-{rand_num}"
            if not Player.objects.filter(player_id=new_id).exists():
                return new_id

    def get_or_create_player(self, full_name):
        full_name = full_name.strip()
        if not full_name: return None

        first_name = full_name.split(' ')[0]

        # Try to find existing player by First Name
        existing = Player.objects.filter(name__istartswith=first_name).first()

        if existing:
            return existing
        else:
            new_id = self.generate_player_id(full_name)
            self.stdout.write(self.style.WARNING(f"Creating NEW player: {full_name} (ID: {new_id})"))
            return Player.objects.create(player_id=new_id, name=full_name)

    # CARROM LOADER
    def load_carrom(self):
        self.stdout.write(self.style.SUCCESS("--- Loading Carrom ---"))

        # 1. Build Group Map
        player_group_map = {}
        try:
            with open('carrom_groups.csv', 'r') as f:
                reader = csv.reader(f)
                headers = next(reader)
                group_names = [h.strip() for h in headers]
                for row in reader:
                    for i, name in enumerate(row):
                        if i < len(group_names) and name.strip():
                            # Map full name to Group (e.g., "Group A")
                            # Your model expects "A", "B". Let's strip "GROUP "
                            g_name = group_names[i].replace('GROUP ', '').strip()
                            player_group_map[name.strip().lower()] = g_name
        except FileNotFoundError:
             self.stdout.write(self.style.ERROR("carrom_groups.csv not found!"))
             return

        # 2. Process Schedule
        try:
            with open('carrom_schedule.csv', 'r') as f:
                reader = csv.DictReader(f)
                counter = 1

                for row in reader:
                    date_str = row['Date'].strip()
                    try:
                        date_obj = datetime.strptime(date_str, "%d December %Y").date()
                    except ValueError:
                        print(f"Skipping invalid date: {date_str}")
                        continue

                    time_str = row['Time (PM)'].strip()

                    # Map CSV Headers to Board Numbers
                    board_map = {'BOARD-1': 1, 'BOARD-2': 2}

                    for board_header, board_num in board_map.items():
                        match_text = row.get(board_header, '').strip()
                        if not match_text or match_text.lower() == 'no match':
                            continue

                        if ' vs ' not in match_text: continue

                        p1_name, p2_name = match_text.split(' vs ')
                        p1_obj = self.get_or_create_player(p1_name)
                        p2_obj = self.get_or_create_player(p2_name)

                        # Lookup Group (Default to None if not found)
                        grp = player_group_map.get(p1_name.strip().lower(), None)

                        match_id = f"CAR-{counter:03d}"

                        CarromMatch.objects.update_or_create(
                            match_id=match_id,
                            defaults={
                                # Carrom Model Fields
                                'scheduled_date': date_obj,
                                'scheduled_time': time_str,
                                'board_number': board_num,
                                'group': grp,
                                'player1': p1_obj,      # Note: player1, not player1_a
                                'player2': p2_obj,      # Note: player2, not player2_a
                                'player1_name': p1_name,
                                'player2_name': p2_name,
                                'status': 'scheduled'
                            }
                        )
                        self.stdout.write(f"Processed {match_id}: {p1_name} vs {p2_name} (Board {board_num})")
                        counter += 1
        except FileNotFoundError:
             self.stdout.write(self.style.ERROR("carrom_schedule.csv not found!"))

    # TT LOADER
    def load_tt(self):
        self.stdout.write(self.style.SUCCESS("--- Loading Table Tennis ---"))

        try:
            with open('tt_schedule.csv', 'r') as f:
                lines = f.readlines()
        except FileNotFoundError:
             self.stdout.write(self.style.ERROR("tt_schedule.csv not found!"))
             return

        # Your model expects 'A' or 'B' for group, not 'Group A'
        col_groups = {1: 'A', 2: 'B', 3: 'A', 4: 'B'}
        counter = 1

        for line in lines[2:]:
            parts = line.strip().split(',')
            if len(parts) < 2: continue

            raw_date = parts[0]
            clean_date_str = raw_date.split('(')[0].strip()

            try:
                date_obj = datetime.strptime(clean_date_str, "%d December %Y").date()
            except ValueError:
                continue

            for col_idx in range(1, 5):
                if col_idx >= len(parts): break
                match_text = parts[col_idx].strip()
                if not match_text or ' vs ' not in match_text: continue

                p1_name, p2_name = match_text.split(' vs ')
                p1_obj = self.get_or_create_player(p1_name)
                p2_obj = self.get_or_create_player(p2_name)

                grp = col_groups[col_idx]
                match_id = f"TT-{counter:03d}"

                TableTennisMatch.objects.update_or_create(
                    match_id=match_id,
                    defaults={
                        # TT Model Fields
                        'scheduled_date': date_obj,
                        'scheduled_time': '18:00',
                        'group': grp,
                        'category': None, # Leaving blank as gender isn't in CSV
                        'player1_a': p1_obj, # Note: player1_a
                        'player2_a': p2_obj, # Note: player2_a
                        'player1_name': p1_name,
                        'player2_name': p2_name,
                        'status': 'scheduled'
                    }
                )
                self.stdout.write(f"Processed {match_id}: {p1_name} vs {p2_name}")
                counter += 1

