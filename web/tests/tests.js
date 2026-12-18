// Tests for the website version. Open /play/tests.html in a browser to run them
// (see docs/11-testing.md); tests/test_web.py runs the same page automatically.
const T = (() => {
  const list = [];
  const test = (name, fn) => list.push({ name, fn });
  // Live checks talk to the real iNaturalist (open tests.html?live to run them).
  test.live = (name, fn) => list.push({ name, fn, live: true });
  function eq(a, b, msg = "") {
    const ja = JSON.stringify(a), jb = JSON.stringify(b);
    if (ja !== jb) throw new Error(`${msg} expected ${jb}, got ${ja}`);
  }
  function ok(v, msg = "expected true") { if (!v) throw new Error(msg); }
  function near(a, b, tol = 1e-4, msg = "") { if (Math.abs(a - b) > tol) throw new Error(`${msg} expected ${b}, got ${a}`); }
  async function throws(p, re) {
    try { await p; } catch (e) { if (re && !re.test(e.message)) throw new Error(`wrong error: ${e.message}`); return e; }
    throw new Error("expected an error");
  }
  function seeded(seed) {   // mulberry32
    return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  async function run(filter, live = false) {
    const out = document.getElementById("results");
    const res = { done: false, passed: 0, failed: 0, failures: [] };
    window.testResults = res;
    await IQ.ready;
    for (const t of list.filter((t) => !!t.live === live && (!filter || t.name.includes(filter)))) {
      await IQ.jobs.waitIdle();
      await IQ.store.wipe();
      IQ.tune.forget();                                  // standard FSRS weights for every test
      if (!live) { FakeInat.reset(); IQ.inat.setMinInterval(0); }
      IQ.util.random = seeded(42);
      IQ.settings.set("openLicenceOnly", true);
      IQ.settings.set("requests", null);
      const li = document.createElement("li");
      try {
        await t.fn();
        await IQ.jobs.waitIdle();
        res.passed++; li.className = "pass"; li.textContent = "✓ " + t.name;
      } catch (e) {
        res.failed++; res.failures.push(`${t.name}: ${e.message}`); li.className = "fail";
        li.textContent = `✗ ${t.name}: ${e.message}`; console.error(t.name, e);
      }
      out.appendChild(li);
    }
    res.done = true;
    document.getElementById("summary").textContent =
      `${res.passed} passed, ${res.failed} failed` + (res.failed ? "" : " 🎉");
    document.getElementById("summary").className = res.failed ? "fail" : "pass";
    return res;
  }
  return { test, eq, ok, near, throws, run };
})();
const { test, eq, ok, near, throws } = T;
const api2 = (m, u, b) => IQ.router.handle(m, u, b);

async function listDeck(names = ["Turdus merula", "Song Thrush", "Redwing"], extra = {}) {
  // No "meet" cards here: these tests are about every answer counting.
  const d = await api2("POST", "/api/decks", { name: "T", source_type: "list", species: names, introduce_new: false, ...extra });
  await IQ.jobs.waitIdle();
  return api2("GET", `/api/decks/${d.id}`);
}

// ---- FSRS (same numbers as the Python version) ------------------------------
test("FSRS matches the Python version", () => {
  // Made with app/fsrs.py: [rating, seconds since previous, state, stability, difficulty, due, scheduled_days, lapses]
  const expected = [[3, 0, 2, 3.173, 5.282434, 1700259200, 3, 0], [3, 259200, 2, 10.738926, 5.272968, 1701209600, 11, 0],
    [1, 864000, 3, 2.146381, 6.790568, 1701123800, 0, 1], [3, 600, 2, 3.021613, 6.774164, 1701383000, 3, 1],
    [4, 172800, 2, 14.566187, 6.236798, 1702592600, 15, 1], [2, 2592000, 2, 25.516724, 6.830774, 1706135000, 26, 1]];
  let c = IQ.fsrs.newCard(), t = 1700000000;
  for (const [r, dt, state, s, d, due, sched, lapses] of expected) {
    t += dt; c = IQ.scheduler.fsrs.review(c, r, t);
    eq(c.state, state, "state"); near(c.stability, s, 1e-5, "stability"); near(c.difficulty, d, 1e-5, "difficulty");
    near(c.due, due, 1e-3, "due"); eq(c.scheduled_days, sched, "interval"); eq(c.lapses, lapses, "lapses");
  }
});

test("new card: Again and Hard are learning steps (1 and 5 min)", () => {
  const f = IQ.scheduler.fsrs;
  eq(f.review(IQ.fsrs.newCard(), 1, 1000).due, 1060);
  eq(f.review(IQ.fsrs.newCard(), 2, 1000).due, 1300);
  eq(f.review(IQ.fsrs.newCard(), 1, 1000).state, IQ.fsrs.LEARNING);
});

test("suggested ratings and interval labels", () => {
  const S = IQ.scheduler;
  eq([S.ratingFromAnswer(false, 1000), S.ratingFromAnswer(true, 2000), S.ratingFromAnswer(true, 8000), S.ratingFromAnswer(true, 20000)], [1, 4, 3, 2]);
  eq([30, 90, 150, 5400, 86400 * 2.5, 86400 * 45, 86400 * 400].map(IQ.quiz.fmtSeconds),
     ["1 min", "2 min", "2 min", "2 h", "2 days", "1.5 months", "1.1 years"]);
});

// ---- decks ------------------------------------------------------------------
test("clean pasted names: CSV, header, comments, repeats", () => {
  eq(IQ.decks.cleanNames("﻿name,count\nTurdus merula,3\n# note\n\n\"Song Thrush\";x\nturdus merula\n12345"),
     ["Turdus merula", "Song Thrush", "12345"]);
});

test("list deck: names, common names and ids, with a report", async () => {
  const d = await listDeck(["Turdus merula", "Song Thrush", "6", "Nonexistent bird", "Fieldf"]);
  eq(d.num_cards, 4);
  const r = d.jobs.find((j) => j.kind === "build").result;
  eq(r.added, 4); eq(r.not_found, ["Nonexistent bird"]);
  eq(r.guessed.map((g) => g.input), ["Fieldf"]);
});

test("taxon deck: most-observed species in a genus", async () => {
  const d = await api2("POST", "/api/decks", { name: "Thrushes", source_type: "taxon", taxon_id: FakeInat.GENUS, limit: 30 });
  await IQ.jobs.waitIdle();
  eq((await api2("GET", `/api/decks/${d.id}`)).num_cards, 5);
});

test("place deck: introduced species left out by default, can be kept", async () => {
  const d = await api2("POST", "/api/decks", { name: "UK", source_type: "place", place_id: 6857, place_name: "UK" });
  await IQ.jobs.waitIdle();
  eq(FakeInat.calls("/observations/species_counts")[0].params.introduced, "false");
  const deck = await api2("GET", `/api/decks/${d.id}`);
  ok(deck.jobs.find((j) => j.kind === "build").result.skipped_introduced);
  eq(deck.new_order, "common");                       // new decks: most-seen species first
  await api2("POST", "/api/decks", { name: "UK", source_type: "place", place_id: 6857, skip_introduced: false });
  await IQ.jobs.waitIdle();
  eq(FakeInat.calls("/observations/species_counts").at(-1).params.introduced ?? null, null);
});

test("deck errors are readable", async () => {
  await throws(api2("POST", "/api/decks", { name: "x", source_type: "list", species: "" }), /at least one species/);
  await throws(api2("GET", "/api/decks/999"), /Deck not found/);
});

test("edit deck: add from search, remove, change settings", async () => {
  const d = await listDeck();
  const r = await api2("POST", `/api/decks/${d.id}/taxa`, { taxon_ids: [6, FakeInat.GENUS] });
  eq(r.added, 1); eq(r.not_species, ["Turdus (genus)"]);
  eq((await api2("POST", `/api/decks/${d.id}/remove`, { taxon_ids: [1] })).removed, 1);
  const e = await api2("PATCH", `/api/decks/${d.id}`, { name: "Renamed", num_choices: 9, new_per_day: 5, place_id: 6857, place_name: "UK" });
  eq([e.name, e.num_choices, e.new_per_day, e.place_id, e.num_cards], ["Renamed", 6, 5, 6857, 3]);
  const add = await api2("POST", `/api/decks/${d.id}/species`, { species: "Fieldfare\nMistle Thrush" });
  await IQ.jobs.waitIdle();
  eq((await api2("GET", `/api/decks/${d.id}`)).num_cards, 5, "after adding names");
  ok(add.job_id);
});

test("deleting a deck deletes its cards and answers", async () => {
  const d = await listDeck();
  const q = await api2("GET", `/api/decks/${d.id}/next`);
  await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: q.choices[0].id });
  await api2("DELETE", `/api/decks/${d.id}`);
  eq([IQ.store.all("decks").length, IQ.store.all("cards").length, IQ.store.all("reviews").length], [0, 0, 0]);
});

