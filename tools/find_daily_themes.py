"""Find good daily challenge themes (0.10.2), and write static/daily-themes.json.

Two kinds of theme (0.10.4): either the group is narrow and the place is the whole world
("Hawks of the world", "Leaf warblers of the world"), or the group is broad and the place is
one country ("Birds of Sri Lanka", "Butterflies of Costa Rica"). Never both broad.

Run it from the project folder, with the virtual environment active:

    python tools/find_daily_themes.py

It takes about 40 minutes the first time (it asks iNaturalist about one thing a second, and remembers the
answers, so a second run is quick). Then look over static/daily-themes.json, delete any theme
you don't like, and commit it. See docs/15-sharing-and-daily.md.

Each theme gets a level (0.10.4), shown with it so players know what to expect:
  * easy:   a broad, well-known group whose 10 most-seen species come from 6 or more genera
            (they look quite different), and seen a lot (EASY_MIN_OBSERVATIONS)
  * medium: 3 to 5 genera among its 10 most-seen species
  * hard:   2 genera
  * expert: all from one genus: true lookalikes (Calidris sandpipers, Setophaga warblers)

What makes a good daily challenge (the rules below, all adjustable at the top):
  * Worldwide: the species of one group (a genus, tribe, subfamily or family), from anywhere.
  * Enough well-photographed species: 10 to 300 species with at least MIN_OBSERVATIONS
    research-grade observations. So "big cats" (5 species) is out; "small cats" is in. (The
    challenge itself uses the 40 most-observed.)
  * Not hopelessly broad: the group's 10 most-seen species come from at most MAX_GENERA genera.
  * Well known: groups are taken most-observed first (the 10 most-seen species' observations
    added up), and a group with fewer than MIN_GROUP_OBSERVATIONS is left out (0.10.3), so
    "Gulls" comes before "Sceloporine lizards".
  * Has a common name on iNaturalist (REQUIRE_COMMON_NAME), which leaves out the many tribes
    and subtribes only experts know by name ("Callophryidina", "Melanoplini").
  * No near-repeats: a group whose species are mostly in one already chosen (or the other way
    round, e.g. "Hares" inside "Hares and rabbits") is left out, unless the two are far apart
    in level (0.10.4): "Hawks of the world" (easy) and "Buzzards" (expert) can both stay.
  * Each starting group has its own limit (ROOTS), so popular groups like birds get more days
    than niche ones like frogs.

Hand-picked classics (0.10.7, EXTRA_THEMES): small cats, owls, hummingbirds and so on are
always in (if iNaturalist has enough photos), before the automatic groups.

Country themes (0.10.4, PLACES x PLACE_GROUPS, adjustable below): each broad group in each
country, native species only, kept if at least PLACE_MIN_SPECIES species there have
PLACE_MIN_OBSERVATIONS observations. Each country gets at most PLACE_PER_COUNTRY themes
(its best-recorded groups), and each group at most its own limit.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

MIN_OBSERVATIONS = 100      # research-grade observations a species needs to count
MIN_SPECIES, MAX_SPECIES = 10, 300   # 0.10.4: up to 300, so broader groups like hawks fit
MAX_GENERA = 8              # among the group's 10 most-seen species
HARD_MAX_GENERA, MEDIUM_MAX_GENERA = 2, 5     # levels (0.10.4): 1 expert, 2 hard, up to 5 medium, more easy
EASY_MIN_OBSERVATIONS = 30000                 # an easy theme must be this well known, or it counts as medium
LEVELS = ("easy", "medium", "hard", "expert")
REQUIRE_COMMON_NAME = True     # False: also allow groups known only by their scientific name
MIN_GROUP_OBSERVATIONS = 5000   # the 10 most-seen species' research-grade observations, added up
SAMPLE = 1000               # most-observed species looked at in each starting group
RANKS = ("genus", "subtribe", "tribe", "subfamily", "family", "superfamily", "order")   # 0.10.4: up to orders (owls)

# Starting groups: (scientific name on iNaturalist, icon, most themes from it). Change freely:
# a bigger number gives that group more days in the cycle.
ROOTS = [
    ("Aves", "🐦", 12), ("Mammalia", "🦊", 8), ("Reptilia", "🦎", 6), ("Amphibia", "🐸", 4),
    ("Actinopterygii", "🐟", 7), ("Elasmobranchii", "🦈", 2),
    ("Papilionoidea", "🦋", 8), ("Lepidoptera", "🦋", 5), ("Odonata", "🐉", 5), ("Coleoptera", "🪲", 5),
    ("Apoidea", "🐝", 3), ("Orthoptera", "🦗", 3), ("Hemiptera", "🪳", 3), ("Araneae", "🕷", 3),
    ("Mollusca", "🐌", 4), ("Decapoda", "🦀", 2), ("Echinodermata", "⭐", 2), ("Cnidaria", "🪸", 2),
    ("Orchidaceae", "🌸", 4), ("Asteraceae", "🌼", 4), ("Rosaceae", "🌹", 3), ("Lamiaceae", "🌿", 2),
    ("Fabaceae", "🌱", 3), ("Cactaceae", "🌵", 2), ("Pinopsida", "🌲", 3), ("Polypodiopsida", "🌿", 2),
    ("Agaricomycetes", "🍄", 5), ("Lecanoromycetes", "🪨", 2),
    # 0.10.7
    ("Diptera", "🪰", 3), ("Vespoidea", "🐝", 2), ("Ericaceae", "🌸", 2), ("Ranunculaceae", "🌼", 2),
    ("Poaceae", "🌾", 2), ("Fagaceae", "🌳", 2), ("Apiaceae", "🌿", 2), ("Bryophyta", "🌿", 2),
    ("Gastropoda", "🐚", 3), ("Testudines", "🐢", 2), ("Squamata", "🐍", 3),
]


# Hand-picked worldwide classics (0.10.7): (scientific name, name to show, icon). Always kept
# if they have at least 10 species with MIN_OBSERVATIONS; the level is worked out as usual. The
# automatic groups then leave out anything that would repeat these.
EXTRA_THEMES = [
    ("Felinae", "Small cats of the world", "🐱"), ("Strigiformes", "Owls of the world", "🦉"),
    ("Trochilidae", "Hummingbirds of the world", "🐦"), ("Picidae", "Woodpeckers of the world", "🐦"),
    ("Alcedinidae", "Kingfishers of the world", "🐦"), ("Spheniscidae", "Penguins of the world", "🐧"),
    ("Psittaciformes", "Parrots of the world", "🦜"), ("Calidris", "Calidris sandpipers of the world", "🐦"),
    ("Phylloscopus", "Leaf warblers of the world", "🐦"), ("Hirundinidae", "Swallows and martins of the world", "🐦"),
    ("Podicipedidae", "Grebes of the world", "🐦"),
    ("Pinnipedia", "Seals and sea lions of the world", "🦭"), ("Cetacea", "Whales and dolphins of the world", "🐋"),
    ("Mustelidae", "Weasels, otters and badgers of the world", "🦦"), ("Chiroptera", "Bats of the world", "🦇"),
    ("Chelonioidea", "Sea turtles of the world", "🐢"), ("Chamaeleonidae", "Chameleons of the world", "🦎"),
    ("Gekkota", "Geckos of the world", "🦎"), ("Hylidae", "Tree frogs of the world", "🐸"),
    ("Salamandridae", "Newts and salamanders of the world", "🦎"), ("Bombus", "Bumble bees of the world", "🐝"),
    ("Sphingidae", "Hawk moths of the world", "🦋"), ("Saturniidae", "Silk moths of the world", "🦋"),
    ("Coccinellidae", "Ladybirds of the world", "🐞"), ("Syrphidae", "Hoverflies of the world", "🪰"),
    ("Vespidae", "Wasps and hornets of the world", "🐝"), ("Formicidae", "Ants of the world", "🐜"),
    ("Salticidae", "Jumping spiders of the world", "🕷"), ("Nudibranchia", "Sea slugs of the world", "🐌"),
    ("Quercus", "Oaks of the world", "🌳"), ("Acer", "Maples of the world", "🍁"), ("Arecaceae", "Palms of the world", "🌴"),
    ("Morchella", "Morels of the world", "🍄"), ("Russula", "Brittlegills of the world", "🍄"),
    ("Lactarius", "Milkcaps of the world", "🍄"), ("Cortinarius", "Webcaps of the world", "🍄"),
]

# Country themes (0.10.4). Places are given by name, as on iNaturalist; a country is preferred
# when the name matches more than one place.
PLACES = [
    "United Kingdom", "Ireland", "France", "Spain", "Portugal", "Italy", "Greece", "Germany", "Netherlands",
    "Sweden", "Norway", "Iceland", "Turkey", "Morocco", "Kenya", "Tanzania", "South Africa", "Madagascar",
    "India", "Sri Lanka", "Nepal", "Thailand", "Malaysia", "Taiwan", "Japan", "Australia", "New Zealand",
    "Canada", "Mexico", "Costa Rica", "Panama", "Colombia", "Ecuador", "Peru", "Brazil", "Argentina", "Chile",
    # 0.10.7
    "United States", "Belgium", "Switzerland", "Austria", "Poland", "Denmark", "Finland", "Croatia", "Israel",
    "Egypt", "Uganda", "Namibia", "Botswana", "China", "Vietnam", "Indonesia", "Philippines", "Singapore",
    "Hong Kong", "South Korea", "Cuba", "Puerto Rico", "Guatemala", "Belize", "Bolivia", "Uruguay",
]
# Broad groups for country themes: (scientific name, what to call it, icon, most themes).
PLACE_GROUPS = [
    ("Aves", "Birds", "🐦", 24), ("Mammalia", "Mammals", "🦊", 12), ("Papilionoidea", "Butterflies", "🦋", 12),
    ("Odonata", "Dragonflies and damselflies", "🐉", 6), ("Reptilia", "Reptiles", "🦎", 6),
    ("Amphibia", "Amphibians", "🐸", 4), ("Orchidaceae", "Orchids", "🌸", 4),
    # 0.10.7
    ("Anthophila", "Bees", "🐝", 3), ("Araneae", "Spiders", "🕷", 3), ("Agaricomycetes", "Mushrooms and other fungi", "🍄", 4),
    ("Actinopterygii", "Fishes", "🐟", 4), ("Testudines", "Turtles", "🐢", 2), ("Coccinellidae", "Ladybirds", "🐞", 2),
]
# Other names iNaturalist may use for a place in PLACES.
PLACE_ALIASES = {"Turkey": ["Türkiye", "Turkiye"]}
PLACE_MIN_OBSERVATIONS = 20      # research-grade observations a species needs in that country
PLACE_MIN_SPECIES = 25
PLACE_MIN_GROUP_OBSERVATIONS = 2000   # the 10 most-seen species' observations there, added up
PLACE_PER_COUNTRY = 2


def judge(species: list[dict], ranks_of: dict[int, dict], *, min_obs=MIN_OBSERVATIONS, min_species=MIN_SPECIES,
          max_species=MAX_SPECIES, max_genera=MAX_GENERA, min_group_obs=MIN_GROUP_OBSERVATIONS,
          require_common_name=REQUIRE_COMMON_NAME) -> list[dict]:
    """Groups that make a good challenge. `species`: [{id, count, ancestor_ids}] (most observed
    first); `ranks_of`: {taxon id: {rank, name, common_name}} for the ancestors. Returns
    candidates [{taxon_id, rank, name, common_name, species: [ids, most seen first]}]."""
    well = [s for s in species if s["count"] >= min_obs]
    members: dict[int, list[dict]] = {}
    for s in well:
        for a in s.get("ancestor_ids") or []:
            if a != s["id"] and (ranks_of.get(a) or {}).get("rank") in RANKS:
                members.setdefault(a, []).append(s)
    genus_of = {s["id"]: next((a for a in s.get("ancestor_ids") or [] if (ranks_of.get(a) or {}).get("rank") == "genus"), None)
                for s in well}
    out = []
    for a, sp in members.items():
        if not (min_species <= len(sp) <= max_species):
            continue
        sp = sorted(sp, key=lambda s: -s["count"])
        genera = len({genus_of[s["id"]] for s in sp[:10]})
        if genera > max_genera:
            continue
        seen = sum(s["count"] for s in sp[:10])
        if seen < min_group_obs:
            continue
        info = ranks_of[a]
        if require_common_name and not (info.get("common_name") or "").strip():
            continue
        out.append({"taxon_id": a, "rank": info["rank"], "name": info["name"], "common_name": info.get("common_name"),
                    "species": [s["id"] for s in sp], "observations": seen, "genera": genera,
                    "level": level(genera, seen)})
    return out


def level(genera: int, observations: int) -> str:
    """easy, medium, hard or expert (0.10.4): how alike the 10 most-seen species are, and how well known."""
    if genera <= 1:
        return "expert"
    if genera <= HARD_MAX_GENERA:
        return "hard"
    if genera <= MEDIUM_MAX_GENERA or observations < EASY_MIN_OBSERVATIONS:
        return "medium"
    return "easy"


def popularity(c: dict) -> float:
    """How well known a group is: its 10 most-seen species' observations; half without a common name."""
    return c.get("observations", 0) * (1 if c.get("common_name") else 0.5)


