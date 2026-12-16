"""URL routes for public player profiles."""

from django.urls import path

from players.views import player_detail

app_name = 'players'

urlpatterns = [
    path('<slug:slug>/', player_detail, name='detail'),
]

