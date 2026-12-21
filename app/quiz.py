"""Build quiz questions and check answers."""
import json
import math
import random
import time

from . import config
from .db import get_conn
from .distractors import pick_distractors
from .inat_client import get_client
from .fsrs import CardState
from .scheduler import (apply_rating, bring_pick_back, pick_next_card, queue_counts, rating_from_answer,
                        restore_state, save_state, schedule, state_json, to_state)
from .images import local_url
from .inat_client import InatError
from .taxa import ensure_details, get_taxon, public, red_list_of, upsert_taxon


class QuizError(Exception):
    pass


def licence_info(code: str | None) -> dict:
    """Readable name and link for an iNaturalist photo licence code (e.g. 'cc-by-nc')."""
    if not code:
        return {"license_name": "All rights reserved", "license_url": None}
    code = code.lower()
    if code == "cc0":
        return {"license_name": "CC0", "license_url": "https://creativecommons.org/publicdomain/zero/1.0/"}
    if code.startswith("cc-"):
        parts = code[3:]
        return {"license_name": "CC " + parts.upper(),
                "license_url": f"https://creativecommons.org/licenses/{parts}/4.0/"}
    return {"license_name": code, "license_url": None}


def _photo_url(url: str, size: str = "large") -> str:
    # iNat photo URLs end in square/small/medium/large/original + extension
    for s in ("square", "small", "medium", "large", "thumb", "original"):
        url = url.replace(f"/{s}.", f"/{size}.")
    return url


def photo_sizes(url: str) -> dict:
    """Local (cached) URLs for the sizes the browser uses."""
    return {"url": local_url(_photo_url(url, "medium")), "large": local_url(_photo_url(url, "large")),
            "original": local_url(_photo_url(url, "original"))}


def is_dead(o: dict) -> bool:
    """True if the community annotated this observation "Alive or Dead: Dead"
    (e.g. roadkill, a dead bird on the beach, pinned insects)."""
    return any(a.get("controlled_attribute_id") == config.ALIVE_OR_DEAD_TERM
               and a.get("controlled_value_id") == config.DEAD_VALUE
               for a in o.get("annotations") or [])


def _store_observations(conn, taxon_id: int, results: list[dict], pool_place_id) -> None:
    now = time.time()
    for o in results:
        photos = [
            {"url": _photo_url(p["url"]), "attribution": p.get("attribution"),
             "license": p.get("license_code")}
            for p in o.get("photos") or [] if p.get("url")
        ]
        if not photos:
            continue
        lat = lng = None
        if o.get("location"):
            try:
                lat, lng = (float(x) for x in o["location"].split(","))
            except ValueError:
                pass
        conn.execute(
            """INSERT INTO observations (id, taxon_id, obs_taxon_id, photos, latitude, longitude, obscured,
                    positional_accuracy, place_guess, observed_on, observer, uri, pool_place_id, fetched_at, dead,
                    faves)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET photos = excluded.photos, fetched_at = excluded.fetched_at,
                   dead = excluded.dead, faves = excluded.faves, retired = 0,
                   pool_place_id = COALESCE(excluded.pool_place_id, observations.pool_place_id)""",
            (o["id"], taxon_id, (o.get("taxon") or {}).get("id"), json.dumps(photos), lat, lng,
             1 if o.get("obscured") else 0, o.get("positional_accuracy"), o.get("place_guess"),
             o.get("observed_on"), (o.get("user") or {}).get("login"),
             o.get("uri") or f"https://www.inaturalist.org/observations/{o['id']}", pool_place_id, now,
             1 if is_dead(o) else 0, int(o.get("faves_count") or 0)),
        )


