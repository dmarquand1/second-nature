"""Which card to show next, and how answers update the schedule (FSRS).

Queue order, like Anki:
  1. cards that are due (learning steps and reviews), most overdue first,
     mixed in with
  2. new species, up to the deck's daily new-card limit, in the order the
     deck asks for (see order_new),
  3. learning cards that will be due within 20 minutes ("learn ahead"),
  4. nothing: you're done for now. Practice mode keeps going with the
     cards that are due soonest. A right answer to a species that isn't due yet
     is practice: it doesn't change when the species comes back (see schedule).
"""
import datetime as dt
import json
import random
import time

from . import config
from .fsrs import AGAIN, EASY, FSRS, GOOD, HARD, LEARNING, NEW, RELEARNING, REVIEW, CardState

RATING_AGAIN, RATING_HARD, RATING_GOOD, RATING_EASY = AGAIN, HARD, GOOD, EASY
LEARN_AHEAD_SECONDS = 20 * 60

fsrs = FSRS(desired_retention=config.DESIRED_RETENTION)


def schedule(before: CardState, rating: int, now: float) -> CardState:
    """FSRS for one answer, except that a right answer to a species that isn't due
    yet (practice) leaves its schedule alone. Otherwise answering the same species
    again and again on one day (e.g. "Keep practising" with a tiny deck) multiplies
    its interval each time: six Easys in a row gave over 2000 days. Wrong answers
    always count."""
    if before.state == REVIEW and before.due is not None and before.due > now and rating != AGAIN:
        return CardState(**vars(before))
    return fsrs.review(before, rating, now)


def rating_from_answer(correct: bool, response_ms: int | None = None) -> int:
    """Suggested rating for a multiple-choice answer. You can change it on the reveal."""
    if not correct:
        return AGAIN
    if response_ms is not None and response_ms < 4000:
        return EASY
    if response_ms is not None and response_ms > 15000:
        return HARD
    return GOOD


def day_start(now: float | None = None) -> float:
    """Unix time when today's study day began (local time, DAY_STARTS_AT_HOUR)."""
    now_dt = dt.datetime.fromtimestamp(now or time.time())
    start = now_dt.replace(hour=config.DAY_STARTS_AT_HOUR, minute=0, second=0, microsecond=0)
    if now_dt < start:
        start -= dt.timedelta(days=1)
    return start.timestamp()


# ---- card <-> database ----------------------------------------------------
def to_state(card: dict) -> CardState:
    return CardState(
        state=card["state"], stability=card["stability"], difficulty=card["difficulty"],
        due=card["due"], last_review=card["last_review"], reps=card["reps"], lapses=card["lapses"],
        scheduled_days=card["scheduled_days"] or 0.0, elapsed_days=card["elapsed_days"] or 0.0,
    )


def state_json(s: CardState) -> str:
    return json.dumps(s.__dict__)


def save_state(conn, card_id: int, s: CardState) -> None:
    conn.execute(
        """UPDATE cards SET state = ?, stability = ?, difficulty = ?, due = ?, last_review = ?,
                            reps = ?, lapses = ?, scheduled_days = ?, elapsed_days = ?
           WHERE id = ?""",
        (s.state, s.stability, s.difficulty, s.due, s.last_review, s.reps, s.lapses,
         s.scheduled_days, s.elapsed_days, card_id),
    )


def apply_rating(conn, card: dict, rating: int, now: float | None = None) -> tuple[str, str]:
    """Run FSRS for one answer and save it. Returns (state_before, state_after) as JSON."""
    now = now or time.time()
    before = to_state(card)
    after = schedule(before, rating, now)
    save_state(conn, card["id"], after)
    return state_json(before), state_json(after)


def restore_state(conn, card_id: int, before_json: str) -> CardState:
    s = CardState(**json.loads(before_json))
    save_state(conn, card_id, s)
    return s


# ---- the queue ------------------------------------------------------------
# A new species you've just met (the "meet" card, then a warm-up question that doesn't
# count) is still new to FSRS but no longer offered as new: it comes back for its first
# real review a few minutes later, like a learning step. In SQL:
FRESH = "(state = 0 AND met_at IS NULL)"                                    # never seen
DUE_AT = f"(CASE WHEN state = 0 THEN met_at + {config.MET_AGAIN_SECONDS} ELSE due END)"


