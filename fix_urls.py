import pathlib, re
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # Esta línea activa el sistema de logueo de Django
    path('accounts/', include('django.contrib.auth.urls')), 
    # Tu app principal
    path('', include('tienda.urls')),
]