def observation_pool(taxon_id: int, place_id: int | None) -> list:
    """All stored observations to quiz on for this species, fetching from iNat if needed.
    Prefers the deck's place; falls back to worldwide if it has too few."""
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM observations WHERE taxon_id = ? AND retired = 0", (taxon_id,)).fetchall()
    client = get_client()
    # Photos saved before version 0.4.1 don't say whether the organism is dead yet:
    # look them up again once (usually straight from the cache).
    unchecked = {r["pool_place_id"] for r in rows if r["dead"] is None or r["faves"] is None}
    if unchecked:
        for pid in unchecked:
            results = client.observations(taxon_id, place_id=pid, per_page=config.OBSERVATIONS_PER_TAXON)
            with get_conn() as conn:
                _store_observations(conn, taxon_id, results, pid)
        with get_conn() as conn:
            conn.execute("UPDATE observations SET dead = COALESCE(dead, 0), faves = COALESCE(faves, 0) "
                         "WHERE taxon_id = ?", (taxon_id,))
            rows = conn.execute("SELECT * FROM observations WHERE taxon_id = ? AND retired = 0", (taxon_id,)).fetchall()
    local = [r for r in rows if place_id and r["pool_place_id"] == place_id]
    fetched = False
    if place_id and not local:
        # Cached API call, so repeating this is cheap.
        results = client.observations(taxon_id, place_id=place_id, per_page=config.OBSERVATIONS_PER_TAXON)
        if len(results) >= 3:
            with get_conn() as conn:
                _store_observations(conn, taxon_id, results, place_id)
            fetched = True
    if not rows and not fetched:
        results = client.observations(taxon_id, per_page=config.OBSERVATIONS_PER_TAXON)
        with get_conn() as conn:
            _store_observations(conn, taxon_id, results, None)
        fetched = True
    if fetched:
        with get_conn() as conn:
            rows = conn.execute("SELECT * FROM observations WHERE taxon_id = ? AND retired = 0", (taxon_id,)).fetchall()
        local = [r for r in rows if place_id and r["pool_place_id"] == place_id]
    return local or rows


def fill_pools_batched(taxon_ids: list[int], place_id: int | None, group: int = 10, min_each: int = 5) -> int:
    """Fetch photo pools for many species with one request per `group` species
    (instead of one each). Species that come back with fewer than `min_each`
    photos are left for observation_pool() to fetch on their own.
    Returns the number of species whose pool was filled."""
    with get_conn() as conn:
        have = {r[0] for r in conn.execute(
            "SELECT DISTINCT taxon_id FROM observations WHERE pool_place_id IS ? AND retired = 0", (place_id,)).fetchall()}
    todo = [t for t in dict.fromkeys(taxon_ids) if t not in have]
    filled = 0
    client = get_client()
    for i in range(0, len(todo), group):
        chunk = todo[i:i + group]
        results = client.observations_many(chunk, place_id=place_id)
        by_species: dict[int, list] = {t: [] for t in chunk}
        for o in results:
            tx = o.get("taxon") or {}
            # The observation may be of a subspecies: match it to the species in its ancestry.
            for sid in [tx.get("id"), *(tx.get("ancestor_ids") or [])]:
                if sid in by_species:
                    by_species[sid].append(o)
                    break
        with get_conn() as conn:
            for sid, obs in by_species.items():
                if len(obs) >= min_each:
                    _store_observations(conn, sid, obs, place_id)
                    filled += 1
    return filled


def _obs_order(r, photo_choice: str = "any") -> tuple:
    """Least shown first. Ties are broken in a fixed shuffled order (so the deck
    warm-up can prepare exactly the photo you'll see next), tilted by favourites:
      best  - most favourites first
      mixed - each favourite makes a photo likelier to come first, but photos
              without favourites still turn up
      any   - favourites ignored"""
    shuffle = ((r["id"] * 2654435761) % 4294967296) / 4294967296    # 0..1, fixed per observation
    faves = r["faves"] or 0
    if photo_choice == "best":
        return (r["times_shown"], -faves, shuffle)
    if photo_choice == "mixed":
        return (r["times_shown"], shuffle / (1 + math.log1p(faves)))
    return (r["times_shown"], shuffle)


def next_observation(taxon_id: int, place_id: int | None, hide_dead: bool = True,
                     photo_choice: str = "any") -> dict | None:
    """The observation that will be shown next for this species.
    With hide_dead, observations annotated as dead are skipped (unless that's all there is)."""
    candidates = observation_pool(taxon_id, place_id)
    if hide_dead:
        candidates = [r for r in candidates if not r["dead"]] or candidates
    return dict(min(candidates, key=lambda r: _obs_order(r, photo_choice))) if candidates else None


