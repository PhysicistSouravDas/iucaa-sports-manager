from django.shortcuts import render
import os
from django.conf import settings

# Create your views here.
def homeview(request):
    return render(request, "pages/index.html", {})

def rules(request):
    pdf_files = os.listdir(settings.MEDIA_ROOT)
    pdf_files = [f for f in pdf_files if f.lower().endswith('.pdf')]

    return render(request, 'pages/rules.html', {'pdfs': pdf_files})

