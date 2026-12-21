"""Deck warm-up: get everything a question needs ready before you study.

For each species in the deck (the ones you'll see soonest first) it fetches:
  * taxonomy (genus / family / order)
  * the pool of research-grade observations
  * the look-alike candidates for the next photo (similar species, congeners,
    same family nearby)
  * the photos themselves, for the next WARMUP_IMAGES_FOR_NEXT species

Everything is cached, so once a deck is warm, questions come almost entirely
from your own computer.
"""
import json

from . import config, images, jobs
from .db import get_conn
from .distractors import pick_distractors, prepare_candidates
from .inat_client import InatError
from .quiz import _photo_url, build_intro, fill_pools_batched, next_observation
from .taxa import ensure_details, ensure_details_many, ensure_obs_counts


def _cards_in_study_order(deck_id: int) -> list[dict]:
    """Species due soonest, then new ones in the deck's "New species order"."""
    import random
    from .scheduler import order_new
    with get_conn() as conn:
        started = [dict(r) for r in conn.execute(
            "SELECT * FROM cards WHERE deck_id = ? AND state != 0 ORDER BY due, id", (deck_id,))]
        new = [dict(r) for r in conn.execute("SELECT * FROM cards WHERE deck_id = ? AND state = 0", (deck_id,))]
        deck = conn.execute("SELECT new_order FROM decks WHERE id = ?", (deck_id,)).fetchone()
        new = order_new(conn, deck_id, new, (deck["new_order"] if deck else None) or "random", random.Random())
    return started + new


@jobs.handler("warmup")
def warmup_deck(job_id: int, deck_id: int, params: dict, progress) -> dict:
    with get_conn() as conn:
        deck = conn.execute("SELECT * FROM decks WHERE id = ?", (deck_id,)).fetchone()
    if not deck:
        return {}
    all_cards = _cards_in_study_order(deck_id)
    # Photos and look-alikes for the next few species only: a big deck would otherwise mean
    # thousands of requests. The rest are prepared as you get to them.
    cards = all_cards[: config.WARMUP_SPECIES_AHEAD]
    total = len(cards)
    progress(0, total, "Getting photos and look-alikes ready", force=True)
    failed = removed = 0
    lookalike_ids: set[int] = set()     # pick the photo (0.17.0): lookalikes whose photos to fetch
    ids = [c["taxon_id"] for c in all_cards]
    # Batched first: taxonomy for 30 species per request, photo pools for 10 per request.
    try:
        progress(0, total, "Fetching taxonomy for all species", force=True)
        ensure_details_many(ids)
        if deck["new_order"] in ("common", "rare"):
            ensure_obs_counts(deck_id)
        progress(0, total, "Fetching photos for all species", force=True)
        fill_pools_batched([c["taxon_id"] for c in cards], deck["place_id"])
    except InatError:
        pass   # fall back to one-by-one below
    for i, card in enumerate(cards, start=1):
        if jobs.build_waiting():
            # A new deck is waiting to be built: let it go first, then carry on from scratch
            # (what's done so far is saved, so the second run is quick).
            jobs.submit("warmup", deck_id, {})
            return {"species": total, "failed": failed, "paused": True}
        try:
            ensure_details(card["taxon_id"])
            obs = next_observation(card["taxon_id"], deck["place_id"], bool(deck["hide_dead"]), deck["photo_choice"])
            if not obs:
                from .decks import drop_no_photo_species
                drop_no_photo_species(deck_id, card["taxon_id"])
                removed += 1
            if obs and deck["answer_mode"] != "typed":     # typed answers have no wrong options to prepare
                prepare_candidates(card["taxon_id"], deck_id, deck["place_id"],
                                   obs["latitude"], obs["longitude"], needed=deck["num_choices"] - 1)
                if deck["answer_mode"] == "photos":        # pick the photo (0.17.0): the lookalikes' photos too
                    picks = pick_distractors(card["taxon_id"], deck["num_choices"] - 1 + config.PHOTO_SPARE_LOOKALIKES,
                                             deck_id=deck_id, place_id=deck["place_id"],
                                             lat=obs["latitude"], lng=obs["longitude"])
                    lookalike_ids.update(d["id"] for d in picks)
            if obs:
                if i <= config.WARMUP_IMAGES_FOR_NEXT:
                    photos = json.loads(obs["photos"])[: config.MAX_PHOTOS_PER_QUESTION]
                    images.prefetch([_photo_url(p["url"], "medium") for p in photos])
                    # A new species gets a "meet" card first: download its photos and lookalikes too.
                    if card["state"] == 0 and card.get("met_at") is None and deck["introduce_new"]:
                        intro = build_intro(card, deck, obs, raw_urls=True)
                        images.prefetch([p["url"] for p in intro["photos"]] + [x["photo_url"] for x in intro["lookalikes"]])
        except InatError:
            failed += 1
        progress(i, total, f"Ready: {i} of {total} species")
    # Pick the photo: photos of the lookalikes too, 10 species per request (any that come back
    # with too few are fetched one by one when a question needs them).
    if lookalike_ids:
        try:
            fill_pools_batched(list(lookalike_ids), deck["place_id"])
        except InatError:
            pass
    progress(total, total, force=True)
    return {"species": total, "failed": failed, "no_photos": removed}


def start(deck_id: int) -> int:
    return jobs.submit("warmup", deck_id, {}, dedupe=True)


def status(deck_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM jobs WHERE deck_id = ? AND kind = 'warmup' ORDER BY id DESC LIMIT 1", (deck_id,)
        ).fetchone()
    return jobs.get_job(row["id"]) if row else None
