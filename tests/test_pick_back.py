"""After a mix-up, your wrong pick comes back soon too (0.9.10).

If you pick species X but it was Y, and X is a species you've already learned in this deck,
X's next review is brought forward to within PICK_BACK_SECONDS. Its score (FSRS stability and
difficulty) is untouched, so it's judged on a real answer when it comes back. Species still
being learned, or not met yet, are left alone.
"""
import time

from fastapi.testclient import TestClient

from app import config
from app.db import get_conn
from app.main import app
from tests.conftest import make_deck
from tests.test_web import _fake_inat, PNG  # noqa
from tests.test_ui import page, server, fresh_player  # noqa: F401


def test_wrong_pick_comes_back_soon_with_its_score_unchanged(fake):
    d = make_deck(species=("Turdus merula", "Song Thrush", "Redwing", "Fieldfare"))
    far = time.time() + 30 * 86400
    with get_conn() as conn:
        conn.execute("UPDATE decks SET introduce_new = 0, answer_source = 'deck' WHERE id = ?", (d["id"],))
    with TestClient(app) as c:
        q = c.get(f"/api/decks/{d['id']}/next").json()
        with get_conn() as conn:
            right = conn.execute("SELECT taxon_id FROM cards WHERE id = (SELECT card_id FROM questions WHERE id = ?)",
                                 (q["question_id"],)).fetchone()[0]
            picks = [ch["id"] for ch in q["choices"] if ch["id"] != right]
            learned, unmet = picks[0], picks[1]
            # The first wrong choice is a species learned a while ago, due in a month.
            conn.execute("UPDATE cards SET state = 2, stability = 40, difficulty = 5, due = ?, last_review = ?, reps = 3 "
                         "WHERE deck_id = ? AND taxon_id = ?", (far, time.time() - 10 * 86400, d["id"], learned))
            before = dict(conn.execute("SELECT * FROM cards WHERE deck_id = ? AND taxon_id = ?", (d["id"], learned)).fetchone())
        r = c.post(f"/api/questions/{q['question_id']}/answer", json={"taxon_id": learned}).json()
        assert not r["correct"] and r["pick_back"] is True
        with get_conn() as conn:
            after = dict(conn.execute("SELECT * FROM cards WHERE deck_id = ? AND taxon_id = ?", (d["id"], learned)).fetchone())
        assert after["due"] <= time.time() + config.PICK_BACK_SECONDS + 1                   # back soon
        assert {k: after[k] for k in ("stability", "difficulty", "state", "reps", "lapses")} == \
               {k: before[k] for k in ("stability", "difficulty", "state", "reps", "lapses")}   # score untouched
        # Answering again doesn't do it twice; picking a species not learned yet changes nothing.
        again = c.post(f"/api/questions/{q['question_id']}/answer", json={"taxon_id": learned}).json()
        assert again["pick_back"] is False
        q2 = c.get(f"/api/decks/{d['id']}/next").json()
        with get_conn() as conn:
            right2 = conn.execute("SELECT taxon_id FROM cards WHERE id = (SELECT card_id FROM questions WHERE id = ?)",
                                  (q2["question_id"],)).fetchone()[0]
            other = next(ch["id"] for ch in q2["choices"] if ch["id"] not in (right2, learned))
            state_before = conn.execute("SELECT state, due FROM cards WHERE deck_id = ? AND taxon_id = ?", (d["id"], other)).fetchone()
        r2 = c.post(f"/api/questions/{q2['question_id']}/answer", json={"taxon_id": other}).json()
        assert r2["pick_back"] is False
        with get_conn() as conn:
            assert tuple(conn.execute("SELECT state, due FROM cards WHERE deck_id = ? AND taxon_id = ?",
                                      (d["id"], other)).fetchone()) == tuple(state_before)


def test_website_says_your_pick_comes_back(page):
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing\nFieldfare")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_function("IQ.store.all('cards').length >= 4", timeout=20000)
    # Every species already learned, due in a month (so no meet cards either).
    page.evaluate("""async () => { const far = Date.now() / 1000 + 30 * 86400;
        for (const c of IQ.store.all('cards')) await IQ.store.update('cards', c.id,
            { state: 2, stability: 40, difficulty: 5, due: far, last_review: Date.now() / 1000 - 864000, reps: 3 }); }""")
    page.goto(page.base + "/play/#/quiz/1")
    page.wait_for_selector("#practice-btn, .choice:not([disabled])", timeout=20000)
    if page.locator("#practice-btn").count():
        page.click("#practice-btn")
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)
    # A wrong answer that is in the deck (the other choices may come from outside it).
    key = str(page.evaluate("""() => {
        const shown = [...document.querySelectorAll('.choice')].map((b) => +b.dataset.id);
        const q = IQ.store.all('questions').filter((q) => !q.answered)
            .find((q) => JSON.stringify([...q.choices].sort()) === JSON.stringify([...shown].sort()));
        const right = IQ.store.get('cards', q.card_id).taxon_id;
        const inDeck = new Set(IQ.store.all('cards').filter((c) => c.deck_id === q.deck_id).map((c) => c.taxon_id));
        return shown.findIndex((id) => id !== right && inDeck.has(id)) + 1;
    }"""))
    assert key != "0"
    picked = int(page.get_attribute(f".choice >> nth={int(key) - 1}", "data-id"))
    page.keyboard.press(key)
    page.wait_for_selector(".reveal")
    assert "comes back soon too" in page.inner_text(".reveal .pick-back")
    due = page.evaluate(f"IQ.store.all('cards').find((c) => c.taxon_id === {picked}).due - Date.now() / 1000")
    assert due <= 601
