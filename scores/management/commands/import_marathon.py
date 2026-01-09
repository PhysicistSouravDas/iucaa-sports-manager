import csv
import os
import re
from datetime import timedelta, datetime
from django.core.management.base import BaseCommand
from django.conf import settings
from scores.models import MarathonParticipant, Player


class Command(BaseCommand):
    help = 'Imports Marathon Data from marathon.csv placed in project root'

    def handle(self, *args, **kwargs):
        file_path = os.path.join(settings.BASE_DIR, 'marathon.csv')

        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR(f'File not found: {file_path}. Please upload it to the project root.'))
            return

        # wipe Marathon data if this script re-runs
        MarathonParticipant.objects.all().delete()

        current_category = "Unknown"
        current_start_time = None

        with open(file_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)

            for row in reader:
                # skip completely empty rows
                if not row or all(c.strip() == '' for c in row):
                    continue

                # clean whitespace from all cells
                row = [c.strip() for c in row]

                # detect category header
                # logic: column0 is empty, but column1 has text (e.g., "Rising Protostarts")
                if row[0] == '' and len(row) > 1 and row[1]:
                    raw_text = row[1]
                    # find the "(start time = ...)" part if it exists
                    if '(' in raw_text:
                        current_category = raw_text.split('(')[0].strip()

                        # extract start time: "Rising Protostars (Start Time =07:18:00)"
                        time_match = re.search(r'Start Time\s*=\s*(\d{1,2}:\d{2}:\d{2})', raw_text)
                        if time_match:
                            t_str = time_match.group(1)
                            current_start_time = datetime.strptime(t_str, '%H:%M:%S').time()
                    else:
                        current_category = raw_text
                        current_start_time = None

                    self.stdout.write(self.style.SUCCESS(f"--- Processing Category: {current_category} ---"))
                    continue

                if "Sr." in row[0] or "BIB" in row[1]:
                    continue

                # process data rows
                # Expected CSV Structure:
                # Col 0: Sr No
                # Col 1: BIB
                # Col 2: Name
                # Col 3: Gender
                # Col 4: Finish Time (HH:MM:SS) - We ignore this usually
                # Col 5: Net Time (MM:SS) - We use this for ranking

                # Check if this is a valid data row (Sr No must be a number)
                if not row[0].isdigit():
                    continue

                try:
                    sr_no = int(row[0])
                    bib = row[1]
                    name = row[2]
                    gender_raw = row[3]
                    finish_clock_str = row[4] # column 4 is finish time (HH:MM:SS)
                    net_time_str = row[5] # The last column usually

                    # Parse Clock Finish Time
                    finish_clock_obj = None
                    if finish_clock_str:
                        try:
                            finish_clock_obj = datetime.strptime(finish_clock_str, '%H:%M:%S').time()
                        except ValueError:
                            pass

                    # Parse Duration
                    duration = None
                    if net_time_str:
                        parts = net_time_str.split(':')
                        if len(parts) == 2: # MM:SS
                            duration = timedelta(minutes=int(parts[0]), seconds=int(parts[1]))
                        elif len(parts) == 3: # HH:MM:SS
                            duration = timedelta(hours=int(parts[0]), minutes=int(parts[1]), seconds=int(parts[2]))

                    # Map Gender
                    gender = 'F' if 'female' in gender_raw.lower() else 'M'

                    # Link Player (First Name Matching)
                    player_obj = None
                    if name:
                        # robust split to get first name (e.g., "First" form "First Last")
                        first_name = name.strip().split()[0] # Take first token
                        # Find existing player in DB with the first name
                        candidates = Player.objects.filter(name__icontains=first_name)
                        if candidates.exists():
                            player_obj = candidates.first()

                            self.stdout.write(f"    -> Match Found: Linked '{name}' to Player ID: {player_obj.player_id}")
                        else:
                            self.stdout.write(self.style.WARNING(f"    -> No existing player found for '{name}'"))

                    # Generate a Unique ID
                    # Format: MAR-<FirstWordOfCategory>-<BIB>
                    # e.g., MAR-Rising-008
                    cat_slug = current_category.split(' ')[0]
                    part_id = f"MAR-{cat_slug}-{bib}"

                    # Save to DB
                    MarathonParticipant.objects.update_or_create(
                        participant_id=part_id,
                        defaults={
                            'category': current_category,
                            'rank': sr_no,
                            'name': name,
                            'gender': gender,
                            'start_time': current_start_time,
                            'finish_clock_time': finish_clock_obj,
                            'finish_time': duration,
                            'status': 'finished' if duration else 'registered',
                            'player': player_obj
                        }
                    )
                    self.stdout.write(f"Imported: {name} ({net_time_str})")

                except Exception as e:
                    self.stdout.write(self.style.WARNING(f"Skipping row {row}: {e}"))

