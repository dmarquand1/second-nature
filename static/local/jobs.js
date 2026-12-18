// Background jobs (building decks, warming up photos), like app/jobs.py.
// One job runs at a time. Building a deck goes ahead of warming up, and a running
// warm-up pauses between species to let a waiting build go first (see warmup.js).
// Their iNaturalist requests use background priority, so the question you're
// looking at always goes first.
// Jobs only run while the page is open. If you close the tab, the job is
// marked "interrupted" next time, and a deck build carries on where it got to.
IQ.jobs = (() => {
  const S = IQ.store, U = IQ.util;
  const handlers = {};
  const queue = [];
  let running = false;
  let idleWaiters = [];

  const handler = (kind, fn) => { handlers[kind] = fn; };

  // On page load: jobs left over from last time were stopped when the page closed (phones
  // often close a tab in the background). Mark them interrupted, and carry on any deck
  // build from where it got to, so the deck still gets all its species.
  async function markInterrupted() {
    const left = S.where("jobs", (j) => j.status === "queued" || j.status === "running");
    for (const j of left) await S.update("jobs", j.id, { status: "interrupted", finished_at: U.now() });
    // Each deck's latest build, if it didn't finish (including ones stopped before this
    // version, which didn't carry on by themselves).
    const latest = new Map();
    for (const j of S.where("jobs", (j) => j.kind === "build")) {
      if (!latest.has(j.deck_id) || j.id > latest.get(j.deck_id).id) latest.set(j.deck_id, j);
    }
    for (const j of latest.values()) {
      if (j.status !== "interrupted" || !S.get("decks", j.deck_id)) continue;
      if (U.now() - (j.created_at || 0) > 7 * 86400) continue;   // long ago: you may have sorted it out yourself
      const params = { ...(j.params || {}), resumed: true };
      if (params.source_type === "list" && Array.isArray(params.species)) {
        // Same order the build works in: ids first, then names.
        const all = IQ.decks.cleanNames(params.species);
        const ordered = all.filter((n) => /^\d+$/.test(n)).concat(all.filter((n) => !/^\d+$/.test(n)));
        params.species = ordered.slice(j.resume_from || 0);
        if (!params.species.length) { await submit("warmup", j.deck_id, params.quick ? { quick: true } : {}, true); continue; }
      }
      await submit("build", j.deck_id, params);
    }
  }

  async function submit(kind, deckId, params = {}, dedupe = false) {
    if (dedupe) {
      const j = S.where("jobs", (j) => j.kind === kind && j.deck_id === deckId && ["queued", "running"].includes(j.status))[0];
      if (j) return j.id;
    }
    const job = await S.insert("jobs", { kind, deck_id: deckId, status: "queued", params, done: 0, total: null,
                                         message: null, result: null, created_at: U.now(), finished_at: null });
    queue.push(job.id);
    run();
    return job.id;
  }

  async function run() {
    if (running) return;
    running = true;
    while (queue.length) {
      const b = queue.findIndex((q) => (S.get("jobs", q) || {}).kind === "build");     // builds first
      const [id] = queue.splice(b >= 0 ? b : 0, 1);
      const job = S.get("jobs", id);
      if (!job || job.status !== "queued") continue;
      const fn = handlers[job.kind];
      if (!fn) { await S.update("jobs", id, { status: "failed", message: `Unknown job kind ${job.kind}` }); continue; }
      await S.update("jobs", id, { status: "running" });
      let lastWrite = 0;
      const progress = (done, total, message, force) => {
        // Progress shows instantly (it's in memory); saved to storage at most twice a second.
        const r = S.get("jobs", id);
        r.done = done;
        if (total != null) r.total = total;
        if (message != null) r.message = message;
        if (force || Date.now() - lastWrite > 500) { lastWrite = Date.now(); S.put("jobs", r); }
      };
      try {
        // A job marked "quick" (the small starter deck) runs at normal speed instead.
        const result = await fn(id, job.deck_id, job.params || {}, progress, { bg: !(job.params || {}).quick });
        await S.update("jobs", id, { status: "done", result: result || {}, finished_at: U.now() });
      } catch (e) {
        console.error(e);
        // Stopped by the daily request limit: a deck build is only paused, and carries on
        // from where it got to next time the page opens (markInterrupted); on the same day it
        // just pauses again, at no cost, until the limit resets.
        if (e.budget && job.kind === "build") {
          await S.update("jobs", id, { status: "interrupted", paused: true, message: String(e.message), finished_at: U.now() });
          continue;
        }
        await S.update("jobs", id, { status: "failed", message: String(e.message || e).slice(0, 500), finished_at: U.now() });
      }
    }
    running = false;
    idleWaiters.forEach((r) => r());
    idleWaiters = [];
  }

  const get = (id) => S.get("jobs", id);
  // True if a deck build is queued (a running warm-up then pauses to let it go first).
  const buildWaiting = () => queue.some((q) => { const j = S.get("jobs", q); return j && j.kind === "build" && j.status === "queued"; });

  function deckJobs(deckId) {
    const js = S.where("jobs", (j) => j.deck_id === deckId);
    const builds = js.filter((j) => j.kind === "build");
    const lastBuild = builds.length ? Math.max(...builds.map((j) => j.id)) : null;
    return js.filter((j) => ["queued", "running"].includes(j.status) || j.id === lastBuild).sort((a, b) => a.id - b.id);
  }

  // Resolves when no job is queued or running (used by tests).
  const waitIdle = () => (running || queue.length ? new Promise((r) => idleWaiters.push(r)) : Promise.resolve());

  return { handler, submit, get, deckJobs, waitIdle, markInterrupted, buildWaiting };
})();
