"""Compare after a mix-up (version 0.7.0).

Each choice in a question comes with a typical photo of that species (its iNaturalist photo,
with credit and licence), so after a wrong answer the page can show the right answer and your
pick side by side straight away: the photos were downloaded with the question.
"""
from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import make_deck
from tests.test_ui import no_meet_cards, page, server, fresh_player  # noqa: F401  (fixtures)


def test_every_choice_has_a_photo_with_credit(fake):
    d = make_deck(introduce_new=False)
    q = TestClient(app).get(f"/api/decks/{d['id']}/next").json()
    assert len(q["choices"]) >= 3
    for c in q["choices"]:
        assert c["photo"]["url"] and c["photo"]["attribution"].startswith("(c) photographer")
        assert c["photo"]["license_name"] == "CC BY"


def test_wrong_answer_shows_both_side_by_side_at_once(page):
    from tests.test_web import _fake_inat, PNG
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.route("https://img.test/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.check("input[name=source_type][value=list]")
    page.fill("input[name=name]", "Thrushes")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing\nFieldfare")
    no_meet_cards(page)
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.goto(page.base + "/play/#/quiz/1")
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)
    right = page.evaluate("(() => { const q = IQ.store.all('questions').sort((a, b) => a.id - b.id)[0];"
                          " return IQ.store.get('cards', q.card_id).taxon_id; })()")
    wrong = page.locator(f".choice:not([data-id='{right}'])").first
    wrong.click()
    page.wait_for_selector(".compare", timeout=2000)
    # 0.9.0: big, over the photo area: this photo, the right answer, your pick.
    assert page.locator(".compare img").count() == 3
    assert page.evaluate("document.querySelector('.main-photo').contains(document.querySelector('.compare'))")
    assert "Right answer" in page.inner_text(".compare .cmp-right")
    assert "Your pick" in page.inner_text(".compare .cmp-pick")
    box = page.locator(".compare .cmp-right img").bounding_box()
    assert box["height"] >= 250, box                     # not a thin strip
    assert "Comparison photos:" in page.inner_text(".reveal .attribution")
    assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0   # no sideways scroll
    page.keyboard.press("c")                             # hide it to look at the question's photos again
    assert page.locator(".compare.hidden").count() == 1
    page.keyboard.press("c")
    assert page.locator(".compare:not(.hidden)").count() == 1
    # A right answer shows no comparison.
    page.keyboard.press("Enter")
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)
    right = page.evaluate("(() => { const q = IQ.store.all('questions').filter((x) => !x.answered).sort((a, b) => a.id - b.id)[0];"
                          " return IQ.store.get('cards', q.card_id).taxon_id; })()")
    page.click(f".choice[data-id='{right}']")
    page.wait_for_selector(".reveal")
    assert page.locator(".compare").count() == 0
