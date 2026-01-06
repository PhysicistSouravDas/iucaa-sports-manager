from django.urls import path

import scores
from .views import homeview, rules, match, standings

app_name = 'pages'

urlpatterns = [
    path('', homeview, name='home'),
    path('rules/', rules, name='rules'),
    path('match/', match, name='match'),
    path('match/badminton/', scores.views.badminton_schedule, name='badminton'),
    path('standings/', standings, name='standings'),
]