def build_intro(card, deck, quiz_obs: dict, raw_urls: bool = False) -> dict:
    """The "meet a new species" card, shown before its first question: a few photos (from
    other observations than the question's), a short description, a link to iNaturalist,
    and the species it's most often confused with (iNaturalist's "similar species", from real
    misidentifications), each with a photo. Same as buildIntro in static/local/quiz.js.
    Nothing here may stop the question: any part that fails is just left out.
    raw_urls gives iNaturalist's photo addresses instead of the local cache's (for warm-up)."""
    def url(u: str) -> str:
        return _photo_url(u, "medium") if raw_urls else local_url(_photo_url(u, "medium"))

    with get_conn() as conn:
        t = get_taxon(conn, card["taxon_id"]) or {}
    intro = {
        "taxon": {"id": card["taxon_id"], "name": t.get("name"), "common_name": t.get("common_name"),
                  "url": f"https://www.inaturalist.org/taxa/{card['taxon_id']}",
                  "wikipedia_url": t.get("wikipedia_url"), "summary": t.get("summary"),
                  "red_list": red_list_of(t)},
        "photos": [], "lookalikes": [],
    }
    try:
        # Typical-looking photos, not the most favourited: people often favourite unusual
        # individuals (melanistic, leucistic, odd poses). So: the species' own iNaturalist
        # photo first (picked by the community to represent it), then observations in a fixed
        # shuffled order, leaving out the few most-favourited ones when there are plenty.
        if t.get("photo_url") and t.get("photo_attribution"):
            sizes = {"url": url(t["photo_url"])} if raw_urls else photo_sizes(t["photo_url"])
            intro["photos"].append({**sizes, "attribution": t["photo_attribution"],
                                    **licence_info(t.get("photo_license"))})
        pool = [r for r in observation_pool(card["taxon_id"], deck["place_id"])
                if r["id"] != quiz_obs["id"] and not r["dead"]]
        if len(pool) >= 8:
            top = {r["id"] for r in sorted(pool, key=lambda r: -(r["faves"] or 0))[:3]}
            pool = [r for r in pool if r["id"] not in top]
        pool.sort(key=lambda r: (r["id"] * 2654435761) % 2**32)
        for r in pool:
            if len(intro["photos"]) >= config.INTRO_PHOTOS:
                break
            p = json.loads(r["photos"])[0]
            sizes = {"url": url(p["url"])} if raw_urls else photo_sizes(p["url"])
            if sizes["url"] not in [x["url"] for x in intro["photos"]]:
                intro["photos"].append({**sizes, "attribution": p.get("attribution"),
                                        **licence_info(p.get("license"))})
    except InatError:
        pass
    try:
        for r in get_client().similar_species(card["taxon_id"], place_id=deck["place_id"]):
            st = r.get("taxon") or {}
            if st.get("id") == card["taxon_id"]:
                continue
            with get_conn() as conn:
                upsert_taxon(conn, st)
                rec = get_taxon(conn, st["id"])
            if not rec.get("photo_url"):
                continue                      # side by side needs a photo
            intro["lookalikes"].append({
                "id": rec["id"], "name": rec["name"], "common_name": rec.get("common_name"),
                "photo_url": url(rec["photo_url"]),
                "attribution": rec.get("photo_attribution"), **licence_info(rec.get("photo_license")),
                "url": f"https://www.inaturalist.org/taxa/{rec['id']}"})
            if len(intro["lookalikes"]) >= config.INTRO_LOOKALIKES:
                break
    except InatError:
        pass
    return intro


def _choice(t: dict) -> dict:
    """A species as an answer option, with its typical photo (for "compare after a mix-up")."""
    photo = ({"url": photo_sizes(t["photo_url"])["url"], "attribution": t.get("photo_attribution"),
              **licence_info(t.get("photo_license"))} if t.get("photo_url") else None)
    return {"id": t["id"], "name": t["name"], "common_name": t.get("common_name"), "photo": photo}


def _photo_tile(t: dict, obs: dict) -> dict | None:
    """Pick the photo (0.17.0): a species with one photo from one of its observations."""
    photos = json.loads(obs["photos"] or "[]")
    if not photos:
        return None
    p = photos[0]
    return {"id": t["id"], "name": t["name"], "common_name": t.get("common_name"),
            "photo": {**photo_sizes(p["url"]), "attribution": p.get("attribution"), **licence_info(p.get("license")),
                      "observation_id": obs["id"], "place_guess": obs.get("place_guess"),
                      "observed_on": obs.get("observed_on")}}


