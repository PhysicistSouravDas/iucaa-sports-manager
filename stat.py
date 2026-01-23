# script to see stats about badminton
# run using `python3 manage.py shell < stat.py`
from scores.models import BadmintonMatch
from django.db.models import Q

# 1. Fetch COMPLETED matches, excluding walkovers
matches = BadmintonMatch.objects.filter(status='completed').exclude(message__icontains='walkover')

total_points = 0
winner_points = 0
loser_points = 0
total_sets = 0
matches_counted = 0
close_sets = 0 # Sets decided by 2 points or less

print(f"Analyzing {matches.count()} valid matches...")

for m in matches:
    if not m.score:
        continue

    # --- Step 1: Determine if Team 1 or Team 2 won ---
    is_team1_winner = False

    # Check by ID first (Most accurate)
    if m.winner:
        p1_ids = [p.id for p in [m.player1_a, m.player1_b] if p]
        if m.winner.id in p1_ids:
            is_team1_winner = True

    # Fallback: Check by Name string
    elif m.winner_name:
        t1_name = m.player1_a.name if m.player1_a else m.player1_name
        if m.player1_b: t1_name += f" & {m.player1_b.name}"

        if m.winner_name in t1_name:
            is_team1_winner = True

    # --- Step 2: Parse Scores ---
    sets = m.score.split(',')

    valid_match = False
    match_win_pts = 0
    match_lose_pts = 0

    for s in sets:
        parts = s.strip().split('-')
        if len(parts) == 2:
            try:
                p1_score = int(parts[0].strip())
                p2_score = int(parts[1].strip())

                # Check for "Close Sets" (difference of 2 or less)
                if abs(p1_score - p2_score) <= 2:
                    close_sets += 1

                # Assign points based on who won the match
                # Assumption: Score format is ALWAYS "P1_Score - P2_Score"
                if is_team1_winner:
                    match_win_pts += p1_score
                    match_lose_pts += p2_score
                else:
                    # Team 2 Won, so P2 score is the winner's score
                    match_win_pts += p2_score
                    match_lose_pts += p1_score

                total_sets += 1
                valid_match = True
            except ValueError:
                continue

    if valid_match:
        winner_points += match_win_pts
        loser_points += match_lose_pts
        matches_counted += 1

total_points = winner_points + loser_points

# --- Step 3: Display Stats ---
print("\n" + "="*40)
print(f"🏸 TOURNAMENT STATISTICS (Badminton)")
print("="*40)
print(f"matches Analyzed:      {matches_counted}")
print(f"Total Sets Played:     {total_sets}")
print(f"Total Points Scored:   {total_points}")
print("-" * 40)
print(f"🏆 Points by WINNERS:  {winner_points}  ({(winner_points/total_points)*100:.1f}%)")
print(f"💔 Points by LOSERS:   {loser_points}  ({(loser_points/total_points)*100:.1f}%)")
print("-" * 40)
print(f"🔥 Close Sets (Diff<=2): {close_sets}")
print(f"Avg Points per Match:  {total_points / matches_counted:.1f}")
print("="*40 + "\n")
