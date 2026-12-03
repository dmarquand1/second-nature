"""IUCN Red List status (version 0.9.0).

Each species carries its worldwide IUCN Red List status (from iNaturalist's
conservation_statuses). National lists are left out. Species threatened with extinction
(Vulnerable, Endangered, Critically Endangered) get a banner that can't be missed on the
"meet a new species" card and on the answer, and a badge in the deck's species list. The
status is never shown on the question itself, where it could give the answer away.

In the fake iNaturalist (tests/conftest.py) the Song Thrush is made "Endangered" and the
Blackbird "Least Concern" (with a national "Endangered" that must be ignored).
"""
from fastapi.testclient import TestClient

from app import db
from app.main import app
from app.taxa import ensure_details_many, red_list
from tests.conftest import make_deck
from tests.test_ui import no_meet_cards, page, server, fresh_player  # noqa: F401  (fixtures)


def test_only_the_worldwide_iucn_status_counts():
    national = {"authority": "Some National List", "iucn": 50, "place": {"id": 6857}}
    assert red_list({"name": "X", "conservation_statuses": [national]}) is None
    rl = red_list({"name": "X", "conservation_statuses": [
        national, {"authority": "IUCN Red List", "iucn": 40, "place": None, "url": "https://www.iucnredlist.org/species/9/9"}]})
    assert rl == {"code": "EN", "label": "Endangered", "threatened": True, "url": "https://www.iucnredlist.org/species/9/9"}
    # No number, just the status code; no link: a Red List search instead.
    rl = red_list({"name": "Panthera tigris", "conservation_statuses": [{"authority": "IUCN Red List", "status": "VU"}]})
    assert rl["code"] == "VU" and rl["threatened"] and "iucnredlist.org/search?query=Panthera" in rl["url"]
    for n, threatened in ((10, False), (20, False), (30, True), (50, True), (60, False), (70, False)):
        assert red_list({"conservation_statuses": [{"authority": "IUCN Red List", "iucn": n}]})["threatened"] is threatened
    assert red_list({}) is None


def test_status_in_deck_list_meet_card_and_answer(fake):
    d = make_deck()                               # Blackbird, Song Thrush, Redwing; meet cards on
    ensure_details_many([c["taxon_id"] for c in d["cards"]])
    client = TestClient(app)
    cards = {c["name"]: c["red_list"] for c in client.get(f"/api/decks/{d['id']}").json()["cards"]}
    assert cards["Turdus philomelos"]["code"] == "EN" and cards["Turdus philomelos"]["threatened"]
    assert cards["Turdus merula"]["code"] == "LC"           # not the national "Endangered"
    assert cards["Turdus iliacus"] is None

    seen = {}
    for _ in range(6):
        q = client.get(f"/api/decks/{d['id']}/next").json()
        if q.get("done"):
            break
        assert "red_list" not in str(q.get("choices"))       # never on the question itself
        if q.get("intro"):
            seen[q["intro"]["taxon"]["name"]] = q["intro"]["taxon"]["red_list"]
        r = client.post(f"/api/questions/{q['question_id']}/answer", json={"taxon_id": q["choices"][0]["id"]}).json()
        seen.setdefault(r["answer"]["name"], r["answer"]["red_list"])
        if not r.get("warmup"):
            client.post(f"/api/questions/{q['question_id']}/rate", json={"rating": r["rating"]})
    assert seen.get("Turdus philomelos", {}).get("code") == "EN"


def test_species_saved_before_090_are_looked_up_again(fake):
    """The upgrade (migration 13) marks every species to be looked up again, for its status."""
    d = make_deck(species=("Song Thrush",))
    tid = d["cards"][0]["taxon_id"]
    ensure_details_many([tid])
    with db.get_conn() as conn:                   # as if saved by 0.8.1, then upgraded
        conn.execute("UPDATE taxa SET red_list = NULL, details_fetched = 0")
    fake.calls.clear()
    assert ensure_details_many([tid]) == 1
    with db.get_conn() as conn:
        assert '"EN"' in conn.execute("SELECT red_list FROM taxa WHERE id = ?", (tid,)).fetchone()[0]


def _website(page):
    from tests.test_web import _fake_inat, PNG
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.route("https://img.test/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))


def test_website_threatened_banner_on_meet_card_and_answer(page):
    _website(page)
    page.goto(page.base + "/play/#/new")
    page.check("input[name=source_type][value=list]")
    page.fill("input[name=name]", "Thrushes")
    # Commonest first: the Song Thrush is met first.
    page.fill("textarea[name=species]", "Song Thrush\nRedwing\nFieldfare")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.goto(page.base + "/play/#/quiz/1")
    # 0.9.5: guess first (nothing on the question that gives it away), then meet it.
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)
    assert page.locator(".rl, .rl-banner").count() == 0           # nothing on the question
    page.keyboard.press("1")
    page.wait_for_selector(".reveal")
    assert "Threatened with extinction" in page.inner_text(".reveal .rl-banner")
    page.keyboard.press("Enter")                                  # "Meet the Song Thrush"
    page.wait_for_selector(".intro-card", timeout=5000)
    assert "Song Thrush" in page.inner_text(".intro-card h2")
    assert page.locator(".intro-card h2 .rl-EN").count() == 1
    banner = page.inner_text(".intro-card .rl-banner")
    assert "Threatened with extinction" in banner and "Endangered" in banner and "IUCN Red List" in banner
    assert page.get_attribute(".intro-card .rl-banner a", "href").startswith("https://www.iucnredlist.org/")
    page.goto(page.base + "/play/#/deck/1")
    page.wait_for_selector(".card.sp .rl-EN", timeout=5000)      # badge in the species list
    assert page.locator(".card.sp .rl").count() == 1             # only threatened species get one there


def test_website_looks_up_status_for_species_saved_before_090(page):
    _website(page)
    page.goto(page.base + "/play/#/new")
    page.check("input[name=source_type][value=list]")
    page.fill("input[name=name]", "Thrushes")
    page.fill("textarea[name=species]", "Song Thrush\nRedwing")
    no_meet_cards(page)
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_function("IQ.store.all('taxa').some((t) => t.red_list)", timeout=20000)
    # As if saved by 0.8.1: no status on the species, and cached iNaturalist answers without it.
    code = page.evaluate("""async () => {
        for (const t of IQ.store.all('taxa')) { const r = { ...t }; delete r.red_list; await IQ.store.put('taxa', r); }
        const id = IQ.store.all('taxa').find((t) => t.name === 'Turdus philomelos').id;
        await IQ.store.cachePut(IQ.inat.cacheKey('/taxa/' + id, {}),
            { total_results: 1, results: [{ id, name: 'Turdus philomelos', rank: 'species', ancestor_ids: [7251, 12705, 12716, id] }] });
        await IQ.taxa.ensureDetails(id);
        return IQ.store.get('taxa', id).red_list.code;
    }""")
    assert code == "EN"
