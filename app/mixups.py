"""Mix-ups: species you answered wrongly, and what you picked instead.

A multiple-choice answer has one pick. A typed answer (0.12.0) can have up to
config.TYPED_GUESSES wrong guesses: the first is the review's chosen_taxon_id, the
later ones are in reviews.more_picks. All of them count as mix-ups (stats page, the
"how you did today" pairs, and the lookalikes chosen as wrong answers).
Same as IQ.util.wrongPicks in static/local/config.js."""
import json


def wrong_picks(r) -> list[int]:
    """The species wrongly picked in one review row (empty if it was right)."""
    if r["correct"]:
        return []
    more = json.loads(r["more_picks"]) if r["more_picks"] else []
    return [t for t in [r["chosen_taxon_id"], *more] if t is not None and t != r["taxon_id"]]


def mixups(conn, deck_id: int | None = None) -> list[dict]:
    """Every mix-up as {taxon_id, chosen_taxon_id, reviewed_at, deck_id}, oldest first."""
    sql = "SELECT taxon_id, chosen_taxon_id, more_picks, correct, reviewed_at, deck_id FROM reviews WHERE correct = 0"
    args: tuple = ()
    if deck_id is not None:
        sql += " AND deck_id = ?"
        args = (deck_id,)
    out = []
    for r in conn.execute(sql + " ORDER BY reviewed_at", args).fetchall():
        for pick in wrong_picks(r):
            out.append({"taxon_id": r["taxon_id"], "chosen_taxon_id": pick,
                        "reviewed_at": r["reviewed_at"], "deck_id": r["deck_id"]})
    return out
