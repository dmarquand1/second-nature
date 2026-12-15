"""Typed answers (0.12.0): type the species' name instead of picking from multiple choice.

A wrong guess shows the ranks it shares with the right answer (the "ladder"), you get
config.TYPED_GUESSES goes, only the first guess counts for spaced repetition, and every
wrong guess counts as a mix-up.
"""
import json

from fastapi.testclient import TestClient

from app import config, quiz, stats
from app.db import get_conn
from app.distractors import _your_confusions
from app.main import app
from tests.conftest import make_deck

BLACKBIRD, SONG, MISTLE, REDWING, FIELDFARE, ROBIN, NIGHTINGALE = range(1, 8)


def _typed_deck(**kw):
    d = make_deck(species=("Turdus merula", "Song Thrush", "Redwing", "Fieldfare"), answer_mode="typed", **kw)
    with get_conn() as conn:
        conn.execute("UPDATE decks SET introduce_new = 0 WHERE id = ?", (d["id"],))
    return d


def _answer_of(qid):
    with get_conn() as conn:
        return conn.execute("SELECT c.taxon_id FROM questions q JOIN cards c ON c.id = q.card_id WHERE q.id = ?",
                            (qid,)).fetchone()[0]


def test_default_is_multiple_choice_and_setting_can_be_switched(fake):
    d = make_deck(species=("Turdus merula", "Song Thrush", "Redwing", "Fieldfare"))
    assert d["answer_mode"] == "choices"
    q = quiz.next_question(d["id"], practice=True)
    assert q["answer_mode"] == "choices" and len(q["choices"]) == 4
    with TestClient(app) as c:
        assert c.patch(f"/api/decks/{d['id']}", json={"answer_mode": "typed"}).json()["answer_mode"] == "typed"
        q = c.get(f"/api/decks/{d['id']}/next?practice=true").json()
        assert q["answer_mode"] == "typed" and q["choices"] == [] and q["guesses"] == config.TYPED_GUESSES
        assert c.patch(f"/api/decks/{d['id']}", json={"answer_mode": "nonsense"}).status_code == 422
        assert c.patch(f"/api/decks/{d['id']}", json={"answer_mode": "choices"}).json()["answer_mode"] == "choices"


def test_species_search_matches_common_or_scientific_names(fake):
    names = lambda res: [t["name"] for t in res]
    assert "Turdus merula" in names(quiz.search_species("blackbird"))
    assert "Turdus merula" in names(quiz.search_species("turdus mer"))
    assert quiz.search_species("t") == []                               # too short
    assert all(t["name"] != "Turdus" for t in quiz.search_species("turdus"))   # species only, not the genus
    # Scientific names only: a common name doesn't match, and no common names are shown.
    assert quiz.search_species("blackbird", sci=True) == []
    sci = quiz.search_species("turdus mer", sci=True)
    assert names(sci) == ["Turdus merula"] and sci[0]["common_name"] is None


def test_species_search_uses_saved_species_when_inaturalist_is_down(fake):
    make_deck(species=("Turdus merula", "Song Thrush"))
    fake.offline = True
    assert [t["name"] for t in quiz.search_species("song")] == ["Turdus philomelos"]


def test_right_first_guess_counts_as_good(fake):
    d = _typed_deck()
    q = quiz.next_question(d["id"])
    right = _answer_of(q["question_id"])
    r = quiz.guess_question(q["question_id"], right, response_ms=20000)   # slow: typing takes time
    assert r["final"] and r["right"] and r["correct"]
    assert r["rating"] == 3                                                # Good, not Hard
    assert all(row["known"] for row in r["ladder"])


