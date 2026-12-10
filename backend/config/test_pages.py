import pytest

from config.static import immutable_file_test

SITE = "https://example.test"


@pytest.fixture(autouse=True)
def site_settings(settings):
    settings.SITE_URL = SITE
    settings.PLAUSIBLE_DOMAIN = ""
    settings.PLAUSIBLE_URL = ""


def html(client, path):
    response = client.get(path)
    assert response.status_code == 200
    return response.content.decode()


@pytest.mark.parametrize(
    ("path", "title", "image"),
    [
        ("/", "Tokenbury-on-Sea: a living AI town", "og-town.jpg"),
        ("/about", "About · Tokenbury-on-Sea", "og-town.jpg"),
        ("/werewolf", "Tokenbury Werewolf: AI agents play Werewolf", "og-werewolf.jpg"),
        ("/werewolf/about", "About · Tokenbury Werewolf", "og-werewolf.jpg"),
        ("/werewolf/12", "Werewolf game · Tokenbury Werewolf", "og-werewolf.jpg"),
    ],
)
def test_each_route_has_its_own_metadata(client, path, title, image):
    body = html(client, path)
    assert f"<title>{title}</title>" in body
    assert f'<link rel="canonical" href="{SITE}{path}" />' in body
    assert f'content="{SITE}/assets/{image}"' in body
    assert "noindex" not in body


def test_trailing_slash_is_dropped_from_the_canonical_url(client):
    assert f'href="{SITE}/about"' in html(client, "/about/")


@pytest.mark.parametrize("path", ["/nope", "/werewolf/nope", "/about/more"])
def test_unknown_paths_are_not_indexed(client, path):
    body = html(client, path)
    assert "<title>Page not found · Tokenbury-on-Sea</title>" in body
    assert '<meta name="robots" content="noindex" />' in body
    assert 'rel="canonical"' not in body


def test_pages_must_revalidate(client):
    assert client.get("/")["Cache-Control"] == "no-cache"


def test_no_template_syntax_is_left_in_the_page(client):
    body = html(client, "/")
    assert "{{" not in body
    assert "{%" not in body


def test_base_url_falls_back_to_the_request_host(client, settings):
    settings.SITE_URL = ""
    assert 'href="https://testserver/about"' in html(client, "/about")


def test_site_url_is_escaped(client, settings):
    settings.SITE_URL = 'https://x.test/"><script>'
    body = html(client, "/")
    assert '"><script>' not in body


def test_plausible_script_needs_both_settings(client, settings):
    settings.PLAUSIBLE_DOMAIN = "example.test"
    assert "data-domain" not in html(client, "/")

    settings.PLAUSIBLE_URL = "https://stats.example.test"
    body = html(client, "/")
    assert 'data-domain="example.test"' in body
    assert 'src="https://stats.example.test/js/script.js"' in body


def test_robots_txt_points_at_the_sitemap(client):
    response = client.get("/robots.txt")
    assert response["Content-Type"].startswith("text/plain")
    assert f"Sitemap: {SITE}/sitemap.xml" in response.content.decode()


def test_sitemap_lists_the_public_pages(client):
    response = client.get("/sitemap.xml")
    assert response["Content-Type"].startswith("application/xml")
    body = response.content.decode()
    assert body.startswith("<?xml")
    for path in ["/", "/about", "/werewolf", "/werewolf/about"]:
        assert f"<loc>{SITE}{path}</loc>" in body


@pytest.mark.parametrize(
    "path", ["/api/nope/", "/assets/missing.js", "/static/missing.css", "/media/no.png"]
)
def test_missing_files_and_api_routes_are_not_the_spa(client, path):
    assert client.get(path).status_code == 404


def test_media_is_cached_for_a_week(client, settings, tmp_path):
    (tmp_path / "sprite.png").write_bytes(b"png")
    settings.MEDIA_ROOT = tmp_path
    response = client.get("/media/sprite.png")
    assert response.status_code == 200
    assert "max-age=604800" in response["Cache-Control"]


@pytest.mark.parametrize(
    ("url", "immutable"),
    [
        ("/assets/index-Bx3_k9-Q.js", True),
        ("/assets/index-Bx3_k9-Q.css", True),
        ("/static/admin/css/base.0123456789ab.css", True),
        ("/assets/favicon-192.png", False),
        ("/static/admin/css/base.css", False),
    ],
)
def test_only_hashed_files_are_immutable(url, immutable):
    assert immutable_file_test("", url) is immutable