def _photo_tiles(target_id: int, obs: dict, distractors: list[dict], want: int, deck, rng: random.Random) -> list[dict]:
    """Pick the photo (0.17.0): the question's own photo plus one photo of each lookalike, from
    a real observation like the question's (never the species' polished iNaturalist photo,
    which would stand out). Same rules as the question's photo: the deck's place first, dead
    ones left out, least shown first. Lookalikes with no photo we can use are skipped (the
    caller asks for a couple of spares). Shuffled. Same as photoTiles in static/local/quiz.js."""
    with get_conn() as conn:
        tiles = [_photo_tile(get_taxon(conn, target_id), obs)]
    for d in distractors:
        if len(tiles) > want:
            break
        try:
            o = next_observation(d["id"], deck["place_id"], bool(deck["hide_dead"]), deck["photo_choice"])
        except InatError:
            o = None
        if not o:
            continue
        with get_conn() as conn:
            tile = _photo_tile(get_taxon(conn, d["id"]) or {"id": d["id"], "name": d.get("name"),
                                                             "common_name": d.get("preferred_common_name")}, o)
            if not tile:
                continue
            tiles.append(tile)
            conn.execute("UPDATE observations SET times_shown = times_shown + 1, last_shown = ? WHERE id = ?",
                         (time.time(), o["id"]))
    rng.shuffle(tiles)
    return tiles


