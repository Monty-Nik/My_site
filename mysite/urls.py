from django.contrib import admin
from django.urls import include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic.base import RedirectView


#j,hf,jnrf
urlpatterns = [
    re_path(r'^admin/', admin.site.urls),
    re_path(r'^polls/', include('polls.urls')),
    re_path(r'^accounts/$', RedirectView.as_view(url='/accounts/login/', permanent=True)),
    re_path(r'^accounts/', include('django.contrib.auth.urls')),
]
#обработка медиа
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

