"""Finding worldwide daily challenge themes (0.10.2): tools/find_daily_themes.py.

The rules are tested here with made-up species; the script itself talks to iNaturalist, so
run it for real on your own computer (python tools/find_daily_themes.py).
"""
import json
from pathlib import Path

from tools.find_daily_themes import (ROOTS, find_extra_themes, find_themes, find_place, find_place_themes, judge, judge_place, level, pick,
                                     pick_places, sentence_case, title, to_file)

ROOT = Path(__file__).parent.parent


def _sp(i, count, genus, tribe=900, family=1000):
    return {"id": i, "count": count, "ancestor_ids": [1, family, tribe, genus, i]}


RANKS = {1: {"rank": "class", "name": "Aves"}, 1000: {"rank": "family", "name": "Felidae", "common_name": "cats"},
         900: {"rank": "subfamily", "name": "Felinae", "common_name": "small cats"},
         **{g: {"rank": "genus", "name": f"G{g}"} for g in range(10, 30)}}


def test_good_group_is_found():
    # 12 small cats in 3 genera, all well observed: a good challenge.
    species = [_sp(100 + k, 1000 - k, 10 + k % 3) for k in range(12)]
    found = judge(species, RANKS)
    assert [c["name"] for c in found if c["rank"] == "subfamily"] == ["Felinae"]
    assert found[0]["species"][0] == 100            # most observed first


def test_groups_without_a_common_name_are_left_out():
    species = [_sp(100 + k, 1000 - k, 10 + k % 3) for k in range(12)]
    ranks = {**RANKS, 900: {"rank": "subfamily", "name": "Felinae", "common_name": None}}
    assert not [c for c in judge(species, ranks) if c["rank"] == "subfamily"]
    assert [c for c in judge(species, ranks, require_common_name=False) if c["rank"] == "subfamily"]


def test_too_few_species_or_too_varied_is_left_out():
    big_cats = [_sp(100 + k, 5000, 10) for k in range(5)]                 # only 5 species
    assert judge(big_cats, RANKS) == []
    varied = [_sp(100 + k, 500, 10 + k) for k in range(12)]               # 12 genera: too easy
    assert judge(varied, RANKS) == []
    rare = [_sp(100 + k, 20, 10) for k in range(12)]                      # too few photos each
    assert judge(rare, RANKS) == []
    obscure = [_sp(100 + k, 150, 10 + k % 3) for k in range(12)]          # hardly anyone sees them (0.10.3)
    assert judge(obscure, RANKS) == []


def test_near_repeats_are_skipped_and_titles_read_well():
    a = {"taxon_id": 1, "species": list(range(10, 30)), "name": "A", "rank": "genus"}
    b = {"taxon_id": 2, "species": list(range(10, 25)), "name": "B", "rank": "genus"}     # mostly the same
    c = {"taxon_id": 3, "species": list(range(50, 62)), "name": "C", "rank": "genus"}
    for x, n in ((a, 9000), (b, 9500), (c, 500)):
        x.update(observations=n, common_name="x")
    # Best known first; b is inside a (a group inside a group), so only one of them.
    assert [x["taxon_id"] for x in pick([a, b, c], [])] == [2, 3]
    assert [x["taxon_id"] for x in pick([a, b, c], [], per_root=1)] == [2]
    c2 = {**c, "common_name": None, "observations": 9000}                  # no common name counts half
    d = {"taxon_id": 4, "species": list(range(70, 82)), "name": "D", "rank": "genus", "observations": 5000, "common_name": "d"}
    assert [x["taxon_id"] for x in pick([c2, d], [])] == [4, 3]
    assert title({"name": "Leopardus", "common_name": "neotropical spotted cats"}) == "Neotropical spotted cats"
    assert sentence_case("Mallards, Pintails, and Allies") == "Mallards, pintails and allies"
    assert sentence_case("Old World Fruit Bats") == "Old World fruit bats"
    assert title({"name": "Anaxyrus", "common_name": "North American Toads"}) == "North American toads"
    assert title({"name": "Phylloscopus", "common_name": "Leaf Warblers"}) == "Leaf warblers of the world"
    assert title({"name": "Setophaga", "common_name": "Setophaga Warblers"}) == "Setophaga warblers of the world"
    assert all(len(r) == 3 and r[2] >= 1 for r in ROOTS)
    assert title({"name": "Strix", "common_name": None}) == "Strix of the world"
    t = to_file([{**c, "icon": "🐱", "common_name": "small cats"}])["themes"][0]
    assert t == {"id": "t3", "taxon_id": 3, "name": "Small cats of the world", "scientific": "C", "rank": "genus",
                 "icon": "🐱", "level": "medium", "species": 12}


