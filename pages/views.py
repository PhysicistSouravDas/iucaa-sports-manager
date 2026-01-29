from datetime import date
from django.utils import timezone
from django.shortcuts import render
import os
from django.conf import settings

from scores.models import (
    BadmintonMatch,
    TableTennisMatch,
    CarromMatch,
    ChessMatch,
    MarathonParticipant,
)
from django.db.models import Q

# Create your views here.
def homeview(request):
    """
    Home page view.
    - Before cutoff: Shows Live Schedule (handles in template).
    - After cutoff: Shows Tournament Statistics.
    """
    # define the cutoff date
    TOURNAMENT_END_DATE = date(2026, 1, 25)
    today = timezone.now().date()

    is_tournament_over = today > TOURNAMENT_END_DATE

    stats = {}

    # only calculate stats if the tournament is over
    if is_tournament_over:

        def calculate_stats(model_class):
            matches = model_class.objects.filter(status='completed').exclude(message__icontains='walkover')

            data = {
                'matches': 0,
                'sets': 0,
                'points': 0,
                'winner_pts': 0,
                'loser_pts': 0,
                'close_sets': 0,  # diff <= 2
            }

            for m in matches:
                if not m.score: continue

                # determine winner side
                is_team1_winner = False
                if m.winner:
                    # check ids (handles singles and doubles fields)
                    p1_ids = []
                    if hasattr(m, 'player1_a') and m.player1_a: p1_ids.append(m.player1_a.id)
                    if hasattr(m, 'player1_b') and m.player1_b: p1_ids.append(m.player1_b.id)
                    # for carrom/chess which might uses 'player1'
                    if hasattr(m, 'player1') and m.player1: p1_ids.append(m.player1.id)

                    if m.winner.id in p1_ids:
                        is_team1_winner = True
                elif m.winner_name:
                    # fallback string check
                    t1_name = ""
                    if hasattr(m, 'player1_a') and m.player1_a: t1_name = m.player1_a.name
                    elif hasattr(m, 'player1_name'): t1_name = m.player1_name

                    if m.winner_name in t1_name:
                        is_team1_winner = True

                # parse scores
                sets = m.score.split(',')
                valid_match = False
                m_win = 0
                m_lose = 0

                for s in sets:
                    parts = s.strip().split('-')
                    if len(parts) == 2:
                        try:
                            p1 = int(parts[0].strip())
                            p2 = int(parts[1].strip())

                            # stats
                            data['points'] += (p1 + p2)
                            data['sets'] += 1
                            if abs(p1 - p2) <= 2: data['close_sets'] += 1

                            # winner/loser split
                            if is_team1_winner:
                                m_win += p1
                                m_lose += p2
                            else:
                                m_win += p2
                                m_lose += p1

                            valid_match = True
                        except ValueError:
                            continue

                if valid_match:
                    data['matches'] += 1
                    data['winner_pts'] += m_win
                    data['loser_pts'] += m_lose

            # calculate percentages for the progress bar
            if data['points'] > 0:
                data['win_pct'] = round((data['winner_pts'] / data['points']) * 100, 1)
                data['lose_pct'] = round((data['loser_pts'] / data['points']) * 100, 1)
            else:
                data['win_pct'] = 0
                data['lose_pct'] = 0

            return data

        # calculata for both sports
        stats['badminton'] = calculate_stats(BadmintonMatch)
        stats['tt'] = calculate_stats(TableTennisMatch)

        context = {
            'is_tournament_over': is_tournament_over,
            'stats': stats,
        }

    return render(request, "pages/index.html", context)

def rules(request):
    pdf_files = os.listdir(settings.MEDIA_ROOT/'rules')
    pdf_files = [f for f in pdf_files if f.lower().endswith('.pdf')]
    # Separate unavailable PDFs to appear last
    pdfs_regular = [f for f in pdf_files if 'unavailable' not in f.lower()]
    pdfs_unavailable = [f for f in pdf_files if 'unavailable' in f.lower()]
    pdfs_sorted = pdfs_regular + pdfs_unavailable

    return render(request, 'pages/rules.html', {'pdfs': pdfs_sorted})

