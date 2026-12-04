"""Meet a new species before its first question (v0.6.0); the answer straight after it
is a warm-up that doesn't count (v0.6.1)."""
from fastapi.testclient import TestClient

import time

from app import config
from app.db import get_conn
from app.main import app
from app.taxa import short_summary
from tests.conftest import make_deck


def test_new_species_come_with_a_meet_card(fake):
    d = make_deck()
    with TestClient(app) as c:
        q = c.get(f"/api/decks/{d['id']}/next").json()
    assert q["is_new"] and q["intro"]
    i = q["intro"]
    assert i["taxon"]["url"].startswith("https://www.inaturalist.org/taxa/")
    assert "is a bird" in (i["taxon"]["summary"] or "") and "<" not in i["taxon"]["summary"]
    assert i["photos"] and q["photos"][0]["url"] not in [p["url"] for p in i["photos"]]   # not the quiz photo
    assert all(p["attribution"] for p in i["photos"])
    looks = i["lookalikes"]
    assert looks and all(x["id"] != i["taxon"]["id"] and x["photo_url"] and x["attribution"] for x in looks)


def test_meet_card_can_be_turned_off(fake):
    d = make_deck(introduce_new=False)
    with TestClient(app) as c:
        assert c.get(f"/api/decks/{d['id']}/next").json()["intro"] is None
        c.patch(f"/api/decks/{d['id']}", json={"introduce_new": True})
        assert c.get(f"/api/decks/{d['id']}/next").json()["intro"]


def test_seen_species_have_no_meet_card(fake):
    d = make_deck(species=("Turdus merula",))
    with TestClient(app) as c:
        q = c.get(f"/api/decks/{d['id']}/next").json()
        c.post(f"/api/questions/{q['question_id']}/answer", json={"taxon_id": 0})   # wrong: back in a minute
        q2 = c.get(f"/api/decks/{d['id']}/next?practice=true").json()
    assert q2["intro"] is None


def test_short_summary():
    assert short_summary("<p>The <b>Blackbird</b> (<i>Turdus merula</i>) is a thrush.[2]</p><p>Males are black.</p>") \
        == "The Blackbird (Turdus merula) is a thrush. Males are black."
    long = "A sentence here. " * 60
    out = short_summary(long)
    assert len(out) <= 450 and out.endswith(".")
    assert short_summary(None) is None


def test_right_first_answer_counts(fake):
    """0.9.9: a right first answer to a new species counts like any other; then you meet it."""
    d = make_deck(species=("Turdus merula", "Song Thrush", "Redwing", "Fieldfare"))
    with TestClient(app) as c:
        q = c.get(f"/api/decks/{d['id']}/next").json()
        assert q["intro"]
        with get_conn() as conn:
            card_id = conn.execute("SELECT card_id FROM questions WHERE id = ?", (q["question_id"],)).fetchone()[0]
            tid = conn.execute("SELECT taxon_id FROM cards WHERE id = ?", (card_id,)).fetchone()[0]
        r = c.post(f"/api/questions/{q['question_id']}/answer", json={"taxon_id": tid}).json()
        assert r["correct"] and not r.get("warmup") and r["meet"] and r["rating"] in (2, 3, 4)
        assert c.post(f"/api/questions/{q['question_id']}/rate", json={"rating": 2}).status_code == 200
        again = c.post(f"/api/questions/{q['question_id']}/answer", json={"taxon_id": tid}).json()
        assert again["rating"] == 2 and again["meet"]                        # answering twice changes nothing
        with get_conn() as conn:
            card = conn.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
            assert card["state"] != 0 and card["met_at"]                     # scheduled, and met
            assert conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 1   # in the stats