def test_themes_file_is_well_formed():
    data = json.loads((ROOT / "static" / "daily-themes.json").read_text(encoding="utf-8"))
    assert isinstance(data["themes"], list)
    for t in data["themes"]:
        assert t["id"] and isinstance(t["taxon_id"], int) and t["name"] and t["icon"]


def test_levels_and_a_fair_share_of_each():
    assert [level(1, 99999), level(2, 99999), level(4, 99999), level(7, 99999), level(7, 1000)] == \
        ["expert", "hard", "medium", "easy", "medium"]
    species = [_sp(100 + k, 1000 - k, 10 + k % 3) for k in range(12)]
    assert {c["level"] for c in judge(species, RANKS) if c["rank"] == "subfamily"} == {"medium"}
    # Plenty of expert candidates and one easy one: with room for 4, the easy one still gets in.
    experts = [{"taxon_id": i, "species": list(range(i * 100, i * 100 + 12)), "observations": 90000 - i,
                "common_name": "x", "level": "expert"} for i in range(1, 8)]
    easy = {"taxon_id": 50, "species": list(range(9000, 9012)), "observations": 100, "common_name": "y", "level": "easy"}
    assert 50 in [c["taxon_id"] for c in pick(experts + [easy], [], per_root=4)]
    assert len(pick(experts, [], per_root=4)) == 4          # a level with too few leaves room for others


# ---- 0.10.4: broader groups, and broad groups in one country ----------------------------

def test_a_broad_group_and_a_lookalike_group_inside_it_can_both_stay():
    hawks = {"taxon_id": 1, "species": list(range(10, 60)), "name": "Accipitridae", "rank": "family",
             "observations": 90000, "common_name": "hawks", "level": "easy"}
    buzzards = {"taxon_id": 2, "species": list(range(10, 22)), "name": "Buteo", "rank": "genus",
                "observations": 40000, "common_name": "buzzards", "level": "expert"}
    kites = {"taxon_id": 3, "species": list(range(30, 42)), "name": "Milvinae", "rank": "subfamily",
             "observations": 30000, "common_name": "kites", "level": "medium"}
    # Buzzards are far from easy, so not a repeat; kites (medium) are too close to easy hawks.
    assert [x["taxon_id"] for x in pick([hawks, buzzards, kites], [])] == [1, 2]


def test_broad_groups_up_to_300_species():
    species = [_sp(100 + k, 5000 - k, 10 + k % 6) for k in range(200)]
    assert [c for c in judge(species, RANKS) if c["rank"] == "subfamily"]


def _place_sp(n, count=500, genera=8):
    return [{"id": 100 + k, "name": f"Genus{k % genera} sp{k}", "count": count - k} for k in range(n)]


def test_country_theme_rules():
    good = judge_place(_place_sp(40))
    assert good and good["genera"] == 8 and good["species"][0] == 100
    assert judge_place(_place_sp(10)) is None                           # too few species
    assert judge_place(_place_sp(40, count=30)) is None                  # hardly recorded there
    few = judge_place(_place_sp(40, genera=2))
    assert few["level"] == "hard"


def test_country_themes_spread_over_countries_and_groups():
    def c(place, root, obs):
        return {"place_id": place, "taxon_id": hash(root) % 1000, "root": root, "observations": obs}
    cands = [c(1, "Aves", 9000), c(1, "Mammalia", 8000), c(1, "Papilionoidea", 7000),
             c(2, "Aves", 5000), c(3, "Aves", 4000), c(3, "Mammalia", 100)]
    groups = [("Aves", "Birds", "", 2), ("Mammalia", "Mammals", "", 5), ("Papilionoidea", "Butterflies", "", 5)]
    got = [(x["place_id"], x["root"]) for x in pick_places(cands, groups, per_country=2)]
    # Every country's best first; birds capped at 2; no country more than 2.
    assert got == [(1, "Aves"), (2, "Aves"), (3, "Mammalia"), (1, "Mammalia")]


class _PlaceClient:
    def __init__(self):
        self.calls = []

    def autocomplete_places(self, q, per_page=10):
        return [{"id": 9, "name": "Sri Lanka District", "display_name": "Sri Lanka District, XX", "admin_level": 20},
                {"id": 7, "name": "Sri Lanka", "display_name": "Sri Lanka", "admin_level": 0, "place_type": 12}] \
            if q == "Sri Lanka" else []

    def search_taxa(self, q, per_page=10):
        return [{"id": 3, "name": "Aves"}] if q == "Aves" else []

    def species_counts(self, **kw):
        self.calls.append(kw)
        return [{"taxon": {"id": 100 + k, "name": f"G{k % 9} s{k}"}, "count": 800 - k} for k in range(60)]