// ---- quiz -------------------------------------------------------------------
test("question: 4 choices (the default) incl. the answer, photos straight from iNaturalist", async () => {
  const d = await listDeck();
  const q = await api2("GET", `/api/decks/${d.id}/next`);
  eq(q.choices.length, 4);
  const card = IQ.store.get("cards", IQ.store.get("questions", q.question_id).card_id);
  ok(q.choices.some((c) => c.id === card.taxon_id), "answer among the choices");
  ok(q.photos[0].url.startsWith("https://inaturalist-open-data.s3.amazonaws.com/") && q.photos[0].url.endsWith("/medium.jpg"), q.photos[0].url);
  ok(q.photos[0].large.endsWith("/large.jpg") && q.photos[0].original.endsWith("/original.jpg"));
  ok(!JSON.stringify(q).includes("/api/img"), "no local photo cache in the website version");
  eq(q.location.lat, 51.75); eq(q.is_new, true);
  // Compare after a mix-up (0.7.0): every choice has a typical photo, with credit.
  ok(q.choices.every((c) => c.photo && c.photo.url && c.photo.license_name), JSON.stringify(q.choices));
});

test("compare after a mix-up: a species whose iNaturalist photo isn't open gets one of its own saved photos", async () => {
  const d = await listDeck();
  // Like the European Robin: its default photo on iNaturalist is "all rights reserved".
  for (const t of IQ.store.all("taxa")) await IQ.store.update("taxa", t.id, { photo_license: null });
  const q = await api2("GET", `/api/decks/${d.id}/next`);
  const asked = IQ.store.get("questions", q.question_id), answerId = IQ.store.get("cards", asked.card_id).taxon_id;
  const right = q.choices.find((c) => c.id === answerId);
  ok(right.photo && right.photo.url.includes("inaturalist-open-data") && right.photo.license_name === "CC BY", JSON.stringify(right));
  const own = IQ.store.get("observations", asked.observation_id).photos.map((p) => p.url.replace("/large.", "/medium."));
  const others = IQ.store.where("observations", (o) => o.taxon_id === answerId && o.id !== asked.observation_id).length;
  if (others) ok(!own.includes(right.photo.url), "not the question's own photo when there's another");
  const closed = q.choices.filter((c) => !IQ.store.get("taxa", c.id).photo_license);
  ok(closed.length && closed.every((c) => !c.photo || !c.photo.url.includes("img.test")), "never a closed default photo");
});

test("look-alikes: a thrush gets other thrushes", async () => {
  const d = await listDeck(["Turdus merula"]);
  const q = await api2("GET", `/api/decks/${d.id}/next`);
  const thrushes = q.choices.filter((c) => c.name.startsWith("Turdus")).length;
  ok(thrushes >= 4, `only ${thrushes} thrushes`);
});

test("answer, change the rating, and the rules for ratings", async () => {
  const d = await listDeck();
  const q = await api2("GET", `/api/decks/${d.id}/next`);
  const card = IQ.store.get("cards", IQ.store.get("questions", q.question_id).card_id);
  const r = await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: card.taxon_id, response_ms: 6000 });
  eq([r.correct, r.rating], [true, 3]);
  eq(Object.keys(r.intervals), ["1", "2", "3", "4"]);
  ok(r.observation.photos[0].license_name === "CC BY" && r.observation.photos[0].license_url.includes("/by/4.0/"));
  const again = await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: 999 });
  eq(again.correct, true, "answering twice doesn't count twice");
  eq(IQ.store.all("reviews").length, 1);
  const rr = await api2("POST", `/api/questions/${q.question_id}/rate`, { rating: 2 });
  eq(rr.rating, 2);
  eq(IQ.store.get("cards", card.id).state, IQ.fsrs.LEARNING, "Hard on a new card = 5 min step");

  const q2 = await api2("GET", `/api/decks/${d.id}/next`);
  const wrong = q2.choices.find((c) => c.id !== IQ.store.get("cards", IQ.store.get("questions", q2.question_id).card_id).taxon_id);
  const r2 = await api2("POST", `/api/questions/${q2.question_id}/answer`, { taxon_id: wrong.id });
  eq([r2.correct, r2.rating], [false, 1]);
  await throws(api2("POST", `/api/questions/${q2.question_id}/rate`, { rating: 3 }), /always rated Again/);
});

test("daily new-species limit, then done; practice keeps going", async () => {
  const d = await listDeck(undefined, { new_per_day: 2 });
  for (let i = 0; i < 2; i++) {
    const q = await api2("GET", `/api/decks/${d.id}/next`);
    const card = IQ.store.get("cards", IQ.store.get("questions", q.question_id).card_id);
    await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: card.taxon_id, response_ms: 1000 });   // Easy
  }
  const done = await api2("GET", `/api/decks/${d.id}/next`);
  eq(done.done, true); eq(done.counts.new_today, 2);
  const p = await api2("GET", `/api/decks/${d.id}/next?practice=true`);
  ok(p.question_id, "practice question");
});

test("questions prepared ahead are different species", async () => {
  const d = await listDeck();
  const a = await api2("GET", `/api/decks/${d.id}/next`), b = await api2("GET", `/api/decks/${d.id}/next`);
  const card = (q) => IQ.store.get("questions", q.question_id).card_id;
  ok(card(a) !== card(b));
});

// ---- iNaturalist client ----------------------------------------------------
test("warm-up uses batched requests", async () => {
  await listDeck(["1", "2", "3", "4", "5"]);
  const batch = FakeInat.calls("/observations").filter((c) => c.params.taxon_id.includes(","));
  ok(batch.length === 1, "one photo request for 5 species");
  eq(FakeInat.calls(/^\/taxa\/\d+$/).length, 0, "no one-by-one taxon lookups");
  // Fieldfare (5) came back with only 2 photos in the batch, so it was fetched on its own.
  ok(FakeInat.calls("/observations").some((c) => c.params.taxon_id === "5"));
  ok(IQ.store.where("observations", (o) => o.taxon_id === 1).length === 6, "subspecies records matched to the species");
});

test("cache: one request for repeats and for two at once; old copy when offline", async () => {
  const p1 = IQ.inat.taxaByIds([1]), p2 = IQ.inat.taxaByIds([1]);
  await Promise.all([p1, p2]);
  await IQ.inat.taxaByIds([1]);
  eq(FakeInat.calls("/taxa/1").length, 1);
  ok(await IQ.inat.cached("/taxa/1"));
  // Make the cached copy old, then go offline: the old copy is used.
  const key = IQ.inat.cacheKey("/taxa/1", {});
  const row = await IQ.store.cacheGet(key);
  await IQ.store.cachePut(key, row.response, 0);
  FakeInat.state.fail = true;
  eq((await IQ.inat.taxaByIds([1]))[0].id, 1);
  await throws(IQ.inat.taxaByIds([2]), /fewer requests|Could not reach iNaturalist/);
});

