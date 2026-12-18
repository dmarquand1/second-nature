// Which card to show next, and how answers update the schedule.
// Same rules as app/scheduler.py: due cards mixed with new ones (up to the daily
// limit), then learning cards due within 20 minutes, then practice mode.
IQ.scheduler = (() => {
  const F = IQ.fsrs, cfg = IQ.config, S = IQ.store, U = IQ.util;
  const LEARN_AHEAD_SECONDS = 20 * 60;
  const fsrs = F.make(F.DEFAULT_W, cfg.DESIRED_RETENTION);
  const STATE_FIELDS = ["state", "stability", "difficulty", "due", "last_review", "reps", "lapses",
                        "scheduled_days", "elapsed_days"];

  function ratingFromAnswer(correct, responseMs) {
    if (!correct) return F.AGAIN;
    if (responseMs != null && responseMs < 4000) return F.EASY;
    if (responseMs != null && responseMs > 15000) return F.HARD;
    return F.GOOD;
  }

  // Unix time when today's study day began (local time, DAY_STARTS_AT_HOUR).
  function dayStart(now) {
    const d = new Date((now ?? U.now()) * 1000);
    const start = new Date(d.getFullYear(), d.getMonth(), d.getDate(), cfg.DAY_STARTS_AT_HOUR);
    if (d < start) start.setDate(start.getDate() - 1);
    return start.getTime() / 1000;
  }

  function toState(card) {
    const s = {};
    for (const k of STATE_FIELDS) s[k] = card[k] ?? (["reps", "lapses", "scheduled_days", "elapsed_days", "state"].includes(k) ? 0 : null);
    return s;
  }
  async function saveState(cardId, s) {
    const fields = {};
    for (const k of STATE_FIELDS) fields[k] = s[k];
    await S.update("cards", cardId, fields);
  }
  // FSRS for one answer, except that a right answer to a species that isn't due yet
  // (practice) leaves its schedule alone. Otherwise answering the same species again and
  // again on one day (e.g. "Keep practising" with a tiny deck) multiplies its interval
  // each time: six Easys in a row gave over 2000 days. Wrong answers always count.
  function scheduleWith(f, before, rating, now) {
    if (before.state === F.REVIEW && before.due != null && before.due > now && rating !== F.AGAIN) return { ...before };
    return f.review(before, rating, now);
  }
  const schedule = (before, rating, now) => scheduleWith(fsrs, before, rating, now);
  // Weights tuned to this player (0.15.0, see tune.js), or null for the standard ones. They
  // apply from each species' next answer; nothing is rescheduled.
  const useWeights = (w) => { fsrs.w = (w || F.DEFAULT_W).slice(); };
  // Once (v0.5.4): re-run every species' answers with the rule above, to undo intervals
  // that practice had pushed years away. Species without early practice come out the same.
  async function replayOnce() {
    const KEY = "sn.replayed054";
    try { if (localStorage.getItem(KEY) === "1") return 0; } catch { return 0; }
    const byCard = new Map();
    for (const r of S.all("reviews")) {
      if (!byCard.has(r.card_id)) byCard.set(r.card_id, []);
      byCard.get(r.card_id).push(r);
    }
    let fixed = 0;
    for (const [cardId, revs] of byCard) {
      const card = S.get("cards", cardId);
      if (!card || revs.some((r) => !r.rating || !r.reviewed_at)) continue;
      revs.sort((a, b) => (a.reviewed_at - b.reviewed_at) || (a.id - b.id));
      let st = F.newCard();
      for (const r of revs) st = schedule(st, r.rating, r.reviewed_at);
      if (card.due != null && st.due != null && st.due < card.due - 60) { await saveState(cardId, st); fixed++; }
    }
    try { localStorage.setItem(KEY, "1"); } catch {}
    return fixed;
  }

  async function applyRating(card, rating, now) {
    now = now ?? U.now();
    const before = toState(card);
    const after = schedule(before, rating, now);
    await saveState(card.id, after);
    return [before, after];
  }

  const deckCards = (deckId) => S.where("cards", (c) => c.deck_id === deckId);

  // A new species you've just met (the "meet" card, then a warm-up question that doesn't
  // count): still new to FSRS, but no longer offered as new. It comes back for its first
  // real review a few minutes later, like a learning step.
  const isMet = (c) => c.state === F.NEW && c.met_at != null;
  const metDue = (c) => c.met_at + cfg.MET_AGAIN_SECONDS;
  const dueAt = (c) => (isMet(c) ? metDue(c) : c.due);
  const isFresh = (c) => c.state === F.NEW && c.met_at == null;

  function queueCounts(deckId, now) {
    now = now ?? U.now();
    const deck = S.get("decks", deckId);
    const newPerDay = deck ? deck.new_per_day : cfg.DEFAULT_NEW_PER_DAY;
    const cards = deckCards(deckId);
    const started = cards.filter((c) => !isFresh(c));
    const due = started.filter((c) => dueAt(c) <= now).length;
    const newTotal = cards.filter(isFresh).length;
    const ds = dayStart(now);
    const newToday = new Set(S.where("reviews", (r) => r.deck_id === deckId && r.reviewed_at >= ds &&
      r.card_before && r.card_before.state === F.NEW).map((r) => r.card_id)
      .concat(cards.filter((c) => c.met_at != null && c.met_at >= ds).map((c) => c.id))).size;
    const later = started.filter((c) => dueAt(c) > now).map(dueAt);
    return {
      due, new_available: Math.max(0, Math.min(newTotal, newPerDay - newToday)), new_total: newTotal,
      new_today: newToday, new_per_day: newPerDay, next_due: later.length ? Math.min(...later) : null,
    };
  }

  // Sort a deck's new cards for its "New species order" setting (same as app/scheduler.py
  // order_new). Ties, and species we know nothing about yet, are in a fixed shuffled order
  // (so the warm-up can prepare the species the quiz will actually pick next).
  const RELATED = [["genus_id", 1.0], ["family_id", 0.6], ["order_id", 0.3]];
  function orderNew(deckId, rows, order) {
    const mix = (r) => Number((BigInt(r.id) * 2654435761n) % 4294967296n);
    rows = [...rows].sort((a, b) => mix(a) - mix(b));
    if (order === "random" || !rows.length) return rows;
    const by = (key) => (a, b) => { const x = key(a), y = key(b);
      for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] < y[i] ? -1 : 1; return 0; };
    if (order === "added") return rows.sort((a, b) => a.id - b.id);
    const tx = (r) => S.get("taxa", r.taxon_id) || {};
    if (order === "common" || order === "rare") {
      // Group and place decks were added most-seen-in-the-place first, which beats
      // worldwide counts (a vagrant can be common somewhere else).
      if (["taxon", "place"].includes((S.get("decks", deckId) || {}).source_type)) {
        return rows.sort((a, b) => (order === "common" ? a.id - b.id : b.id - a.id));
      }
      const sign = order === "common" ? -1 : 1;
      return rows.sort(by((r) => [tx(r).obs_count == null ? 1 : 0, sign * (tx(r).obs_count || 0)]));
    }
    const started = deckCards(deckId).filter((c) => c.state !== F.NEW);
    if (order === "grouped") {         // finish the groups you've started, then the next, genus by genus
      const fams = new Set(started.map((c) => tx(c).family_id).filter(Boolean));
      const gens = new Set(started.map((c) => tx(c).genus_id).filter(Boolean));
      return rows.sort(by((r) => { const t = tx(r); return [fams.has(t.family_id) ? 0 : 1, gens.has(t.genus_id) ? 0 : 1,
        t.order_id || 0, t.family_id || 0, t.genus_id || 0, t.name || ""]; }));
    }
    if (order === "varied") {          // groups you've seen least of first
      const seen = { order_id: new Map(), family_id: new Map(), genus_id: new Map() };
      for (const c of started) for (const k in seen) { const v = tx(c)[k]; if (v) seen[k].set(v, (seen[k].get(v) || 0) + 1); }
      return rows.sort(by((r) => ["order_id", "family_id", "genus_id"].map((k) => seen[k].get(tx(r)[k]) || 0)));
    }
    // "hard" / "easy": relatives of the species you find hardest / know best first (FSRS difficulty 1-10).
    const best = { genus_id: new Map(), family_id: new Map(), order_id: new Map() };
    for (const c of started) {
      const d = c.difficulty ?? 5.5;
      const w = order === "hard" ? (d - 1) / 9 : (10 - d) / 9;
      for (const [k] of RELATED) { const v = tx(c)[k]; if (v) best[k].set(v, Math.max(best[k].get(v) || 0, w)); }
    }
    const score = (r) => Math.max(0, ...RELATED.map(([k, rel]) => (best[k].get(tx(r)[k]) || 0) * rel));
    return rows.sort(by((r) => [-score(r)]));
  }

  function pickNextCard(deckId, { now, practice = false } = {}) {
    now = now ?? U.now();
    const qs = S.where("questions", (q) => q.deck_id === deckId);
    const lastId = qs.length ? qs.reduce((a, b) => (b.id > a.id ? b : a)).card_id : null;
    const pending = new Set(qs.filter((q) => !q.answered && q.created_at > now - cfg.PREFETCH_PENDING_MINUTES * 60)
      .map((q) => q.card_id));
    const avoid = new Set([...pending, lastId]);
    const first = (rows) => { const others = rows.filter((r) => !avoid.has(r.id)); return (others.length ? others : rows)[0] || null; };
    const byDue = (a, b) => (dueAt(a) - dueAt(b)) || (a.id - b.id);

    const cards = deckCards(deckId);
    const due = cards.filter((c) => !isFresh(c) && dueAt(c) <= now).sort(byDue);
    const counts = queueCounts(deckId, now);
    const newRows = counts.new_available > 0
      ? orderNew(deckId, cards.filter(isFresh), (S.get("decks", deckId) || {}).new_order || "random") : [];

    const freshDue = due.filter((r) => !avoid.has(r.id));
    let freshNew = newRows.filter((r) => !avoid.has(r.id));
    const ahead = cards.filter((c) => (c.state === F.LEARNING || c.state === F.RELEARNING || isMet(c)) &&
      dueAt(c) <= now + LEARN_AHEAD_SECONDS).sort(byDue);
    // Test sooner: once MAX_NEW_IN_PROGRESS new species are met or being learned (or about to
    // be met in a question prepared ahead), quiz on those before meeting another.
    const inProgress = cards.filter((c) => c.state === F.LEARNING || c.state === F.RELEARNING || isMet(c) ||
      (isFresh(c) && pending.has(c.id))).length;
    if (inProgress >= cfg.MAX_NEW_IN_PROGRESS && ahead.some((c) => !avoid.has(c.id))) freshNew = [];
    if (freshDue.length && freshNew.length) {
      if (U.random() < counts.new_available / (counts.new_available + freshDue.length)) return freshNew[0];
      return freshDue[0];
    }
    if (freshDue.length || freshNew.length) return (freshDue.length ? freshDue : freshNew)[0];

    if (practice) {
      // "Keep practising" once nothing is due (0.10.1): a species still being learned comes first
      // if it's really due now; otherwise every studied species takes its turn, the one asked
      // longest ago first, so practice goes round the whole deck. (Before 0.10.1 it took the few
      // due soonest, which were the same 3 species being learned, over and over.)
      const dueNow = ahead.filter((c) => !avoid.has(c.id) && (dueAt(c) ?? 0) <= now);
      if (dueNow.length) return dueNow[0];
      const lastAsked = new Map();
      for (const q of qs) lastAsked.set(q.card_id, Math.max(lastAsked.get(q.card_id) || 0, q.created_at || 0));
      const studied = cards.filter((c) => !isFresh(c)).sort((a, b) =>
        ((lastAsked.get(a.id) || 0) - (lastAsked.get(b.id) || 0)) || ((dueAt(a) ?? 0) - (dueAt(b) ?? 0)) || (a.id - b.id));
      if (studied.length) return first(studied);
      const soonest = [...cards].sort((a, b) => (isFresh(a) - isFresh(b)) ||
        ((dueAt(a) ?? 0) - (dueAt(b) ?? 0)) || (a.id - b.id)).slice(0, 5);
      return first(soonest);
    }
    return ahead.length ? first(ahead) : null;
  }

  // After a mix-up (0.9.10): the species you wrongly picked, if it's in this deck and already
  // learned, comes back within PICK_BACK_SECONDS. Only its due time moves: its score (FSRS
  // stability and difficulty) is untouched, so it's judged on a real answer when it comes back.
  // Species still being learned are coming back soon anyway, and new ones are left alone.
  // True if the pick is a learned species in this deck (so it's coming back soon).
  async function bringPickBack(deckId, taxonId, now = U.now()) {
    const soon = now + cfg.PICK_BACK_SECONDS;
    const cards = S.where("cards", (c) => c.deck_id === deckId && c.taxon_id === taxonId && c.state === F.REVIEW);
    for (const c of cards) if (c.due == null || c.due > soon) await S.update("cards", c.id, { due: soon });
    return cards.length > 0;
  }

  return { fsrs, schedule, scheduleWith, useWeights, replayOnce, bringPickBack, LEARN_AHEAD_SECONDS, ratingFromAnswer, dayStart, toState, saveState, applyRating,
           queueCounts, orderNew, pickNextCard, isMet, isFresh };
})();
