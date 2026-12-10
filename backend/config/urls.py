from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from config.http import cache_public
from config.pages import page, robots_txt, sitemap_xml
from world.views import (
    active_banner,
    active_instance,
    agent_detail,
    health,
    locations,
    tick_days,
    tick_detail,
    tick_latest,
    tick_list,
)

# Re-uploads get a new filename, so media URLs rarely change.
MEDIA_MAX_AGE = 60 * 60 * 24 * 7


def media(request, path):
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    return cache_public(response, MEDIA_MAX_AGE)


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/werewolf/", include("werewolf.urls")),
    path("api/health/", health),
    path("api/instance/", active_instance),
    path("api/banner/", active_banner),
    path("api/agents/<int:pk>/", agent_detail),
    path("api/locations/", locations),
    path("api/ticks/", tick_list),
    path("api/ticks/days/", tick_days),
    path("api/ticks/latest/", tick_latest),
    path("api/ticks/<int:pk>/", tick_detail),
    path("media/<path:path>", media),
    path("robots.txt", robots_txt),
    path("sitemap.xml", sitemap_xml),
    # Everything else is a client-side route of the React app.
    re_path(r"^(?!(?:api|admin|media|static|assets)(?:/|$))", page),
]
