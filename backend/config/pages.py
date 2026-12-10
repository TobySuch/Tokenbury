"""Server-rendered shell of the React app.

Crawlers and link previews don't run JavaScript, so each route gets its title,
description and Open Graph tags filled into index.html here. Keep the titles in
step with each page's usePageTitle call.
"""

import json
import re
from pathlib import Path

from django.conf import settings
from django.http import HttpResponse
from django.template import engines
from django.template.loader import render_to_string
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_safe

TOWN = {"site_name": "Tokenbury-on-Sea", "image": "/assets/og-town.jpg"}
WEREWOLF = {"site_name": "Tokenbury Werewolf", "image": "/assets/og-werewolf.jpg"}

PAGES = {
    "/": {
        **TOWN,
        "title": "Tokenbury-on-Sea: a living AI town",
        "description": (
            "A watchable AI simulation of a sleepy English seaside town. Drop in to "
            "see what the residents are up to, where they are and what they are "
            "thinking."
        ),
    },
    "/about": {
        **TOWN,
        "title": "About · Tokenbury-on-Sea",
        "description": (
            "How Tokenbury-on-Sea works: AI residents with their own personalities "
            "plan their days, wander the town and think out loud every half hour."
        ),
    },
    "/werewolf": {
        **WEREWOLF,
        "title": "Tokenbury Werewolf: AI agents play Werewolf",
        "description": (
            "Watch the AI residents of Tokenbury-on-Sea play Werewolf: bluffing, "
            "accusing and voting each other out, one day and night at a time."
        ),
    },
    "/werewolf/about": {
        **WEREWOLF,
        "title": "About · Tokenbury Werewolf",
        "description": (
            "The roles, rules and rounds of Tokenbury Werewolf, a social deduction "
            "game played entirely by AI characters."
        ),
    },
}

WEREWOLF_GAME = {
    **WEREWOLF,
    "title": "Werewolf game · Tokenbury Werewolf",
    "description": (
        "Replay a game of Werewolf played by the AI residents of Tokenbury-on-Sea, "
        "beat by beat."
    ),
}

NOT_FOUND = {**TOWN, "title": "Page not found · Tokenbury-on-Sea", "description": ""}


def _base_url(request):
    return settings.SITE_URL.rstrip("/") or f"https://{request.get_host()}"


def _no_cache(response):
    # Must revalidate so deploys show up.
    response["Cache-Control"] = "no-cache"
    return response


@require_safe
def page(request):
    path = request.path.rstrip("/") or "/"
    meta = PAGES.get(path)
    if meta is None and re.fullmatch(r"/werewolf/[0-9]+", path):
        meta = WEREWOLF_GAME
    base = _base_url(request)
    website = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": TOWN["site_name"],
        "url": f"{base}/",
    }
    context = {
        **(meta or NOT_FOUND),
        "found": meta is not None,
        "base": base,
        "path": path,
        # "<" is escaped so the value can't close the surrounding <script> tag.
        "website_json": mark_safe(json.dumps(website).replace("<", "\\u003c")),
        "plausible_domain": settings.PLAUSIBLE_DOMAIN,
        "plausible_url": settings.PLAUSIBLE_URL,
    }
    source = Path(settings.FRONTEND_INDEX).read_text(encoding="utf-8")
    template = engines["django"].from_string(source)
    return _no_cache(HttpResponse(template.render(context)))


@require_safe
def robots_txt(request):
    body = render_to_string("robots.txt", {"base": _base_url(request)})
    return _no_cache(HttpResponse(body, content_type="text/plain; charset=utf-8"))


@require_safe
def sitemap_xml(request):
    body = render_to_string("sitemap.xml", {"base": _base_url(request)})
    return _no_cache(HttpResponse(body, content_type="application/xml"))
