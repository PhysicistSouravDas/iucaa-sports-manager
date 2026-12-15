"""
URL routes for public pages.
"""

from django.urls import path

from .views import home, marathon, rules

app_name = 'pages'

urlpatterns = [
    path('', home, name='home'),
    path('marathon/', marathon, name='marathon'),
    path('rules/', rules, name='rules'),
]

