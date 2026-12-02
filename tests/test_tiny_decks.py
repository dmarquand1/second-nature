"""Tiny decks and practice: answering the same species again and again doesn't
push its next review years away, and a deck that's still finding its species waits
until it has a few (v0.5.4)."""
import time

import pytest

from app import config, quiz
from app.db import get_conn
from app.fsrs import REVIEW, CardState
from app.scheduler import schedule
from tests.conftest import make_deck


def test_practice_does_not_push_the_next_review_away():
    now = time.time()
    card = CardState(state=REVIEW, stability=10, difficulty=5, due=now + 5 * 86400, last_review=now - 86400, reps=3)
    for _ in range(10):                                   # "Easy" ten times while it isn't due
        card = schedule(card, 4, now)
        now += 60
    assert card.due < time.time() + 6 * 86400            # unchanged (it was 5 days away)


def test_wrong_answers_in_practice_still_count():
    now = time.time()
    card = CardState(state=REVIEW, stability=10, difficulty=5, due=now + 5 * 86400, last_review=now - 86400, reps=3)
    after = schedule(card, 1, now)
    assert after.due < now + 86400 and after.lapses == 1


def test_due_species_are_scheduled_as_usual():
    now = time.time()
    card = CardState(state=REVIEW, stability=10, difficulty=5, due=now - 60, last_review=now - 10 * 86400, reps=3)
    assert schedule(card, 3, now).due > now + 5 * 86400


def test_deck_still_finding_species_waits_for_a_few(fake):
    d = make_deck()
    with get_conn() as conn:
        ids = [r[0] for r in conn.execute("SELECT id FROM cards WHERE deck_id = ?", (d["id"],))]
        conn.execute(f"DELETE FROM cards WHERE id IN ({','.join('?' * len(ids[1:]))})", ids[1:])   # 1 species left
        conn.execute("INSERT INTO jobs (kind, deck_id, status, params, created_at) VALUES ('build', ?, 'running', '{}', ?)",
                     (d["id"], time.time()))
    with pytest.raises(quiz.QuizError, match="still finding its species"):
        quiz.next_question(d["id"])
    with get_conn() as conn:                              # build finished: a 1-species deck is allowed
        conn.execute("UPDATE jobs SET status = 'done' WHERE deck_id = ?", (d["id"],))
    assert quiz.next_question(d["id"]).get("question_id")
    assert config.MIN_SPECIES_TO_STUDY == 4


def test_interrupted_build_carries_on_when_the_app_starts(fake):
    import json
    from app import decks, jobs
    d = make_deck(species=("Turdus merula",))
    with get_conn() as conn:
        conn.execute("INSERT INTO jobs (kind, deck_id, status, params, created_at) VALUES ('build', ?, 'interrupted', ?, ?)",
                     (d["id"], json.dumps({"source_type": "list", "species": ["Turdus merula", "Song Thrush", "Redwing"]}),
                      time.time()))
    assert decks.resume_interrupted_builds() == 1
    assert jobs.wait_idle(10)
    assert decks.get_deck(d["id"])["num_cards"] == 3
    assert decks.resume_interrupted_builds() == 0        # finished now: nothing to carry on
