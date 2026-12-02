"""Leaving out introduced species and rare visitors (version 0.6.2).

Decks made from a group or a place leave out, by default:
  * introduced species: iNaturalist is asked with introduced=false, which drops observations
    of species its checklists mark as introduced where they were seen;
  * rare visitors (vagrants, place decks only): species with under RARE_VISITOR_SHARE of all
    the records listed. The cut-off scales with the place, and at least
    MIN_SPECIES_AFTER_FILTER species are always kept, so a small place doesn't lose them all.
"""
from app import config, decks, jobs


def _counts(*numbers):
    return [{"count": n, "taxon": {"id": i, "name": f"Species {i}", "preferred_common_name": None}}
            for i, n in enumerate(numbers, start=1)]


def test_rare_visitors_are_the_tail(monkeypatch):
    monkeypatch.setattr(config, "MIN_SPECIES_AFTER_FILTER", 2)
    # 1,000,000 records in all: the cut-off is 50.
    kept, rare = decks.drop_rare_visitors(_counts(600_000, 399_000, 900, 60, 30, 10))
    assert [c["count"] for c in kept] == [600_000, 399_000, 900, 60]
    assert [c["count"] for c in rare] == [30, 10]


def test_small_place_keeps_its_species():
    # A small reserve: everything has few records, but nothing is rare *for the place*.
    kept, rare = decks.drop_rare_visitors(_counts(30, 12, 5, 2, 1))
    assert len(kept) == 5 and rare == []


def test_never_fewer_than_the_minimum(monkeypatch):
    monkeypatch.setattr(config, "MIN_SPECIES_AFTER_FILTER", 3)
    kept, rare = decks.drop_rare_visitors(_counts(10_000_000, 1, 1, 1, 1))
    assert len(kept) == 3 and len(rare) == 2


def test_place_deck_leaves_out_introduced_by_default(fake):
    d = decks.create_deck("UK birds", "place", {"place_id": 6857, "place_name": "United Kingdom"})
    jobs.wait_idle(10)
    calls = [kw for name, kw in fake.calls if name == "species_counts"]
    assert calls[0]["skip_introduced"] is True        # the build (wrong answers can be anything)
    result = jobs.get_job(d["job_id"])["result"]
    assert result["skipped_introduced"] is True and result["rare_visitors"] == []


def test_both_can_be_turned_off(fake, monkeypatch):
    monkeypatch.setattr(config, "RARE_VISITOR_SHARE", 0.5)     # would drop almost everything
    d = decks.create_deck("UK birds", "place", {"place_id": 6857, "skip_introduced": False,
                                                "skip_rare_visitors": False})
    jobs.wait_idle(10)
    calls = [kw for name, kw in fake.calls if name == "species_counts"]
    assert not any(kw["skip_introduced"] for kw in calls)
    assert decks.get_deck(d["id"])["num_cards"] == 7
    assert "rare_visitors" not in jobs.get_job(d["job_id"])["result"]


def test_group_deck_without_a_place_keeps_rare_species(fake, monkeypatch):
    monkeypatch.setattr(config, "RARE_VISITOR_SHARE", 0.5)
    d = decks.create_deck("Turdus", "taxon", {"taxon_id": 12716, "limit": 3})
    jobs.wait_idle(10)
    assert decks.get_deck(d["id"])["num_cards"] == 3
