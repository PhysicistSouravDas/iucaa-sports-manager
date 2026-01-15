from django.urls import path

import scores
from .views import (
    homeview,
    rules,
    match,
    standings,
    tt_standings,
    carrom_standings,
    carrom_standings_pdf,
    marathon_list_view,
    cricket_team_view,
    hall_of_fame,
)

app_name = 'pages'

urlpatterns = [
    path('', homeview, name='home'),
    path('rules/', rules, name='rules'),
    path('match/', match, name='match'),
    path('match/badminton/', scores.views.badminton_schedule, name='badminton'),
    path('marathon/', marathon_list_view, name='marathon-list'),
    path('cricket/', cricket_team_view, name='cricket-team'),
    # standings
    path('standings/', standings, name='standings'),
    path('standings/tabletennis/', tt_standings, name='tt-standings'),
    path('standings/carrom/', carrom_standings, name='carrom-standings'),
    path('standings/carrom-pdf/', carrom_standings_pdf, name='carrom-standings-pdf'),
    # hall of fame
    path('winners/', hall_of_fame, name='hall-of-fame'),
]

