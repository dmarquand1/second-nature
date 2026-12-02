"""Meet a new species before its first question (v0.6.0)."""
from fastapi.testclient import TestClient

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
