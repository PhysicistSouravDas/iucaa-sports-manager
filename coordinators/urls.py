"""
URL routes for coordinator admin panel.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    login_page,
    dashboard_page,
    coordinator_login,
    coordinator_logout,
    coordinator_status,
    CoordinatorPlayerViewSet,
    CoordinatorBadmintonViewSet,
    CoordinatorTableTennisViewSet,
    CoordinatorCarromViewSet,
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
router.register(r'carrom', CoordinatorCarromViewSet, basename='coord-carrom')
router.register(r'chess', CoordinatorChessViewSet, basename='coord-chess')
router.register(r'cricket/teams', CoordinatorCricketTeamViewSet, basename='coord-cricket-teams')
router.register(r'cricket', CoordinatorCricketViewSet, basename='coord-cricket')
router.register(r'marathon/participants', CoordinatorMarathonParticipantViewSet, basename='coord-marathon-participants')
router.register(r'marathon', CoordinatorMarathonEventViewSet, basename='coord-marathon')

urlpatterns = [
    # HTML Pages
    path('', dashboard_page, name='coordinator-dashboard'),
    path('login-page/', login_page, name='coordinator-login-page'),
    # API Endpoints
    path('login/', coordinator_login, name='coordinator-login'),
    path('logout/', coordinator_logout, name='coordinator-logout'),
    path('status/', coordinator_status, name='coordinator-status'),
    path('api/', include(router.urls)),
]