test("rate limit: the quiz goes ahead of background work", async () => {
  IQ.inat.setMinInterval(0.03);
  const order = [];
  const bg = [3, 4, 5].map((i) => IQ.inat.get(`/taxa/${i}`, {}, "taxa", { bg: true }).then(() => order.push("bg" + i)));
  const fg = IQ.inat.get("/taxa/6", {}, "taxa").then(() => order.push("fg"));
  await Promise.all([...bg, fg]);
  ok(order.indexOf("fg") <= 1, `order was ${order}`);
});

test("photo licences: only open-licence photos, credited with the photo", async () => {
  const d = await listDeck(["Luscinia megarhynchos"]);
  ok(FakeInat.calls("/observations").every((c) => c.params.photo_license && c.params.photo_license.includes("cc-by")));
  const q = await api2("GET", `/api/decks/${d.id}/next?practice=true`);
  eq(q.photos.length, 1, "the all-rights-reserved photo is left out");
  eq([q.photos[0].attribution, q.photos[0].license_name], ["(c) tester, CC BY", "CC BY"], "credit with the photo");
  ok(!JSON.stringify(q.photos).includes("observations/"), "credit doesn't link to the observation (gives the answer away)");
  IQ.settings.set("openLicenceOnly", false);                  // the website ignores this...
  eq((await api2("GET", `/api/decks/${d.id}/next?practice=true`)).photos.length, 1, "can't be switched off");
  IQ.config.ALLOW_ALL_LICENCES = true;                        // ...unless a test forces it, proving the filter works
  try { eq((await api2("GET", `/api/decks/${d.id}/next?practice=true`)).photos.length, 2); }
  finally { IQ.config.ALLOW_ALL_LICENCES = false; }
});

