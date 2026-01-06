from django.urls import path

import scores
from .views import homeview, rules, match, standings, tt_standings, carrom_standings

app_name = 'pages'

urlpatterns = [
    path('', homeview, name='home'),
    path('rules/', rules, name='rules'),
    path('match/', match, name='match'),
    path('match/badminton/', scores.views.badminton_schedule, name='badminton'),
    # standings
    path('standings/', standings, name='standings'),
    path('standings/tabletennis/', tt_standings, name='tt_standings'),
    path('standings/carrom/', carrom_standings, name='carrom_standings'),
]
