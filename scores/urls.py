"""
URL routes for public scores API.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PlayerViewSet,
    BadmintonMatchViewSet,
    TableTennisMatchViewSet,
    CarromMatchViewSet,
    ChessMatchViewSet,
    CricketTeamViewSet,
    CricketMatchViewSet,
    MarathonParticipantViewSet,
    MarathonEventViewSet,
)

router = DefaultRouter()
router.register(r'players', PlayerViewSet, basename='players')
router.register(r'badminton', BadmintonMatchViewSet, basename='badminton')
router.register(r'tabletennis', TableTennisMatchViewSet, basename='tabletennis')
router.register(r'carrom', CarromMatchViewSet, basename='carrom')
router.register(r'chess', ChessMatchViewSet, basename='chess')
router.register(r'cricket/teams', CricketTeamViewSet, basename='cricket-teams')
router.register(r'cricket', CricketMatchViewSet, basename='cricket')
router.register(r'marathon/participants', MarathonParticipantViewSet, basename='marathon-participants')
router.register(r'marathon', MarathonEventViewSet, basename='marathon')

urlpatterns = [
    path('scores/', include(router.urls)),
]