def match(request):
    pdf_files = os.listdir(settings.MEDIA_ROOT/'match')
    pdf_files = [f for f in pdf_files if f.lower().endswith('.pdf')]
    # Separate unavailable PDFs to appear last
    pdfs_regular = [f for f in pdf_files if 'unavailable' not in f.lower()]
    pdfs_unavailable = [f for f in pdf_files if 'unavailable' in f.lower()]
    pdfs_sorted = pdfs_regular + pdfs_unavailable

    return render(request, 'pages/match.html', {'pdfs': pdfs_sorted})

# def badminton_schedule(request):
#     return render(request, "pages/badminton_schedule.html", {})

def standings(request):
    return render(request, "pages/standings.html")

def tt_standings(request):
    return render(request, 'pages/tt_standings.html')

def carrom_standings(request):
    return render(request, 'pages/carrom_standings.html')

# marathon list
# def marathon_list_view(request):
#     # fetch all finished participants
#     participants = MarathonParticipant.objects.filter(status='finished').order_by('category', 'rank')
#
#     # group by category manually to control order
#     # we might want a specific order of categories
#     cat_order = [
#         "Rising Protostars",
#         "Terrific Tauris",
#         "Amazing Alpha Centauris",
#         "Charismatic Cepheids",
#         "Majestic Miras",
#     ]
#
#     grouped_data = []
#
#     for cat in cat_order:
#         # filter list for this category
#         cat_runners = participants.filter(category__istartswith=cat).order_by('rank')
#
#         # get start time from the first runner (since we stored it for everyone, or just pass it manually)
#         start_time = None
#         if cat_runners.exists():
#             start_time = cat_runners.first().start_time
#             grouped_data.append({
#                 'category': cat,
#                 'start_time': start_time,
#                 'runners': cat_runners,
#             })
#
#     # also catch any 'other' categories not in the hardcoded list
#     others = participants.exclude(category__in=[c for c in cat_order for c in participants.value_list('category', flat=True) if c.startswith(cat.split()[0])])
#
#     return render(request, 'pages/marathon_list.html', {'grouped_data': grouped_data})

