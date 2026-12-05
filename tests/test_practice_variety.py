"""Keep practising goes round the whole deck (version 0.10.1).

Reported on the iNaturalist forum: after "All done for now", Keep practising showed the same
3 species over and over. Practice took the few species due soonest, which were the ones still
being learned (up to 3 at a time). Now a species being learned only comes first when it's
really due; otherwise the studied species take turns, the one asked longest ago first.
"""
import time

from app import db, quiz
from tests.conftest import make_deck

ALL = ("Turdus merula", "Song Thrush", "Mistle Thrush", "Redwing", "Fieldfare", "European Robin",
       "Common Nightingale")


def _set_up(deck_id):
    """4 species learned (due in weeks), 3 being learned (due in 15 minutes): nothing due now."""
    now = time.time()
    with db.get_conn() as conn:
        ids = [r[0] for r in conn.execute("SELECT id FROM cards WHERE deck_id = ? ORDER BY id", (deck_id,))]
        for i, cid in enumerate(ids):
            learning = i < 3
            conn.execute("UPDATE cards SET state = ?, due = ?, stability = ?, difficulty = 5, reps = 2, last_review = ? WHERE id = ?",
                         (1 if learning else 2, now + (900 if learning else 30 * 86400), 0.5 if learning else 30, now - 60, cid))
    return ids


def test_practice_goes_round_every_studied_species(fake):
    d = make_deck(species=ALL, introduce_new=False)
    ids = _set_up(d["id"])
    assert len(ids) == 7
    seen = []
    for _ in range(14):
        q = quiz.next_question(d["id"], practice=True)
        assert not q.get("done")
        with db.get_conn() as conn:
            seen.append(conn.execute("SELECT card_id FROM questions WHERE id = ?", (q["question_id"],)).fetchone()[0])
        quiz.answer_question(q["question_id"], q["choices"][0]["id"])
    assert set(seen[:7]) == set(ids), "the first 7 practice questions should be 7 different species"
    assert all(a != b for a, b in zip(seen, seen[1:])), "never the same species twice in a row"
