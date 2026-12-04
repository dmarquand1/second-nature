"""Getting found (0.9.12): the website tells search engines and link previews what it is.
See docs/14-getting-found.md."""
import json
import re
import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient

from app import config
from app.main import app

SITE = "https://dmarquand1.github.io/second-nature/"
ROOT = config.WEB_DIR.parent


def _index():
    return (config.WEB_DIR / "index.html").read_text(encoding="utf-8")


def test_page_has_a_title_description_and_canonical_address():
    html = _index()
    assert re.search(r"<title>Second Nature: .*species identification.*</title>", html)
    desc = re.search(r'<meta name="description" content="([^"]+)"', html).group(1)
    assert 50 <= len(desc) <= 170, "Google shows about 155 characters"
    assert f'<link rel="canonical" href="{SITE}">' in html


def test_link_previews_have_a_picture():
    html = _index()
    for prop in ("og:title", "og:description", "og:url", "og:image"):
        assert f'property="{prop}"' in html, prop
    assert f'content="{SITE}static/share.png"' in html
    assert (config.STATIC_DIR / "share.png").stat().st_size < 300_000


def test_structured_data_names_the_site():
    html = _index()
    block = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1)
    data = json.loads(block)
    assert data["@type"] == "WebSite" and data["name"] == "Second Nature" and data["url"] == SITE


def test_there_is_readable_text_before_the_quiz_starts():
    html = _index()
    main = re.search(r'<main id="app">(.*?)</main>', html, re.S).group(1)
    assert "<h1>" in main and "species" in main and 'href="about.html"' in main


def test_sitemap_lists_the_pages_that_exist():
    tree = ET.parse(config.WEB_DIR / "sitemap.xml")
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in tree.getroot().findall("s:url/s:loc", ns)]
    assert locs == [SITE, SITE + "about.html"]
    assert (config.WEB_DIR / "about.html").exists()


def test_llms_txt_follows_the_proposed_format():
    text = (config.WEB_DIR / "llms.txt").read_text(encoding="utf-8")
    assert text.startswith("# Second Nature\n") and "\n> " in text and SITE in text


def test_publish_workflow_copies_the_new_files():
    wf = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
    assert "cp web/about.html web/sitemap.xml web/llms.txt _site/" in wf
    assert "web/google*.html" in wf


def test_about_page_is_served_in_the_local_preview(fake):
    with TestClient(app) as c:
        r = c.get("/play/about.html")
        assert r.status_code == 200 and "<h1>Second Nature" in r.text
