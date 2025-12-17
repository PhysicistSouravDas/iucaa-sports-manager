from django.urls import path

from .views import homeview, rules

urlpatterns = [
    path('', homeview, name='home'),
    path('rules/', rules, name='rules'),
]
