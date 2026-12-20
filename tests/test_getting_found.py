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
    assert locs[:3] == [SITE, SITE + "about.html", SITE + "compare/"]
    for loc in locs[1:]:
        rel = loc[len(SITE):]
        assert (config.WEB_DIR / (rel + "index.html" if rel.endswith("/") else rel)).exists(), loc


def test_llms_txt_follows_the_proposed_format():
    text = (config.WEB_DIR / "llms.txt").read_text(encoding="utf-8")
    assert text.startswith("# Second Nature\n") and "\n> " in text and SITE in text


def test_publish_workflow_copies_the_new_files():
    wf = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
    assert "cp web/about.html web/sitemap.xml web/llms.txt _site/" in wf
    assert "web/google*.html" in wf
    assert "cp -r web/compare _site/compare" in wf


def test_about_page_is_served_in_the_local_preview(fake):
    with TestClient(app) as c:
        r = c.get("/play/about.html")
        assert r.status_code == 200 and "<h1>Second Nature" in r.text


# ---- Tell them apart pages (web/compare/, made by tools/build_compare.py) ----

from tools import build_compare
from tools.compare_pairs import PAIRS, SPECIES


def _unpack(s):
    """Like DeckLink.unpackIds in static/views/share.js."""
    out, prev = [], 0
    for part in s.split("."):
        prev += int(part, 36)
        out.append(prev)
    return out


def test_compare_pages_match_what_the_script_makes():
    """Run `python -m tools.build_compare` after changing tools/compare_pairs.py."""
    for path, text in build_compare.build().items():
        assert path.read_text(encoding="utf-8") == text, f"{path.name} is out of date"
    made = {p.name for p in build_compare.build() if p.parent.name == "compare"}
    assert {p.name for p in (config.WEB_DIR / "compare").glob("*.html")} == made


def test_every_statement_on_a_compare_page_has_a_source():
    for p in PAIRS:
        assert p["a"] in SPECIES and p["b"] in SPECIES and p["sources"], p["slug"]
        for feature, ta, tb, keys in p["rows"]:
            assert keys and all(k in p["sources"] for k in keys), (p["slug"], feature)
            assert ta or tb
        for text, keys in p["notes"]:
            assert keys and all(k in p["sources"] for k in keys), (p["slug"], text)
        for name, url in p["sources"].values():
            assert url.startswith("https://"), url


def test_compare_photos_are_openly_licensed_and_credited():
    for name, sci, tid, photo, credit, lic, obs in SPECIES.values():
        assert lic in build_compare.LICENCES and photo.startswith("https://inaturalist-open-data.s3.amazonaws.com/")
        assert credit and obs > 0


def test_practise_this_pair_is_a_working_deck_link():
    assert build_compare.pack_ids([48662, 58586, 51743, 50065]) == "11jq.12z.1am.5a3"   # as share.js makes it
    for p in PAIRS:
        html = (config.WEB_DIR / "compare" / f"{p['slug']}.html").read_text(encoding="utf-8")
        link = re.search(r'href="\.\./#/shared\?([^"]+)"', html).group(1).replace("&amp;", "&")
        q = dict(x.split("=", 1) for x in link.split("&"))
        ids = _unpack(q["s"])
        name, deck = p["deck"]
        assert sorted(ids) == sorted(deck) and len(ids) >= 4, p["slug"]          # 4 answers to choose from
        assert SPECIES[p["a"]][2] in ids and SPECIES[p["b"]][2] in ids
        assert q["a"] == "deck" and q["d"] == str(len(ids)) and q["c"] == "4"


def test_compare_pages_have_a_title_description_and_canonical_address():
    for p in PAIRS:
        html = (config.WEB_DIR / "compare" / f"{p['slug']}.html").read_text(encoding="utf-8")
        assert re.search(r"<title>.+ vs .+: how to tell them apart</title>", html)
        desc = re.search(r'<meta name="description" content="([^"]+)"', html).group(1)
        assert 50 <= len(desc) <= 170, p["slug"]
        assert f'<link rel="canonical" href="{SITE}compare/{p["slug"]}.html">' in html
        assert html.count("<figure>") == 2 and "<h1>" in html and "Sources</h2>" in html
    about = (config.WEB_DIR / "about.html").read_text(encoding="utf-8")
    assert 'href="compare/"' in about


def test_compare_pages_are_served_in_the_local_preview(fake):
    with TestClient(app) as c:
        assert "Tell them apart" in c.get("/play/compare/").text
        r = c.get(f"/play/compare/{PAIRS[0]['slug']}.html")
        assert r.status_code == 200 and "how to tell them apart" in r.text
        assert c.get("/play/compare/nope.html").status_code == 404
        assert c.get("/play/compare/..%2Fabout.html").status_code == 404


def test_about_and_compare_pages_count_visits():
    """0.16.1: pages outside the game load the visit counter too, so GoatCounter shows whether
    search engines send people to them (they're counted as /about, /compare, /compare/<pair>)."""
    about = (config.WEB_DIR / "about.html").read_text(encoding="utf-8")
    assert '<script src="static/local/visits.js' in about
    for name in ["index"] + [p["slug"] for p in PAIRS]:
        html = (config.WEB_DIR / "compare" / f"{name}.html").read_text(encoding="utf-8")
        assert '<script src="../static/local/visits.js"></script>' in html, name
