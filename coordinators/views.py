"""
Views for coordinator admin panel:
- Login/logout (session-based)
- CRUD endpoints for each sport score (requires login)
"""
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.authentication import SessionAuthentication
import json


# CSRF-exempt session auth for coordinator API
class CsrfExemptSessionAuthentication(SessionAuthentication):
    def enforce_csrf(self, request):
        return  # Skip CSRF check for API

from scores.models import (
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
from scores.serializers import (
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

# ----------------- HTML PAGE VIEWS -----------------

def login_page(request):
    """Renders the login HTML page."""
    if request.user.is_authenticated:
        return redirect('coordinator-dashboard')
    return render(request, 'coordinators/login.html')

def dashboard_page(request):
    """Renders the main dashboard HTML page."""
    if not request.user.is_authenticated:
        return redirect('coordinator-login-page')
    return render(request, 'coordinators/dashboard.html')

# ----------------- Auth views (session-based) -----------------


@csrf_exempt
@require_POST
def coordinator_login(request):
    """
    Authenticate coordinator with username/password.
    Default: admin / admin (create via createsuperuser or fixture).
    """
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    username = data.get('username')
    password = data.get('password')
    user = authenticate(request, username=username, password=password)

    if user is not None:
        login(request, user)
        return JsonResponse({'message': 'Login successful', 'username': user.username})
    return JsonResponse({'error': 'Invalid credentials'}, status=401)


@require_POST
@csrf_exempt
def coordinator_logout(request):
    """Log out the current coordinator."""
    logout(request)
    return JsonResponse({'message': 'Logged out'})


@require_GET
def coordinator_status(request):
    """
    Check if the current session is authenticated
    and return list of assigned sports.
    """
    if request.user.is_authenticated:
        response = {
            'authenticated': True,
            'username': request.user.username,
            'is_superuser': request.user.is_superuser,
            'allowed_sports': []  # list of slugs
        }

        # mapping DB sport codes to API slugs
        # ensure these keys match the Sport.code in the database
        code_map = {
            'BAD': 'badminton',
            'TT': 'tabletennis',
            'CAR': 'carrom',
            'CRI': 'cricket',
            'CHE': 'chess',
            'MAR': 'marathon',
        }

        # 1. superusers get everything
        if request.user.is_superuser:
            response['allowed_sports'] = list(code_map.values())

        # 2. coordinators get their assigned sports
        elif hasattr(request.user, 'coordinator_profile'):
            assigned = request.user.coordinator_profile.sports.all()
            for s in assigned:
                if s.code in code_map:
                    response['allowed_sports'].append(code_map[s.code])

        return JsonResponse(response)

    return JsonResponse({'authenticated': False})


# --------------- Coordinator CRUD ViewSets (auth required) ---------------


class CoordinatorPlayerViewSet(viewsets.ModelViewSet):
    """Full CRUD for players (coordinators only)."""
    queryset = Player.objects.all()
    serializer_class = PlayerSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [CsrfExemptSessionAuthentication]


class CoordinatorBadmintonViewSet(viewsets.ModelViewSet):
    """Full CRUD for badminton matches (coordinators only)."""
    queryset = BadmintonMatch.objects.all()
    serializer_class = BadmintonMatchSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [CsrfExemptSessionAuthentication]

    @action(detail=False, methods=['post'], 
            authentication_classes=[CsrfExemptSessionAuthentication],
            permission_classes=[IsAuthenticated])
    def submit_score(self, request):
        """Submit score for an existing match by match_id. Payload: { match_id, score, winner_id (optional), winner_name (optional) }"""
        data = request.data
        match_id = data.get('match_id')
        if not match_id:
            return JsonResponse({'error': 'match_id required'}, status=400)
        try:
            match = BadmintonMatch.objects.get(match_id=match_id)
        except BadmintonMatch.DoesNotExist:
            return JsonResponse({'error': 'Match not found'}, status=404)

        score = data.get('score', '').strip()
        message = data.get('message', '').strip()
        winner_id = data.get('winner_id')
        winner_name = data.get('winner_name', '')

        if score:
            match.score = score
        if message:
            match.message = message
            # auto-cancel logic
            if any(k in message.lower() for k in ['absent', 'cancelled', 'canceled', 'cancel']):
                match.status = 'cancelled'
        if winner_id:
            try:
                match.winner = Player.objects.get(id=winner_id)
                match.winner_name = match.winner.name
            except Player.DoesNotExist:
                match.winner = None
        elif winner_name:
            match.winner = None
            match.winner_name = winner_name

        # Mark completed if score provided
        if score:
            match.status = 'completed'

        match.save()
        serializer = self.get_serializer(match)
        return JsonResponse(serializer.data, safe=False)


class CoordinatorTableTennisViewSet(viewsets.ModelViewSet):
    """Full CRUD for table tennis matches (coordinators only)."""
    queryset = TableTennisMatch.objects.all()
    serializer_class = TableTennisMatchSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [CsrfExemptSessionAuthentication]

    @action(detail=False, methods=['post'],
            authentication_classes=[CsrfExemptSessionAuthentication],
            permission_classes=[IsAuthenticated])
    def submit_score(self, request):
        """Submit score for an existing TT match by match_id."""
        data = request.data
        match_id = data.get('match_id')
        if not match_id:
            return JsonResponse({'error': 'match_id required'}, status=400)
        try:
            match = TableTennisMatch.objects.get(match_id=match_id)
        except TableTennisMatch.DoesNotExist:
            return JsonResponse({'error': 'Match not found'}, status=404)

        score = data.get('score', '').strip()
        message = data.get('message', '').strip()
        winner_id = data.get('winner_id')
        winner_name = data.get('winner_name', '')

        if score:
            match.score = score
        if message:
            match.message = message
            # auto-cancel logic
            if any(k in message.lower() for k in ['absent', 'cancelled', 'canceled', 'cancel']):
                match.status = 'cancelled'
        if winner_id:
            try:
                match.winner = Player.objects.get(id=winner_id)
                match.winner_name = match.winner.name
            except Player.DoesNotExist:
                match.winner = None
        elif winner_name:
            match.winner = None
            match.winner_name = winner_name

        if score:
            match.status = 'completed'

        match.save()
        serializer = self.get_serializer(match)
        return JsonResponse(serializer.data, safe=False)

class CoordinatorCarromViewSet(viewsets.ModelViewSet):
    queryset = CarromMatch.objects.all()
    serializer_class = CarromMatchSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [CsrfExemptSessionAuthentication]

    @action(detail=False, methods=['post'])
    def submit_score(self, request):
        data = request.data
        match_id = data.get('match_id')
        try:
            match = CarromMatch.objects.get(match_id=match_id)
        except CarromMatch.DoesNotExist:
            return JsonResponse({'error': 'Match not found'}, status=404)

        # Carrom has a score like points, margin, for the winner
        # The score, saved as "x-y", will be parsed as x points, y margin
        score = data.get('score', '').strip()
        if score:
            match.score = score
            match.status = 'completed'  # auto-complete if score exists
        
        if 'message' in data:
            match.message = data.get('message', '').strip()
            # auto-cancel logic
            if any(k in match.message.lower() for k in ['absent', 'cancelled', 'canceled', 'cancel']):
                match.status = 'cancelled'

        # handle winner
        winner_id = data.get('winner_id')
        winner_name = data.get('winner_name', '')

        if winner_id:
            try:
                match.winner = Player.objects.get(id=winner_id)
                match.winner_name = match.winner.name
            except Player.DoesNotExist:
                match.winner = None
        elif winner_name:
            match.winner = None
            match.winner_name = winner_name

        # For Carrom, we might just mark completed manually # or via message
        if data.get('mark_completed'):
            match.status = 'completed'
        # elif match.message and 'won' in match.message.lower():
        #      match.status = 'completed'
        # ensure cancellation overrides 'completed' if keyword exists
        if match.status != 'cancelled' and data.get('score'):
            match.status = 'completed'

        match.save()
        return JsonResponse(self.get_serializer(match).data)


class CoordinatorChessViewSet(viewsets.ModelViewSet):
    """Full CRUD for chess matches (coordinators only)."""
    queryset = ChessMatch.objects.all()
    serializer_class = ChessMatchSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [CsrfExemptSessionAuthentication]

    @action(detail=False, methods=['post'],
            authentication_classes=[CsrfExemptSessionAuthentication],
            permission_classes=[IsAuthenticated])
    def submit_score(self, request):
        """Submit result for an existing chess match by match_id."""
        data = request.data
        match_id = data.get('match_id')
        if not match_id:
            return JsonResponse({'error': 'match_id required'}, status=400)
        try:
            match = ChessMatch.objects.get(match_id=match_id)
        except ChessMatch.DoesNotExist:
            return JsonResponse({'error': 'Match not found'}, status=404)

        result = data.get('result', '').strip()
        winner_id = data.get('winner_id')
        winner_name = data.get('winner_name', '')

        if result:
            match.result = result
        if winner_id:
            try:
                match.winner = Player.objects.get(id=winner_id)
                match.winner_name = match.winner.name
            except Player.DoesNotExist:
                match.winner = None
        elif winner_name:
            match.winner = None
            match.winner_name = winner_name

        if result:
            match.status = 'completed'

        match.save()
        serializer = self.get_serializer(match)
        return JsonResponse(serializer.data, safe=False)


class CoordinatorCricketTeamViewSet(viewsets.ModelViewSet):
    """Full CRUD for cricket teams (coordinators only)."""
    queryset = CricketTeam.objects.all()
    serializer_class = CricketTeamSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [CsrfExemptSessionAuthentication]


class CoordinatorCricketViewSet(viewsets.ModelViewSet):
    """Full CRUD for cricket matches (coordinators only)."""
    queryset = CricketMatch.objects.all()
    serializer_class = CricketMatchSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [CsrfExemptSessionAuthentication]

    @action(detail=False, methods=['post'],
            authentication_classes=[CsrfExemptSessionAuthentication],
            permission_classes=[IsAuthenticated])
    def submit_score(self, request):
        """Submit score for an existing cricket match by match_id."""
        data = request.data
        match_id = data.get('match_id')
        if not match_id:
            return JsonResponse({'error': 'match_id required'}, status=400)
        try:
            match = CricketMatch.objects.get(match_id=match_id)
        except CricketMatch.DoesNotExist:
            return JsonResponse({'error': 'Match not found'}, status=404)

        # Update scores
        if 'team1_runs' in data:
            match.team1_runs = int(data['team1_runs'])
        if 'team1_wickets' in data:
            match.team1_wickets = int(data['team1_wickets'])
        if 'team1_overs' in data:
            match.team1_overs = float(data['team1_overs'])
        if 'team2_runs' in data:
            match.team2_runs = int(data['team2_runs'])
        if 'team2_wickets' in data:
            match.team2_wickets = int(data['team2_wickets'])
        if 'team2_overs' in data:
            match.team2_overs = float(data['team2_overs'])

        result = data.get('result', '').strip()
        if result:
            match.result = result
            match.status = 'completed'

        match.save()
        serializer = self.get_serializer(match)
        return JsonResponse(serializer.data, safe=False)


class CoordinatorMarathonParticipantViewSet(viewsets.ModelViewSet):
    """Full CRUD for marathon participants (coordinators only)."""
    queryset = MarathonParticipant.objects.all()
    serializer_class = MarathonParticipantSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [CsrfExemptSessionAuthentication]

    @action(detail=False, methods=['post'],
            authentication_classes=[CsrfExemptSessionAuthentication],
            permission_classes=[IsAuthenticated])
    def submit_result(self, request):
        """Submit result for an existing marathon participant by participant_id."""
        data = request.data
        participant_id = data.get('participant_id')
        if not participant_id:
            return JsonResponse({'error': 'participant_id required'}, status=400)
        try:
            participant = MarathonParticipant.objects.get(participant_id=participant_id)
        except MarathonParticipant.DoesNotExist:
            return JsonResponse({'error': 'Participant not found'}, status=404)

        finish_time = data.get('finish_time', '').strip()
        rank = data.get('rank')

        if finish_time:
            # Parse MM:SS.ms or HH:MM:SS format
            import re
            from datetime import timedelta
            match = re.match(r'(\d+):(\d+)(?:\.(\d+))?', finish_time)
            if match:
                mins = int(match.group(1))
                secs = int(match.group(2))
                ms = int(match.group(3) or 0) * 10
                participant.finish_time = timedelta(minutes=mins, seconds=secs, milliseconds=ms)
            participant.status = 'finished'

        if rank:
            participant.rank = int(rank)

        participant.save()
        serializer = self.get_serializer(participant)
        return JsonResponse(serializer.data, safe=False)


class CoordinatorMarathonEventViewSet(viewsets.ModelViewSet):
    """Full CRUD for marathon events (coordinators only)."""
    queryset = MarathonEvent.objects.all()
    serializer_class = MarathonEventSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [CsrfExemptSessionAuthentication]

