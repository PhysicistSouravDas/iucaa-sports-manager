"""
URL routes for public pages.
"""

from django.urls import path

from .views import home, live_board, marathon, match_hub, rules, sport_schedule

app_name = 'pages'

urlpatterns = [
    path('', home, name='home'),
    path('live-board/', live_board, name='live-board'),
    path('marathon/', marathon, name='marathon'),
    path('rules/', rules, name='rules'),
    path('match/', match_hub, name='match'),
    path('match/<slug:sport_slug>/', sport_schedule, name='sport-schedule'),
]

