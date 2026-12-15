"""Numbers for the Stats page: progress, struggles, mix-ups, upcoming reviews.

Everything comes from the `cards` (FSRS state) and `reviews` (answer log) tables.
Pass a deck id for one deck, or None for all decks.
"""
import datetime as dt
import time

from . import config
from .db import get_conn
from .images import local_url
from .mixups import mixups
from .scheduler import day_start

MATURE_DAYS = 21          # like Anki: a card is "mature" when its interval/stability passes 3 weeks


def _day_key(ts: float) -> str:
    """Study-day (starting DAY_STARTS_AT_HOUR) that a timestamp belongs to, as YYYY-MM-DD."""
    d = dt.datetime.fromtimestamp(ts) - dt.timedelta(hours=config.DAY_STARTS_AT_HOUR)
    return d.date().isoformat()


def _streak(days: set[str], today: str) -> int:
    """Consecutive study days ending today (or yesterday, if you haven't studied yet today)."""
    d = dt.date.fromisoformat(today)
    if today not in days:
        d -= dt.timedelta(days=1)
    n = 0
    while d.isoformat() in days:
        n += 1
        d -= dt.timedelta(days=1)
    return n


def _taxon(row, prefix="") -> dict:
    return {"id": row[f"{prefix}id"], "name": row[f"{prefix}name"], "common_name": row[f"{prefix}common_name"],
            "photo_url": local_url(row[f"{prefix}photo_url"])}


