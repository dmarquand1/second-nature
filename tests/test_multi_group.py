"""A deck made from more than one group (0.9.11), e.g. geometrid and noctuid moths in one deck.

The groups go to iNaturalist together (taxon_id=a,b), so their species are ranked together by
how often they're observed. In the fake iNaturalist, Turdus has 5 species and Erithacus 2.
"""
from fastapi.testclient import TestClient

from app import jobs
from app.main import app
from tests.conftest import GENUS, OTHER_GENUS
from tests.test_web import _fake_inat, PNG  # noqa
from tests.test_ui import page, server, fresh_player  # noqa: F401


def test_deck_from_two_groups(fake):
    with TestClient(app) as c:
        one = c.post("/api/decks", json={"name": "Thrushes", "source_type": "taxon", "taxon_id": GENUS}).json()
        both = c.post("/api/decks", json={"name": "Thrushes and robins", "source_type": "taxon",
                                          "taxon_id": GENUS, "taxon_ids": [GENUS, OTHER_GENUS],
                                          "taxon_name": "Thrushes and Robins"}).json()
        assert jobs.wait_idle(10)
        assert c.get(f"/api/decks/{one['id']}").json()["num_cards"] == 5
        d = c.get(f"/api/decks/{both['id']}").json()
        assert d["num_cards"] == 7
        assert {"Turdus merula", "Erithacus rubecula"} <= {x["name"] for x in d["cards"]}
        assert d["source_params"]["taxon_ids"] == [GENUS, OTHER_GENUS]
        calls = [kw["taxon_id"] for name, kw in fake.calls if name == "species_counts"]
        assert f"{GENUS},{OTHER_GENUS}" in calls                     # asked for together
        bad = c.post("/api/decks", json={"name": "X", "source_type": "taxon", "taxon_ids": []})
        assert bad.status_code == 400


def test_website_new_deck_with_two_groups(page):
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.check("input[name=source_type][value=taxon]")
    for q in ("Turdus", "Erithacus"):
        page.fill("#taxon-q", q)
        page.click("#taxon-results li >> nth=0")
    picked = page.inner_text("#taxon-picked")
    assert "Thrushes" in picked and "Robins" in picked
    assert page.input_value("input[name=name]") == "Thrushes and Robins"   # named after both
    page.click("#taxon-picked [data-drop='1']")                            # take one out again...
    assert "Robins" not in page.inner_text("#taxon-picked")
    assert page.input_value("input[name=name]") == "Thrushes"
    page.fill("#taxon-q", "Erithacus")                                     # ...and put it back
    page.click("#taxon-results li >> nth=0")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_function("IQ.store.all('cards').length === 7", timeout=20000)
    page.goto(page.base + "/play/#/")
    page.wait_for_selector(".card.deck")
    assert "Thrushes and Robins" in page.inner_text("#deck-list")
