"""Ready-made deck gallery (version 0.8.0).

static/gallery.json lists decks by NAME (a group and optionally a place). Adding one looks
them up on iNaturalist and builds a group deck. tests/test_live.py checks every name exists.
"""
import json
from pathlib import Path

from tests.test_ui import page, server, fresh_player  # noqa: F401  (fixtures)

GALLERY = json.loads((Path(__file__).parent.parent / "static" / "gallery.json").read_text(encoding="utf-8"))


def test_gallery_file_is_well_formed():
    decks = [g for s in GALLERY["sections"] for g in s["decks"]]
    assert len(decks) >= 12
    assert len({g["id"] for g in decks}) == len(decks)              # ids are unique
    for g in decks:
        assert g["name"] and g["taxon"][0].isupper() and g["icon"] and g["blurb"]
        assert 10 <= g.get("limit", 30) <= 60
        assert g["kind"] in ("Animals", "Plants", "Fungi")
    # A real range: animals, plants and fungi, and places on every inhabited continent.
    kinds = [g["kind"] for g in decks]
    assert kinds.count("Plants") >= 5 and kinds.count("Fungi") >= 2
    places = {g.get("place") for g in decks}
    for p in ("United Kingdom", "Costa Rica", "Kenya", "Australia", "Japan", "United States", "Brazil"):
        assert p in places


def test_add_a_deck_from_the_gallery(page):
    from tests.test_web import _fake_inat
    page.route("https://api.inaturalist.org/**", _fake_inat)
    test_gallery = {"sections": [{"title": "Test", "blurb": "", "decks": [
        {"id": "t-thrushes", "icon": "x", "name": "Thrushes of Britain", "taxon": "Turdus",
         "place": "United Kingdom", "limit": 10, "blurb": "Test deck."}]}]}
    page.route("**/static/gallery.json*", lambda r: r.fulfill(status=200, content_type="application/json",
                                                              body=json.dumps(test_gallery)))
    page.goto(page.base + "/play/#/gallery")
    page.wait_for_selector(".gallery-card")
    assert "any group of species, anywhere" in page.inner_text(".gallery-head")
    page.click(".gallery-add")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_function("IQ.store.all('cards').length >= 4", timeout=20000)
    deck = page.evaluate("IQ.store.all('decks')[0]")
    assert deck["name"] == "Thrushes of Britain" and deck["place_id"] == 6857
    assert deck["source_params"]["gallery"] == "t-thrushes" and deck["source_params"]["taxon_id"] == 12716
    page.goto(page.base + "/play/#/gallery")                          # now shown as added
    page.wait_for_selector(".gallery-card a.btn")
    assert "Added" in page.inner_text(".gallery-card")


def test_real_gallery_page_shows_every_deck(page):
    n = sum(len(s["decks"]) for s in GALLERY["sections"])
    for path in ("/play/#/gallery", "/#/gallery"):            # website and local app
        page.goto(page.base + path)
        page.wait_for_selector(".gallery-card")
        assert page.locator(".gallery-card").count() == n
        assert page.locator(".gallery-section h2").count() == len(GALLERY["sections"])
    page.click(".gallery-filter [data-kind=Fungi]")
    fungi = sum(1 for s in GALLERY["sections"] for g in s["decks"] if g["kind"] == "Fungi")
    assert page.locator(".gallery-card:visible").count() == fungi