def test_wrong_first_answer_does_not_count(fake):
    d = make_deck(species=("Turdus merula", "Song Thrush", "Redwing", "Fieldfare"))
    with TestClient(app) as c:
        q = c.get(f"/api/decks/{d['id']}/next").json()
        assert q["intro"]
        with get_conn() as conn:
            card_id = conn.execute("SELECT card_id FROM questions WHERE id = ?", (q["question_id"],)).fetchone()[0]
            tid = conn.execute("SELECT taxon_id FROM cards WHERE id = ?", (card_id,)).fetchone()[0]
        wrong = next(ch["id"] for ch in q["choices"] if ch["id"] != tid)
        r = c.post(f"/api/questions/{q['question_id']}/answer", json={"taxon_id": wrong}).json()
        assert not r["correct"] and r["warmup"] and r["meet"] and r["rating"] is None
        again = c.post(f"/api/questions/{q['question_id']}/answer", json={"taxon_id": tid}).json()
        assert again["warmup"] and not again["correct"]                      # can't be answered again
        assert c.post(f"/api/questions/{q['question_id']}/rate", json={"rating": 4}).status_code == 400
        with get_conn() as conn:
            card = conn.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
            assert card["state"] == 0 and card["met_at"]                     # FSRS untouched, but met
            assert conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 0   # not in stats
        deck = c.get(f"/api/decks/{d['id']}").json()
        assert deck["queue"]["new_today"] == 1                               # it used up a new slot
        assert deck["queue"]["new_total"] == 3                               # and isn't "new" any more
        # A few minutes later it comes back for real: no meet card, and that answer counts.
        with get_conn() as conn:
            conn.execute("UPDATE cards SET met_at = ? WHERE id = ?", (time.time() - config.MET_AGAIN_SECONDS - 1, card_id))
            conn.execute("UPDATE decks SET new_per_day = 1 WHERE id = ?", (d["id"],))   # so it's the only one
        q2 = c.get(f"/api/decks/{d['id']}/next").json()
        with get_conn() as conn:
            assert conn.execute("SELECT card_id FROM questions WHERE id = ?", (q2["question_id"],)).fetchone()[0] == card_id
        assert q2["intro"] is None and not q2["is_new"]
        r2 = c.post(f"/api/questions/{q2['question_id']}/answer", json={"taxon_id": tid}).json()
        assert not r2.get("warmup") and r2["rating"] in (3, 4)
        with get_conn() as conn:
            assert conn.execute("SELECT state FROM cards WHERE id = ?", (card_id,)).fetchone()[0] != 0


def test_quizzed_after_a_few_new_species(fake):
    """At most MAX_NEW_IN_PROGRESS species are met before you're quizzed on them (0.6.5),
    instead of meeting a whole day's worth of new species in a row."""
    d = make_deck(species=("Turdus merula", "Song Thrush", "Redwing", "Fieldfare", "Mistle Thrush",
                           "Erithacus rubecula", "Turdus torquatus"))
    seen = []
    with TestClient(app) as c:
        for _ in range(8):
            q = c.get(f"/api/decks/{d['id']}/next").json()
            with get_conn() as conn:
                card_id = conn.execute("SELECT card_id FROM questions WHERE id = ?", (q["question_id"],)).fetchone()[0]
                tid = conn.execute("SELECT taxon_id FROM cards WHERE id = ?", (card_id,)).fetchone()[0]
            seen.append(("meet" if q["intro"] else "quiz", card_id))
            # A wrong first answer, so the species is met but not yet learned (since 0.9.9 a right
            # one counts as normal, and Good takes a new species straight to a few days away).
            pick = next(ch["id"] for ch in q["choices"] if ch["id"] != tid) if q["intro"] else tid
            r = c.post(f"/api/questions/{q['question_id']}/answer", json={"taxon_id": pick}).json()
            if not r.get("warmup"):
                c.post(f"/api/questions/{q['question_id']}/rate", json={"rating": r["rating"]})
    kinds = [k for k, _ in seen]
    assert kinds[:4] == ["meet", "meet", "meet", "quiz"], seen
    assert kinds[3:6].count("meet") <= 1, seen               # quizzed on the three met
    met = [cid for k, cid in seen if k == "meet"]
    assert len(met) == len(set(met))                          # each met once
