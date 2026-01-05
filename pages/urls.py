from django.urls import path

from .views import homeview, rules, match, badminton_schedule, standings

app_name = 'pages'

urlpatterns = [
    path('', homeview, name='home'),
    path('rules/', rules, name='rules'),
    path('match/', match, name='match'),
    path('match/badminton/', badminton_schedule, name='badminton'),
    path('standings/', standings, name='standings'),
]