def next_question(deck_id: int, rng: random.Random | None = None, practice: bool = False) -> dict:
    rng = rng or random.Random()
    with get_conn() as conn:
        deck = conn.execute("SELECT * FROM decks WHERE id = ?", (deck_id,)).fetchone()
        if not deck:
            raise QuizError("Deck not found.")
        have = conn.execute("SELECT COUNT(*) FROM cards WHERE deck_id = ?", (deck_id,)).fetchone()[0]
        if not have:
            raise QuizError("This deck has no species yet.")
        # Don't start on a deck that's still finding its species with only one or two in
        # (you'd see the same species over and over): wait for a few more.
        building = conn.execute("SELECT 1 FROM jobs WHERE deck_id = ? AND kind = 'build' AND status IN ('queued', 'running')",
                                (deck_id,)).fetchone()
        if have < config.MIN_SPECIES_TO_STUDY and building:
            raise QuizError(f"This deck is still finding its species ({have} so far).")
        card = pick_next_card(conn, deck_id, rng, practice=practice)
        counts = queue_counts(conn, deck_id)
    # A species with no research-grade photos we can use is taken out of the deck
    # (the deck page lists them), and the next species is tried instead.
    for _ in range(config.MAX_NO_PHOTO_SKIPS):
        if not card:
            # Nothing due and no new cards left today.
            return {"done": True, "counts": counts}
        obs = next_observation(card["taxon_id"], deck["place_id"], bool(deck["hide_dead"]), deck["photo_choice"])
        if obs:
            break
        from .decks import drop_no_photo_species
        drop_no_photo_species(deck_id, card["taxon_id"])
        with get_conn() as conn:
            if not conn.execute("SELECT 1 FROM cards WHERE deck_id = ?", (deck_id,)).fetchone():
                raise QuizError("None of the species in this deck have research-grade photos we can show.")
            card = pick_next_card(conn, deck_id, rng, practice=practice)
            counts = queue_counts(conn, deck_id)
    else:
        raise QuizError("No research-grade photos found for these species on iNaturalist.")
    typed = deck["answer_mode"] == "typed"
    photo_mode = deck["answer_mode"] == "photos"
    tiles = None
    if typed:
        # Typed answers (0.12.0): no choices. Look up the species' family, genus etc. now, so
        # the ranks you got right can be shown at once after a wrong guess.
        choice_ids = []
        try:
            ancestor_ladder(card["taxon_id"])
        except InatError:
            pass
    else:
        n_wrong = deck["num_choices"] - 1
        distractors = pick_distractors(card["taxon_id"], n_wrong + (config.PHOTO_SPARE_LOOKALIKES if photo_mode else 0),
                                       deck_id=deck_id, place_id=deck["place_id"],
                                       lat=obs["latitude"], lng=obs["longitude"], rng=rng)
        if photo_mode:
            tiles = _photo_tiles(card["taxon_id"], obs, distractors, n_wrong, deck, rng)
            choice_ids = [t["id"] for t in tiles]
        else:
            choice_ids = [card["taxon_id"]] + [d["id"] for d in distractors]
            rng.shuffle(choice_ids)

    fresh = card["state"] == 0 and card.get("met_at") is None
    intro = build_intro(card, deck, obs) if fresh and deck["introduce_new"] else None
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO questions (deck_id, card_id, observation_id, choices, created_at, introduced) VALUES (?, ?, ?, ?, ?, ?)",
            (deck_id, card["id"], obs["id"], json.dumps(choice_ids), time.time(), 1 if intro else 0),
        )
        qid = cur.lastrowid
        conn.execute("UPDATE observations SET times_shown = times_shown + 1, last_shown = ? WHERE id = ?",
                     (time.time(), obs["id"]))
        # A typical photo of each choice, so after a mix-up your pick and the right answer
        # can be compared side by side at once (the page downloads these with the question).
        # Pick the photo (0.17.0): each choice is a photo of that species instead.
        choices = tiles or [_choice(get_taxon(conn, tid)) for tid in choice_ids]
        tiles_target = get_taxon(conn, card["taxon_id"]) if photo_mode else None

    photos = json.loads(obs["photos"])[: config.MAX_PHOTOS_PER_QUESTION]
    return {
        "question_id": qid,
        "deck_id": deck_id,
        # Photos come through the local offline cache. Attribution is shown on reveal.
        # Medium photos (~3x smaller) appear first; the page swaps in the large one when it
        # has loaded, and the viewer loads the original when you zoom in.
        # Photographer and licence go with each photo (shown under it), as the licences require.
        "photos": [{**photo_sizes(p["url"]), "attribution": p.get("attribution"), **licence_info(p.get("license"))}
                   for p in photos],
        "location": {
            "lat": obs["latitude"], "lng": obs["longitude"],
            "obscured": bool(obs["obscured"]), "accuracy_m": obs["positional_accuracy"],
            "place_guess": obs["place_guess"],
        },
        "observed_on": obs["observed_on"],
        "choices": choices,
        "is_new": fresh,
        "scientific_names": bool(deck["scientific_names"]),   # show scientific names only (0.10.1)
        "answer_mode": "typed" if typed else "photos" if photo_mode else "choices",   # 0.12.0, 0.17.0
        "guesses": config.TYPED_GUESSES if typed else None,
        # Pick the photo: the species to find (its name is the question).
        "ask": ({"name": tiles_target["name"], "common_name": tiles_target.get("common_name")} if photo_mode else None),
        "counts": counts,
        "intro": intro,
    }


