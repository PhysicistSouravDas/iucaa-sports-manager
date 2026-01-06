from django.shortcuts import render
import os
from django.conf import settings

# Create your views here.
def homeview(request):
    return render(request, "pages/index.html", {})

def rules(request):
    pdf_files = os.listdir(settings.MEDIA_ROOT/'rules')
    pdf_files = [f for f in pdf_files if f.lower().endswith('.pdf')]
    # Separate unavailable PDFs to appear last
    pdfs_regular = [f for f in pdf_files if 'unavailable' not in f.lower()]
    pdfs_unavailable = [f for f in pdf_files if 'unavailable' in f.lower()]
    pdfs_sorted = pdfs_regular + pdfs_unavailable

    return render(request, 'pages/rules.html', {'pdfs': pdfs_sorted})

def match(request):
    pdf_files = os.listdir(settings.MEDIA_ROOT/'match')
    pdf_files = [f for f in pdf_files if f.lower().endswith('.pdf')]
    # Separate unavailable PDFs to appear last
    pdfs_regular = [f for f in pdf_files if 'unavailable' not in f.lower()]
    pdfs_unavailable = [f for f in pdf_files if 'unavailable' in f.lower()]
    pdfs_sorted = pdfs_regular + pdfs_unavailable

    return render(request, 'pages/match.html', {'pdfs': pdfs_sorted})

# def badminton_schedule(request):
#     return render(request, "pages/badminton_schedule.html", {})

def standings(request):
    return render(request, "pages/standings.html")

def tt_standings(request):
    return render(request, 'pages/tt_standings.html')

def carrom_standings(request):
    return render(request, 'pages/carrom_standings.html')

