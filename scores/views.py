"""
DRF ViewSets for public score retrieval.
"""
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.decorators import action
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

