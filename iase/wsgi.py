"""
WSGI config for iase project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/3.2/howto/deployment/wsgi/
"""

import os
import sys
import site
from django.core.wsgi import get_wsgi_application
from pathlib import Path

# Calculate path to .env file
# Assuming wsgi.py is in /var/www/html/iase/wsgi.py
# We want /var/www/html/.env
BASE_DIR = Path(__file__).resolve().parent.parent

venv_path = BASE_DIR / '.venv/lib/python3.6/site-packages'
site.addsitedir(str(venv_path))

sys.path.append(str(BASE_DIR))

from dotenv import load_dotenv
load_dotenv(BASE_DIR / '.env')

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'iase.settings')

application = get_wsgi_application()