test("daily request limit: background stops first, studying keeps a reserve", async () => {
  const lim = [IQ.config.DAILY_REQUEST_LIMIT, IQ.config.DAILY_BACKGROUND_LIMIT];
  IQ.config.DAILY_REQUEST_LIMIT = 5; IQ.config.DAILY_BACKGROUND_LIMIT = 3;
  try {
    IQ.settings.set("requests", null);
    for (const i of [1, 2, 3]) await IQ.inat.get(`/taxa/${i}`, {}, "taxa", { bg: true });
    await throws(IQ.inat.get("/taxa/4", {}, "taxa", { bg: true }), /daily limit/);
    await IQ.inat.get("/taxa/4", {}, "taxa");                  // studying still allowed
    await IQ.inat.get("/taxa/5", {}, "taxa");
    await throws(IQ.inat.get("/taxa/6", {}, "taxa"), /today's limit/);
    await IQ.inat.get("/taxa/1", {}, "taxa");                  // cached answers still work
    eq(IQ.inat.requestsToday(), 5);
  } finally { [IQ.config.DAILY_REQUEST_LIMIT, IQ.config.DAILY_BACKGROUND_LIMIT] = lim; IQ.settings.set("requests", null); }
});

test("daily request limit: a deck build pauses, keeps what it found, and carries on next day", async () => {
  const lim = [IQ.config.DAILY_REQUEST_LIMIT, IQ.config.DAILY_BACKGROUND_LIMIT];
  IQ.config.DAILY_REQUEST_LIMIT = 100; IQ.config.DAILY_BACKGROUND_LIMIT = 3;
  try {
    IQ.settings.set("requests", null);
    const all = ["Turdus merula", "Song Thrush", "Mistle Thrush", "Redwing", "Fieldfare", "European Robin", "Common Nightingale"];
    const d = await api2("POST", "/api/decks", { name: "Big", source_type: "list", species: all, introduce_new: false });
    await IQ.jobs.waitIdle();
    const build = () => IQ.store.where("jobs", (j) => j.kind === "build" && j.deck_id === d.id).sort((a, b) => b.id - a.id)[0];
    eq([build().status, !!build().paused], ["interrupted", true], "paused, not failed");
    ok(/daily limit/.test(build().message));
    const first = (await api2("GET", `/api/decks/${d.id}`)).num_cards;
    ok(first > 0 && first < all.length, `kept the species found before the limit (${first})`);
    for (let day = 2; day <= 3; day++) {                        // a new day: carries on from where it got to
      IQ.settings.set("requests", null);
      await IQ.jobs.markInterrupted();
      await IQ.jobs.waitIdle();
    }
    eq(build().status, "done");
    eq((await api2("GET", `/api/decks/${d.id}`)).num_cards, all.length, "found the rest over the next days");
  } finally { [IQ.config.DAILY_REQUEST_LIMIT, IQ.config.DAILY_BACKGROUND_LIMIT] = lim; IQ.settings.set("requests", null); }
});

test("dead organisms: hidden by default, can be shown", async () => {
  const d = await listDeck(["Turdus merula"]);
  eq(d.hide_dead, true);
  const dead = new Set(IQ.store.where("observations", (o) => o.dead === 1).map((o) => o.id));
  ok(dead.size > 0, "dead annotation read");
  const shown = async (n) => {
    const ids = new Set();
    for (let i = 0; i < n; i++) {
      const q = await api2("GET", `/api/decks/${d.id}/next?practice=true`);
      ids.add(IQ.store.get("questions", q.question_id).observation_id);
    }
    return ids;
  };
  ok(![...(await shown(12))].some((id) => dead.has(id)), "a dead one was shown");
  // Photos saved by version 0.4.0 have no dead flag: they're checked again once.
  await IQ.store.putMany("observations", IQ.store.where("observations", () => true).map((o) => { const c = { ...o }; delete c.dead; return c; }));
  ok(![...(await shown(6))].some((id) => dead.has(id)), "old photos were checked");
  eq(IQ.store.where("observations", (o) => o.dead == null).length, 0);
  eq((await api2("PATCH", `/api/decks/${d.id}`, { hide_dead: false })).hide_dead, false);
  ok([...(await shown(12))].some((id) => dead.has(id)), "dead ones should come round when allowed");
});

test("photo choice: best first, any by default, asks iNat for favourites", async () => {
  const d = await listDeck(["Turdus merula"]);
  eq(d.photo_choice, "any");
  ok(FakeInat.calls("/observations").every((c) => c.params.order_by == null), "default order, not most-favourited first");
  eq(IQ.store.get("observations", 1005).faves, 12);
  await api2("PATCH", `/api/decks/${d.id}`, { photo_choice: "best" });
  const first = await api2("GET", `/api/decks/${d.id}/next?practice=true`);
  eq(IQ.store.get("questions", first.question_id).observation_id, 1005);
  const row = (id, faves) => ({ id, times_shown: 0, faves });
  for (let i = 1; i < 100; i++) {
    const [a, b] = [IQ.quiz.obsKey(row(i, 10), "mixed"), IQ.quiz.obsKey(row(i, 0), "mixed")];
    ok(a[1] < b[1], "favourites tilt mixed");
  }
});

test("photo pools fetched most-favourited first (before 0.6.3) are retired once", async () => {
  const d = await listDeck(["Turdus merula"]);
  await api2("GET", `/api/decks/${d.id}/next?practice=true`);
  localStorage.removeItem("sn.pools063");
  await IQ.quiz.retireFavouritePoolsOnce();
  ok(IQ.store.all("observations").every((r) => r.retired), "all retired");
  const before = FakeInat.calls("/observations").length;
  ok(!(await api2("GET", `/api/decks/${d.id}/next?practice=true`)).done, "still gets a question");
  ok(IQ.store.all("observations").some((r) => !r.retired), "a fresh pool was stored");
  ok(FakeInat.calls("/observations").length >= before, "asked again (or from the cache)");
});

test("wrong answers from: anywhere by default, only this deck, mostly this deck", async () => {
  const ids = async (d) => new Set((await api2("GET", `/api/decks/${d.id}/next?practice=true`)).choices.map((c) => c.id));
  const d = await listDeck();                                         // species 1, 2, 4
  eq(d.answer_source, "anywhere");
  const only = await api2("PATCH", `/api/decks/${d.id}`, { answer_source: "deck" });
  eq(only.answer_source, "deck");
  for (let i = 0; i < 4; i++) eq([...(await ids(d))].sort(), [1, 2, 4], "only deck species");
  await api2("PATCH", `/api/decks/${d.id}`, { answer_source: "mostly_deck" });
  for (let i = 0; i < 4; i++) {
    const s = await ids(d);
    ok(s.size === 4 && [1, 2, 4].every((x) => s.has(x)), "deck species first, then topped up");
  }
  const big = await listDeck(["Turdus merula", "Song Thrush", "Mistle Thrush", "Redwing", "Fieldfare", "European Robin"],
                             { answer_source: "mostly_deck" });
  for (let i = 0; i < 4; i++) ok([...(await ids(big))].every((x) => x <= 6), "a big enough deck stays inside");
  const one = await listDeck(["Turdus merula"], { answer_source: "deck" });
  eq((await ids(one)).size, 4, "a one-species deck still gets choices");
  const c = await IQ.distractors.deckCandidates(1, big.id);
  ok(c.get(2).score > c.get(6).score, "close relatives score higher");
});

test("new species order: added, common, rare, relatives, grouped, variety", async () => {
  const all = ["Turdus merula", "Song Thrush", "Mistle Thrush", "Redwing", "Fieldfare", "European Robin", "Common Nightingale"];
  const d = await listDeck(all);
  eq(d.new_order, "common");
  const order = (o) => IQ.scheduler.orderNew(d.id, IQ.store.where("cards", (c) => c.deck_id === d.id && c.state === 0), o)
    .map((c) => c.taxon_id);
  eq(order("added"), [1, 2, 3, 4, 5, 6, 7]);
  eq(order("common"), [1, 2, 3, 4, 5, 6, 7]);
  eq(order("rare"), [7, 6, 5, 4, 3, 2, 1]);
  eq([...order("random")].sort(), [1, 2, 3, 4, 5, 6, 7]);
  const start = async (tid, difficulty) => {
    const c = IQ.store.where("cards", (c) => c.deck_id === d.id && c.taxon_id === tid)[0];
    await IQ.store.update("cards", c.id, { state: 2, difficulty, due: 9e12 });
  };
  await start(6, 9.5);                  // Robin: hard
  await start(1, 1.5);                  // Blackbird: easy
  eq(order("hard")[0], 7, "the hard Robin's relative first");
  ok([2, 3, 4, 5].includes(order("easy")[0]), "the easy Blackbird's relatives first");
  eq(order("grouped")[0], 7, "finish the genus you've started");
  const p = await api2("PATCH", `/api/decks/${d.id}`, { new_order: "rare" });
  eq(p.new_order, "rare");
  const q = await api2("GET", `/api/decks/${d.id}/next`);
  eq(IQ.store.get("cards", IQ.store.get("questions", q.question_id).card_id).taxon_id, 7, "the quiz follows the order");
  // Species saved before 0.4.6 have no count: setting common/rare looks them up.
  for (const t of IQ.store.all("taxa")) await IQ.store.update("taxa", t.id, { obs_count: null });
  await api2("PATCH", `/api/decks/${d.id}`, { new_order: "common" });
  await IQ.jobs.waitIdle();
  eq(IQ.store.get("taxa", 7).obs_count, 1000);
  const v = await listDeck(all);
  for (const tid of [1, 2]) {
    const c = IQ.store.where("cards", (c) => c.deck_id === v.id && c.taxon_id === tid)[0];
    await IQ.store.update("cards", c.id, { state: 2, difficulty: 5, due: 9e12 });
  }
  const vo = IQ.scheduler.orderNew(v.id, IQ.store.where("cards", (c) => c.deck_id === v.id && c.state === 0), "varied");
  eq(vo.slice(0, 2).map((c) => c.taxon_id).sort(), [6, 7], "variety: something different first");
});

test("a new deck is built straight away, even while another deck is warming up", async () => {
  IQ.inat.setMinInterval(0.02);                        // make requests take a little time
  const all = ["Turdus merula", "Song Thrush", "Mistle Thrush", "Redwing", "Fieldfare", "European Robin", "Common Nightingale"];
  const a = await api2("POST", "/api/decks", { name: "A", source_type: "list", species: all });
  for (let i = 0; i < 500 && !IQ.store.where("jobs", (j) => j.kind === "warmup" && j.status === "running").length; i++) {
    await IQ.util.sleep(10);
  }
  const b = await api2("POST", "/api/decks", { name: "B", source_type: "list", species: ["Redwing"] });
  await IQ.jobs.waitIdle();
  const js = IQ.store.all("jobs").sort((x, y) => x.id - y.id);
  const buildB = js.find((j) => j.kind === "build" && j.deck_id === b.id);
  const warmA = js.filter((j) => j.kind === "warmup" && j.deck_id === a.id);
  ok(warmA[0].result.paused, "A's warm-up paused for B");
  ok(buildB.finished_at <= warmA[warmA.length - 1].finished_at, "B built before A's warm-up finished");
  ok(warmA[warmA.length - 1].status === "done" && !warmA[warmA.length - 1].result.paused, "A's warm-up carried on");
  eq((await api2("GET", `/api/decks/${b.id}`)).num_cards, 1);
});

test("species with no research-grade photos are taken out of the deck", async () => {
  FakeInat.state.noPhotos = new Set([7]);                     // the Nightingale (rarest) has none
  const all = ["Turdus merula", "Song Thrush", "Mistle Thrush", "Redwing", "Fieldfare", "European Robin", "Common Nightingale"];
  const d = await listDeck(all, { new_order: "rare" });
  const after = await api2("GET", `/api/decks/${d.id}`);
  eq(after.num_cards, 6, "taken out by the warm-up");
  eq(after.no_photos.map((t) => t.name), ["Luscinia megarhynchos"]);
  // Found while studying: skipped, taken out, and the next species is shown instead.
  const e = await listDeck(["Turdus merula", "Common Nightingale"], { new_order: "rare" });
  const q = await api2("GET", `/api/decks/${e.id}/next`);
  eq(IQ.store.get("cards", IQ.store.get("questions", q.question_id).card_id).taxon_id, 1);
  eq((await api2("GET", `/api/decks/${e.id}`)).num_cards, 1);
  // Network trouble never takes species out.
  FakeInat.state.noPhotos = new Set();
  const f = await listDeck(["Turdus merula", "Song Thrush"]);
  await IQ.store.remove("observations", IQ.store.all("observations").map((o) => o.id));
  await IQ.store.trimCache(0, 0);
  FakeInat.state.fail = true;
  await throws(api2("GET", `/api/decks/${f.id}/next`));
  FakeInat.state.fail = false;
  eq((await api2("GET", `/api/decks/${f.id}`)).num_cards, 2, "nothing taken out when offline");
});

test("too many requests: everything backs off, with a clear message", async () => {
  const start = IQ.config.BACKOFF_START_SECONDS;
  IQ.config.BACKOFF_START_SECONDS = 0.05;              // 0.05 s, 0.1 s, 0.2 s... instead of 15 s, 30 s, 60 s
  IQ.inat.setMinInterval(0.001);                       // back-off only applies when there's a rate limit
  FakeInat.state.busy = true;
  try {
    const t0 = Date.now();
    const e = await throws(IQ.inat.taxaByIds([1]), /fewer requests/);
    ok(e.busy, "marked as busy");
    ok(Date.now() - t0 >= 140, "waited longer each time");
    ok(IQ.inat.coolingDown(), "every request now waits");
  } finally {
    IQ.config.BACKOFF_START_SECONDS = start;
    IQ.inat.setMinInterval(0);
    FakeInat.state.busy = false;
  }
});

test("warm-up only prepares the next few species, in the deck's order", async () => {
  const ahead = IQ.config.WARMUP_SPECIES_AHEAD;
  IQ.config.WARMUP_SPECIES_AHEAD = 3;
  try {
    const d = await listDeck(["Turdus merula", "Song Thrush", "Mistle Thrush", "Redwing", "Fieldfare", "European Robin",
                              "Common Nightingale"], { new_order: "rare" });
    const w = IQ.warmup.status(d.id);
    eq([w.status, w.total], ["done", 3]);
    const looked = FakeInat.calls("/identifications/similar_species").map((c) => Number(c.params.taxon_id));
    eq([...new Set(looked)].sort(), [5, 6, 7], "look-alikes fetched only for the 3 rarest");
  } finally { IQ.config.WARMUP_SPECIES_AHEAD = ahead; }
});

// ---- stats and backup -------------------------------------------------------
test("stats: totals, mix-ups, forecast", async () => {
  const d = await listDeck();
  for (let i = 0; i < 3; i++) {
    const q = await api2("GET", `/api/decks/${d.id}/next?practice=true`);
    const right = IQ.store.get("cards", IQ.store.get("questions", q.question_id).card_id).taxon_id;
    const pick = i === 0 ? q.choices.find((c) => c.id !== right).id : right;
    await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: pick, response_ms: 5000 });
  }
  const s = await api2("GET", "/api/stats");
  eq([s.totals.reviews, s.totals.correct, s.totals.streak, s.totals.today_reviews], [3, 2, 1, 3]);
  eq(s.confusions.length, 1); eq(s.daily.length, 30); eq(s.forecast.length, 14);
  eq(s.per_deck[0].reviews, 3);
  eq(s.states.new + s.states.learning + s.states.young + s.states.mature, 3);
});

