"""
URL routes for public pages.
"""

from django.urls import path

from .views import home, marathon

app_name = 'pages'

urlpatterns = [
    path('', home, name='home'),
    path('marathon/', marathon, name='marathon'),
]

