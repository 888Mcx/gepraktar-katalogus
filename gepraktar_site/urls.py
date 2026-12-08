"""A projekt fő URL-térképe."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("shop.urls")),
]

# Fejlesztés közben a Django kiszolgálja a feltöltött képeket is.
# Élesben ezt a Nginx végzi (lásd deploy/gepraktar.conf).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