test("how you did today: easy, hard and a pair you keep mixing up (0.11.0)", async () => {
  const d = await listDeck();
  for (let i = 0; i < 3; i++) {
    const q = await api2("GET", `/api/decks/${d.id}/next?practice=true`);
    const right = IQ.store.get("cards", IQ.store.get("questions", q.question_id).card_id).taxon_id;
    const pick = i === 0 ? q.choices.find((c) => c.id !== right).id : right;
    await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: pick, response_ms: 5000 });
  }
  let s = await api2("GET", `/api/decks/${d.id}/today`);
  eq([s.answered, s.right, s.pairs.length], [3, 2, 0]);                 // one mix-up isn't a pair yet
  const wrong = IQ.store.where("reviews", (r) => !r.correct)[0];
  ok(s.hard.some((t) => t.id === wrong.taxon_id) && !s.easy.some((t) => t.id === wrong.taxon_id), "wrong one is hard");
  // The same two mixed up the other way round, three days ago: now it's a pair.
  await IQ.store.insert("reviews", { ...wrong, id: undefined, taxon_id: wrong.chosen_taxon_id, chosen_taxon_id: wrong.taxon_id,
                                     reviewed_at: wrong.reviewed_at - 3 * 86400 });
  s = await api2("GET", `/api/decks/${d.id}/today`);
  eq([s.answered, s.pairs.length, s.pairs[0].count, s.pairs[0].today], [3, 1, 2, true]);
});

test("backup and restore", async () => {
  const d = await listDeck();
  const q = await api2("GET", `/api/decks/${d.id}/next`);
  await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: q.choices[0].id });
  const backup = JSON.parse(JSON.stringify(IQ.store.exportData()));
  ok(!backup.tables.observations && !backup.tables.jobs, "photo lists and jobs aren't in the backup");
  await IQ.store.wipe();
  eq(IQ.store.all("decks").length, 0);
  await IQ.store.importData(backup);
  eq([IQ.store.all("decks").length, IQ.store.all("cards").length, IQ.store.all("reviews").length], [1, 3, 1]);
  eq(IQ.store.all("reviews")[0].question_id, null);
  const q2 = await api2("GET", `/api/decks/${d.id}/next`);        // studying carries on after restoring
  ok(q2.question_id && !q2.done);
  await throws(IQ.store.importData({ hello: 1 }), /isn't an Second Nature backup/);
});

test("lightweight: saved iNaturalist answers keep only what the app uses", async () => {
  const d = await listDeck();
  const q = await api2("GET", `/api/decks/${d.id}/next`);
  const call = FakeInat.calls("/observations")[0];
  const row = await IQ.store.cacheGet(IQ.inat.cacheKey("/observations", call.params));
  ok(row, "observations answer is cached");
  const o = row.response.results[0];
  ok(!o.identifications && !o.uri, "bulky fields dropped");
  ok(o.photos.length <= IQ.config.PHOTOS_KEPT_PER_OBSERVATION && o.photos[0].url && o.photos[0].license_code, "photos kept");
  ok(o.annotations && o.faves_count !== undefined && o.user.login === "tester", "fields the app needs kept");
  const stored = IQ.store.all("observations")[0];
  ok(!("uri" in stored) && !("obs_taxon_id" in stored) && !("fetched_at" in stored), "stored photo lists are slim");
  const card = IQ.store.get("cards", IQ.store.get("questions", q.question_id).card_id);
  const r = await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: card.taxon_id });
  ok(r.observation.uri.endsWith(`/observations/${r.observation.id}`), "link to the observation still works");
  const rev = IQ.store.all("reviews")[0];
  ok(!("choices" in rev) && !("card_after" in rev), "answers don't keep extra copies");
  // Search-as-you-type isn't saved at all.
  await IQ.inat.autocompleteTaxa("Turdus");
  ok(!(await IQ.inat.cached("/taxa/autocomplete", { q: "Turdus", per_page: 10, is_active: "true" })), "autocomplete not cached");
});

test("lightweight: old saved answers are trimmed, newest kept", async () => {
  const now = Date.now() / 1000;
  for (let i = 0; i < 5; i++) await IQ.store.cachePut(`k${i}`, { i }, now - (4 - i) * 60);
  await IQ.store.cachePut("ancient", { old: true }, now - 30 * 86400);
  await IQ.store.trimCache(14, 3);
  eq(await IQ.store.cacheCount(), 3);
  ok(!(await IQ.store.cacheGet("ancient")) && !(await IQ.store.cacheGet("k0")), "oldest deleted");
  ok(await IQ.store.cacheGet("k4"), "newest kept");
});

test("lightweight: tidying up keeps every bit of progress", async () => {
  const d = await listDeck();
  for (let i = 0; i < 6; i++) {
    const q = await api2("GET", `/api/decks/${d.id}/next?practice=true`);
    await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: q.choices[i % 2].id });
  }
  // An answer saved by an older version, with the extra copies it used to keep.
  const first = IQ.store.all("reviews")[0];
  await IQ.store.put("reviews", { ...first, choices: [1, 2, 3], card_after: { ...first.card_before } });
  for (const q of IQ.store.all("questions")) await IQ.store.update("questions", q.id, { created_at: 0 });
  const before = [IQ.store.all("decks").length, IQ.store.all("cards").length, IQ.store.all("reviews").length];
  const stats = JSON.stringify(await api2("GET", "/api/stats"));
  const cards = JSON.stringify(IQ.store.all("cards"));
  const done = await IQ.store.compact(2);
  ok(done.questions === 5 && IQ.store.all("questions").length === 1, "old questions tidied (latest kept)");
  eq([IQ.store.all("decks").length, IQ.store.all("cards").length, IQ.store.all("reviews").length], before, "progress kept");
  eq(JSON.stringify(IQ.store.all("cards")), cards, "species progress unchanged");
  eq(JSON.stringify(await api2("GET", "/api/stats")), stats, "statistics unchanged");
  ok(IQ.store.all("reviews").every((r) => !("choices" in r) && !("card_after" in r)), "extra copies dropped");
  const latest = new Map();
  for (const r of IQ.store.all("reviews")) if (!latest.has(r.card_id) || r.id > latest.get(r.card_id).id) latest.set(r.card_id, r);
  ok([...latest.values()].every((r) => "stability" in r.card_before), "latest answer per species keeps what rating needs");
  // Studying carries on, and the latest answer's rating can still be changed.
  const q = await api2("GET", `/api/decks/${d.id}/next?practice=true`);
  const card = IQ.store.get("cards", IQ.store.get("questions", q.question_id).card_id);
  await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: card.taxon_id });
  eq((await api2("POST", `/api/questions/${q.question_id}/rate`, { rating: 4 })).rating, 4);
});

