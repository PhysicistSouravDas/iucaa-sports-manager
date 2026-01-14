"""
DRF ViewSets for public score retrieval.
"""
from datetime import timedelta, date
from django.shortcuts import render
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from django.utils import timezone
from .models import (
    Player,
    BadmintonMatch,
    TableTennisMatch,
    CarromMatch,
    ChessMatch,
    CricketTeam,
    CricketMatch,
    MarathonParticipant,
    MarathonEvent,
)
from .serializers import (
    PlayerSerializer,
    BadmintonMatchSerializer,
    TableTennisMatchSerializer,
    CarromMatchSerializer,
    ChessMatchSerializer,
    CricketTeamSerializer,
    CricketMatchSerializer,
    MarathonParticipantSerializer,
    MarathonEventSerializer,
)


class PlayerViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoint for players."""
    queryset = Player.objects.all()
    serializer_class = PlayerSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = super().get_queryset()
        sport = self.request.query_params.get('sport')
        if sport:
            qs = qs.filter(sports__code=sport)
        return qs


class BadmintonMatchViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoint for badminton matches."""
    queryset = BadmintonMatch.objects.all()
    serializer_class = BadmintonMatchSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = super().get_queryset()
        status = self.request.query_params.get('status')
        category = self.request.query_params.get('category')

        # Date Filtering
        date_param = self.request.query_params.get('date')
        if date_param:
            qs = qs.filter(scheduled_date=date_param)

        if status:
            qs = qs.filter(status=status)
        if category:
            qs = qs.filter(category=category)
        return qs

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get upcoming matches: scheduled in future or currently live."""
        now = timezone.now()
        qs = list(self.queryset.filter(status__in=['scheduled', 'live', 'postponed']).order_by('scheduled_date', 'scheduled_time'))
        out = []
        for m in qs:
            # combine date and time into timezone-aware datetime for comparison
            try:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, m.scheduled_time))
            except Exception:
                # fallback: if no time, treat as scheduled
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, timezone.time()))
            if m.status == 'live' or dt >= now:
                out.append(m)
        serializer = self.get_serializer(out, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def results(self, request):
        """Get matches that have happened (past datetime) or are completed."""
        now = timezone.now()
        qs_completed = list(self.queryset.filter(status='completed').order_by('-scheduled_date', '-scheduled_time'))
        qs_all = list(self.queryset.all().order_by('-scheduled_date', '-scheduled_time'))
        out = {m.id: m for m in qs_completed}
        for m in qs_all:
            try:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, m.scheduled_time))
            except Exception:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, timezone.time()))
            if dt < now:
                out[m.id] = m
        serializer = self.get_serializer(list(out.values()), many=True)
        return Response(serializer.data)


class TableTennisMatchViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoint for table tennis matches."""
    queryset = TableTennisMatch.objects.all()
    serializer_class = TableTennisMatchSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = super().get_queryset()

        # Date Filtering
        date_param = self.request.query_params.get('date')
        if date_param:
            qs = qs.filter(scheduled_date=date_param)

        status = self.request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)
        return qs

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get upcoming matches: scheduled in future or currently live."""
        now = timezone.now()
        qs = list(self.queryset.filter(status__in=['scheduled', 'live', 'postponed']).order_by('scheduled_date', 'scheduled_time'))
        out = []
        for m in qs:
            try:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, m.scheduled_time))
            except Exception:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, timezone.time()))
            if m.status == 'live' or dt >= now:
                out.append(m)
        serializer = self.get_serializer(out, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def results(self, request):
        """Get matches that have happened (past datetime) or are completed."""
        now = timezone.now()
        qs_completed = list(self.queryset.filter(status='completed').order_by('-scheduled_date', '-scheduled_time'))
        qs_all = list(self.queryset.all().order_by('-scheduled_date', '-scheduled_time'))
        out = {m.id: m for m in qs_completed}
        for m in qs_all:
            try:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, m.scheduled_time))
            except Exception:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, timezone.time()))
            if dt < now:
                out[m.id] = m
        serializer = self.get_serializer(list(out.values()), many=True)
        return Response(serializer.data)

class CarromMatchViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoint for Carrom matches."""
    queryset = CarromMatch.objects.all()
    serializer_class = CarromMatchSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = super().get_queryset()

        # Date Filtering
        date_param = self.request.query_params.get('date')
        if date_param:
            qs = qs.filter(scheduled_date=date_param)

        status = self.request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)

        # Carrom specific: Filter by Board Number (1 or 2)
        board = self.request.query_params.get('board')
        if board:
            qs = qs.filter(board_number=board)

        return qs

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get upcoming matches."""
        now = timezone.now()
        # Include board_number in ordering
        qs = list(self.queryset.filter(status__in=['scheduled', 'live', 'postponed']).order_by('scheduled_date', 'scheduled_time', 'board_number'))
        out = []
        for m in qs:
            try:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, m.scheduled_time))
            except Exception:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, timezone.time()))

            if m.status == 'live' or dt >= now:
                out.append(m)

        serializer = self.get_serializer(out, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def results(self, request):
        """Get past/completed matches."""
        now = timezone.now()
        qs_completed = list(self.queryset.filter(status='completed').order_by('-scheduled_date', '-scheduled_time'))
        qs_all = list(self.queryset.all().order_by('-scheduled_date', '-scheduled_time'))

        out = {m.id: m for m in qs_completed}
        for m in qs_all:
            try:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, m.scheduled_time))
            except Exception:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, timezone.time()))

            if dt < now:
                out[m.id] = m

        serializer = self.get_serializer(list(out.values()), many=True)
        return Response(serializer.data)

class ChessMatchViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoint for chess matches."""
    queryset = ChessMatch.objects.all()
    serializer_class = ChessMatchSerializer
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get upcoming matches: scheduled in future or currently live."""
        now = timezone.now()
        qs = list(self.queryset.filter(status__in=['scheduled', 'live', 'postponed']).order_by('scheduled_date', 'scheduled_time'))
        out = []
        for m in qs:
            try:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, m.scheduled_time))
            except Exception:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, timezone.time()))
            if m.status == 'live' or dt >= now:
                out.append(m)
        serializer = self.get_serializer(out, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def results(self, request):
        """Get matches that have happened (past datetime) or are completed."""
        now = timezone.now()
        qs_completed = list(self.queryset.filter(status='completed').order_by('-scheduled_date', '-scheduled_time'))
        qs_all = list(self.queryset.all().order_by('-scheduled_date', '-scheduled_time'))
        out = {m.id: m for m in qs_completed}
        for m in qs_all:
            try:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, m.scheduled_time))
            except Exception:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, timezone.time()))
            if dt < now:
                out[m.id] = m
        serializer = self.get_serializer(list(out.values()), many=True)
        return Response(serializer.data)


class CricketTeamViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoint for cricket teams."""
    queryset = CricketTeam.objects.all()
    serializer_class = CricketTeamSerializer
    permission_classes = [AllowAny]


class CricketMatchViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoint for cricket matches."""
    queryset = CricketMatch.objects.all()
    serializer_class = CricketMatchSerializer
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get upcoming matches: scheduled in future or currently live."""
        now = timezone.now()
        qs = list(self.queryset.filter(status__in=['scheduled', 'live', 'postponed']).order_by('scheduled_date', 'scheduled_time'))
        out = []
        for m in qs:
            try:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, m.scheduled_time))
            except Exception:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, timezone.time()))
            if m.status == 'live' or dt >= now:
                out.append(m)
        serializer = self.get_serializer(out, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def results(self, request):
        """Get matches that have happened (past datetime) or are completed."""
        now = timezone.now()
        qs_completed = list(self.queryset.filter(status='completed').order_by('-scheduled_date', '-scheduled_time'))
        qs_all = list(self.queryset.all().order_by('-scheduled_date', '-scheduled_time'))
        out = {m.id: m for m in qs_completed}
        for m in qs_all:
            try:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, m.scheduled_time))
            except Exception:
                dt = timezone.make_aware(timezone.datetime.combine(m.scheduled_date, timezone.time()))
            if dt < now:
                out[m.id] = m
        serializer = self.get_serializer(list(out.values()), many=True)
        return Response(serializer.data)


class MarathonParticipantViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoint for marathon participants."""
    queryset = MarathonParticipant.objects.all()
    serializer_class = MarathonParticipantSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = super().get_queryset()
        category = self.request.query_params.get('category')
        if category:
            qs = qs.filter(category=category)
        return qs


class MarathonEventViewSet(viewsets.ReadOnlyModelViewSet):
    """Public read-only endpoint for marathon events."""
    queryset = MarathonEvent.objects.all()
    serializer_class = MarathonEventSerializer
    permission_classes = [AllowAny]

@api_view(['GET'])
def badminton_standings(request):
    """
    Calculates standings categorized by Event (MS, WS, XD, etc.) and Group.
    Structure: { "Men Singles": { "Group A": [], "Group B": [] }, ... }
    """
    # 1. get all completed league matches
    # we filter by 'league' round to avoid mixing in Quarter/Semi-finals
    all_matches = BadmintonMatch.objects.filter(round='league')

    CAT_MAP = {
        'MS': "Men's Singles (MS)",
        'WS': "Women's Singles (WS)",
        'MD': "Men's Doubles (MD)",
        'WD': "Women's Doubles (WD)",
        'XD': "Mixed Doubles (XD)",
        'BS': "Boys' Singles (BS)",
        'GS': "Girls' Singles (GS)",
        'VS': "Veterans' Singles (VS)",
    }

    # Structure: stats['Category Name']['Group Name']['Player Name'] = { ... }
    stats = {}

    for m in all_matches:
        # data cleaning
        raw_group = m.group
        raw_cat = m.category # e.g., "MS"

        # skipping invalid rows
        if not raw_group or not raw_cat: continue

        # clean whitespace
        g = raw_group.strip()

        # use the Mapping (fallback to raw code if not found)
        cat = CAT_MAP.get(raw_cat, raw_cat)

        # initialize Dictionary Structure
        if cat not in stats: stats[cat] = {}
        if g not in stats[cat]: stats[cat][g] = {}

        # resolve names
        p1 = "TBD"
        if m.player1_a:
            p1 = m.player1_a.name
            if m.player1_b: p1 += f" & {m.player1_b.name}" # Doubles
        elif m.player1_name:
            p1 = m.player1_name

        p2 = "TBD"
        if m.player2_a:
            p2 = m.player2_a.name
            if m.player2_b: p2 += f" & {m.player2_b.name}" # Doubles
        elif m.player2_name:
            p2 = m.player2_name

        if p1 == "TBD" or p2 == "TBD": continue

        # initialize the stats with PF, PA, PD (Points For, Points Against, Points Diff)
        if p1 not in stats[cat][g]:
            stats[cat][g][p1] = {'name': p1, 'P': 0, 'W': 0, 'L':0, 'Pts': 0, 'PF': 0, 'PA': 0, 'PD': 0}
        if p2 not in stats[cat][g]:
            stats[cat][g][p2] = {'name': p2, 'P': 0, 'W': 0, 'L':0, 'Pts': 0, 'PF': 0, 'PA': 0, 'PD': 0}

        # process results
        if m.status == 'completed':
            stats[cat][g][p1]['P'] += 1
            stats[cat][g][p2]['P'] += 1

            # calculate points difference
            # this handles "21-0, 21-0" perfectly if entered in m.score
            s1, s2 = parse_score_string(m.score)

            stats[cat][g][p1]['PF'] += s1
            stats[cat][g][p1]['PA'] += s2
            stats[cat][g][p1]['PD'] += (s1 - s2)

            stats[cat][g][p2]['PF'] += s2
            stats[cat][g][p2]['PA'] += s1
            stats[cat][g][p2]['PD'] += (s2 - s1)

            # determine winner
            is_p1_winner = False
            is_p2_winner = False

            if m.winner:
                p1_ids = [x.id for x in [m.player1_a, m.player1_b] if x]
                p2_ids = [x.id for x in [m.player2_a, m.player2_b] if x]
                if m.winner.id in p1_ids: is_p1_winner = True
                elif m.winner.id in p2_ids: is_p2_winner = True
            else:
                w_name = m.winner_name or ""
                if w_name:
                    if p1 in w_name: is_p1_winner = True
                    elif p2 in w_name: is_p2_winner = True

            if is_p1_winner:
                stats[cat][g][p1]['W'] += 1
                stats[cat][g][p1]['Pts'] += 2
                stats[cat][g][p2]['L'] += 1
            elif is_p2_winner:
                stats[cat][g][p2]['W'] += 1
                stats[cat][g][p2]['Pts'] += 2
                stats[cat][g][p1]['L'] += 1

    # format the output
    # convert dictionaries to sorted lists for JSON
    final_output = {}

    # sort categories alphabetically
    for cat in sorted(stats.keys()):
        final_output[cat] = {}
        # sort groups (Group A, Group B...)
        for grp in sorted(stats[cat].keys()):
            players_dict = stats[cat][grp]
            # sort players: points (descending), then wins (descending)
            # TODO: also account point difference in case of a tie
            sorted_players = sorted(players_dict.values(), key=lambda x: (-x['Pts'], -x['PD'], -x['W']))
            final_output[cat][grp] = sorted_players

    return Response(final_output)

def badminton_schedule(request):
    """
    Displays the full Badminton schedule, grouped by date.
    Handles 'No Match' days with special messages (hard-coded).
    Displays Badminton schedule separated by Fixtures (Upcoming) and Results (Completed).
    """
    # 1. fetch all matches
    all_matches = BadmintonMatch.objects.all()

    # 2. Split QuerySets
    # Completed: Status is 'completed' or 'walkover' (Results Tab) - Sort Descending (Newest First)
    completed_qs = all_matches.filter(status__in=['completed', 'walkover']).order_by('-scheduled_date', '-scheduled_time')

    # Upcoming: Keeping all matches, but matches done are greyed out
    upcoming_qs = all_matches.order_by('scheduled_date', 'scheduled_time')

    # 3. define special dates (holidays/events)
    # we can move this to a database model later TODO
    SPECIAL_EVENTS = {
        date(2025, 12, 28): "IUCAA FOUNDATION DAY",
        date(2025, 12, 29): "IUCAA FOUNDATION DAY LECTURE",
    }

    # Helper function to group matches by date
    def group_matches_by_date(queryset, include_empty_special_days=False):
        # Quick exit if no matches and no special days needed
        if not queryset.exists() and not include_empty_special_days:
            return []

        grouped_data = []

        # Determine Start and End dates
        if queryset.exists():
            start_d = queryset.first().scheduled_date
            end_d = queryset.last().scheduled_date

            # Safety check for None dates
            if not start_d or not end_d:
                return []

            # Ensure we loop from Earliest -> Latest (Min to Max)
            if start_d > end_d:
                start_d, end_d = end_d, start_d

            # Loop through the dates
            curr = start_d
            while curr <= end_d:
                day_matches = queryset.filter(scheduled_date=curr)

                day_info = {
                    'date': curr,
                    'matches': day_matches,
                    'is_special': False,
                    'message': ""
                }

                if not day_matches.exists():
                    if curr in SPECIAL_EVENTS:
                        day_info['is_special'] = True
                        day_info['message'] = SPECIAL_EVENTS[curr]

                if day_matches.exists() or (include_empty_special_days and day_info['is_special']):
                    grouped_data.append(day_info)

                curr += timedelta(days=1)

            # For Results, we usually want the list reversed (Newest Date First)
            # The loop above builds chronologically.
            return grouped_data

    # Build the lists
    # For upcoming, we want special events to show up
    upcoming_data = group_matches_by_date(upcoming_qs, include_empty_special_days=True)

    # For results, we just want dates with matches, and we want to reverse the list (Dec 25 before Dec 24)
    completed_data = group_matches_by_date(completed_qs, include_empty_special_days=False)
    completed_data.reverse()

    return render(request, 'pages/badminton_schedule.html', {
        'upcoming_schedule': upcoming_data,
        'completed_schedule': completed_data,
        'has_upcoming': len(upcoming_data) > 0,
        'has_results': len(completed_data) > 0
    })


@api_view(['GET'])
def tabletennis_standings_api(request):
    """
    Calculates TT Standings (Group A, B).
    Win = 2 pts.
    """
    # filter only matches that have a group assigned (League matches)
    matches = TableTennisMatch.objects.filter(round='league').exclude(status='cancelled')

    # fetch playoff winners (tie-breaker matches)
    # we look for matches marked as 'playoff' to resolve ties
    playoff_qs = TableTennisMatch.objects.filter(round='playoff', status='completed')
    playoff_winners = []
    for pm in playoff_qs:
        if pm.winner: playoff_winners.append(pm.winner.name)
        elif pm.winner_name: playoff_winners.append(pm.winner_name)

    stats = {}

    for m in matches:
        g = m.group.strip()
        # initialize group
        if g not in stats: stats[g] = {}

        # resolve names
        p1 = m.player1_a.name if m.player1_a else m.player1_name
        p2 = m.player2_a.name if m.player2_a else m.player2_name

        if not p1 or not p2: continue

        # initialize the stats with PF, PA, PD (Points For, Points Against, Points Diff)
        if p1 not in stats[g]:
            stats[g][p1] = {'name': p1, 'P': 0, 'W': 0, 'L':0, 'Pts': 0, 'PF': 0, 'PA': 0, 'PD': 0}
        if p2 not in stats[g]:
            stats[g][p2] = {'name': p2, 'P': 0, 'W': 0, 'L':0, 'Pts': 0, 'PF': 0, 'PA': 0, 'PD': 0}

        # process results
        if m.status == 'completed':
            stats[g][p1]['P'] += 1
            stats[g][p2]['P'] += 1

            # calculate points difference
            # this handles "11-0, 11-0" perfectly if entered in m.score
            s1, s2 = parse_score_string(m.score)

            stats[g][p1]['PF'] += s1
            stats[g][p1]['PA'] += s2
            stats[g][p2]['PF'] += s2
            stats[g][p2]['PA'] += s1

            # determine winner
            winner_name = m.winner.name if m.winner else m.winner_name
            if not winner_name: continue

            if winner_name == p1 or (m.winner and m.winner == m.player1_a):
                stats[g][p1]['W'] += 1
                stats[g][p1]['Pts'] += 2
                stats[g][p2]['L'] += 1
            elif winner_name == p2 or (m.winner and m.winner == m.player2_a):
                stats[g][p2]['W'] += 1
                stats[g][p2]['Pts'] += 2
                stats[g][p1]['L'] += 1

    # format for JSON
    final_output = {}
    for grp in sorted(stats.keys()):
        # recompute PD just to be safe
        for p in stats[grp].values():
            p['PD'] = p['PF'] - p['PA']

        # sort order:
        # 1. Points (high to low)
        # 2. PD (high to low)
        # 3. Wins (high to low)
        # 4. playoff winner (if x is in playoff_winners, value is 0, else 1. Low sorts first)
        sorted_players = sorted(stats[grp].values(), key=lambda x: (-x['Pts'], -x['PD'], -x['W'], 0 if x['name'] in playoff_winners else 1))

        # qualification logic
        WITHDRAWN_PLAYERS = ['Sudeb', 'Sudeb Ranjan Datta']  # hard-coded names here
        quota = 4

        # 1. identify valid candidates (indices)
        candidates = []
        for i, p in enumerate(sorted_players):
            p['q_status'] = ""  # default
            p['row_class'] = ""  # default

            if any(wd in p['name'] for wd in WITHDRAWN_PLAYERS):
                p['q_status'] = "WD"
                p['row_class'] = "withdrawn"
                # skip quota check for withdrawn players
            else:
                candidates.append(i)

        # 2. check for boundary tie (rank4 vs rank5)
        boundary_tie = False
        if len(candidates) > quota:
            p4 = sorted_players[candidates[quota-1]]  # 4th valid player
            p5 = sorted_players[candidates[quota]]  # 5th valid player

            # check if stats are identical and neither is a confirmed playoff winner
            if (p4['Pts'] == p5['Pts'] and p4['PD'] == p5['PD'] and p4['W'] == p5['W']):
                is_p4_winner = p4['name'] in playoff_winners
                is_p5_winner = p5['name'] in playoff_winners
                if not is_p4_winner and not is_p5_winner:
                    boundary_tie = True

        # 3. assign status
        for count, idx in enumerate(candidates):
            p = sorted_players[idx]

            if count < quota:
                if count == (quota - 1) and boundary_tie:
                    p['q_status'] = "PO"  # Playoff Pending
                else:
                    p['q_status'] = "Q"
                    p['row_class'] = "qualified"
            elif count == quota and boundary_tie:
                p['q_status'] = "PO"

        final_output[grp] = sorted_players

    return Response(final_output)


@api_view(['GET'])
def carrom_standings_api(request):
    """
    Calculates Carrom Standings (Groups A-F)
    """
    matches = CarromMatch.objects.exclude(group__isnull=True).exclude(group__exact='')
    stats = {}

    for m in matches:
        g = m.group.strip()
        if g not in stats: stats[g] = {}

        # Resolve Names (Carrom uses player1, not player1_a)
        p1 = m.player1.name if m.player1 else m.player1_name
        p2 = m.player2.name if m.player2 else m.player2_name

        if not p1 or not p2: continue

        if p1 not in stats[g]: stats[g][p1] = {'name': p1, 'P': 0, 'W': 0, 'L': 0, 'Pts': 0}
        if p2 not in stats[g]: stats[g][p2] = {'name': p2, 'P': 0, 'W': 0, 'L': 0, 'Pts': 0}

        if m.status == 'completed':
            stats[g][p1]['P'] += 1
            stats[g][p2]['P'] += 1

            winner_name = m.winner.name if m.winner else m.winner_name
            if not winner_name: continue

            if winner_name == p1 or (m.winner and m.winner == m.player1):
                stats[g][p1]['W'] += 1
                stats[g][p1]['Pts'] += 2
                stats[g][p2]['L'] += 1
            elif winner_name == p2 or (m.winner and m.winner == m.player2):
                stats[g][p2]['W'] += 1
                stats[g][p2]['Pts'] += 2
                stats[g][p1]['L'] += 1

    final_output = {}
    for grp in sorted(stats.keys()):
        final_output[grp] = sorted(stats[grp].values(), key=lambda x: (-x['Pts'], -x['W']))

    return Response(final_output)

# helper function for parsing
def parse_score_string(score_str):
    """
    Parses "21-19, 15-21, 21-10" into total points.
    Returns (p1_total, p2_total).
    Assumes format is always "P1_Score - P2_Score".
    """
    p1_total = 0
    p2_total = 0
    if not score_str:
        return 0, 0

    # split by comma first (sets)
    sets = score_str.split(',')
    for s in sets:
        # split by hyphen (points)
        parts = s.split('-')
        if len(parts) == 2:
            try:
                p1_val = int(parts[0].strip())
                p2_val = int(parts[1].strip())
                p1_total += p1_val
                p2_total += p2_val
            except ValueError:
                continue
    return p1_total, p2_total

