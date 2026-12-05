"""Scientific names only (deck setting, version 0.10.1).

Asked for on the iNaturalist forum: a way to hide common names, to learn scientific names.
Each deck has the setting (off by default). Questions then show only the scientific name;
after answering, and on the meet card, the common name follows in brackets.
"""
from fastapi.testclient import TestClient

from app import quiz
from app.main import app
from tests.conftest import make_deck
from tests.test_ui import page, server  # noqa: F401  (fixtures; the browser test skips without Playwright)
from tests.test_share_and_daily import _offline_inat


def test_setting_is_off_by_default_and_reaches_the_question(fake):
    d = make_deck()
    assert d["scientific_names"] == 0
    assert quiz.next_question(d["id"], practice=True)["scientific_names"] is False
    d2 = make_deck(species=("Turdus merula", "Song Thrush", "Redwing", "Fieldfare"), scientific_names=True)
    assert quiz.next_question(d2["id"], practice=True)["scientific_names"] is True


def test_setting_can_be_changed(fake):
    d = make_deck()
    with TestClient(app) as c:
        assert c.patch(f"/api/decks/{d['id']}", json={"scientific_names": True}).status_code == 200
        assert c.get(f"/api/decks/{d['id']}").json()["scientific_names"] == 1
        assert c.get(f"/api/decks/{d['id']}/next?practice=true").json()["scientific_names"] is True


def test_website_quiz_shows_scientific_names_only(page):
    _offline_inat(page)
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Latin thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing\nFieldfare")
    page.click("#more-options summary")
    page.uncheck("input[name=introduce_new]")
    page.check("input[name=scientific_names]")
    assert "scientific names only" in page.inner_text("#options-summary")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_function("IQ.store.all('cards').length === 4", timeout=15000)
    assert page.evaluate("IQ.store.all('decks')[0].scientific_names") is True
    page.goto(page.base + "/play/#/quiz/1")
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)
    choices = page.inner_text(".choices")
    assert "Turdus" in choices
    for common in ("Blackbird", "Song Thrush", "Redwing", "Fieldfare"):
        assert common not in choices
    page.keyboard.press("1")
    page.wait_for_selector("#reveal .reveal")
    assert "(" in page.inner_text("#reveal .rv-main")       # the common name, in brackets, after answering