def test_wrong_guess_fills_in_the_ranks_it_got_right(fake):
    d = _typed_deck()
    q = quiz.next_question(d["id"])
    right = _answer_of(q["question_id"])
    thrush = next(t for t in (SONG, MISTLE, REDWING) if t != right)       # same genus
    r = quiz.guess_question(q["question_id"], thrush)
    assert not r["final"] and r["guesses_left"] == config.TYPED_GUESSES - 1
    assert "answer" not in r                                               # still hidden
    ranks = {row["rank"]: row for row in r["ladder"]}
    assert ranks["order"]["known"] and ranks["order"]["name"] == "Passeriformes"
    assert ranks["genus"]["known"] and ranks["genus"]["name"] == "Turdus"
    assert not ranks["species"]["known"] and "name" not in ranks["species"]

    # A robin only shares the family (and order).
    r = quiz.guess_question(q["question_id"], ROBIN)
    ranks = {row["rank"]: row for row in r["ladder"]}
    assert ranks["family"]["known"] and not ranks["genus"]["known"] and "name" not in ranks["genus"]

    # Third go, right: the answer is shown, but only the first guess counted (Again).
    r = quiz.guess_question(q["question_id"], right)
    assert r["final"] and r["right"] and not r["correct"] and r["rating"] == 1
    assert r["answer"]["id"] == right and r["chosen"]["id"] == thrush
    assert [g["id"] for g in r["guesses"]] == [thrush, ROBIN, right]
    assert r["compare"]["right"]["id"] == right and r["compare"]["pick"]["id"] == thrush

    # Asking again just shows the result again; nothing more is recorded.
    again = quiz.guess_question(q["question_id"], BLACKBIRD)
    assert again["final"] and [g["id"] for g in again["guesses"]] == [thrush, ROBIN, right]
    with get_conn() as conn:
        rev = conn.execute("SELECT * FROM reviews WHERE question_id = ?", (q["question_id"],)).fetchall()
    assert len(rev) == 1 and rev[0]["chosen_taxon_id"] == thrush and json.loads(rev[0]["more_picks"]) == [ROBIN]


def test_out_of_goes_or_giving_up_reveals_everything(fake):
    d = _typed_deck()
    q = quiz.next_question(d["id"])
    right = _answer_of(q["question_id"])
    for i in range(config.TYPED_GUESSES):
        r = quiz.guess_question(q["question_id"], NIGHTINGALE if i % 2 else ROBIN)
    assert r["final"] and not r["right"] and r["guesses_left"] == 0 and r["answer"]["id"] == right
    assert all("name" in row for row in r["ladder"])                       # the whole ladder, named

    q2 = quiz.next_question(d["id"])
    r = quiz.guess_question(q2["question_id"], None)                       # give up straight away
    assert r["final"] and not r["correct"] and r["rating"] == 1 and r["chosen"] is None and r["compare"] is None
    with get_conn() as conn:
        assert conn.execute("SELECT chosen_taxon_id FROM reviews WHERE question_id = ?",
                            (q2["question_id"],)).fetchone()[0] is None


def test_every_wrong_guess_counts_as_a_mix_up(fake):
    d = _typed_deck()
    q = quiz.next_question(d["id"])
    right = _answer_of(q["question_id"])
    quiz.guess_question(q["question_id"], ROBIN)
    quiz.guess_question(q["question_id"], NIGHTINGALE)
    quiz.guess_question(q["question_id"], None)
    pairs = {(c["answer"]["id"], c["chosen"]["id"]): c["count"] for c in stats.overview(d["id"])["confusions"]}
    assert pairs == {(right, ROBIN): 1, (right, NIGHTINGALE): 1}
    assert {r["id"] for r in _your_confusions(right)} == {ROBIN, NIGHTINGALE}
    assert {r["id"] for r in _your_confusions(NIGHTINGALE)} == {right}
    # Mixed up twice: the "how you did today" card names the pair.
    q = quiz.next_question(d["id"], practice=True)
    with get_conn() as conn:
        conn.execute("UPDATE questions SET card_id = (SELECT id FROM cards WHERE deck_id = ? AND taxon_id = ?) "
                     "WHERE id = ?", (d["id"], right, q["question_id"]))
    quiz.guess_question(q["question_id"], NIGHTINGALE)
    today = stats.today_summary(d["id"])
    assert any({p["a"]["id"], p["b"]["id"]} == {right, NIGHTINGALE} for p in today["pairs"])


def test_new_species_wrong_first_guess_doesnt_count(fake):
    d = make_deck(species=("Turdus merula", "Song Thrush", "Redwing", "Fieldfare"), answer_mode="typed")
    q = quiz.next_question(d["id"])
    assert q["intro"] is not None
    right = _answer_of(q["question_id"])
    quiz.guess_question(q["question_id"], ROBIN)
    r = quiz.guess_question(q["question_id"], right)
    assert r["final"] and r["warmup"] and r["meet"] and r["right"]
    with get_conn() as conn:
        assert conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 0


