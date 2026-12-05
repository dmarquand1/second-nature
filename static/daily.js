// Daily challenge (0.10.0): the same 10 wildlife photos for everyone each day, then a
// result to share, Wordle-style. No server, no accounts, no leaderboard: every player's
// browser works out the same set from the date alone, and results stay in the browser.
//
// How everyone gets the same set without a server:
//   1. The date picks the theme: a worldwide group from static/daily-themes.json (0.10.2: made by
//      tools/find_daily_themes.py, e.g. "Ocelots and allies of the world"), or, until that list
//      exists, one of the ready-made gallery decks (static/gallery.json). Since 0.10.8 challenge #1 uses the list too.
//      Each theme comes once before any comes again, in an order shuffled from the date.
//   2. The theme's most-observed species (from iNaturalist) are put in an order that comes
//      from mixing the date with each species' id ("hashing"). The first ten that have a
//      usable photo are the questions. A species dropping in or out of the list only
//      changes things if it would have been one of the ten.
//   3. For each species, the date gives a number, and the question uses the observation
//      whose iNaturalist id is just below it. New observations always get higher ids, so
//      this stays the same all day, for everyone.
//   4. The wrong answers are the theme's species most closely related to the right one
//      (same genus, then family...), with ties settled by the date again.
// The day is the player's own calendar day, like Wordle.
//
// Nothing here touches your decks or your spaced repetition schedule.
const Daily = (() => {
  const FIRST_DAY = "2026-12-05";    // challenge #1
  const QUESTIONS = 10, CHOICES = 4;
  const ID_RANGE = [2e6, 2.4e8];     // observation ids to aim at (all long since taken)
  const OPEN = ["cc0", "cc-by", "cc-by-nc", "cc-by-sa", "cc-by-nd", "cc-by-nc-sa", "cc-by-nc-nd"];
  const KEY = "sn.daily", RESULTS = "sn.dailyResults";

  const pad = (n) => String(n).padStart(2, "0");
  function today(d) {
    if (!d && Daily.todayForTests) return Daily.todayForTests;
    d = d || new Date();
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; }
  const dayNumber = (key) => { const [y, m, d] = key.split("-").map(Number); return Math.round(Date.UTC(y, m - 1, d) / 864e5); };
  const number = (key) => dayNumber(key) - dayNumber(FIRST_DAY) + 1;

  // A number from 0 to 1 that depends only on the text (FNV-1a hash, then mixed).
  function rnd(text) {
    let h = 0x811c9dc5;
    for (let i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 0x01000193); }
    h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d); h ^= h >>> 12; h = Math.imul(h, 0x297a2d39); h ^= h >>> 15;
    return (h >>> 0) / 4294967296;
  }
  const byHash = (list, label) => list.slice().sort((a, b) => rnd(label(a)) - rnd(label(b)));

  // ---- the theme ---------------------------------------------------------------
  const MIN_WORLD_THEMES = 7;          // fewer than this in daily-themes.json: use the gallery
  let galleryThemes = null, worldThemes = null;
  async function loadWorldThemes() {
    if (Daily.worldForTests) return Daily.worldForTests;
    if (worldThemes) return worldThemes;
    try {
      const v = (window.IQ && IQ.VERSION) || "";
      const r = await fetch(new URL(`static/daily-themes.json?v=${v}`, document.baseURI));
      worldThemes = r.ok ? ((await r.json()).themes || []).filter((t) => t.id && t.taxon_id && t.name) : [];
    } catch { worldThemes = []; }
    return worldThemes;
  }
  // The themes a given day picks from: the list in daily-themes.json (from challenge #1, 0.10.8),
  // or the gallery decks if that list has too few themes.
  async function themes(key = today()) {
    if (Daily.themesForTests) return Daily.themesForTests;
    const world = await loadWorldThemes();
    if (world.length >= MIN_WORLD_THEMES) return world;
    if (!galleryThemes) galleryThemes = (await loadGallery()).sections.flatMap((s) => s.decks);
    return galleryThemes;
  }
  // Difficulty (0.10.4): each theme in daily-themes.json has a level, shown with it, so players
  // know what to expect. Days aren't tied to a level: the shuffle mixes them all.
  const LEVEL_LABEL = { easy: "Easy", medium: "Medium", hard: "Hard", expert: "Expert" };

  function themeFor(key, list) {
    const n = number(key) - 1, len = list.length;          // challenge #1 starts the first cycle
    const cycle = Math.floor(n / len), i = ((n % len) + len) % len;
    const shuffled = byHash(list, (g) => `theme|${cycle}|${g.id}`);
    if (!list.some((t) => LEVEL_LABEL[t.level])) return shuffled[i];
    // With levels: take turns between them (in a shuffled order each round), so easy, medium,
    // hard and expert days come mixed, rather than, say, five hard ones in a row.
    const byLevel = Object.keys(LEVEL_LABEL).map((lv) => shuffled.filter((t) => t.level === lv))
      .concat([shuffled.filter((t) => !LEVEL_LABEL[t.level])]).filter((g) => g.length);
    const order = [];
    for (let round = 0; order.length < len; round++) {
      for (const g of byHash(byLevel, (g) => `round|${cycle}|${round}|${g[0].id}`)) if (g[round]) order.push(g[round]);
    }
    return order[i];
  }
  async function resolveTheme(g) {
    if (Daily.resolveForTests) return Daily.resolveForTests(g);
    return resolveGalleryDeck(g);
  }

  // ---- talking to iNaturalist -----------------------------------------------------
  // On the website, through the same polite client as everything else (one request a
  // second, cached, backs off when busy). In the local app, straight from this browser.
  let lastRequest = 0;
  async function inat(path, params, kind) {
    if (window.IQ && IQ.inat) return IQ.inat.get(path, params, kind);
    const wait = Math.max(0, lastRequest + 1000 - Date.now());
    lastRequest = Date.now() + wait;
    if (wait) await new Promise((r) => setTimeout(r, wait));
    const qs = Object.entries(params).filter(([, v]) => v != null).map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join("&");
    const res = await fetch(`https://api.inaturalist.org/v1${path}?${qs}`, { headers: { Accept: "application/json" } });
    if (!res.ok) throw new Error("iNaturalist didn't answer just now. Wait a minute, then try again.");
    return res.json();
  }

  const isDead = (o) => (o.annotations || []).some((a) => a.controlled_attribute_id === 17 && a.controlled_value_id === 19);
  const size = (url, s) => { for (const x of ["square", "small", "medium", "large", "thumb", "original"]) url = url.split(`/${x}.`).join(`/${s}.`); return url; };
  function licence(code) {
    code = (code || "").toLowerCase();
    if (code === "cc0") return { license_name: "CC0", license_url: "https://creativecommons.org/publicdomain/zero/1.0/" };
    const parts = code.slice(3);
    return { license_name: "CC " + parts.toUpperCase(), license_url: `https://creativecommons.org/licenses/${parts}/4.0/` };
  }
  // What a question keeps of an observation: open-licence photos only, alive, with a photo.
  function usable(o) {
    if (!o || isDead(o)) return null;
    const photos = (o.photos || []).filter((p) => p.url && OPEN.includes((p.license_code || "").toLowerCase())).slice(0, 4)
      .map((p) => ({ url: size(p.url, "medium"), large: size(p.url, "large"), attribution: p.attribution || null, ...licence(p.license_code) }));
    if (!photos.length) return null;
    let lat = null, lng = null;
    if (o.location) { const [a, b] = String(o.location).split(",").map(Number); if (!isNaN(a) && !isNaN(b)) { lat = a; lng = b; } }
    return { id: o.id, uri: `https://www.inaturalist.org/observations/${o.id}`, observed_on: o.observed_on || null, photos,
             location: { lat, lng, place_guess: o.place_guess || null, obscured: !!o.obscured, accuracy_m: o.positional_accuracy || null } };
  }
  async function observationFor(key, sp, placeId) {
    const aim = Math.floor(ID_RANGE[0] + rnd(`${key}|obs|${sp.id}`) * (ID_RANGE[1] - ID_RANGE[0]));
    const base = { taxon_id: sp.id, place_id: placeId, quality_grade: "research", photos: "true",
                   photo_license: OPEN.join(","), order_by: "id", per_page: 5 };
    for (const extra of [{ id_below: aim, order: "desc" }, { id_above: aim, order: "asc" }]) {
      const r = await inat("/observations", { ...base, ...extra }, "observations");
      for (const o of r.results || []) { const q = usable(o); if (q) return q; }
    }
    return null;
  }
  // The wrong answers: the 3 closest relatives (hard and expert themes); medium themes 2 of
  // them and one other from the theme; easy themes 1 and two others (0.10.4).
  const CLOSE = { easy: 1, medium: 2, hard: 3, expert: 3 };
  function choicesFor(key, sp, pool, level = "hard") {
    const anc = new Set(sp.ancestor_ids || []);
    const shared = (t) => (t.ancestor_ids || []).filter((a) => anc.has(a)).length;
    const tie = (a, b) => rnd(`${key}|wrong|${sp.id}|${a.id}`) - rnd(`${key}|wrong|${sp.id}|${b.id}`);
    const rest = pool.filter((t) => t.id !== sp.id);
    const close = rest.slice().sort((a, b) => shared(b) - shared(a) || tie(a, b)).slice(0, CLOSE[level] ?? 3);
    // The others: not the very closest relatives (those would make it hard again), in date order.
    const top = close.length ? shared(close[0]) : 0;
    const left = rest.filter((t) => !close.includes(t)).sort((a, b) => (shared(a) >= top) - (shared(b) >= top) || tie(a, b));
    const others = close.concat(left).slice(0, CHOICES - 1);
    return byHash([sp, ...others], (t) => `${key}|order|${sp.id}|${t.id}`)
      .map((t) => ({ id: t.id, name: t.name, common_name: t.preferred_common_name || t.common_name || null }));
  }

  // ---- today's challenge, kept in this browser ---------------------------------------
  const load = (k, dflt) => { try { return JSON.parse(localStorage.getItem(k)) ?? dflt; } catch { return dflt; } };
  const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };

  // Today's state: { key, number, theme, place_id, pool, order, cursor, questions, answers }.
  async function state(key = today()) {
    const s = load(KEY, null);
    if (s && s.key === key && s.v === 1) return s;
    const g = themeFor(key, await themes(key));
    return { v: 1, key, number: number(key),
             theme: { id: g.id, name: g.name, icon: g.icon || "", limit: g.limit || (g.taxon_id ? 40 : 30), taxon_id: g.taxon_id || null,
                      place_id: g.taxon_id && g.place_id ? g.place_id : null, place: g.place || null,
                      level: LEVEL_LABEL[g.level] ? g.level : null },
             pool: null, place_id: null, order: null, cursor: 0, questions: [], answers: [] };
  }

  // Look up the theme's species (once a day).
  async function prepare(s) {
    if (s.pool) return s;
    let taxon, place = null;
    if (s.theme.taxon_id) {                                            // from daily-themes.json (0.10.2)
      taxon = { id: s.theme.taxon_id };                                // a worldwide group,
      if (s.theme.place_id) place = { id: s.theme.place_id };          // or a broad group in one country (0.10.4)
    }
    else ({ taxon, place } = await resolveTheme((await themes(s.key)).find((x) => x.id === s.theme.id)));
    const r = await inat("/observations/species_counts", { quality_grade: "research", taxon_id: taxon.id,
      place_id: place ? place.id : null, per_page: s.theme.limit, introduced: place ? "false" : null }, "species_counts");
    const pool = (r.results || []).map((x) => x.taxon).filter((t) => t && t.rank === "species")
      .map((t) => ({ id: t.id, name: t.name, common_name: t.preferred_common_name || null, ancestor_ids: t.ancestor_ids || [] }));
    // The wrong answers are the closest relatives, so each species' ancestors are needed.
    const bare = pool.filter((t) => !t.ancestor_ids.length).map((t) => t.id);
    for (let k = 0; k < bare.length; k += 30) {
      const got = await inat(`/taxa/${bare.slice(k, k + 30).join(",")}`, {}, "taxa");
      for (const t of got.results || []) { const p = pool.find((x) => x.id === t.id); if (p) p.ancestor_ids = t.ancestor_ids || []; }
    }
    if (pool.length < CHOICES) throw new Error("Today's challenge couldn't find enough species. Try again later.");
    s.pool = pool;
    s.place_id = place ? place.id : null;
    s.order = byHash(pool, (t) => `${s.key}|species|${t.id}`).map((t) => t.id);
    if (s.key === today()) save(KEY, s);
    return s;
  }

  const total = (s) => Math.min(QUESTIONS, s.pool ? s.pool.length : QUESTIONS);

  // Question i (0-based), found the first time it's asked for. Saved as soon as it's
  // found, so a reload shows the same photos.
  let finding = Promise.resolve();
  function question(s, i) {
    const run = finding.then(async () => {
      await prepare(s);
      while (s.questions.length <= i && s.cursor < s.order.length && s.questions.length < total(s)) {
        const sp = s.pool.find((t) => t.id === s.order[s.cursor]);
        s.cursor++;
        const obs = await observationFor(s.key, sp, s.place_id);
        if (!obs) continue;                    // no usable photo: the next species takes its place
        s.questions.push({ answer: { id: sp.id, name: sp.name, common_name: sp.common_name }, obs, choices: choicesFor(s.key, sp, s.pool, s.theme.level || "hard") });
        if (s.key === today()) save(KEY, s);
      }
      if (i >= s.questions.length) { s.short = true; return null; }   // fewer usable species than questions
      return s.questions[i];
    });
    finding = run.catch(() => {});
    return run;
  }

  // Record an answer (once: a question can't be answered twice).
  function answer(s, i, pickId) {
    if (s.answers[i]) return s.answers[i];
    const a = { pick: pickId, right: pickId === s.questions[i].answer.id };
    s.answers[i] = a;
    save(KEY, s);
    if (finished(s)) {
      const all = load(RESULTS, {});
      all[s.key] = { n: s.number, right: score(s), of: s.answers.length, theme: s.theme.name };
      // Keep just the last 400 days.
      const keys = Object.keys(all).sort();
      for (const k of keys.slice(0, Math.max(0, keys.length - 400))) delete all[k];
      save(RESULTS, all);
    }
    return a;
  }
  const score = (s) => s.answers.filter((a) => a && a.right).length;
  const finished = (s) => s.answers.filter(Boolean).length >= (s.short ? s.questions.length : total(s)) && s.answers.length > 0;

  // Days in a row with a finished challenge, up to today (or yesterday, if today's isn't done yet).
  function streak(key = today()) {
    const all = load(RESULTS, {});
    let n = 0, d = dayNumber(key);
    if (!all[key]) d--;
    for (;; d--) {
      const dt = new Date(d * 864e5);
      const k = `${dt.getUTCFullYear()}-${pad(dt.getUTCMonth() + 1)}-${pad(dt.getUTCDate())}`;
      if (!all[k]) return n;
      n++;
    }
  }

  // The result to share: no spoilers, just how it went.
  function shareText(s) {
    const squares = s.answers.map((a) => (a && a.right ? "🟩" : "🟥")).join("");
    const lv = s.theme.level ? ` (${LEVEL_LABEL[s.theme.level].toLowerCase()})` : "";
    return `Second Nature daily #${s.number} 🌿\n${s.theme.icon ? s.theme.icon + " " : ""}${s.theme.name}${lv}: ${score(s)}/${s.answers.length}\n${squares}\n${typeof siteUrl === "function" ? siteUrl() : "https://dmarquand1.github.io/second-nature/"}#/daily`;
  }

  return { today, number, rnd, themeFor, themes, state, prepare, question, answer, score, finished, total, streak,
           shareText, choicesFor, usable, LEVEL_LABEL, QUESTIONS, CHOICES, KEY, RESULTS, themesForTests: null, worldForTests: null, todayForTests: null, resolveForTests: null };
})();