test("free up space: deletes saved iNaturalist results, keeps progress", async () => {
  const d = await listDeck();
  const q = await api2("GET", `/api/decks/${d.id}/next`);
  await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: q.choices[0].id });
  ok((await IQ.store.cacheCount()) > 0 && IQ.store.all("observations").length > 0);
  const before = [IQ.store.all("decks").length, IQ.store.all("cards").length, IQ.store.all("reviews").length];
  await IQ.store.freeUpSpace();
  eq([await IQ.store.cacheCount(), IQ.store.all("observations").length], [0, 0]);
  eq([IQ.store.all("decks").length, IQ.store.all("cards").length, IQ.store.all("reviews").length], before, "progress kept");
  const q2 = await api2("GET", `/api/decks/${d.id}/next`);           // studying carries on
  ok(q2.question_id && q2.photos.length);
});

test("unknown address gives a clear error", async () => {
  await throws(api2("GET", "/api/nope"), /Not found/);
});

// ---- forum requests (0.10.1) ---------------------------------------------------
test("keep practising goes round every studied species, not the same 3", async () => {
  const d = await listDeck(["Turdus merula", "Song Thrush", "Mistle Thrush", "Redwing", "Fieldfare", "European Robin", "Common Nightingale"]);
  const now = IQ.util.now();
  for (const [i, c] of IQ.store.where("cards", (c) => c.deck_id === d.id).entries()) {
    const learning = i < 3;     // 3 being learned (due in 15 minutes), 4 learned (due in weeks)
    await IQ.store.update("cards", c.id, { state: learning ? 1 : 2, due: now + (learning ? 900 : 30 * 86400),
                                           stability: learning ? 0.5 : 30, difficulty: 5, reps: 2, last_review: now - 60 });
  }
  const seen = [];
  for (let k = 0; k < 7; k++) {
    const q = await api2("GET", `/api/decks/${d.id}/next?practice=true`);
    seen.push(IQ.store.get("questions", q.question_id).card_id);
    await api2("POST", `/api/questions/${q.question_id}/answer`, { taxon_id: q.choices[0].id });
  }
  eq(new Set(seen).size, 7, `practice showed ${new Set(seen).size} different species in 7 questions`);
});

test("scientific names only: the question says so", async () => {
  const d = await listDeck(["Turdus merula", "Song Thrush", "Redwing", "Fieldfare"], { scientific_names: true });
  eq(d.scientific_names, true);
  eq((await api2("GET", `/api/decks/${d.id}/next`)).scientific_names, true);
  await api2("PATCH", `/api/decks/${d.id}`, { scientific_names: false });
  eq((await api2("GET", `/api/decks/${d.id}`)).scientific_names, false);
});

// ---- shared deck links and the word filter (0.10.0) ----------------------------
test("word filter: catches disguised swearing, lets nature names through", () => {
  for (const bad of ["fuck", "F U C K", "f.u.c.k", "fuuuuck", "Fück", "fuсk (Cyrillic с)", "5h1t birds", "sh*t", "n1gg3r",
                     "mother fucker", "fu ck", "nazi birds", "Birds at www.example.com", "@someone", "p0rn"]) {
    ok(!WordFilter.isClean(bad), `missed: ${bad}`);
  }
  for (const good of ["Great tits of Britain", "Blue-footed boobies", "Woodcock and snipe", "Bastard toadflax",
                      "Oilseed rape pests", "Scunthorpe birds", "Shiitake and friends", "Sussex wildflowers", "Dickcissel",
                      "Amanita vaginata group", "Pennisetum grasses", "Spicy peppers", "Assassin bugs", "Cuckoos",
                      "Black swan kingfisher", "Top 50 moths (UK)", "Raccoons", "Cock-of-the-rock", "Shag and cormorant"]) {
    ok(WordFilter.isClean(good), `blocked: ${good}`);
  }
  eq(WordFilter.safeName("  sh1t  "), "Shared deck");
  eq(WordFilter.safeName("Moths\u0000 of  Kent"), "Moths of Kent");
  eq(WordFilter.safeName("12345"), "Shared deck");            // no letters
  eq(WordFilter.safeName("x".repeat(100)).length, 60);
});

test("deck link: species ids packed small and read back exactly", () => {
  const ids = [12716, 3, 144849, 12716, 5000000, 47];
  const packed = DeckLink.packIds(ids);
  ok(/^[0-9a-z.]+$/.test(packed), packed);
  eq(DeckLink.unpackIds(packed), [3, 47, 12716, 144849, 5000000]);
  eq(DeckLink.unpackIds("1.x!"), null);
  eq(DeckLink.unpackIds(""), null);
  const s = DeckLink.read(`v=1&n=${encodeURIComponent("Kent moths")}&s=${packed}&c=9&d=-4&o=nonsense&hd=0&p=97394&pn=Kent`);
  eq([s.name, s.ids.length, s.num_choices, s.new_per_day, s.new_order, s.hide_dead, s.place_id, s.place_name],
     ["Kent moths", 5, 6, 0, "common", false, 97394, "Kent"]);
  eq(DeckLink.read(`n=f%20u%20c%20k&s=${packed}`).name, "Shared deck");   // checked when opened, too
  eq(DeckLink.read("n=hello"), null);
  ok(DeckLink.read(`s=${packed}`).key === DeckLink.read(`s=${packed}&n=other`).key, "same species, same fingerprint");
});

// ---- spaced repetition tuned to you (0.15.0) ------------------------------------
// A pretend learner: the app schedules them with the standard weights, but whether they
// remember each time comes from their own memory (weights trueW), with dice.
function simulateLearner(trueW, cards = 60, days = 240, seed = 7) {
  const F = IQ.fsrs, app = F.make(F.DEFAULT_W), truth = F.make(trueW);
  let x = seed;
  const dice = () => { x = (Math.imul(x, 1664525) + 1013904223) >>> 0; return x / 4294967296; };
  const reviews = [], t0 = 1.75e9;
  for (let c = 1; c <= cards; c++) {
    let st = F.newCard(), tr = F.newCard(), t = t0 + c * 3600;
    while (t < t0 + days * 86400) {
      const p = tr.stability == null ? 0.7 : truth.retrievability((t - tr.last_review) / 86400, tr.stability);
      const rating = dice() < p ? F.GOOD : F.AGAIN;
      reviews.push({ id: reviews.length + 1, card_id: c, deck_id: 1, rating, correct: rating > 1 ? 1 : 0, reviewed_at: t });
      st = IQ.scheduler.scheduleWith(app, st, rating, t);
      tr = truth.review(tr, rating, t);
      t = st.due;
    }
  }
  return reviews;
}