def test_guess_route(fake):
    d = _typed_deck()
    with TestClient(app) as c:
        q = c.get(f"/api/decks/{d['id']}/next").json()
        r = c.post(f"/api/questions/{q['question_id']}/guess", json={"taxon_id": ROBIN, "response_ms": 5000}).json()
        assert r["final"] is False and r["guess"]["id"] == ROBIN
        r = c.post(f"/api/questions/{q['question_id']}/guess", json={}).json()           # give up
        assert r["final"] is True and r["answer"]["id"] == _answer_of(q["question_id"])
        res = c.get("/api/search/species?q=robin").json()
        assert res and res[0]["id"] == ROBIN
        assert c.get("/api/search/species?q=robin&sci=true").json() == []



# ---- in the browser (skipped without Playwright) ------------------------------------
from tests.test_ui import page, server  # noqa: E402,F401  (fixtures)
from tests.test_share_and_daily import _offline_inat  # noqa: E402

SHOTS = None   # set to a folder to save screenshots while checking the layout by hand


def _shot(page, name):
    if SHOTS:
        page.wait_for_timeout(400)
        page.screenshot(path=f"{SHOTS}/{name}.png")


def _play_typed(page, phone=False):
    """Guess wrong (the ladder fills in), then give up (the answer and the whole ladder show)."""
    if phone:
        page.set_viewport_size({"width": 390, "height": 760})
    page.wait_for_selector("#guess-in", timeout=20000)
    _shot(page, "1-question")
    page.fill("#guess-in", "robin")
    page.wait_for_selector("#suggest li[data-i]")
    assert "European Robin" in page.inner_text("#suggest")
    _shot(page, "2-list")
    page.keyboard.press("Enter")
    page.wait_for_selector("#ladder:not(.hidden)")
    assert "Family" in page.inner_text("#ladder") and "Turdidae" in page.inner_text("#ladder")
    assert "European Robin" in page.inner_text("#guess-note")
    assert "2 guesses left" in page.inner_text("#goes-left")
    _shot(page, "3-wrong-guess")
    page.click("#give-up")
    page.wait_for_selector("#reveal .reveal")
    assert "Turdus" in page.inner_text("#ladder")                        # the genus, revealed
    assert page.is_hidden("#guess-in")
    _shot(page, "4-answer")
    page.keyboard.press("Enter")                                         # Again, next question
    page.wait_for_function("document.querySelector('#guess-in') && !document.querySelector('#reveal .reveal')")


def test_local_app_typed_quiz(page):
    d = make_deck(species=("Turdus merula", "Song Thrush", "Redwing", "Fieldfare"), answer_mode="typed")
    with get_conn() as conn:
        conn.execute("UPDATE decks SET introduce_new = 0 WHERE id = ?", (d["id"],))
    page.goto(page.base + f"/#/quiz/{d['id']}")
    _play_typed(page)
    with get_conn() as conn:
        assert conn.execute("SELECT COUNT(*) FROM reviews WHERE rating = 1").fetchone()[0] == 1


def test_website_typed_quiz_and_setting(page):
    _offline_inat(page)
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Typed thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing\nFieldfare")
    page.click("#more-options summary")
    page.uncheck("input[name=introduce_new]")
    page.select_option("select[name=answer_mode]", "typed")
    assert "type the name" in page.inner_text("#options-summary")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_function("IQ.store.all('cards').length === 4", timeout=15000)
    assert page.evaluate("IQ.store.all('decks')[0].answer_mode") == "typed"
    page.goto(page.base + "/play/#/quiz/1")
    _play_typed(page, phone=True)          # the website, phone sized
    assert page.evaluate("IQ.store.all('reviews').length") == 1
    assert page.evaluate("IQ.util.wrongPicks(IQ.store.all('reviews')[0])") == [6]      # the robin
    # Back to multiple choice on the edit page.
    page.goto(page.base + "/play/#/deck/1/edit")
    page.select_option("#e-mode", "choices")
    page.click("#save")
    page.wait_for_function("IQ.store.all('decks')[0].answer_mode === 'choices'")
