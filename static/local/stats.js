// Numbers for the Stats page, like app/stats.py.
IQ.stats = (() => {
  const S = IQ.store, U = IQ.util, cfg = IQ.config, T = IQ.taxa, Sch = IQ.scheduler;
  const MATURE_DAYS = 21;
  const r3 = (x) => Math.round(x * 1000) / 1000;
  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

  // Study day (starting DAY_STARTS_AT_HOUR) a timestamp belongs to, as YYYY-MM-DD.
  const dayKey = (ts) => iso(new Date((ts - cfg.DAY_STARTS_AT_HOUR * 3600) * 1000));
  const addDays = (key, n) => { const [y, m, d] = key.split("-").map(Number); return iso(new Date(y, m - 1, d + n)); };

  function streak(days, today) {
    let d = days.has(today) ? today : addDays(today, -1), n = 0;
    while (days.has(d)) { n++; d = addDays(d, -1); }
    return n;
  }

  const tx = (t) => ({ id: t.id, name: t.name, common_name: t.common_name ?? null, photo_url: T.photoFor(t) });

  function overview(deckId = null, now = null, days = 30) {
    now = now ?? U.now();
    const inDeck = (r) => deckId == null || r.deck_id === deckId;
    const today = dayKey(now);
    const rev = S.where("reviews", inDeck);
    const cards = S.where("cards", inDeck);
    const cardById = new Map(cards.map((c) => [c.id, c]));

    // Struggles: species seen at least twice with at least one miss.
    const perCard = new Map();
    for (const r of rev) {
      const p = perCard.get(r.card_id) || { seen: 0, right: 0 };
      p.seen++; p.right += r.correct ? 1 : 0;
      perCard.set(r.card_id, p);
    }
    const struggles = [...perCard].map(([cid, p]) => ({ c: cardById.get(cid), ...p }))
      .filter((x) => x.c && x.seen >= 2 && x.seen > x.right && S.get("taxa", x.c.taxon_id))
      .sort((a, b) => ((b.seen - b.right) / b.seen - (a.seen - a.right) / a.seen) ||
        ((b.seen - b.right) - (a.seen - a.right)) || ((b.c.difficulty || 0) - (a.c.difficulty || 0)))
      .slice(0, 15)
      .map((x) => ({ ...tx(S.get("taxa", x.c.taxon_id)), deck_id: x.c.deck_id, deck_name: (S.get("decks", x.c.deck_id) || {}).name,
                     seen: x.seen, right: x.right, accuracy: r3(x.right / x.seen), lapses: x.c.lapses,
                     difficulty: x.c.difficulty ? Math.round(x.c.difficulty * 10) / 10 : null }));

    const pairs = new Map();
    for (const r of rev) {
      for (const pick of U.wrongPicks(r)) {         // every wrong typed guess counts too (0.12.0)
        const k = `${r.taxon_id}:${pick}`;
        const p = pairs.get(k) || { a: r.taxon_id, b: pick, n: 0, last: 0 };
        p.n++; p.last = Math.max(p.last, r.reviewed_at);
        pairs.set(k, p);
      }
    }
    const confusions = [...pairs.values()].filter((p) => S.get("taxa", p.a) && S.get("taxa", p.b))
      .sort((x, y) => (y.n - x.n) || (y.last - x.last)).slice(0, 15)
      .map((p) => ({ answer: tx(S.get("taxa", p.a)), chosen: tx(S.get("taxa", p.b)), count: p.n, last: p.last }));

    const strongest = cards.filter((c) => c.state === 2 && S.get("taxa", c.taxon_id))
      .sort((a, b) => b.stability - a.stability).slice(0, 10)
      .map((c) => ({ ...tx(S.get("taxa", c.taxon_id)), stability_days: Math.round(c.stability) }));

    const perDeck = deckId != null ? [] : S.all("decks").sort((a, b) => (a.name < b.name ? -1 : 1)).map((d) => {
      const rs = S.where("reviews", (r) => r.deck_id === d.id), cs = S.where("cards", (c) => c.deck_id === d.id);
      const right = rs.filter((r) => r.correct).length;
      return { id: d.id, name: d.name, species: cs.length, studied: cs.filter((c) => c.state !== 0).length,
               mature: cs.filter((c) => c.state === 2 && c.stability >= MATURE_DAYS).length,
               due: cs.filter((c) => c.state !== 0 && c.due <= now).length, reviews: rs.length,
               accuracy: rs.length ? r3(right / rs.length) : null };
    });

    const total = rev.length, right = rev.filter((r) => r.correct).length;
    const studyDays = new Set(rev.map((r) => dayKey(r.reviewed_at)));
    const ds = Sch.dayStart(now);
    const todayRev = rev.filter((r) => r.reviewed_at >= ds);
    const totals = {
      reviews: total, correct: right, accuracy: total ? r3(right / total) : null, days_studied: studyDays.size,
      streak: streak(studyDays, today), today_reviews: todayRev.length,
      today_accuracy: todayRev.length ? r3(todayRev.filter((r) => r.correct).length / todayRev.length) : null,
      minutes: Math.round(rev.reduce((n, r) => n + Math.min(r.response_ms || 0, 120000), 0) / 60000),
    };

    const byDay = new Map();
    for (const r of rev) { const k = dayKey(r.reviewed_at); const b = byDay.get(k) || [0, 0]; b[0]++; b[1] += r.correct ? 1 : 0; byDay.set(k, b); }
    const daily = [];
    for (let i = days - 1; i >= 0; i--) { const k = addDays(today, -i); const [n, c] = byDay.get(k) || [0, 0]; daily.push({ date: k, reviews: n, correct: c }); }

    const states = { new: 0, learning: 0, young: 0, mature: 0 };
    for (const c of cards) {
      if (c.state === 0) states.new++;
      else if (c.state === 1 || c.state === 3) states.learning++;
      else if ((c.stability || 0) >= MATURE_DAYS) states.mature++;
      else states.young++;
    }

    const endToday = ds + 86400;
    const fc = new Array(14).fill(0);
    for (const c of cards) {
      if (c.state === 0 || c.due == null) continue;
      const i = c.due < endToday ? 0 : Math.floor((c.due - endToday) / 86400) + 1;
      if (i < 14) fc[i]++;
    }
    const forecast = fc.map((n, i) => ({ day: i, date: addDays(today, i), due: n }));

    return { deck_id: deckId, totals, daily, states, forecast, struggles, confusions, strongest, per_deck: perDeck };
  }

  // How today went in one deck, for the "all done for now" screen (like app/stats.py today_summary).
  function today(deckId, now = null) {
    now = now ?? U.now();
    const ds = Sch.dayStart(now), cap = cfg.SUMMARY_LIST_MAX;
    const deck = S.get("decks", deckId) || {};
    const all = S.where("reviews", (r) => r.deck_id === deckId);
    const rev = all.filter((r) => r.reviewed_at >= ds).sort((a, b) => a.reviewed_at - b.reviewed_at);
    const met = S.where("cards", (c) => c.deck_id === deckId && c.met_at != null && c.met_at >= ds)
      .sort((a, b) => a.met_at - b.met_at).map((c) => c.taxon_id);
    const newIds = [...new Set(met.concat(rev.filter((r) => r.card_before && r.card_before.state === 0).map((r) => r.taxon_id)))];

    const per = new Map();
    for (const r of rev) {
      const p = per.get(r.taxon_id) || { seen: 0, wrong: 0, slow: 0, ms: [] };
      p.seen++; if (!r.correct) p.wrong++; if (r.correct && r.rating === 2) p.slow++;
      if (r.response_ms) p.ms.push(r.response_ms);
      per.set(r.taxon_id, p);
    }
    const fastest = (t) => (per.get(t).ms.length ? Math.min(...per.get(t).ms) : 1e9);
    const easy = [...per.keys()].filter((t) => !per.get(t).wrong && !per.get(t).slow).sort((a, b) => fastest(a) - fastest(b));
    const hard = [...per.keys()].filter((t) => per.get(t).wrong || per.get(t).slow)
      .sort((a, b) => (per.get(b).wrong - per.get(a).wrong) || (per.get(b).slow - per.get(a).slow) || (fastest(b) - fastest(a)));

    const pairs = new Map();
    for (const r of all) {
      for (const pick of U.wrongPicks(r)) {         // every wrong typed guess counts too (0.12.0)
        const [a, b] = [r.taxon_id, pick].sort((x, y) => x - y);
        const p = pairs.get(`${a}:${b}`) || { a, b, n: 0, last: 0 };
        p.n++; p.last = Math.max(p.last, r.reviewed_at);
        pairs.set(`${a}:${b}`, p);
      }
    }
    const pairList = [...pairs.values()].filter((p) => p.n >= cfg.CONFUSED_PAIR_MIN && S.get("taxa", p.a) && S.get("taxa", p.b))
      .sort((x, y) => ((x.last < ds) - (y.last < ds)) || (y.n - x.n) || (y.last - x.last))
      .slice(0, cfg.SUMMARY_PAIRS_MAX)
      .map((p) => ({ a: tx(S.get("taxa", p.a)), b: tx(S.get("taxa", p.b)), count: p.n, today: p.last >= ds }));

    const named = (ids) => ids.filter((t) => S.get("taxa", t)).map((t) => tx(S.get("taxa", t)));
    const nw = named(newIds), ez = named(easy);
    const hd = named(hard).map((t) => ({ ...t, wrong: per.get(t.id).wrong, slow: per.get(t.id).slow > 0 }));
    return {
      deck_id: deckId, scientific_names: !!deck.scientific_names,
      answered: rev.length, right: rev.filter((r) => r.correct).length,
      new: nw.slice(0, cap), new_count: nw.length, easy: ez.slice(0, cap), easy_count: ez.length,
      hard: hd.slice(0, cap), hard_count: hd.length, pairs: pairList,
    };
  }

  return { overview, today, dayKey };
})();