def queue_counts(conn, deck_id: int, now: float | None = None) -> dict:
    now = now or time.time()
    deck = conn.execute("SELECT new_per_day FROM decks WHERE id = ?", (deck_id,)).fetchone()
    new_per_day = deck["new_per_day"] if deck else config.DEFAULT_NEW_PER_DAY
    due = conn.execute(
        f"SELECT COUNT(*) FROM cards WHERE deck_id = ? AND NOT {FRESH} AND {DUE_AT} <= ?", (deck_id, now)
    ).fetchone()[0]
    new_total = conn.execute(f"SELECT COUNT(*) FROM cards WHERE deck_id = ? AND {FRESH}", (deck_id,)).fetchone()[0]
    ds = day_start(now)
    new_today = conn.execute(
        """SELECT COUNT(*) FROM (
             SELECT card_id FROM reviews
              WHERE deck_id = ? AND reviewed_at >= ? AND json_extract(card_before, '$.state') = ?
             UNION SELECT id FROM cards WHERE deck_id = ? AND met_at >= ?)""",
        (deck_id, ds, NEW, deck_id, ds),
    ).fetchone()[0]
    next_due = conn.execute(
        f"SELECT MIN({DUE_AT}) FROM cards WHERE deck_id = ? AND NOT {FRESH} AND {DUE_AT} > ?", (deck_id, now)
    ).fetchone()[0]
    new_available = max(0, min(new_total, new_per_day - new_today))
    return {
        "due": due,
        "new_available": new_available,
        "new_total": new_total,
        "new_today": new_today,
        "new_per_day": new_per_day,
        "next_due": next_due,
    }


# How related two species are, for the "hard", "easy" and "varied" orders.
_RELATED = (("genus_id", 1.0), ("family_id", 0.6), ("order_id", 0.3))


def order_new(conn, deck_id: int, new_rows: list[dict], order: str, rng: random.Random) -> list[dict]:
    """Sort a deck's new cards for the deck's "New species order" setting.

    Ties (and species we know nothing about yet) are in a fixed shuffled order, so the
    warm-up can prepare the species the quiz will actually pick next."""
    rows = sorted(new_rows, key=lambda r: (r["id"] * 2654435761) % 2**32)
    if order == "random" or not rows:
        return rows
    if order == "added":
        return sorted(rows, key=lambda r: r["id"])
    taxa = {r["id"]: dict(r) for r in conn.execute(
        "SELECT t.* FROM taxa t JOIN cards c ON c.taxon_id = t.id WHERE c.deck_id = ?", (deck_id,))}
    tx = lambda r: taxa.get(r["taxon_id"], {})        # noqa: E731
    if order in ("common", "rare"):
        # Group and place decks were added most-seen-in-the-place first, which beats
        # worldwide counts (a vagrant can be common somewhere else).
        src = conn.execute("SELECT source_type FROM decks WHERE id = ?", (deck_id,)).fetchone()
        if src and src["source_type"] in ("taxon", "place"):
            return sorted(rows, key=lambda r: r["id"] * (1 if order == "common" else -1))
        sign = -1 if order == "common" else 1
        # Species whose count we don't know yet go last.
        return sorted(rows, key=lambda r: (tx(r).get("obs_count") is None, sign * (tx(r).get("obs_count") or 0)))

    started = [dict(r) for r in conn.execute(
        "SELECT taxon_id, difficulty, state FROM cards WHERE deck_id = ? AND state != ?", (deck_id, NEW))]
    if order == "grouped":
        # Finish the groups you've started, then the next group, genus by genus.
        fams = {tx(c).get("family_id") for c in started} - {None}
        gens = {tx(c).get("genus_id") for c in started} - {None}
        return sorted(rows, key=lambda r: (tx(r).get("family_id") not in fams, tx(r).get("genus_id") not in gens,
                                           tx(r).get("order_id") or 0, tx(r).get("family_id") or 0,
                                           tx(r).get("genus_id") or 0, tx(r).get("name", "")))
    if order == "varied":
        # Groups you've seen least of first, so you get a broad sweep before the fine detail.
        seen = {k: {} for k, _ in _RELATED}
        for c in started:
            for k, _ in _RELATED:
                if tx(c).get(k):
                    seen[k][tx(c)[k]] = seen[k].get(tx(c)[k], 0) + 1
        return sorted(rows, key=lambda r: tuple(seen[k].get(tx(r).get(k), 0) for k in ("order_id", "family_id", "genus_id")))

    # "hard" / "easy": relatives of the species you find hardest / know best come first.
    # FSRS difficulty runs from 1 (easy) to 10 (hard).
    best = {k: {} for k, _ in _RELATED}
    for c in started:
        d = c["difficulty"] if c["difficulty"] is not None else 5.5
        w = (d - 1) / 9 if order == "hard" else (10 - d) / 9
        for k, _ in _RELATED:
            if tx(c).get(k):
                best[k][tx(c)[k]] = max(best[k].get(tx(c)[k], 0), w)

    def score(r):
        return max((best[k].get(tx(r).get(k), 0) * rel for k, rel in _RELATED), default=0)
    return sorted(rows, key=lambda r: -score(r))