test("spaced repetition tuned to you: finds how a learner really remembers", async () => {
  const F = IQ.fsrs;
  for (const [label, factor] of [["remembers well", 4], ["forgets fast", 0.3]]) {
    const trueW = F.DEFAULT_W.map((v, i) => (i < 4 ? v * factor : v));
    const d = IQ.tune.data(simulateLearner(trueW, 150));
    ok(IQ.tune.enough(d), `${label}: ${d.answers} answers, ${d.spaced} a day or more apart`);
    const r = await IQ.tune.fit(d.hist);
    ok(r.after < r.before * 0.98, `${label}: fits better (${r.before.toFixed(4)} → ${r.after.toFixed(4)})`);
    ok(r.after < IQ.tune.loss(trueW, d.hist).loss + 0.02, `${label}: about as good as the truth`);
    ok(r.w.every((v, i) => v >= IQ.tune.BOUNDS[i][0] && v <= IQ.tune.BOUNDS[i][1]), `${label}: inside FSRS's limits`);
    ok(r.w[0] <= r.w[1] && r.w[1] <= r.w[2] && r.w[2] <= r.w[3], `${label}: Again < Hard < Good < Easy`);
    // On average, the tuned weights predict how often they're right, closer than the standard ones.
    const std = IQ.tune.loss(F.DEFAULT_W, d.hist), tuned = IQ.tune.loss(r.w, d.hist);
    const off = (x) => Math.abs(x.predicted - x.actual);
    ok(off(tuned) < 0.015 && off(tuned) < off(std),
       `${label}: right ${(100 * std.actual).toFixed(1)}% of the time; predicted ${(100 * std.predicted).toFixed(1)}% standard, ${(100 * tuned.predicted).toFixed(1)}% tuned`);
    ok(factor > 1 ? r.w[2] > F.DEFAULT_W[2] : r.w[2] < F.DEFAULT_W[2], `${label}: a first Good sticks ${factor > 1 ? "longer" : "less long"}: ${r.w[2]}`);
  }
});

test("spaced repetition tuned to you: the quick replay gives the same as FSRS itself", () => {
  const F = IQ.fsrs, w = F.DEFAULT_W.map((v, i) => (i < 4 ? v * 2 : i === 8 ? v + 0.3 : v));
  // Some Hard and Easy answers too, and a practice answer before it was due.
  const revs = simulateLearner(F.DEFAULT_W, 30, 120).map((r, k) => ({ ...r, rating: r.rating === 3 ? [2, 3, 3, 4][k % 4] : r.rating }));
  revs.push({ id: 9999, card_id: 1, rating: 3, reviewed_at: revs.filter((r) => r.card_id === 1).pop().reviewed_at + 2 * 86400 });
  const hist = IQ.tune.histories(revs);
  for (const weights of [F.DEFAULT_W, w]) {
    const a = IQ.tune.loss(weights, hist), b = IQ.tune.lossByReview(weights, hist);
    eq(a.n, b.n);
    near(a.loss, b.loss, 1e-9);
  }
});

test("spaced repetition tuned to you: needs enough answers, used straight away, can be undone", async () => {
  const F = IQ.fsrs;
  await IQ.store.putMany("reviews", simulateLearner(F.DEFAULT_W, 5, 30));
  let r = await IQ.tune.tuneNow();
  eq([r.tuned, r.reason], [false, "not enough"]);
  eq(IQ.tune.saved(), null);
  await IQ.store.wipe();
  await IQ.store.putMany("reviews", simulateLearner(F.DEFAULT_W.map((v, i) => (i < 4 ? v * 4 : v))));
  r = await IQ.tune.tuneNow();
  ok(r.tuned && IQ.tune.better(r) > 0, JSON.stringify(r));
  eq(IQ.scheduler.fsrs.w, r.w, "used from the next answer");
  const std = F.make(F.DEFAULT_W).review(F.newCard(), F.GOOD, 0).scheduled_days;
  ok(IQ.scheduler.fsrs.review(F.newCard(), F.GOOD, 0).scheduled_days > std, "a new species answered Good comes back later");
  IQ.scheduler.useWeights(null);
  IQ.tune.start();                                         // the page opening again
  eq(IQ.scheduler.fsrs.w, r.w, "kept for next time");
  IQ.tune.reset();
  eq([IQ.scheduler.fsrs.w, IQ.tune.saved(), IQ.tune.auto()], [F.DEFAULT_W, null, false], "back to the standard settings");
});

// ---- daily challenge (0.10.0) -------------------------------------------------
test("daily challenge: the same picks for everyone, a new theme each day", () => {
  const list = Array.from({ length: 30 }, (_, i) => ({ id: `t${i}` }));
  eq(Daily.themeFor("2026-12-06", list), Daily.themeFor("2026-12-06", list.slice()));
  // Every theme once before any comes again.
  const month = Array.from({ length: 30 }, (_, d) => Daily.themeFor(`2027-01-${String(d + 1).padStart(2, "0")}`, list).id);
  ok(new Set(month).size >= 25, `themes repeat too soon: ${new Set(month).size}`);
  eq(Daily.number("2026-12-05"), 1);
  eq(Daily.number("2027-01-01"), 28);
  ok(Daily.rnd("a") !== Daily.rnd("b") && Daily.rnd("a") === Daily.rnd("a"));
  // Wrong answers: the closest relatives first, in an order that doesn't depend on the list's order.
  const t = (id, anc) => ({ id, name: `S${id}`, ancestor_ids: anc });
  const pool = [t(1, [9, 10, 11]), t(2, [9, 10, 11]), t(3, [9, 10, 12]), t(4, [9, 13, 14]), t(5, [9, 10, 11]), t(6, [99])];
  const c1 = Daily.choicesFor("2026-12-06", pool[0], pool), c2 = Daily.choicesFor("2026-12-06", pool[0], pool.slice().reverse());
  eq(c1, c2);
  eq(c1.map((c) => c.id).sort(), [1, 2, 3, 5]);
  eq(Daily.shareText({ number: 3, theme: { icon: "🦋", name: "Butterflies" }, answers: [{ right: true }, { right: false }] })
    .split("\n").slice(0, 3), ["Second Nature daily #3 🌿", "🦋 Butterflies: 1/2", "🟩🟥"]);
});

test("daily challenge: themes from daily-themes.json from day 1, the gallery when there are too few", async () => {
  const world = Array.from({ length: 8 }, (_, i) => ({ id: `t${i + 1}`, taxon_id: i + 1, name: `Group ${i + 1} of the world`, icon: "🐦" }));
  const gallery = [{ id: "g1", name: "Gallery deck", taxon: "Aves" }];
  const had = window.loadGallery;
  window.loadGallery = async () => ({ sections: [{ decks: gallery }] });
  try {
    Daily.worldForTests = world;
    eq((await Daily.themes("2026-12-05"))[0].id, world[0].id);           // from challenge #1 (0.10.8)
    eq((await Daily.themes("2026-12-06")).length, 8);
    const firstCycle = new Set(Array.from({ length: 8 }, (_, d) => Daily.themeFor(`2026-12-${String(5 + d).padStart(2, "0")}`, world).id));
    eq(firstCycle.size, 8, "each worldwide theme once before any repeats");
    Daily.worldForTests = world.slice(0, 3);                              // too few: the gallery
    eq((await Daily.themes("2026-12-06"))[0].id, "g1");
  } finally { Daily.worldForTests = null; window.loadGallery = had; }
});

