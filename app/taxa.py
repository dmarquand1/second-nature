"""Store and look up taxa locally (names, photos, genus/family/order ids)."""
import html
import json
import re
import time
from urllib.parse import quote

from .db import get_conn
from .inat_client import get_client


def _photo(t: dict) -> str | None:
    p = t.get("default_photo") or {}
    return p.get("medium_url") or p.get("square_url") or p.get("url")


def short_summary(text: str | None) -> str | None:
    """The start of a Wikipedia summary as plain text: tags and [1]-style notes removed, cut
    at a sentence end before about 450 characters. Same as IQ.util.shortSummary (website)."""
    t = re.sub(r"</?(p|br|div|li)[^>]*>", " ", str(text or ""), flags=re.I)
    t = html.unescape(re.sub(r"<[^>]*>", "", t))
    t = re.sub(r"\s+", " ", re.sub(r"\[\d+\]", "", t)).strip()
    if len(t) <= 450:
        return t or None
    cut = t[:450]
    end = cut.rfind(". ")
    return cut[: end + 1] if end > 150 else re.sub(r"\s+\S*$", "", cut) + "…"


def upsert_taxon(conn, t: dict) -> None:
    """Save the basic fields of an iNat taxon object (from any endpoint)."""
    conn.execute(
        """
        INSERT INTO taxa (id, name, common_name, rank, iconic_taxon_name, ancestor_ids,
                          photo_url, wikipedia_url, obs_count, summary, photo_attribution, photo_license, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            name = excluded.name,
            common_name = COALESCE(excluded.common_name, taxa.common_name),
            rank = excluded.rank,
            iconic_taxon_name = COALESCE(excluded.iconic_taxon_name, taxa.iconic_taxon_name),
            ancestor_ids = COALESCE(excluded.ancestor_ids, taxa.ancestor_ids),
            photo_url = COALESCE(excluded.photo_url, taxa.photo_url),
            wikipedia_url = COALESCE(excluded.wikipedia_url, taxa.wikipedia_url),
            obs_count = COALESCE(excluded.obs_count, taxa.obs_count),
            summary = COALESCE(excluded.summary, taxa.summary),
            photo_attribution = CASE WHEN excluded.photo_url IS NOT NULL THEN excluded.photo_attribution ELSE taxa.photo_attribution END,
            photo_license = CASE WHEN excluded.photo_url IS NOT NULL THEN excluded.photo_license ELSE taxa.photo_license END,
            updated_at = excluded.updated_at
        """,
        (
            t["id"], t["name"], t.get("preferred_common_name"), t.get("rank"),
            t.get("iconic_taxon_name"),
            json.dumps(t["ancestor_ids"]) if t.get("ancestor_ids") else None,
            _photo(t), t.get("wikipedia_url"), t.get("observations_count"),
            short_summary(t.get("wikipedia_summary")), (t.get("default_photo") or {}).get("attribution"),
            (t.get("default_photo") or {}).get("license_code"), time.time(),
        ),
    )


RANKS = ("genus", "family", "order")

# IUCN Red List categories, by the number iNaturalist gives them ("iucn" field).
RED_LIST = {5: ("DD", "Data Deficient"), 10: ("LC", "Least Concern"), 20: ("NT", "Near Threatened"),
            30: ("VU", "Vulnerable"), 40: ("EN", "Endangered"), 50: ("CR", "Critically Endangered"),
            60: ("EW", "Extinct in the Wild"), 70: ("EX", "Extinct")}
_BY_CODE = {code.lower(): n for n, (code, _) in RED_LIST.items()}


def red_list(t: dict) -> dict | None:
    """The species' global IUCN Red List status, from iNat's conservation_statuses.
    National or regional lists are left out: only the worldwide assessment says whether
    a species is threatened with extinction."""
    for cs in t.get("conservation_statuses") or []:
        if cs.get("place") or cs.get("place_id") or "iucn" not in (cs.get("authority") or "").lower():
            continue
        n = cs.get("iucn") if cs.get("iucn") in RED_LIST else _BY_CODE.get((cs.get("status") or "").lower())
        if n is None:
            continue
        code, label = RED_LIST[n]
        url = cs.get("url") if str(cs.get("url") or "").startswith("http") else None
        return {"code": code, "label": label, "threatened": 30 <= n <= 50,
                "url": url or f"https://www.iucnredlist.org/search?query={quote(t.get('name') or '')}"}
    return None