def answer_question(question_id: int, chosen_taxon_id: int | None, response_ms: int | None = None,
                    typed: bool = False) -> dict:
    """Answer a question. chosen_taxon_id None means you gave up (typed answers).
    typed: a right answer is rated Good whatever the time (typing takes longer than a click)."""
    with get_conn() as conn:
        q = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
        if not q:
            raise QuizError("Question not found.")
        card = dict(conn.execute("SELECT * FROM cards WHERE id = ?", (q["card_id"],)).fetchone())
        obs = dict(conn.execute("SELECT * FROM observations WHERE id = ?", (q["observation_id"],)).fetchone())
        chosen_id = int(chosen_taxon_id) if chosen_taxon_id is not None else None
        correct = chosen_id == card["taxon_id"]
        observation = {
            "id": obs["id"], "uri": obs["uri"], "observer": obs["observer"],
            "observed_on": obs["observed_on"], "place_guess": obs["place_guess"],
            "photos": [{**p, **licence_info(p.get("license"))}
                       for p in json.loads(obs["photos"])[: config.MAX_PHOTOS_PER_QUESTION]],
        }
        # A new species is asked before you meet it (0.9.5), then you meet it. A right answer
        # counts like any other (0.9.9). A wrong one doesn't count against you: no review, FSRS
        # untouched, and the species comes back for real a few minutes after you meet it.
        if q["introduced"]:
            if not q["answered"]:
                conn.execute("UPDATE cards SET met_at = ? WHERE id = ? AND state = 0 AND met_at IS NULL",
                             (time.time(), card["id"]))
            reviewed = conn.execute("SELECT 1 FROM reviews WHERE question_id = ?", (question_id,)).fetchone()
            if (q["answered"] and not reviewed) or (not q["answered"] and not correct):
                pick_back = False
                if not q["answered"]:
                    conn.execute("UPDATE questions SET answered = 1, chosen_taxon_id = ? WHERE id = ?",
                                 (chosen_id, question_id))
                    pick_back = chosen_id is not None and bring_pick_back(conn, q["deck_id"], chosen_id)
                answer = get_taxon(conn, card["taxon_id"])
                chosen = get_taxon(conn, chosen_id) if chosen_id is not None else None
                return {"correct": False, "rating": None, "intervals": {}, "warmup": True, "meet": True,
                        "pick_back": pick_back,
                        "answer": public(answer), "chosen": public(chosen) if chosen else None,
                        "observation": observation}
        pick_back = False
        if not q["answered"]:
            if not correct and chosen_id is not None:   # a mix-up: your pick comes back soon too (0.9.10)
                pick_back = bring_pick_back(conn, q["deck_id"], chosen_id)
            rating = rating_from_answer(correct, None if typed else response_ms)
            before, after = apply_rating(conn, card, rating)
            conn.execute(
                """INSERT INTO reviews (question_id, deck_id, card_id, taxon_id, observation_id, chosen_taxon_id,
                                        correct, rating, response_ms, choices, reviewed_at, card_before, card_after)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (question_id, q["deck_id"], card["id"], card["taxon_id"], obs["id"], chosen_id,
                 int(correct), rating, response_ms, q["choices"], time.time(), before, after),
            )
            conn.execute("UPDATE questions SET answered = 1 WHERE id = ?", (question_id,))
        review = conn.execute("SELECT * FROM reviews WHERE question_id = ?", (question_id,)).fetchone()
        correct = bool(review["correct"])
        intervals = rating_previews(review["card_before"], review["reviewed_at"])
        answer = get_taxon(conn, card["taxon_id"])
        chosen = get_taxon(conn, chosen_id) if chosen_id is not None else None
    return {
        "correct": correct,
        "rating": review["rating"],
        "intervals": intervals,      # e.g. {"1": "1 min", "3": "3 days"}
        "meet": bool(q["introduced"]),   # a new species, right first time: meet it next (0.9.9)
        "pick_back": pick_back,          # your wrong pick is a learned species here: back soon (0.9.10)
        "answer": public(answer),
        "chosen": public(chosen) if chosen else None,
        "observation": observation,
    }


def _fmt_seconds(sec: float) -> str:
    if sec < 3600:
        return f"{max(1, round(sec / 60))} min"
    if sec < 86400:
        return f"{round(sec / 3600)} h"
    days = sec / 86400
    if days < 31:
        return f"{round(days)} day" + ("s" if round(days) != 1 else "")
    if days < 365:
        return f"{days / 30.4:.1f} months"
    return f"{days / 365:.1f} years"


def rating_previews(before_json: str, reviewed_at: float) -> dict:
    """How long until the card comes back for each possible rating."""
    if not before_json:   # answered before version 0.2
        return {}
    before = CardState(**json.loads(before_json))
    return {
        str(r): _fmt_seconds(schedule(before, r, reviewed_at).due - reviewed_at)
        for r in (1, 2, 3, 4)
    }


def rate_question(question_id: int, rating: int) -> dict:
    """Change the rating of an answered question (e.g. you guessed, so mark it Hard).
    The card is reset to how it was before the answer and FSRS is re-run."""
    if rating not in (1, 2, 3, 4):
        raise QuizError("Rating must be 1 (Again), 2 (Hard), 3 (Good) or 4 (Easy).")
    with get_conn() as conn:
        q = conn.execute("SELECT introduced FROM questions WHERE id = ?", (question_id,)).fetchone()
        review = conn.execute("SELECT * FROM reviews WHERE question_id = ?", (question_id,)).fetchone()
        if q and q["introduced"] and not review:
            raise QuizError("A wrong first answer to a new species has no rating.")
        if not review:
            raise QuizError("Answer the question first.")
        if not review["card_before"]:
            raise QuizError("This answer was given before spaced repetition was added.")
        if not review["correct"] and rating != 1:
            raise QuizError("A wrong answer is always rated Again.")
        later = conn.execute("SELECT 1 FROM reviews WHERE card_id = ? AND id > ?",
                             (review["card_id"], review["id"])).fetchone()
        if later:
            raise QuizError("This species has been reviewed again since, so this rating can't change.")
        restored = restore_state(conn, review["card_id"], review["card_before"])
        card = dict(conn.execute("SELECT * FROM cards WHERE id = ?", (review["card_id"],)).fetchone())
        after = schedule(to_state(card), rating, review["reviewed_at"])
        save_state(conn, card["id"], after)
        conn.execute("UPDATE reviews SET rating = ?, card_after = ? WHERE id = ?",
                     (rating, state_json(after), review["id"]))
    return {"rating": rating, "due": after.due, "state": after.state, "previous_state": restored.state}


# ---- typed answers (0.12.0) --------------------------------------------------
# Instead of multiple choice you type the species' name (common or scientific) and pick it
# from the list that appears. A wrong guess fills in the "ladder": the ranks your guess shares
# with the right answer (kingdom, phylum, class, order, family, genus). You get
# config.TYPED_GUESSES goes. Only the first counts for spaced repetition, exactly like a
# multiple-choice pick: right is rated Good, wrong (or giving up) is Again, even if a later
# guess gets it. Every wrong guess counts as a mix-up (see app/mixups.py).
# Same as the typed functions in static/local/quiz.js.

def search_species(q: str, sci: bool = False, limit: int = 8) -> list[dict]:
    """Species matching what you've typed, for the list under the answer box.
    sci (deck setting "Scientific names only"): only scientific names match and are shown.
    If iNaturalist can't be reached, species already saved on this computer are searched."""
    q = " ".join((q or "").split())
    if len(q) < 2:
        return []
    words = q.lower().split()

    def sci_match(name: str) -> bool:
        parts = (name or "").lower().split()
        return all(any(p.startswith(w) for p in parts) for w in words)

    try:
        found = [t for t in get_client().autocomplete_species(q) if t.get("rank") == "species"]
        out = [{"id": t["id"], "name": t["name"], "common_name": t.get("preferred_common_name")} for t in found]
    except InatError:
        like = f"%{q}%"
        with get_conn() as conn:
            rows = conn.execute(
                """SELECT id, name, common_name FROM taxa WHERE rank = 'species'
                   AND (name LIKE ? OR common_name LIKE ?) ORDER BY obs_count DESC LIMIT 30""",
                (like, like)).fetchall()
        out = [dict(r) for r in rows]
    if sci:
        out = [{**t, "common_name": None} for t in out if sci_match(t["name"])]
    return out[:limit]


def ancestor_ladder(taxon_id: int) -> list[dict]:
    """The species' kingdom, phylum, class, order, family and genus (those it has), top down,
    each {rank, id, name, common_name}. Names are looked up once (one batched, cached request)."""
    t = ensure_details(taxon_id)
    anc = [a for a in json.loads(t.get("ancestor_ids") or "[]") if a != taxon_id]
    with get_conn() as conn:
        have = {r["id"]: dict(r) for r in conn.execute(
            f"SELECT id, name, common_name, rank FROM taxa WHERE id IN ({','.join('?' * len(anc))})", anc)} if anc else {}
    missing = [a for a in anc if a not in have or not have[a].get("rank")]
    if missing:
        found = get_client().taxa_by_ids(missing)
        with get_conn() as conn:
            for a in found:
                upsert_taxon(conn, a)
                have[a["id"]] = {"id": a["id"], "name": a["name"], "common_name": a.get("preferred_common_name"),
                                 "rank": a.get("rank")}
    by_rank = {have[a]["rank"]: have[a] for a in anc if a in have}
    return [{"rank": r, "id": by_rank[r]["id"], "name": by_rank[r]["name"], "common_name": by_rank[r].get("common_name")}
            for r in config.LADDER_RANKS if r in by_rank]


def ladder(answer_id: int, guess_id: int | None, reveal: bool = False) -> list[dict]:
    """The ladder for one guess: each rank of the right answer, and whether the guess got it.
    Names are only given for ranks the guess got right (or all of them once revealed)."""
    try:
        rows = ancestor_ladder(answer_id)
    except InatError:
        rows = []
    shared: set = set()
    if guess_id is not None:
        g = ensure_details(guess_id)
        shared = set(json.loads(g.get("ancestor_ids") or "[]")) | {guess_id}
    with get_conn() as conn:
        a = get_taxon(conn, answer_id) or {"id": answer_id, "name": None}
    rows = rows + [{"rank": "species", "id": answer_id, "name": a["name"], "common_name": a.get("common_name")}]
    out = []
    for r in rows:
        known = r["id"] in shared
        out.append({"rank": r["rank"], "known": known,
                    **({"name": r["name"], "common_name": r["common_name"]} if known or reveal else {})})
    return out


def guess_question(question_id: int, taxon_id: int | None, response_ms: int | None = None) -> dict:
    """One typed guess (taxon_id), or giving up (None).
    Returns {final, right, guesses_left, guess, ladder}. While you still have goes the answer
    stays hidden. When final (right, out of goes, or gave up) it also has everything
    answer_question returns (answer, rating, intervals...) plus "compare" photos."""
    with get_conn() as conn:
        q = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
        if not q:
            raise QuizError("Question not found.")
        card = conn.execute("SELECT taxon_id FROM cards WHERE id = ?", (q["card_id"],)).fetchone()
        if not card:
            raise QuizError("Question not found.")
    answer_id = card["taxon_id"]
    state = json.loads(q["guesses"]) if q["guesses"] else {"ids": [], "pick_back": False}
    ids = state["ids"]

    def is_final() -> bool:
        return bool(ids) and (ids[-1] == answer_id or ids[-1] is None or len(ids) >= config.TYPED_GUESSES)

    if not is_final():
        if taxon_id is not None:
            taxon_id = int(taxon_id)
            ensure_details(taxon_id)          # its name, photo and ancestors (for the ladder)
        ids.append(taxon_id)
        if len(ids) == 1:
            first = answer_question(question_id, taxon_id, response_ms, typed=True)
            state["pick_back"] = bool(first.get("pick_back"))
        elif taxon_id is not None and taxon_id != answer_id:
            with get_conn() as conn:          # a later wrong guess: a mix-up too
                r = conn.execute("SELECT id, more_picks FROM reviews WHERE question_id = ?", (question_id,)).fetchone()
                if r:
                    more = json.loads(r["more_picks"] or "[]") + [taxon_id]
                    conn.execute("UPDATE reviews SET more_picks = ? WHERE id = ?", (json.dumps(more), r["id"]))
        with get_conn() as conn:
            conn.execute("UPDATE questions SET guesses = ? WHERE id = ?", (json.dumps(state), question_id))
    last = ids[-1]
    final = is_final()
    with get_conn() as conn:
        g = get_taxon(conn, last) if last is not None else None
    out = {"final": final, "right": last == answer_id, "guesses_left": max(0, config.TYPED_GUESSES - len(ids)),
           "guess": public(g) if g else None,
           "ladder": ladder(answer_id, last, reveal=final) if (last is not None or final) else []}
    if not final:
        return out
    res = answer_question(question_id, ids[0], typed=True)     # already answered: just the reveal
    res["pick_back"] = state["pick_back"]
    with get_conn() as conn:
        res["guesses"] = [public(get_taxon(conn, t)) if t is not None and get_taxon(conn, t) else None for t in ids]
        wrong = next((t for t in ids if t is not None and t != answer_id), None)
        res["compare"] = ({"right": _choice(get_taxon(conn, answer_id)), "pick": _choice(get_taxon(conn, wrong))}
                          if wrong is not None and get_taxon(conn, wrong) else None)
        if wrong is not None and res.get("chosen") is None:
            res["chosen"] = public(get_taxon(conn, wrong))
    return {**res, **out}