test("daily challenge: levels shown, mixed through the days, gentler wrong answers on easy themes", () => {
  const levels = ["easy", "medium", "hard", "expert"];
  const world = Array.from({ length: 20 }, (_, i) => ({ id: `t${i}`, taxon_id: i + 1, name: `G${i}`, level: levels[i % 4] }));
  // Challenge #1 (5 Dec 2026) starts the list's first cycle of 20 days.
  const days = Array.from({ length: 20 }, (_, d) => Daily.themeFor(`2026-12-${String(d + 5).padStart(2, "0")}`, world));
  eq(new Set(days.map((t) => t.id)).size, 20, "each theme once per cycle");
  // No long runs of one level.
  let run = 1, longest = 1;
  for (let k = 1; k < days.length; k++) { run = days[k].level === days[k - 1].level ? run + 1 : 1; longest = Math.max(longest, run); }
  ok(longest <= 2, `${longest} days in a row at one level`);
  const t = (id, anc) => ({ id, name: `S${id}`, ancestor_ids: anc });
  const pool = [t(1, [9, 10, 11]), t(2, [9, 10, 11]), t(3, [9, 10, 11]), t(5, [9, 10, 11]), t(6, [99]), t(7, [98]), t(8, [97])];
  const closeOnes = (lv) => Daily.choicesFor("2027-02-01", pool[0], pool, lv).filter((c) => [2, 3, 5].includes(c.id)).length;
  eq([closeOnes("expert"), closeOnes("hard"), closeOnes("medium"), closeOnes("easy")], [3, 3, 2, 1]);
  ok(Daily.shareText({ number: 9, theme: { icon: "🐦", name: "Gulls of the world", level: "hard" }, answers: [{ right: true }] })
    .includes("Gulls of the world (hard): 1/1"));
});

test("daily challenge: past challenges (0.14.0), played late, kept, not in the streak", async () => {
  eq([Daily.keyFor(1), Daily.keyFor(28), Daily.number(Daily.keyFor(400))], ["2026-12-05", "2027-01-01", 400]);
  ok(Daily.shareText({ number: 3, theme: { name: "B" }, answers: [{ right: true }] }).endsWith("#/daily/3"), "the link opens that day");
  const keys = [Daily.KEY, Daily.RESULTS, Daily.PAST], kept = keys.map((k) => localStorage.getItem(k));
  const world = Array.from({ length: 8 }, (_, i) => ({ id: `t${i}`, taxon_id: i + 1, name: `G${i}`, icon: "🐦", level: "hard" }));
  Daily.worldForTests = world;
  // Play a day without iNaturalist: one question, answered right or wrong.
  const play = async (key, right = true) => {
    const s = await Daily.state(key);
    Object.assign(s, { pool: [], order: [], short: true, questions: [{ answer: { id: 1 } }] });
    Daily.answer(s, 0, right ? 1 : 2);
    return s;
  };
  try {
    keys.forEach((k) => localStorage.removeItem(k));
    Daily.todayForTests = "2026-12-10";                                   // challenge #6
    const days = await Daily.archive();
    eq(days.map((d) => d.number), [6, 5, 4, 3, 2, 1], "newest first, from today");
    eq(days[3].theme.name, Daily.themeFor("2026-12-07", world).name, "the theme everyone got that day");
    const s = await play("2026-12-07");
    eq([s.number, s.late], [3, true]);
    eq([Daily.result("2026-12-07").late, Daily.result("2026-12-07").sq, Daily.streak()], [true, "1", 0], "late: no streak");
    eq((await Daily.state("2026-12-07")).answers.length, 1, "kept with its answers");
    eq(Daily.shareTextFor(Daily.result("2026-12-07")).split("\n"), ["Second Nature daily #3 🌿", `🐦 ${s.theme.name} (hard): 1/1`, "🟩",
       (typeof siteUrl === "function" ? siteUrl() : "https://dmarquand1.github.io/second-nature/") + "#/daily/3"]);
    eq((await Daily.archive())[3].result.right, 1, "your score in the list");
    await play("2026-12-10", false);                                       // today's, on the day
    eq(Daily.streak(), 1);
    ok(!Daily.result("2026-12-10").late);
    // The next day, yesterday's goes with the past ones (so it can be shown in full).
    Daily.todayForTests = "2026-12-11";
    await Daily.state();
    eq((await Daily.state("2026-12-10")).answers.length, 1);
    eq(Daily.streak(), 1, "yesterday's still counts until today's is missed");
    // Only the most recent few past days keep their photos.
    Daily.todayForTests = "2026-12-30";
    for (let d = 12; d <= 29; d++) await play(`2026-12-${d}`);
    eq(Object.keys(JSON.parse(localStorage.getItem(Daily.PAST))).length, 7);
    ok(Daily.result("2026-12-12"), "older scores are still kept");
  } finally {
    Daily.worldForTests = null; Daily.todayForTests = null;
    keys.forEach((k, i) => (kept[i] == null ? localStorage.removeItem(k) : localStorage.setItem(k, kept[i])));
  }
});

test("daily challenge: only open-licence photos, never dead ones", () => {
  const photo = (code) => ({ url: "https://x/photos/1/square.jpg", license_code: code, attribution: "(c) a" });
  eq(Daily.usable({ id: 1, photos: [photo(null)] }), null);
  eq(Daily.usable({ id: 1, photos: [photo("cc-by")], annotations: [{ controlled_attribute_id: 17, controlled_value_id: 19 }] }), null);
  const q = Daily.usable({ id: 1, location: "51.5,-1.2", photos: [photo(null), photo("cc-by-nc")] });
  eq([q.photos.length, q.photos[0].url, q.photos[0].license_name, q.location.lat], [1, "https://x/photos/1/medium.jpg", "CC BY-NC", 51.5]);
});

// ---- live checks against the real iNaturalist (tests.html?live) --------------
test.live("iNaturalist answers this browser directly (search)", async () => {
  const r = await IQ.inat.autocompleteTaxa("Turdus merula");
  ok(r.some((t) => t.name === "Turdus merula"), "Turdus merula not found");
});

test.live("open-licence photos come from the open-data server", async () => {
  const [t] = (await IQ.inat.searchTaxa("Turdus merula", "species")).filter((x) => x.name === "Turdus merula");
  const obs = await IQ.inat.observations(t.id, null, 20);
  ok(obs.length >= 5, `only ${obs.length} observations`);
  const photos = obs.flatMap((o) => o.photos);
  ok(photos.some((p) => IQ.config.OPEN_LICENCES.includes(p.license_code)), "no open-licence photos");
  ok(photos.some((p) => p.url.includes("inaturalist-open-data")), "photos not on the open-data server");
  ok(obs.every((o) => Array.isArray(o.annotations)), "observations don't include annotations (needed to hide dead ones)");
  ok(obs.every((o) => o.faves_count !== undefined), "observations don't say how many favourites they have");
});

test.live("look-alike lookups work", async () => {
  const [t] = (await IQ.inat.searchTaxa("Turdus merula", "species")).filter((x) => x.name === "Turdus merula");
  ok((await IQ.inat.similarSpecies(t.id)).length > 0, "no similar species");
  ok((await IQ.inat.speciesCounts({ taxon_id: t.id, per_page: 5 })).length > 0, "no species counts");
});

test.live("typed answers: name search and the ladder (0.12.0)", async () => {
  const found = await IQ.quiz.searchSpecies("blackbird");
  const bb = found.find((t) => t.name === "Turdus merula");
  ok(bb, "blackbird not found by its common name");
  ok((await IQ.quiz.searchSpecies("turdus mer", true)).some((t) => t.name === "Turdus merula"), "not found by scientific name");
  const whites = (await IQ.quiz.searchSpecies("zoothera dauma")).find((t) => t.name === "Zoothera dauma");
  ok(whites, "White's Thrush not found");
  const rows = Object.fromEntries((await IQ.quiz.ladder(bb.id, whites.id)).map((r) => [r.rank, r]));
  eq(IQ.config.LADDER_RANKS.filter((r) => rows[r]).length, 6);
  eq([rows.kingdom.name, rows.family.known, rows.family.name, rows.genus.known], ["Animalia", true, "Turdidae", false]);
});

test.live("a real deck gives a real question", async () => {
  const d = await listDeck(["Turdus merula", "Erithacus rubecula"]);
  eq(d.num_cards, 2);
  const q = await api2("GET", `/api/decks/${d.id}/next`);
  ok(q.photos.length > 0 && q.choices.length === 5, "question incomplete");
  await new Promise((resolve, reject) => {
    const im = new Image(); im.onload = resolve; im.onerror = () => reject(new Error("photo didn't load")); im.src = q.photos[0].url;
  });
});
