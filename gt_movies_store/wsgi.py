"""
WSGI config for gt_movies_store project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os, sys
path = '/home/sripothuraju/gt-movies-store'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gt_movies_store.settings')

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