def overlaps(a: dict, b: dict) -> bool:
    """True if most of one group's species are in the other (near-repeats, or one inside the other)."""
    sa, sb = set(a["species"]), set(b["species"])
    return len(sa & sb) >= 0.5 * min(len(sa), len(sb))


def close_levels(a: dict, b: dict) -> bool:
    """Levels next to each other (or the same): a group inside another only counts as a repeat then."""
    la, lb = LEVELS.index(a.get("level", "medium")), LEVELS.index(b.get("level", "medium"))
    return abs(la - lb) <= 1


MAX_NESTED = 1   # 0.10.5: pairs of a broad group and a lookalike group inside it, per starting group


def pick(candidates: list[dict], chosen: list[dict], per_root=12, max_nested=MAX_NESTED) -> list[dict]:
    """Take candidates best known first, skipping any that overlap one already chosen. The
    starting group's limit is shared between the levels (about a quarter each), so every level
    gets themes from every group, and a level with too few candidates leaves room for the others.
    At most `max_nested` themes per starting group may sit inside (or around) another chosen one."""
    share = max(1, -(-per_root // len(LEVELS)))          # a quarter, rounded up
    taken, per_level, nested = [], {lv: 0 for lv in LEVELS}, 0
    ranked = sorted(candidates, key=lambda c: (-popularity(c), c["taxon_id"]))
    for limit in (share, per_root):                       # first a fair share each, then fill up
        for c in ranked:
            if len(taken) >= per_root:
                return taken
            lv = c.get("level", "medium")
            if c in taken or per_level[lv] >= limit or any(c["taxon_id"] == o["taxon_id"] for o in chosen):
                continue
            inside = [o for o in chosen + taken if overlaps(c, o)]
            if any(close_levels(c, o) for o in inside) or (inside and nested >= max_nested):
                continue
            taken.append(c)
            per_level[lv] += 1
            nested += bool(inside)
    return taken


# Words that keep their capital in a theme's name (places and peoples); everything else after
# the first word goes lower case, so "Mallards, Pintails, and Allies" reads "Mallards, pintails and allies".
KEEP_CAPITAL = {"old", "new", "world", "american", "african", "asian", "australian", "european", "neotropical",
                "pacific", "atlantic", "indian", "madagascan", "malagasy", "japanese", "chinese", "eurasian",
                "arctic", "antarctic", "mediterranean", "caribbean", "andean", "himalayan", "oriental", "palearctic",
                "nearctic", "holarctic", "afrotropical", "indo-pacific", "north", "south", "central", "western",
                "eastern", "northern", "southern", "mexican", "brazilian", "hawaiian", "philippine", "bornean"}


def sentence_case(name: str, scientific: str = "") -> str:
    words = name.replace(", and ", " and ").split(" ")
    out = []
    for i, w in enumerate(words):
        bare = w.strip(",.()").lower()
        latin = bool(scientific) and bare == scientific.lower()
        out.append(w if i == 0 or latin or bare in KEEP_CAPITAL or w.isupper() else w.lower())
    s = " ".join(out)
    return s[0].upper() + s[1:]


def title(c: dict) -> str:
    if c.get("title"):
        return c["title"]
    common = (c.get("common_name") or "").strip()
    if not common:
        return f"{c['name']} of the world"
    common = sentence_case(common, c.get("name", ""))
    # Already says where ("North American toads", "Old World fruit bats"): no "of the world".
    if any(w.strip(",.()").lower() in KEEP_CAPITAL for w in common.split(" ")):
        return common
    return f"{common} of the world"


def find_themes(client, roots=ROOTS, log=print, start=(), **rules) -> list[dict]:
    """`start`: themes already chosen (the hand-picked ones), which new ones mustn't repeat."""
    themes = list(start)
    for name, icon, most in roots:
        found = [t for t in client.search_taxa(name, per_page=10) if t.get("name", "").lower() == name.lower()]
        if not found:
            log(f"  {name}: not found on iNaturalist, skipped")
            continue
        root = found[0]
        counts = client.species_counts_many(SAMPLE, taxon_id=root["id"])
        species = [{"id": r["taxon"]["id"], "count": r["count"], "ancestor_ids": r["taxon"].get("ancestor_ids")} for r in counts]
        # Some answers leave out each species' ancestors: look those species up (30 at a time).
        missing = [s["id"] for s in species if not s["ancestor_ids"] and s["count"] >= rules.get("min_obs", MIN_OBSERVATIONS)]
        if missing:
            full = {t["id"]: t for t in client.taxa_by_ids(missing)}
            for s in species:
                if not s["ancestor_ids"] and s["id"] in full:
                    s["ancestor_ids"] = full[s["id"]].get("ancestor_ids") or []
        # The ranks and names of the groups those species belong to.
        anc = {a for s in species for a in (s["ancestor_ids"] or [])} - {s["id"] for s in species}
        ranks_of = {t["id"]: {"rank": t.get("rank"), "name": t.get("name"), "common_name": t.get("preferred_common_name")}
                    for t in client.taxa_by_ids(sorted(anc))} if anc else {}
        cands = judge(species, ranks_of, **rules)
        taken = pick(cands, themes, per_root=most)
        for c in taken:
            themes.append({**c, "icon": icon, "root": name})
        log(f"  {name}: {len(cands)} possible, {len(taken)} taken: " + ", ".join(f"{title(c)} ({c['level']})" for c in taken))
    return themes


def judge_place(species: list[dict], *, min_obs=PLACE_MIN_OBSERVATIONS, min_species=PLACE_MIN_SPECIES,
                min_group_obs=PLACE_MIN_GROUP_OBSERVATIONS) -> dict | None:
    """One broad group in one country (0.10.4). `species`: [{id, name, count}] most observed first.
    Returns {species, observations, genera, level}, or None if it wouldn't make a good challenge."""
    well = sorted((s for s in species if s["count"] >= min_obs), key=lambda s: -s["count"])
    if len(well) < min_species:
        return None
    seen = sum(s["count"] for s in well[:10])
    if seen < min_group_obs:
        return None
    genera = len({s["name"].split(" ")[0] for s in well[:10]})
    return {"species": [s["id"] for s in well], "observations": seen, "genera": genera, "level": level(genera, seen)}


def pick_places(candidates: list[dict], groups=PLACE_GROUPS, per_country=PLACE_PER_COUNTRY) -> list[dict]:
    """Best-recorded first, every country's best group before any country's second."""
    most = {g[0]: g[3] for g in groups}
    ranked = sorted(candidates, key=lambda c: (-c["observations"], c["place_id"], c["taxon_id"]))
    taken, per_place, per_group = [], {}, {}
    for round_ in range(1, per_country + 1):
        for c in ranked:
            if c in taken or per_place.get(c["place_id"], 0) >= round_ or per_group.get(c["root"], 0) >= most.get(c["root"], 0):
                continue
            taken.append(c)
            per_place[c["place_id"]] = per_place.get(c["place_id"], 0) + 1
            per_group[c["root"]] = per_group.get(c["root"], 0) + 1
    return taken


def find_extra_themes(client, extras=EXTRA_THEMES, log=print) -> list[dict]:
    """The hand-picked worldwide themes (0.10.7), each with its level worked out."""
    out = []
    for sci, name, icon in extras:
        found = [t for t in client.search_taxa(sci, per_page=10) if t.get("name", "").lower() == sci.lower()]
        if not found:
            log(f"  {sci}: not found on iNaturalist, skipped")
            continue
        t = found[0]
        counts = client.species_counts(taxon_id=t["id"], per_page=200)
        judged = judge_place([{"id": r["taxon"]["id"], "name": r["taxon"].get("name", ""), "count": r["count"]} for r in counts],
                             min_obs=MIN_OBSERVATIONS, min_species=MIN_SPECIES, min_group_obs=0)
        if not judged:
            log(f"  {name}: too few well-photographed species, skipped")
            continue
        out.append({**judged, "taxon_id": t["id"], "rank": t.get("rank"), "name": t.get("name", sci),
                    "common_name": name, "title": name, "icon": icon, "root": "extra"})
    log("  " + ", ".join(f"{c['title']} ({c['level']})" for c in out))
    return out


def find_place(client, name: str) -> dict | None:
    """An iNaturalist place by name, a country if there is one of that name."""
    names = [name] + PLACE_ALIASES.get(name, [])
    wants = {n.lower() for n in names}
    found = []
    for q in names:
        found = [p for p in client.autocomplete_places(q) if {(p.get("name") or "").lower(),
                 (p.get("display_name") or "").lower().split(",")[0].strip()} & wants]
        if found:
            break
    found.sort(key=lambda p: (p.get("admin_level") != 0, p.get("place_type") != 12))
    return found[0] if found else None


def find_place_themes(client, places=PLACES, groups=PLACE_GROUPS, log=print) -> list[dict]:
    roots = {}
    for sci, label, icon, _ in groups:
        found = [t for t in client.search_taxa(sci, per_page=10) if t.get("name", "").lower() == sci.lower()]
        if found:
            roots[sci] = (found[0]["id"], label, icon)
        else:
            log(f"  {sci}: not found on iNaturalist, skipped")
    cands = []
    for name in places:
        place = find_place(client, name)
        if not place:
            log(f"  {name}: place not found on iNaturalist, skipped")
            continue
        good = []
        for sci, (taxon_id, label, icon) in roots.items():
            counts = client.species_counts(taxon_id=taxon_id, place_id=place["id"], per_page=100, skip_introduced=True)
            judged = judge_place([{"id": r["taxon"]["id"], "name": r["taxon"].get("name", ""), "count": r["count"]} for r in counts])
            if judged:
                good.append(label)
                cands.append({**judged, "taxon_id": taxon_id, "root": sci, "label": label, "icon": icon,
                              "place_id": place["id"], "place": name})
        log(f"  {name}: " + (", ".join(good) if good else "nothing suitable"))
    taken = pick_places(cands, groups)
    log(f"  Country themes: {len(cands)} possible, {len(taken)} taken: "
        + ", ".join(f"{place_title(c)} ({c['level']})" for c in taken))
    return taken


# Places that read with "the" in front: "Birds of the United Kingdom".
THE_PLACES = {"United Kingdom", "Netherlands", "United States", "Philippines", "Bahamas", "Czech Republic",
              "Dominican Republic", "Gambia", "Seychelles", "Maldives", "Falkland Islands", "Canary Islands"}


def place_title(c: dict) -> str:
    the = "the " if c["place"] in THE_PLACES else ""
    return f"{c['label']} of {the}{c['place']}"


def to_file(themes: list[dict]) -> dict:
    return {
        "_about": "Daily challenge themes (0.10.2), made by tools/find_daily_themes.py. Each is a worldwide group, or a broad "
                  "group in one country (with place_id, native species only); "
                  "the challenge takes its most-observed species. 'level' (easy, medium, hard, expert) is shown with it, "
                  "and makes the wrong answers gentler on easy themes. Delete any you don't want, or change a level; "
                  "order doesn't matter (the date shuffles them). See docs/15-sharing-and-daily.md.",
        "made": date.today().isoformat(),
        "themes": [{"id": f"t{t['taxon_id']}", "taxon_id": t["taxon_id"], "name": title(t), "scientific": t["name"],
                    "rank": t["rank"], "icon": t["icon"], "level": t.get("level", "medium"),
                    "species": len(t["species"])} for t in themes if not t.get("place_id")]
                + [{"id": f"p{t['place_id']}t{t['taxon_id']}", "taxon_id": t["taxon_id"], "place_id": t["place_id"],
                    "place": t["place"], "name": place_title(t), "scientific": t["root"], "icon": t["icon"],
                    "level": t.get("level", "medium"), "species": len(t["species"])} for t in themes if t.get("place_id")],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=str(ROOT_DIR / "static" / "daily-themes.json"))
    args = parser.parse_args()
    from app.db import init_db
    from app.inat_client import get_client
    init_db()
    print("Looking for daily challenge themes on iNaturalist (about 40 minutes the first time; Ctrl+C to stop,"
          " and a second run is quick)...")
    client = get_client()
    print("Hand-picked worldwide groups:")
    extras = find_extra_themes(client)
    print("Worldwide groups:")
    themes = find_themes(client, start=extras)
    print("Broad groups in one country:")
    themes += find_place_themes(client)
    Path(args.out).write_text(json.dumps(to_file(themes), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nDone: {len(themes)} themes written to {args.out}")
    print("Look them over, delete any you don't like, then commit the file.")


if __name__ == "__main__":
    main()
