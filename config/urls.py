"""
URL Configuration for Chrono site.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    # Administration à l'URL /gestion/ comme exigé par la mission
    path('gestion/', admin.site.urls),
    # Application boutique principale
    path('', include('shop.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