def pick_next_card(conn, deck_id: int, rng: random.Random | None = None, now: float | None = None,
                   practice: bool = False) -> dict | None:
    rng = rng or random.Random()
    now = now or time.time()
    last = conn.execute(
        "SELECT card_id FROM questions WHERE deck_id = ? ORDER BY id DESC LIMIT 1", (deck_id,)
    ).fetchone()
    last_id = last["card_id"] if last else None
    # Cards already in a question prepared ahead (not answered yet) are avoided,
    # so preloading 2-3 questions doesn't give you the same species twice.
    pending = {r[0] for r in conn.execute(
        "SELECT card_id FROM questions WHERE deck_id = ? AND answered = 0 AND created_at > ?",
        (deck_id, now - config.PREFETCH_PENDING_MINUTES * 60),
    ).fetchall()}
    avoid = pending | {last_id}

    def first(rows):
        rows = [dict(r) for r in rows]
        others = [r for r in rows if r["id"] not in avoid]
        return (others or rows)[0] if rows else None

    due = conn.execute(
        f"SELECT * FROM cards WHERE deck_id = ? AND NOT {FRESH} AND {DUE_AT} <= ? ORDER BY {DUE_AT}",
        (deck_id, now),
    ).fetchall()
    counts = queue_counts(conn, deck_id, now)
    new_rows = []
    if counts["new_available"] > 0:
        new_rows = conn.execute(f"SELECT * FROM cards WHERE deck_id = ? AND {FRESH}", (deck_id,)).fetchall()
        deck_row = conn.execute("SELECT new_order FROM decks WHERE id = ?", (deck_id,)).fetchone()
        new_rows = order_new(conn, deck_id, [dict(r) for r in new_rows],
                             (deck_row["new_order"] if deck_row else None) or "random", rng)

    ahead = [dict(r) for r in conn.execute(
        f"""SELECT * FROM cards WHERE deck_id = ? AND (state IN (?, ?) OR (state = 0 AND met_at IS NOT NULL))
              AND {DUE_AT} <= ? ORDER BY {DUE_AT}""",
        (deck_id, LEARNING, RELEARNING, now + LEARN_AHEAD_SECONDS),
    ).fetchall()]

    # Mix due and new cards in proportion to how many of each are left.
    due = [dict(r) for r in due]
    fresh_due = [r for r in due if r["id"] not in avoid]
    fresh_new = [r for r in new_rows if r["id"] not in avoid]
    # Test sooner: once MAX_NEW_IN_PROGRESS new species are met or being learned (or about to be
    # met in a question prepared ahead), quiz on those before meeting another.
    in_progress = conn.execute(
        "SELECT id, state, met_at FROM cards WHERE deck_id = ? AND (state IN (?, ?) OR state = 0)",
        (deck_id, LEARNING, RELEARNING)).fetchall()
    n_in_progress = sum(1 for c in in_progress
                        if c["state"] != NEW or c["met_at"] is not None or c["id"] in pending)
    if n_in_progress >= config.MAX_NEW_IN_PROGRESS and any(c["id"] not in avoid for c in ahead):
        fresh_new = []
    if fresh_due and fresh_new:
        if rng.random() < counts["new_available"] / (counts["new_available"] + len(fresh_due)):
            return fresh_new[0]
        return fresh_due[0]
    if fresh_due or fresh_new:
        return (fresh_due or fresh_new)[0]

    if practice:
        return _practice_card(conn, deck_id, ahead, avoid, now, first)
    return first(ahead) if ahead else None


def _practice_card(conn, deck_id: int, ahead: list[dict], avoid: set, now: float, first) -> dict | None:
    """"Keep practising" once nothing is due (0.10.1). A species still being learned comes first
    if it's really due now. Otherwise every species you've studied takes its turn, the one
    asked longest ago first, so practice goes round the whole deck. (Before 0.10.1 it took the
    few due soonest, which were the same 3 species being learned, over and over.)"""
    def due_at(c):
        return (c["met_at"] or 0) + config.MET_AGAIN_SECONDS if c["state"] == NEW else (c["due"] or 0)
    due_now = [c for c in ahead if c["id"] not in avoid and due_at(c) <= now]
    if due_now:
        return due_now[0]
    studied = conn.execute(
        f"""SELECT cards.*, (SELECT MAX(created_at) FROM questions q WHERE q.card_id = cards.id) AS last_asked
              FROM cards WHERE deck_id = ? AND NOT {FRESH}
             ORDER BY COALESCE(last_asked, 0), {DUE_AT}, id""", (deck_id,)).fetchall()
    if studied:
        return first(studied)
    # Nothing studied yet: the species due soonest (new ones last).
    soonest = conn.execute(
        f"SELECT * FROM cards WHERE deck_id = ? ORDER BY {FRESH}, {DUE_AT} LIMIT 5", (deck_id,)).fetchall()
    return first(soonest)


def bring_pick_back(conn, deck_id: int, taxon_id: int, now: float | None = None) -> bool:
    """After a mix-up (0.9.10): the species you wrongly picked, if it's in this deck and already
    learned, comes back within PICK_BACK_SECONDS. Only its due time moves: its score (FSRS
    stability and difficulty) is untouched, so it's judged on a real answer when it comes back.
    Species still being learned are coming back soon anyway, and new ones are left alone.
    Returns True if the pick is a learned species in this deck (so it's coming back soon)."""
    now = now or time.time()
    soon = now + config.PICK_BACK_SECONDS
    rows = conn.execute("SELECT id, due FROM cards WHERE deck_id = ? AND taxon_id = ? AND state = ?",
                        (deck_id, taxon_id, REVIEW)).fetchall()
    for r in rows:
        if r["due"] is None or r["due"] > soon:
            conn.execute("UPDATE cards SET due = ? WHERE id = ?", (soon, r["id"]))
    return bool(rows)
