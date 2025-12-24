from django.urls import path

from .views import homeview, rules, match

urlpatterns = [
    path('', homeview, name='home'),
    path('rules/', rules, name='rules'),
    path('match/', match, name='match'),
]
