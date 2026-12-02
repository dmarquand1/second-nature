"""Leaving out introduced species (version 0.6.2) and common species first (0.6.3).

Decks made from a group or a place leave out introduced species by default: iNaturalist is
asked with introduced=false, which drops observations of species its checklists mark as
introduced where they were seen. (0.6.2 also tried leaving out rare visitors by their number
of records; it couldn't tell scarce natives from vagrants, so 0.6.3 took it out.)
New decks introduce the most-observed species first, so new players meet common ones first.
"""
from app import decks, jobs


def test_place_deck_leaves_out_introduced_by_default(fake):
    d = decks.create_deck("UK birds", "place", {"place_id": 6857, "place_name": "United Kingdom"})
    jobs.wait_idle(10)
    calls = [kw for name, kw in fake.calls if name == "species_counts"]
    assert calls[0]["skip_introduced"] is True        # the build (wrong answers can be anything)
    assert jobs.get_job(d["job_id"])["result"]["skipped_introduced"] is True


def test_introduced_can_be_kept(fake):
    decks.create_deck("UK birds", "place", {"place_id": 6857, "skip_introduced": False})
    jobs.wait_idle(10)
    calls = [kw for name, kw in fake.calls if name == "species_counts"]
    assert not any(kw["skip_introduced"] for kw in calls)


def test_new_decks_start_with_common_species(fake):
    d = decks.create_deck("UK birds", "place", {"place_id": 6857})
    jobs.wait_idle(10)
    assert decks.get_deck(d["id"])["new_order"] == "common"
