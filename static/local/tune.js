// Spaced repetition tuned to you (0.15.0). FSRS has 19 numbers ("weights") that describe how
// memory works: how long a species sticks after the first answer, how much a right answer
// strengthens it, how much a wrong one sets it back... The standard ones fit people on
// average. With enough of your own answers, this finds the ones that fit you, so species
// come back when you're really about to forget them: sooner if you forget fast, later if
// you don't.
//
// How: replay every species' answers with a set of weights (every answer counting, as in the
// official FSRS optimiser) and, at each answer that came a day or more after the one before, ask "how likely was a right answer?" (FSRS's
// retrievability). The better the weights, the closer those guesses are to what you really
// did (measured by log loss). The weights are then nudged downhill a little at a time
// (Adam, with slopes found by trying each weight a bit up and a bit down), kept inside the
// limits FSRS allows, and held close to the standard ones when there's little data.
// Kept only if they fit your answers better than the standard ones.
//
// Nothing is rescheduled when the weights change: they apply from each species' next answer.
// See docs/07-spaced-repetition.md.
IQ.tune = (() => {
  const F = IQ.fsrs, S = IQ.store, U = IQ.util, cfg = IQ.config;
  const DAY = 86400;
  const SAVED = "fsrsTuned", AUTO = "fsrsAutoTune";
  // FSRS-5's limits for each weight (as in the official optimiser, fsrs-rs).
  const BOUNDS = [[0.001, 100], [0.001, 100], [0.001, 100], [0.001, 100], [1, 10], [0.001, 4], [0.001, 4],
    [0.001, 0.75], [0, 4.5], [0, 0.8], [0.001, 3.5], [0.001, 5], [0.001, 0.25], [0.001, 0.9], [0, 4], [0, 1],
    [1, 6], [0, 2], [0, 2]];
  const STEPS = 200, RATE = 0.03, H = 1e-3, MAX_ANSWERS = 20000;

  // The weights are searched in a space where one step means much the same for each:
  // the first four (starting stabilities, 0.001 to 100 days) by their logarithm, the
  // rest as a fraction of their allowed range.
  const toX = (w) => w.map((v, i) => (i < 4 ? Math.log(v) : (v - BOUNDS[i][0]) / (BOUNDS[i][1] - BOUNDS[i][0])));
  const fromX = (x) => x.map((v, i) => (i < 4 ? Math.exp(v) : BOUNDS[i][0] + v * (BOUNDS[i][1] - BOUNDS[i][0])));
  function clampX(x) {
    const out = x.map((v, i) => (i < 4 ? Math.min(Math.max(v, Math.log(BOUNDS[i][0])), Math.log(BOUNDS[i][1]))
                                       : Math.min(Math.max(v, 0), 1)));
    // Again < Hard < Good < Easy for how long a first answer sticks.
    const first = out.slice(0, 4).sort((a, b) => a - b);
    for (let i = 0; i < 4; i++) out[i] = first[i];
    return out;
  }

  // Each species' answers in order: [{ t, rating }], from the saved reviews.
  function histories(reviews = S.all("reviews")) {
    const ok = reviews.filter((r) => r.rating >= 1 && r.rating <= 4 && r.reviewed_at && r.card_id != null)
      .sort((a, b) => (a.reviewed_at - b.reviewed_at) || (a.id - b.id)).slice(-MAX_ANSWERS);
    const byCard = new Map();
    for (const r of ok) {
      if (!byCard.has(r.card_id)) byCard.set(r.card_id, []);
      byCard.get(r.card_id).push({ t: r.reviewed_at, rating: r.rating });
    }
    return [...byCard.values()];
  }

  // How well weights w predict the answers: mean log loss over the answers that came a day
  // or more after the one before (lower is better), how many there were, and the average
  // chance of a right answer they predicted against how often you were really right.
  //
  // Every answer counts towards memory here, as in the official optimiser, including practice
  // answers the scheduler doesn't let move a species' due date (scheduler.js): a right answer
  // is a right answer. (Leaving them out made the fit jumpy, since which answers count as
  // practice changes with the weights being tried.)
  //
  // Tuning replays every answer thousands of times, so this is FSRS's review() (fsrs.js)
  // boiled down to the numbers that matter: stability, difficulty and state, with no objects
  // made along the way. lossByReview() below does the same with review() itself, and a test
  // checks they agree.
  function loss(w, hist) {
    const { NEW, LEARNING, REVIEW, RELEARNING, AGAIN, HARD, EASY, FACTOR, DECAY } = F;
    const clampD = (d) => (d < 1 ? 1 : d > 10 ? 10 : d);
    const initD = (r) => clampD(w[4] - Math.exp(w[5] * (r - 1)) + 1), dEasy = initD(EASY);
    const nextD = (d, r) => clampD(w[7] * dEasy + (1 - w[7]) * (d - w[6] * (r - 3) * (10 - d) / 9));
    let sum = 0, n = 0, predicted = 0, right = 0;
    for (const answers of hist) {
      let state = NEW, s = 0, d = 0, last = 0;
      for (const a of answers) {
        const r = a.rating, days = state === NEW ? 0 : Math.max(a.t - last, 0) / DAY;
        if (state !== NEW && days >= 1) {
          let p = Math.pow(1 + FACTOR * days / s, DECAY);
          p = p < 1e-4 ? 1e-4 : p > 1 - 1e-4 ? 1 - 1e-4 : p;
          sum -= r > AGAIN ? Math.log(p) : Math.log(1 - p);
          predicted += p; right += r > AGAIN ? 1 : 0;
          n++;
        }
        if (state === NEW) {
          s = Math.max(w[r - 1], 0.1); d = initD(r);
          state = r === AGAIN || r === HARD ? LEARNING : REVIEW;
        } else if (state === LEARNING || state === RELEARNING || days < 1) {
          s = s * Math.exp(w[17] * (r - 3 + w[18])); d = nextD(d, r);
          if (state === REVIEW) state = r === AGAIN ? RELEARNING : REVIEW;
          else if (r !== AGAIN && r !== HARD) state = REVIEW;
        } else {
          const R = Math.pow(1 + FACTOR * days / s, DECAY), d0 = d;
          d = nextD(d, r);
          if (r === AGAIN) {
            s = Math.min(w[11] * Math.pow(d0, -w[12]) * (Math.pow(s + 1, w[13]) - 1) * Math.exp(w[14] * (1 - R)), s);
            state = RELEARNING;
          } else {
            s = s * (1 + Math.exp(w[8]) * (11 - d0) * Math.pow(s, -w[9]) * (Math.exp(w[10] * (1 - R)) - 1) *
                    (r === HARD ? w[15] : 1) * (r === EASY ? w[16] : 1));
            state = REVIEW;
          }
        }
        last = a.t;
      }
    }
    return { loss: n ? sum / n : NaN, n, predicted: n ? predicted / n : NaN, actual: n ? right / n : NaN };
  }
  // The same, the slow way, with FSRS's own review() (for the tests).
  function lossByReview(w, hist) {
    const f = F.make(w, cfg.DESIRED_RETENTION);
    let sum = 0, n = 0;
    for (const answers of hist) {
      let st = F.newCard();
      for (const a of answers) {
        if (st.stability != null && (a.t - st.last_review) / DAY >= 1) {
          const p = Math.min(Math.max(f.retrievability((a.t - st.last_review) / DAY, st.stability), 1e-4), 1 - 1e-4);
          sum -= a.rating > F.AGAIN ? Math.log(p) : Math.log(1 - p);
          n++;
        }
        st = f.review(st, a.rating, a.t);
      }
    }
    return { loss: n ? sum / n : NaN, n };
  }

  // What there is to tune from: answers, and those a day or more after the one before.
  function data(reviews) {
    const hist = histories(reviews);
    return { hist, answers: hist.reduce((n, h) => n + h.length, 0), spaced: loss(F.DEFAULT_W, hist).n };
  }
  const enough = (d) => d.answers >= cfg.TUNE_MIN_ANSWERS && d.spaced >= cfg.TUNE_MIN_SPACED;

  // Find the weights that fit these answers best. Gives the page a moment between steps.
  async function fit(hist, onStep) {
    const x0 = toX(F.DEFAULT_W);
    const base = loss(F.DEFAULT_W, hist);
    const pull = 5 / Math.max(base.n, 1);                  // keeps weights near the standard ones with little data
    const objective = (x) => loss(fromX(x), hist).loss + pull * x.reduce((s, v, i) => s + (v - x0[i]) ** 2, 0);
    let x = x0.slice();
    const m = x.map(() => 0), v = x.map(() => 0), b1 = 0.9, b2 = 0.999;
    for (let step = 1; step <= STEPS; step++) {
      const g = x.map((_, i) => {
        const up = x.slice(), down = x.slice();
        up[i] += H; down[i] -= H;
        return (objective(clampX(up)) - objective(clampX(down))) / (2 * H);
      });
      x = clampX(x.map((xi, i) => {
        m[i] = b1 * m[i] + (1 - b1) * g[i];
        v[i] = b2 * v[i] + (1 - b2) * g[i] * g[i];
        const mh = m[i] / (1 - b1 ** step), vh = v[i] / (1 - b2 ** step);
        return xi - RATE * mh / (Math.sqrt(vh) + 1e-8);
      }));
      if (onStep) onStep(step, STEPS);
      await U.sleep(0);                                    // keep the page responsive
    }
    const w = fromX(x).map((n) => +n.toFixed(5));
    return { w, before: base.loss, after: loss(w, hist).loss, spaced: base.n };
  }

  // ---- saved in this browser ---------------------------------------------------------
  const saved = () => IQ.settings.get(SAVED, null);
  const auto = () => IQ.settings.get(AUTO, true) !== false;

  // Tune now from all your answers. Keeps the result only if it fits better than the
  // standard weights. Returns what happened, for the Settings page.
  let running = null;
  function tuneNow(onStep) {
    if (running) return running;
    running = (async () => {
      const d = data();
      if (!enough(d)) return { tuned: false, reason: "not enough", ...counts(d) };
      const r = await fit(d.hist, onStep);
      if (!(r.after < r.before)) return { tuned: false, reason: "no better", ...counts(d) };
      const s = { w: r.w, at: U.now(), answers: d.answers, spaced: r.spaced, before: r.before, after: r.after };
      IQ.settings.set(SAVED, s);
      IQ.scheduler.useWeights(s.w);
      return { tuned: true, ...s };
    })().finally(() => { running = null; });
    return running;
  }
  const counts = (d) => ({ answers: d.answers, spaced: d.spaced });

  // Back to the standard weights (and no automatic tuning until switched on again).
  function reset() {
    IQ.settings.set(SAVED, null);
    IQ.settings.set(AUTO, false);
    IQ.scheduler.useWeights(null);
  }
  function setAuto(on) { IQ.settings.set(AUTO, !!on); }
  // Forget the tuning (after deleting everything or restoring a backup): standard weights,
  // and automatic tuning back on, so it tunes again from the answers you now have.
  function forget() {
    IQ.settings.set(SAVED, null);
    IQ.settings.set(AUTO, null);
    IQ.scheduler.useWeights(null);
  }

  // When the page opens: use your tuned weights, and (if automatic) tune again in the
  // background once there's enough new to learn from: the first time there are enough
  // answers, then every TUNE_EVERY_DAYS days if you've answered at least a fifth more.
  function start() {
    const s = saved();
    if (s && Array.isArray(s.w) && s.w.length === F.DEFAULT_W.length) IQ.scheduler.useWeights(s.w);
    if (!cfg.TUNE_AUTO || !auto()) return;
    setTimeout(() => {
      const now = saved();
      if (now && (U.now() - now.at < cfg.TUNE_EVERY_DAYS * DAY || S.all("reviews").length < now.answers * 1.2)) return;
      tuneNow().catch((e) => console.warn("Tuning spaced repetition:", e));
    }, 5000);
  }

  // How much better tuned weights fit than the standard ones, as a percentage.
  const better = (s) => (s && s.before > 0 ? Math.round(100 * (s.before - s.after) / s.before) : 0);

  return { BOUNDS, histories, loss, lossByReview, data, enough, fit, tuneNow, reset, forget, setAuto, auto, saved, start, better, toX, fromX };
})();
