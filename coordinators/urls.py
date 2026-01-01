"""
URL routes for coordinator admin panel.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    coordinator_login,
    coordinator_logout,
    coordinator_status,
    CoordinatorPlayerViewSet,
    CoordinatorBadmintonViewSet,
    CoordinatorTableTennisViewSet,
    CoordinatorChessViewSet,
    CoordinatorCricketTeamViewSet,
    CoordinatorCricketViewSet,
    CoordinatorMarathonParticipantViewSet,
    CoordinatorMarathonEventViewSet,
)

router = DefaultRouter()
router.register(r'players', CoordinatorPlayerViewSet, basename='coord-players')
router.register(r'badminton', CoordinatorBadmintonViewSet, basename='coord-badminton')
router.register(r'tabletennis', CoordinatorTableTennisViewSet, basename='coord-tabletennis')
router.register(r'chess', CoordinatorChessViewSet, basename='coord-chess')
router.register(r'cricket/teams', CoordinatorCricketTeamViewSet, basename='coord-cricket-teams')
router.register(r'cricket', CoordinatorCricketViewSet, basename='coord-cricket')
router.register(r'marathon/participants', CoordinatorMarathonParticipantViewSet, basename='coord-marathon-participants')
router.register(r'marathon', CoordinatorMarathonEventViewSet, basename='coord-marathon')

urlpatterns = [
    path('login/', coordinator_login, name='coordinator-login'),
    path('logout/', coordinator_logout, name='coordinator-logout'),
    path('status/', coordinator_status, name='coordinator-status'),
    path('api/', include(router.urls)),
]