def _save_details(t: dict, rank_of: dict[int, tuple[str, int]] | None = None) -> None:
    """Store a taxon with its genus/family/order ids.
    Uses t["ancestors"] when iNat includes it, otherwise `rank_of` (ancestor id -> rank)."""
    ids = dict.fromkeys(RANKS)
    if t.get("ancestors"):
        for a in t["ancestors"]:
            if a.get("rank") in ids:
                ids[a["rank"]] = a["id"]
    elif rank_of:
        for aid in t.get("ancestor_ids") or []:
            rank = rank_of.get(aid)
            if rank in ids:
                ids[rank] = aid
    with get_conn() as conn:
        upsert_taxon(conn, t)
        conn.execute(
            "UPDATE taxa SET genus_id = ?, family_id = ?, order_id = ?, red_list = ?, details_fetched = 1 WHERE id = ?",
            (ids["genus"], ids["family"], ids["order"], json.dumps(red_list(t)), t["id"]),
        )


def ensure_details(taxon_id: int) -> dict:
    """Make sure we know the genus/family/order of a taxon. Returns the DB row as dict."""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM taxa WHERE id = ?", (taxon_id,)).fetchone()
    if row and row["details_fetched"]:
        return dict(row)
    ensure_details_many([taxon_id])
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM taxa WHERE id = ?", (taxon_id,)).fetchone()
    return dict(row) if row else {}


def ensure_details_many(taxon_ids: list[int]) -> int:
    """Fetch genus/family/order for many taxa at once: 30 per iNaturalist request
    instead of one request each. Returns how many were fetched."""
    with get_conn() as conn:
        done = {r[0] for r in conn.execute(
            f"SELECT id FROM taxa WHERE details_fetched = 1 AND id IN ({','.join('?' * len(taxon_ids))})",
            list(taxon_ids)).fetchall()} if taxon_ids else set()
    todo = [int(t) for t in dict.fromkeys(taxon_ids) if int(t) not in done]
    if not todo:
        return 0
    client = get_client()
    found = client.taxa_by_ids(todo)
    # If iNat left out the ancestor list, look the ancestors up too (also batched,
    # and shared: all thrushes have the same genus, family and order).
    missing = {aid for t in found if not t.get("ancestors") for aid in (t.get("ancestor_ids") or [])
               if aid != t["id"]}
    rank_of = {}
    if missing:
        rank_of = {a["id"]: a.get("rank") for a in client.taxa_by_ids(sorted(missing))}
    for t in found:
        _save_details(t, rank_of)
    return len(found)


def get_taxon(conn, taxon_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM taxa WHERE id = ?", (taxon_id,)).fetchone()
    return dict(row) if row else None


def public(t: dict) -> dict:
    """The fields the frontend needs to show a taxon."""
    return {
        "id": t["id"],
        "name": t["name"],
        "common_name": t.get("common_name"),
        "rank": t.get("rank"),
        "photo_url": t.get("photo_url"),
        "url": f"https://www.inaturalist.org/taxa/{t['id']}",
        "wikipedia_url": t.get("wikipedia_url"),
        "red_list": red_list_of(t),
    }


def red_list_of(t: dict) -> dict | None:
    """The saved Red List status of a taxa row (stored as JSON)."""
    rl = t.get("red_list")
    return json.loads(rl) if isinstance(rl, str) else rl


def ensure_obs_counts(deck_id: int) -> int:
    """Look up how often each species in the deck has been observed on iNaturalist,
    for species saved before version 0.4.6 (30 per request). Used by the common/rare orders."""
    with get_conn() as conn:
        todo = [r[0] for r in conn.execute(
            """SELECT t.id FROM cards c JOIN taxa t ON t.id = c.taxon_id
               WHERE c.deck_id = ? AND t.obs_count IS NULL""", (deck_id,)).fetchall()]
    if not todo:
        return 0
    found = get_client().taxa_by_ids(todo)
    with get_conn() as conn:
        for t in found:
            if t.get("observations_count") is not None:
                conn.execute("UPDATE taxa SET obs_count = ? WHERE id = ?", (t["observations_count"], t["id"]))
    return len(found)
