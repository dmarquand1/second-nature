"""Live checks against the REAL iNaturalist API (internet needed, ~15 seconds).

Skipped in normal test runs. Run them on purpose with:
    pytest -m live
They make about 12 requests (1 per second), so please don't run them in a loop.
They check that iNaturalist still answers the way the app expects.
"""
import pytest

from app import config, db, images, inat_client, quiz
from app.inat_client import InatClient
from app.taxa import ensure_details_many

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def live(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    tmp = tmp_path_factory.mktemp("live")
    mp.setattr(config, "DB_PATH", tmp / "live.db")
    mp.setattr(config, "IMAGE_CACHE_DIR", tmp / "images")
    db.init_db()
    client = InatClient()
    inat_client.set_client(client)
    yield client
    inat_client.set_client(None)
    mp.undo()


@pytest.fixture(scope="module")
def blackbird(live):
    results = live.search_taxa("Turdus merula", rank="species")
    match = [t for t in results if t["name"] == "Turdus merula"]
    assert match, "iNat search no longer finds Turdus merula"
    return match[0]


def test_search_finds_species_with_common_name(blackbird):
    assert blackbird["rank"] == "species"
    assert blackbird.get("preferred_common_name")


def test_batched_taxonomy_gives_genus_family_order(live, blackbird):
    song_thrush = live.search_taxa("Turdus philomelos", rank="species")[0]
    assert ensure_details_many([blackbird["id"], song_thrush["id"]]) == 2
    with db.get_conn() as conn:
        rows = conn.execute("SELECT * FROM taxa WHERE id IN (?, ?)", (blackbird["id"], song_thrush["id"])).fetchall()
    for r in rows:
        assert r["genus_id"] and r["family_id"] and r["order_id"]
    assert rows[0]["genus_id"] == rows[1]["genus_id"]   # both Turdus


def test_observations_have_photos_location_and_licence(live, blackbird):
    obs = live.observations(blackbird["id"], per_page=10)
    assert obs
    o = obs[0]
    assert o["photos"] and o["photos"][0]["url"]
    assert "attribution" in o["photos"][0] and "license_code" in o["photos"][0]
    assert o.get("location") and o.get("observed_on")
    assert images.allowed(o["photos"][0]["url"].replace("square", "medium"))
    # Annotations (e.g. "Alive or Dead") come with each observation, so dead ones can be hidden.
    assert all(isinstance(x.get("annotations"), list) for x in obs)
    # Favourites come with each observation, for the "Which photos" deck setting.
    assert all("faves_count" in x for x in obs)


def test_batched_observations_cover_several_species(live, blackbird):
    robin = live.search_taxa("Erithacus rubecula", rank="species")[0]
    filled = quiz.fill_pools_batched([blackbird["id"], robin["id"]], None)
    assert filled >= 1


def test_similar_species_and_counts(live, blackbird):
    assert live.similar_species(blackbird["id"])
    uk = [p for p in live.autocomplete_places("United Kingdom") if "United Kingdom" in (p.get("display_name") or "")]
    assert uk
    from app.taxa import ensure_details
    genus_id = ensure_details(blackbird["id"])["genus_id"]
    counts = live.species_counts(taxon_id=genus_id, place_id=uk[0]["id"], per_page=10)
    assert any(c["taxon"]["id"] == blackbird["id"] for c in counts)


def test_photo_downloads_into_cache(live, blackbird):
    url = live.observations(blackbird["id"], per_page=10)[0]["photos"][0]["url"].replace("square", "medium")
    path, ctype = images.get_image(url)
    assert path.exists() and path.stat().st_size > 1000 and ctype.startswith("image/")


def test_introduced_species_can_be_left_out(live):
    """Rose-ringed Parakeets are well recorded in the UK but introduced there (0.6.2)."""
    parakeet = [t for t in live.search_taxa("Psittacula krameri", rank="species") if t["name"] == "Psittacula krameri"]
    uk = [p for p in live.autocomplete_places("United Kingdom") if "United Kingdom" in (p.get("display_name") or "")]
    assert parakeet and uk
    pid, place = parakeet[0]["id"], uk[0]["id"]
    assert live.species_counts(taxon_id=pid, place_id=place, per_page=5), "no parakeet records in the UK?"
    assert not live.species_counts(taxon_id=pid, place_id=place, per_page=5, skip_introduced=True)


def test_every_gallery_deck_exists(live):
    """Every ready-made deck's group and place can be found by name (0.8.0). About 40 requests."""
    import json
    from pathlib import Path
    gallery = json.loads((Path(__file__).parent.parent / "static" / "gallery.json").read_text(encoding="utf-8"))
    missing = []
    for g in (g for s in gallery["sections"] for g in s["decks"]):
        if not any(t["name"].lower() == g["taxon"].lower() for t in live.autocomplete_taxa(g["taxon"])):
            missing.append(f"{g['id']}: group {g['taxon']}")
        if g.get("place"):
            names = [(p.get("display_name") or p.get("name") or "").lower() for p in live.autocomplete_places(g["place"])]
            want = g["place"].lower()
            if not any(n == want or n.split(",")[0].strip() == want for n in names):
                missing.append(f"{g['id']}: place {g['place']} (found {names[:3]})")
    assert not missing, missing


def test_red_list_status_comes_through(live):
    """iNaturalist still gives the worldwide IUCN Red List status (0.9.0): the Tiger is
    Endangered, the Blackbird Least Concern."""
    from app.taxa import red_list
    found = {}
    for name in ("Panthera tigris", "Turdus merula"):
        t = [t for t in live.search_taxa(name, rank="species") if t["name"] == name]
        assert t, name
        found[name] = red_list(live.taxa_by_ids([t[0]["id"]])[0])
    assert found["Panthera tigris"] and found["Panthera tigris"]["code"] == "EN" and found["Panthera tigris"]["threatened"]
    assert found["Turdus merula"] and found["Turdus merula"]["code"] == "LC"


def test_typed_answers_name_search_and_ladder(live, blackbird):
    """Typed answers (0.12.0): the species search finds common and scientific names (species only),
    and a wrong guess from the same family (White's Thrush, Zoothera) fills in the ranks down to it."""
    found = quiz.search_species("blackbird")
    assert any(t["name"] == "Turdus merula" for t in found), found
    assert all(t["id"] for t in found)
    assert any(t["name"] == "Turdus merula" for t in quiz.search_species("turdus mer", sci=True))
    whites = next(t for t in quiz.search_species("zoothera dauma") if t["name"] == "Zoothera dauma")
    rows = {r["rank"]: r for r in quiz.ladder(blackbird["id"], whites["id"])}
    assert [r for r in config.LADDER_RANKS if r in rows] == list(config.LADDER_RANKS)   # all six ranks
    assert rows["kingdom"]["name"] == "Animalia" and rows["class"]["name"] == "Aves"
    assert rows["family"]["known"] and rows["family"]["name"] == "Turdidae"
    assert not rows["genus"]["known"] and "name" not in rows["genus"]
