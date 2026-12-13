"""
Public page views for IASE 2026-27.
"""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render


def home(request: HttpRequest) -> HttpResponse:
    """Render the IASE 2026-27 landing and archive portal page."""
    return render(request, 'pages/index.html')