def test_country_themes_found_and_written():
    client = _PlaceClient()
    assert find_place(client, "Sri Lanka")["id"] == 7          # the country, not a district
    found = find_place_themes(client, ["Sri Lanka", "Atlantis"], [("Aves", "Birds", "🐦", 5)], log=lambda *_: None)
    assert client.calls and all(c["skip_introduced"] and c["place_id"] == 7 for c in client.calls)
    out = to_file(found)["themes"]
    assert out == [{"id": "p7t3", "taxon_id": 3, "place_id": 7, "place": "Sri Lanka", "name": "Birds of Sri Lanka",
                    "scientific": "Aves", "icon": "🐦", "level": out[0]["level"], "species": 60}]


def test_only_one_broad_and_lookalike_pair_per_starting_group():
    def g(i, sp, obs, lv):
        return {"taxon_id": i, "species": sp, "name": f"N{i}", "rank": "genus", "observations": obs,
                "common_name": "x", "level": lv}
    hawks, buteos = g(1, list(range(10, 60)), 90000, "easy"), g(2, list(range(10, 22)), 40000, "expert")
    ducks, mallards = g(3, list(range(100, 150)), 80000, "easy"), g(4, list(range(100, 112)), 30000, "expert")
    assert [x["taxon_id"] for x in pick([hawks, buteos, ducks, mallards], [])] == [1, 3, 2]
    assert [x["taxon_id"] for x in pick([hawks, buteos, ducks, mallards], [], max_nested=2)] == [1, 3, 2, 4]


def test_a_place_found_by_its_other_name():
    class C:
        def autocomplete_places(self, q, per_page=10):
            return [{"id": 5, "name": "Türkiye", "display_name": "Türkiye", "admin_level": 0}] if q == "Türkiye" else []
    assert find_place(C(), "Turkey")["id"] == 5


def test_country_names_read_well():
    from tools.find_daily_themes import place_title
    assert place_title({"label": "Birds", "place": "United Kingdom"}) == "Birds of the United Kingdom"
    assert place_title({"label": "Butterflies", "place": "Netherlands"}) == "Butterflies of the Netherlands"
    assert place_title({"label": "Birds", "place": "Sri Lanka"}) == "Birds of Sri Lanka"


class _ExtraClient:
    def search_taxa(self, q, per_page=10):
        return {"Felinae": [{"id": 42, "name": "Felinae", "rank": "subfamily"}],
                "Panthera": [{"id": 43, "name": "Panthera", "rank": "genus"}]}.get(q, [])

    def species_counts(self, taxon_id=None, **kw):
        n = 30 if taxon_id == 42 else 4
        return [{"taxon": {"id": 500 + k, "name": f"G{k % 4} s{k}"}, "count": 5000 - k} for k in range(n)]


def test_hand_picked_themes():
    found = find_extra_themes(_ExtraClient(), [("Felinae", "Small cats of the world", "🐱"),
                                               ("Panthera", "Big cats of the world", "🐯"),     # too few species
                                               ("Nowhere", "Nothing", "")], log=lambda *_: None)
    assert [t["taxon_id"] for t in found] == [42]
    out = to_file(found)["themes"][0]
    assert out["name"] == "Small cats of the world" and out["id"] == "t42" and out["level"] == "medium"


def test_the_same_group_is_never_chosen_twice():
    a = {"taxon_id": 42, "species": list(range(10, 60)), "name": "Felinae", "rank": "subfamily",
         "observations": 90000, "common_name": "small cats", "level": "expert"}
    b = {**a, "level": "easy"}
    assert pick([b], [a]) == []


def test_ROOTS_and_lists_have_no_mistakes():
    from tools.find_daily_themes import EXTRA_THEMES, PLACE_GROUPS, PLACES
    assert len({r[0] for r in ROOTS}) == len(ROOTS)
    assert len(set(PLACES)) == len(PLACES)
    assert len({g[0] for g in PLACE_GROUPS}) == len(PLACE_GROUPS)
    assert len({e[0] for e in EXTRA_THEMES}) == len(EXTRA_THEMES)
    assert all(e[1].endswith("of the world") for e in EXTRA_THEMES)
