from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, include
from django.contrib import admin
from django.urls import path, include, re_path
from django.views.static import serve as static_serve
from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('mediastore/', include('mediastore.urls')),
    path("api/chat/", include("chat.urls")),
    path("api/notifications/", include("notifications.urls")),
    path('api/music/', include('music.urls')),  # Added music app URLs
    
    path('', TemplateView.as_view(template_name='index.html'), name='home'),

    re_path(r'^assets/(?P<path>.*)$', static_serve, {
        'document_root': "/mnt/c/Users/Lenovo 500/Documents/kookvid-fe1/first-step-repo/dist/assets",
    }),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