def overview(deck_id: int | None = None, now: float | None = None, days: int = 30) -> dict:
    now = now or time.time()
    deck_sql = "" if deck_id is None else " AND deck_id = ?"
    deck_args = () if deck_id is None else (deck_id,)
    today = _day_key(now)

    with get_conn() as conn:
        rev = conn.execute(f"SELECT reviewed_at, correct, response_ms FROM reviews WHERE 1=1{deck_sql}",
                           deck_args).fetchall()

        cards = conn.execute(f"SELECT state, stability, due FROM cards WHERE 1=1{deck_sql}", deck_args).fetchall()

        struggles = conn.execute(
            f"""SELECT t.id, t.name, t.common_name, t.photo_url, c.deck_id, d.name AS deck_name,
                       c.lapses, c.difficulty, c.stability,
                       COUNT(r.id) AS seen, SUM(r.correct) AS right
                FROM cards c JOIN taxa t ON t.id = c.taxon_id JOIN decks d ON d.id = c.deck_id
                JOIN reviews r ON r.card_id = c.id
                WHERE 1=1{deck_sql.replace('deck_id', 'c.deck_id')}
                GROUP BY c.id HAVING seen >= 2 AND seen > right
                ORDER BY (seen - right) * 1.0 / seen DESC, (seen - right) DESC, c.difficulty DESC
                LIMIT 15""", deck_args).fetchall()

        # Mix-ups, counting every wrong typed guess too (0.12.0, see app/mixups.py).
        pairs: dict[tuple, dict] = {}
        for m in mixups(conn, deck_id):
            p = pairs.setdefault((m["taxon_id"], m["chosen_taxon_id"]), {"n": 0, "last": 0.0})
            p["n"] += 1
            p["last"] = max(p["last"], m["reviewed_at"])
        confusions = []
        for (a, b), p in sorted(pairs.items(), key=lambda kp: (-kp[1]["n"], -kp[1]["last"])):
            ra = conn.execute("SELECT id, name, common_name, photo_url FROM taxa WHERE id = ?", (a,)).fetchone()
            rb = conn.execute("SELECT id AS b_id, name AS b_name, common_name AS b_common_name, "
                              "photo_url AS b_photo_url FROM taxa WHERE id = ?", (b,)).fetchone()
            if ra and rb:
                confusions.append({**dict(ra), **dict(rb), "n": p["n"], "last": p["last"]})
            if len(confusions) >= 15:
                break

        strongest = conn.execute(
            f"""SELECT t.id, t.name, t.common_name, t.photo_url, c.stability
                FROM cards c JOIN taxa t ON t.id = c.taxon_id
                WHERE c.state = 2{deck_sql.replace('deck_id', 'c.deck_id')}
                ORDER BY c.stability DESC LIMIT 10""", deck_args).fetchall()

        per_deck = []
        if deck_id is None:
            for d in conn.execute("SELECT id, name FROM decks ORDER BY name").fetchall():
                r = conn.execute("SELECT COUNT(*), COALESCE(SUM(correct), 0) FROM reviews WHERE deck_id = ?",
                                 (d["id"],)).fetchone()
                c = conn.execute(
                    """SELECT COUNT(*), SUM(state != 0), SUM(state = 2 AND stability >= ?),
                              SUM(state != 0 AND due <= ?) FROM cards WHERE deck_id = ?""",
                    (MATURE_DAYS, now, d["id"])).fetchone()
                per_deck.append({"id": d["id"], "name": d["name"], "species": c[0], "studied": c[1] or 0,
                                 "mature": c[2] or 0, "due": c[3] or 0, "reviews": r[0],
                                 "accuracy": round(r[1] / r[0], 3) if r[0] else None})

    # Totals
    total = len(rev)
    right = sum(r["correct"] for r in rev)
    study_days = {_day_key(r["reviewed_at"]) for r in rev}
    today_rev = [r for r in rev if r["reviewed_at"] >= day_start(now)]
    totals = {
        "reviews": total,
        "correct": right,
        "accuracy": round(right / total, 3) if total else None,
        "days_studied": len(study_days),
        "streak": _streak(study_days, today),
        "today_reviews": len(today_rev),
        "today_accuracy": round(sum(r["correct"] for r in today_rev) / len(today_rev), 3) if today_rev else None,
        "minutes": round(sum(min(r["response_ms"] or 0, 120000) for r in rev) / 60000),
    }

    # Reviews per day, last `days` days (oldest first)
    by_day = {}
    for r in rev:
        k = _day_key(r["reviewed_at"])
        b = by_day.setdefault(k, [0, 0])
        b[0] += 1
        b[1] += r["correct"]
    t0 = dt.date.fromisoformat(today)
    daily = []
    for i in range(days - 1, -1, -1):
        k = (t0 - dt.timedelta(days=i)).isoformat()
        n, c = by_day.get(k, (0, 0))
        daily.append({"date": k, "reviews": n, "correct": c})

    # Card states
    states = {"new": 0, "learning": 0, "young": 0, "mature": 0}
    for c in cards:
        if c["state"] == 0:
            states["new"] += 1
        elif c["state"] in (1, 3):
            states["learning"] += 1
        elif (c["stability"] or 0) >= MATURE_DAYS:
            states["mature"] += 1
        else:
            states["young"] += 1

    # Upcoming reviews: day 0 is today including anything overdue
    end_today = day_start(now) + 86400
    forecast = [0] * 14
    for c in cards:
        if c["state"] == 0 or c["due"] is None:
            continue
        i = 0 if c["due"] < end_today else int((c["due"] - end_today) // 86400) + 1
        if i < 14:
            forecast[i] += 1
    forecast = [{"day": i, "date": (t0 + dt.timedelta(days=i)).isoformat(), "due": n} for i, n in enumerate(forecast)]

    return {
        "deck_id": deck_id,
        "totals": totals,
        "daily": daily,
        "states": states,
        "forecast": forecast,
        "struggles": [{**_taxon(r), "deck_id": r["deck_id"], "deck_name": r["deck_name"], "seen": r["seen"],
                       "right": r["right"], "accuracy": round(r["right"] / r["seen"], 3), "lapses": r["lapses"],
                       "difficulty": round(r["difficulty"], 1) if r["difficulty"] else None}
                      for r in struggles],
        "confusions": [{"answer": _taxon(r), "chosen": _taxon(r, "b_"), "count": r["n"], "last": r["last"]}
                       for r in confusions],
        "strongest": [{**_taxon(r), "stability_days": round(r["stability"])} for r in strongest],
        "per_deck": per_deck,
    }


def today_summary(deck_id: int, now: float | None = None) -> dict:
    """How today went in one deck, for the "all done for now" screen (0.11.0).

    * new: species you met today (meet card or first answer).
    * easy: species answered today, right every time and never slow (no Hard or Again).
    * hard: species you got wrong today, or were slow on (rated Hard).
    * pairs: two species you have mixed up at least CONFUSED_PAIR_MIN times in this deck,
      counting both ways round and all your history, most recently mixed up first.
    The first guess at a brand-new species isn't counted (it isn't a review).
    """
    now = now or time.time()
    ds = day_start(now)
    cap = config.SUMMARY_LIST_MAX
    with get_conn() as conn:
        deck = conn.execute("SELECT scientific_names FROM decks WHERE id = ?", (deck_id,)).fetchone()
        rev = conn.execute(
            """SELECT taxon_id, chosen_taxon_id, correct, rating, response_ms, reviewed_at,
                      json_extract(card_before, '$.state') AS before_state
               FROM reviews WHERE deck_id = ? AND reviewed_at >= ? ORDER BY reviewed_at""",
            (deck_id, ds)).fetchall()
        met = [r[0] for r in conn.execute(
            "SELECT taxon_id FROM cards WHERE deck_id = ? AND met_at >= ? ORDER BY met_at", (deck_id, ds))]
        mixed = mixups(conn, deck_id)      # every wrong typed guess counts too (0.12.0)

        taxa: dict[int, dict] = {}

        def taxon(tid: int) -> dict | None:
            if tid not in taxa:
                row = conn.execute("SELECT id, name, common_name, photo_url FROM taxa WHERE id = ?", (tid,)).fetchone()
                taxa[tid] = _taxon(row) if row else None
            return taxa[tid]

        # New today, in the order you met them.
        new_ids = list(dict.fromkeys(met + [r["taxon_id"] for r in rev if r["before_state"] == 0]))

        # Easy and hard, from today's answers.
        per: dict[int, dict] = {}
        for r in rev:
            p = per.setdefault(r["taxon_id"], {"seen": 0, "wrong": 0, "slow": 0, "ms": []})
            p["seen"] += 1
            p["wrong"] += 0 if r["correct"] else 1
            p["slow"] += 1 if r["correct"] and r["rating"] == 2 else 0
            if r["response_ms"]:
                p["ms"].append(r["response_ms"])
        fastest = lambda tid: min(per[tid]["ms"]) if per[tid]["ms"] else 10 ** 9
        easy = sorted((t for t, p in per.items() if not p["wrong"] and not p["slow"]), key=fastest)
        hard = sorted((t for t, p in per.items() if p["wrong"] or p["slow"]),
                      key=lambda t: (-per[t]["wrong"], -per[t]["slow"], -fastest(t)))

        # Pairs that keep getting mixed up (either way round, all history in this deck).
        pairs: dict[tuple, dict] = {}
        for r in mixed:
            a, b = sorted((r["taxon_id"], r["chosen_taxon_id"]))
            p = pairs.setdefault((a, b), {"n": 0, "last": 0.0})
            p["n"] += 1
            p["last"] = max(p["last"], r["reviewed_at"])
        keep = sorted(((k, p) for k, p in pairs.items() if p["n"] >= config.CONFUSED_PAIR_MIN),
                      key=lambda kp: (kp[1]["last"] < ds, -kp[1]["n"], -kp[1]["last"]))

        def named(ids):
            out = [taxon(t) for t in ids]
            return [t for t in out if t]

        new = named(new_ids)
        easy_t, hard_t = named(easy), named(hard)
        hard_t = [{**t, "wrong": per[t["id"]]["wrong"], "slow": per[t["id"]]["slow"] > 0} for t in hard_t]
        pair_list = []
        for (a, b), p in keep:
            ta, tb = taxon(a), taxon(b)
            if ta and tb:
                pair_list.append({"a": ta, "b": tb, "count": p["n"], "today": p["last"] >= ds})
            if len(pair_list) >= config.SUMMARY_PAIRS_MAX:
                break
    return {
        "deck_id": deck_id,
        "scientific_names": bool(deck["scientific_names"]) if deck else False,
        "answered": len(rev),
        "right": sum(r["correct"] for r in rev),
        "new": new[:cap], "new_count": len(new),
        "easy": easy_t[:cap], "easy_count": len(easy_t),
        "hard": hard_t[:cap], "hard_count": len(hard_t),
        "pairs": pair_list,
    }
