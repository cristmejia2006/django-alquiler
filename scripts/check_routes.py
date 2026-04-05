import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alquiler_site.settings')
import django
django.setup()
from django.test import Client
c = Client()
for path in ['/clientes/', '/accounts/login/', '/peliculas/', '/categorias/']:
    r = c.get(path)
    print(path, r.status_code, getattr(r, 'url', None))
