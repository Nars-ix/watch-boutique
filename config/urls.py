"""
URL Configuration for Chrono site.
"""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    # Administration à l'URL /gestion/ comme exigé par la mission
    path('gestion/', admin.site.urls),
    # Application boutique principale
    path('', include('shop.urls')),
    # Fichiers médias (photos montres) servis en prod si pas de serveur statique dédié
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
