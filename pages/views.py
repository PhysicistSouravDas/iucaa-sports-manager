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
    return render(request, "pages/index.html", {})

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
        winner_name = "Unknown"
        runner_up_name = "Unknown"

        # determine winner name
        if m.winner:
            winner_name = m.winner_name
        elif m.winner_name:
            winner_name = m.winner_name

        # determine runner-up (the player who is not the winner)
        # check player 1
        p1 = m.player1_a.name if m.player1_a else m.player1_name
        # check player 2
        p2 = m.player2_a.name if m.player2_a else m.player2_name

        # logic: if winner is P1, then runner-up is P2, and vice versa
        if winner_name == p1:
            runner_up_name = p2
        elif winner_name == p2:
            runner_up_name = p1

        # add to list
        winners_list.append({
            'sport': 'Badminton',
            'category': m.get_category_display(),
            'winner': winner_name,
            'runner_up': runner_up_name,
            'score': m.score,
        })

    return render(request, 'pages/hall_of_fame.html', {'winners': winners_list})

