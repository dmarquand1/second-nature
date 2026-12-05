"""How you did today (0.11.0).

When you've finished a deck's reviews for the day, the "All done for now" card says how the
day went: how many you answered and got right, the new species you met, which species were
easy (right every time, not slow) and which were hard (wrong, or slow), and any pair of species
you keep mixing up, with a tip to read up on how to tell them apart.
"""
import json
import time

from fastapi.testclient import TestClient

from app import config, stats
from app.db import get_conn
from app.main import app
from tests.conftest import make_deck
from tests.test_web import _fake_inat, PNG  # noqa
from tests.test_ui import page, server, fresh_player, no_meet_cards  # noqa: F401

SPECIES = ("Turdus merula", "Song Thrush", "Redwing", "Fieldfare")


def _ids(deck_id):
    with get_conn() as conn:
        return {r["name"]: r["id"] for r in conn.execute(
            "SELECT t.id, t.name, c.id AS card_id FROM cards c JOIN taxa t ON t.id = c.taxon_id WHERE c.deck_id = ?",
            (deck_id,))}


def _review(deck_id, taxon_id, chosen, when, rating=None, ms=5000, new=False):
    with get_conn() as conn:
        card = conn.execute("SELECT id FROM cards WHERE deck_id = ? AND taxon_id = ?", (deck_id, taxon_id)).fetchone()[0]
        correct = int(chosen == taxon_id)
        conn.execute(
            """INSERT INTO reviews (deck_id, card_id, taxon_id, chosen_taxon_id, correct, rating, response_ms,
                                    reviewed_at, card_before)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (deck_id, card, taxon_id, chosen, correct, rating or (3 if correct else 1), ms, when,
             json.dumps({"state": 0 if new else 2})))


def test_summary_lists_new_easy_hard_and_mixed_up_pairs(fake):
    d = make_deck(species=SPECIES)
    t = _ids(d["id"])
    names = sorted(t)
    a, b, c, e = (t[n] for n in names)
    now = time.time()
    yesterday = now - 2 * 86400
    # Yesterday: a was mistaken for b once.
    _review(d["id"], a, b, yesterday)
    # Today: a new (met with the meet card), right; b mistaken for a; c right but slow; e right and fast.
    with get_conn() as conn:
        conn.execute("UPDATE cards SET met_at = ? WHERE deck_id = ? AND taxon_id = ?", (now - 60, d["id"], a))
    _review(d["id"], a, a, now - 50, rating=4, ms=2000, new=True)
    _review(d["id"], b, a, now - 40)
    _review(d["id"], c, c, now - 30, rating=2, ms=20000)
    _review(d["id"], e, e, now - 20, rating=4, ms=1500, new=True)

    s = stats.today_summary(d["id"], now)
    assert (s["answered"], s["right"]) == (4, 3)
    assert [x["id"] for x in s["new"]] == [a, e] and s["new_count"] == 2
    assert [x["id"] for x in s["easy"]] == [e, a]                 # fastest first
    hard = {x["id"]: x for x in s["hard"]}
    assert set(hard) == {b, c}
    assert s["hard"][0]["id"] == b and hard[b]["wrong"] == 1      # wrong before slow
    assert hard[c]["slow"] is True and hard[c]["wrong"] == 0
    # a and b were mixed up twice, once each way round: that's a pair worth reading up on.
    assert len(s["pairs"]) == 1
    p = s["pairs"][0]
    assert {p["a"]["id"], p["b"]["id"]} == {a, b} and p["count"] == 2 and p["today"] is True
    assert p["a"]["common_name"] is not None or p["a"]["name"]

    # The same through the API.
    with TestClient(app) as client:
        assert client.get(f"/api/decks/{d['id']}/today").json()["answered"] == 4
        assert client.get("/api/decks/999/today").status_code == 404


def test_one_mix_up_is_not_a_pair_and_yesterday_is_not_today(fake):
    d = make_deck(species=SPECIES)
    t = list(_ids(d["id"]).values())
    _review(d["id"], t[0], t[1], time.time() - 3 * 86400)
    _review(d["id"], t[2], t[2], time.time() - 3 * 86400)
    s = stats.today_summary(d["id"])
    assert s["answered"] == 0 and s["pairs"] == [] and s["easy"] == [] and s["hard"] == []
    assert config.CONFUSED_PAIR_MIN == 2


def test_lists_are_short_with_a_count_of_the_rest(fake, monkeypatch):
    monkeypatch.setattr(config, "SUMMARY_LIST_MAX", 2)
    d = make_deck(species=SPECIES)
    for tid in _ids(d["id"]).values():
        _review(d["id"], tid, tid, time.time() - 10)
    s = stats.today_summary(d["id"])
    assert len(s["easy"]) == 2 and s["easy_count"] == 4


def _deck_all_done_today(page):
    """On the website: a deck where everything was answered today and nothing is due."""
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.route("https://img.test/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.check("input[name=source_type][value=list]")
    page.fill("input[name=name]", "Thrushes")
    page.fill("textarea[name=species]", "\n".join(SPECIES))
    no_meet_cards(page)
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_function("IQ.store.where('cards', (c) => c.deck_id === 1).length === 4", timeout=20000)
    # Every species learned and answered today: two easy, one slow, one mixed up (twice, ever).
    page.evaluate("""async () => {
      const S = IQ.store, now = Date.now() / 1000;
      const cards = S.where('cards', (c) => c.deck_id === 1).sort((a, b) => a.taxon_id - b.taxon_id);
      for (const c of cards) await S.update('cards', c.id, { state: 2, stability: 30, difficulty: 5,
        due: now + 20 * 86400, last_review: now - 100, reps: 3 });
      const add = (c, chosen, rating, ms, ago, newCard) => S.insert('reviews', { deck_id: 1, card_id: c.id,
        taxon_id: c.taxon_id, chosen_taxon_id: chosen, correct: chosen === c.taxon_id, rating, response_ms: ms,
        reviewed_at: now - ago, card_before: { state: newCard ? 0 : 2 }, card_after: null, choices: [] });
      const [a, b, c, d] = cards;
      await add(a, b.taxon_id, 1, 5000, 3 * 86400, false);
      await add(b, a.taxon_id, 1, 5000, 60, false);
      await add(a, a.taxon_id, 4, 2000, 50, true);
      await add(c, c.taxon_id, 2, 20000, 40, false);
      await add(d, d.taxon_id, 4, 1500, 30, true);
    }""")


def test_website_shows_how_today_went_on_one_screen(page):
    _deck_all_done_today(page)
    s = page.evaluate("IQ.stats.today(1)")
    assert (s["answered"], s["right"], s["new_count"], s["easy_count"], s["hard_count"]) == (4, 3, 2, 2, 2)
    assert len(s["pairs"]) == 1 and s["pairs"][0]["count"] == 2
    for w, h in ((1280, 720), (390, 844)):
        page.set_viewport_size({"width": w, "height": h})
        page.goto(page.base + "/play/#/")
        page.goto(page.base + "/play/#/quiz/1")
        page.wait_for_selector(".done .pair-tip", timeout=20000)
        text = page.inner_text(".done")
        assert "Today: 4 answered, 3 right, 2 new species" in text
        assert "EASY" in text.upper() and "HARD" in text.upper()
        if w > 600:                                       # a phone leaves out the notes to save room
            assert "wrong 1×" in text and "slow" in text
        assert "You keep mixing up" in text and "field guide" in text
        links = page.eval_on_selector_all(".pair-tip a", "els => els.map((e) => e.href)")
        assert len(links) == 2 and all(u.startswith("https://www.inaturalist.org/taxa/") for u in links)
        page.screenshot(path=f"/tmp/today-{w}x{h}.png")
        # One screen: no scrolling, either way.
        assert page.evaluate("document.documentElement.scrollHeight - innerHeight") <= 0, (w, h)
        assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0, (w, h)


def test_a_busy_day_still_fits_one_phone_screen(page):
    """Long lists and long names: a phone shows 2 names a list and one pair, and doesn't scroll."""
    _deck_all_done_today(page)
    page.set_viewport_size({"width": 360, "height": 740})
    page.goto(page.base + "/play/#/deck/1")
    page.wait_for_function("window.IQ && IQ.stats")
    page.evaluate("""() => {
      const t = (i) => ({ id: 100 + i, name: 'Phylloscopus collybitoides ' + i, common_name: 'Common Mountain Chiffchaff ' + i,
                          photo_url: null, wrong: 2, slow: false });
      const list = [1, 2, 3, 4, 5].map(t);
      IQ.stats.today = () => ({ deck_id: 1, scientific_names: false, answered: 140, right: 97,
        new: list, new_count: 10, easy: list, easy_count: 30, hard: list, hard_count: 25,
        pairs: [{ a: t(8), b: t(9), count: 12, today: true }, { a: t(6), b: t(7), count: 3, today: false }] });
    }""")
    page.evaluate("location.hash = '#/quiz/1'")
    page.wait_for_selector(".done .pair-tip", timeout=20000)
    page.screenshot(path="/tmp/today-busy-360x740.png")
    assert page.locator(".pair-tip").count() == 1
    assert page.locator(".today-lists .chip").count() == 6
    assert "+8 more" in page.inner_text(".today-lists")
    assert page.evaluate("document.documentElement.scrollHeight - innerHeight") <= 0
    assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