def marathon_list_view(request):
    # 1. Fetch all finished runners
    # We assume 'rank' (Sr. No) correlates with winning order.
    # If not, we can order_by('finish_time')
    all_runners = MarathonParticipant.objects.filter(status='finished').order_by('rank')

    # 2. Pre-process: Extract BIB from ID (e.g., MAR-Rising-8 -> 8) and format duration string
    for runner in all_runners:
        parts = runner.participant_id.split('-')
        runner.bib = parts[-1] if parts else ""

        # Format Duration (timedelta) to MM:SS or HH:MM:SS string
        if runner.finish_time:
            total_seconds = int(runner.finish_time.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            if hours > 0:
                runner.net_time_display = f"{hours}:{minutes:02}:{seconds:02}"
            else:
                runner.net_time_display = f"{minutes:02}:{seconds:02}"
        else:
            runner.net_time_display = ""

    # 3. Grouping Logic (Dictionary ensures NO duplicates)
    cat_map = {}
    for runner in all_runners:
        c = runner.category.strip()
        if c not in cat_map:
            cat_map[c] = []
        cat_map[c].append(runner)

    grouped_data = []
    for cat_name, runners in cat_map.items():
        # Get start time from the first runner in this group
        start_time = runners[0].start_time if runners else None

        grouped_data.append({
            'category_name': cat_name,
            'start_time': start_time,
            'runners': runners # Already sorted by rank
        })

    # Sort groups by Start Time (Earliest First), then Alphabetical
    # We use str() to safely handle time comparison
    grouped_data.sort(key=lambda x: (str(x['start_time']), x['category_name']))

    return render(request, 'pages/marathon_list.html', {
        'overall': all_runners,
        'grouped_data': grouped_data
    })

def cricket_team_view(request):
    return render(request, 'pages/cricket_team.html')

def carrom_standings_pdf(request):
    """
    Serve the static PDF links page for Carrom.
    """
    return render(request, 'pages/carrom_standings_pdf.html')

def hall_of_fame(request):
    """
    Fetches winners and runners-up from all completed Finals.
    """
    winners_list = []

    # badminton
    # fetch all completed finals
    badminton_finals = BadmintonMatch.objects.filter(round='final', status='completed')

    for m in badminton_finals:
        # construct full team names (handling doubles)
        # team 1
        t1_name = m.player1_a.name if m.player1_a else m.player1_name
        if m.player1_b:
            t1_name += f" & {m.player1_b.name}"

        # team 2
        t2_name = m.player2_a.name if m.player2_a else m.player2_name
        if m.player2_b:
            t2_name += f" & {m.player2_b.name}"

        # determine winner (check which team the winner belongs to)
        final_winner = "Unknown"
        final_runner = "Unknown"
        is_team1_winner = False

        if m.winner:
            # check if the winner ID matches anyone in Team 1
            p1a_id = m.player1_a.id if m.player1_a else -1
            p1b_id = m.player1_b.id if m.player1_b else -1
            if m.winner.id == p1a_id or m.winner.id == p1b_id:
                is_team1_winner = True
        elif m.winner_name:
            # fallback: check if winner string is part of team 1 name
            if m.winner_name in t1_name:
                is_team1_winner = True

        # assign final strings
        if is_team1_winner:
            final_winner = t1_name
            final_runner = t2_name
        else:
            # if Team 1 didn't win, assume Team 2 won
            final_winner = t2_name
            final_runner = t1_name

        # add to list
        winners_list.append({
            'sport': 'Badminton',
            'category': m.get_category_display(),
            'winner': final_winner,
            'runner_up': final_runner,
            'score': m.score,
        })

    # Table-tennis
    tt_finals = TableTennisMatch.objects.filter(round='final', status='completed')

    for m in tt_finals:
        # Team 1
        t1_name = m.player1_a.name if m.player1_a else m.player1_name
        if m.player1_b:
            t1_name += f" & {m.player1_b.name}"

        # Team 2
        t2_name = m.player2_a.name if m.player2_a else m.player2_name
        if m.player2_b:
            t2_name += f" & {m.player2_b.name}"

        final_winner = "Unknown"
        final_runner = "Unknown"
        is_team1_winner = False

        if m.winner:
            p1a_id = m.player1_a.id if m.player1_a else -1
            p1b_id = m.player1_b.id if m.player1_b else -1
            if m.winner.id == p1a_id or m.winner.id == p1b_id:
                is_team1_winner = True
        elif m.winner_name:
            if m.winner_name in t1_name:
                is_team1_winner = True

        if is_team1_winner:
            final_winner = t1_name
            final_runner = t2_name
        else:
            final_winner = t2_name
            final_runner = t1_name

        winners_list.append({
            'sport': 'Table Tennis',
            'category': m.get_category_display() if m.category else "Open",
            'winner': final_winner,
            'runner_up': final_runner,
            'score': m.score,
        })

    # Carrom
    carrom_finals = CarromMatch.objects.filter(round='final', status='completed')

    for m in carrom_finals:
        # Carrom is simpler (Player 1 vs Player 2)
        t1_name = m.player1.name if m.player1 else m.player1_name
        t2_name = m.player2.name if m.player2 else m.player2_name

        final_winner = "Unknown"
        final_runner = "Unknown"
        is_p1_winner = False

        if m.winner:
            if m.player1 and m.winner.id == m.player1.id:
                is_p1_winner = True
        elif m.winner_name:
            if m.winner_name == t1_name:
                is_p1_winner = True

        if is_p1_winner:
            final_winner = t1_name
            final_runner = t2_name
        else:
            final_winner = t2_name
            final_runner = t1_name

        winners_list.append({
            'sport': 'Carrom',
            'category': f"Board {m.board_number}", # Carrom often doesn't have named categories, or uses Board
            'winner': final_winner,
            'runner_up': final_runner,
            'score': m.score,
        })

    # Chess
    chess_finals = ChessMatch.objects.filter(round='final', status='completed')

    for m in chess_finals:
        # Chess is also simpler (Player 1 vs Player 2)
        t1_name = m.player1.name if m.player1 else m.player1_name
        t2_name = m.player2.name if m.player2 else m.player2_name

        final_winner = "Unknown"
        final_runner = "Unknown"
        is_p1_winner = False

        if m.winner:
            if m.player1 and m.winner.id == m.player1.id:
                is_p1_winner = True
        elif m.winner_name:
            if m.winner_name == t1_name:
                is_p1_winner = True

        if is_p1_winner:
            final_winner = t1_name
            final_runner = t2_name
        else:
            final_winner = t2_name
            final_runner = t1_name

        winners_list.append({
            'sport': 'Chess',
            'category': f"{m.get_category_display()}" if m.category else "",
            'winner': final_winner,
            'runner_up': final_runner,
        })

    return render(request, 'pages/hall_of_fame.html', {'winners': winners_list})

