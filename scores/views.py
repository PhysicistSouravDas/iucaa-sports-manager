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
    """
    # 1. fetch all matches, ordered by Date and Time
    matches = BadmintonMatch.objects.all().order_by('scheduled_date', 'scheduled_time')

    if not matches.exists():
        return render(request, 'pages/badminton_schedule.html', {'schedule': []})

    # 2. define special dates (holidays/events)
    # we can move this to a database model later TODO
    SPECIAL_EVENTS = {
        date(2025, 12, 28): "IUCAA FOUNDATION DAY",
        date(2025, 12, 29): "IUCAA FOUNDATION DAY LECTURE",
    }

    # 3. Determine Date Range (First Match to Last Match)
    start_date = matches.first().scheduled_date
    end_date = matches.last().scheduled_date

    # 4. Build the schedule list
    schedule_data = []
    current_date = start_date

    while current_date <= end_date:
        # get matches for this specific day
        day_matches = matches.filter(scheduled_date=current_date)

        day_info = {
            'date': current_date,
            'matches': day_matches,
            'is_special': False,
            'message': "",
        }

        # if no matches, check if it is a special event
        if not day_matches.exists():
            if current_date in SPECIAL_EVENTS:
                day_info['is_special'] = True
                day_info['message'] = SPECIAL_EVENTS[current_date]
            else:
                # if it is just an empty day with no event, we might skip it
                # or show "Rest Day". Let's skip empty days for now to keep it clean.
                pass

        # only add to list if there are matches OR it's a special event
        if day_matches.exists() or day_info['is_special']:
            schedule_data.append(day_info)

        # move to next day
        current_date += timedelta(days=1)

    return render(request, 'pages/badminton_schedule.html', {'schedule': schedule_data})

@api_view(['GET'])
def tabletennis_standings_api(request):
    """
    Calculates TT Standings (Group A, B).
    Win = 2 pts.
    """
    # filter only matches that have a group assigned (League matches)
    matches = TableTennisMatch.objects.exclude(group__isnull=True).exclude(group__exact='')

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

        # sort by points (descending), then points difference (descending), then wins (descending)
        final_output[grp] = sorted(stats[grp].values(), key=lambda x: (-x['Pts'], -x['PD'], -x['W']))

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

