"""Shared deck links (0.10.0), the parts the local app's server does.

A shared deck arrives as a list of iNaturalist ids; the preview asks for a few species by id,
and the new deck remembers which link it came from (so opening the link again says
"You already have it"). The link itself and the word filter are tested in web/tests.html.
"""
from fastapi.testclient import TestClient

from app import jobs
from app.main import app


def test_preview_species_by_id(fake):
    with TestClient(app) as c:
        r = c.get("/api/taxa?ids=1,2,999999")
        assert r.status_code == 200
        names = {t["name"] for t in r.json()}
        assert {"Turdus merula", "Turdus philomelos"} <= names
        assert c.get("/api/taxa?ids=").json() == []
        assert c.get("/api/taxa?ids=abc").status_code == 422


def test_add_a_shared_deck(fake):
    with TestClient(app) as c:
        r = c.post("/api/decks", json={"name": "Shared thrushes", "source_type": "list", "species": ["1", "2", "4"],
                                       "shared": "sabc-5", "num_choices": 5, "new_order": "random"})
        assert r.status_code == 200, r.text
        jobs.wait_idle(10)
        d = c.get(f"/api/decks/{r.json()['id']}").json()
        assert d["num_cards"] == 3 and d["num_choices"] == 5 and d["new_order"] == "random"
        assert d["source_params"]["shared"] == "sabc-5"
