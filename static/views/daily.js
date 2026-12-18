// Daily challenge screen (#/daily, 0.10.0): today's 10 photos, then your result to share.
// #/daily/12 (0.14.0) is challenge #12, today's or a past one; #/daily/past lists them all.
// The picking happens in static/daily.js. Uses the quiz's layout, so it fits one screen.
async function DailyView(n = null) {
  const app = document.getElementById("app");
  const todayKey = Daily.today(), latest = Daily.number(todayKey);
  if (n != null && (n < 1 || n > latest)) {
    app.innerHTML = `<div class="card daily-start"><h1>No challenge #${esc(String(n))} yet</h1>
      <p>Today's is #${latest}.</p>
      <div class="row"><a class="btn primary" href="#/daily">Today's challenge</a><a class="btn" href="#/daily/past">Past challenges</a></div></div>`;
    return;
  }
  const key = n == null ? todayKey : Daily.keyFor(n), past = key !== todayKey;
  app.innerHTML = `<div class="card daily-start"><p class="muted">Loading ${past ? `challenge #${n}` : "today's challenge"}…</p></div>`;
  const here = stillHere();
  let s;
  try { s = await Daily.state(key); } catch (e) { app.innerHTML = `<p class="error">${esc(e.message)}</p>`; return; }
  if (!here()) return;
  // Played already, but its photos are no longer kept: show the saved score.
  const saved = Daily.result(key);
  if (saved && !Daily.finished(s)) return savedResult(app, s, saved);

  let map = null, i = 0, alive = true, answered = false, startedTheQuiz = false, current = null;
  const onResize = () => { if (startedTheQuiz) { quizPlaceMap(map); quizFit(map); } };
  window.addEventListener("resize", onResize);
  const cleanup = () => {
    alive = false;
    window.removeEventListener("resize", onResize);
    document.removeEventListener("keydown", onKey);
    if (map) map.remove();
    document.body.classList.remove("quiz-page");
    if (Viewer.isOpen()) Viewer.close();
  };
  window.currentCleanup = cleanup;

  // Start looking up the first questions straight away, so Start is quick.
  const warm = () => Daily.question(s, 0).then(() => Daily.question(s, 1)).catch(() => {});

  if (Daily.finished(s)) return showResult();
  const done = s.answers.filter(Boolean).length;
  if (!done) { startCard(); warm(); } else { i = done; startQuiz(); }

  function startCard() {
    const streak = Daily.streak();
    app.innerHTML = `
      <div class="card daily-start${past ? " daily-past" : ""}">
        <p class="muted small">Daily challenge #${s.number} · ${esc(formatDate(s.key))}${s.theme.level
          ? ` · <span class="level level-${esc(s.theme.level)}">${esc(Daily.LEVEL_LABEL[s.theme.level])}</span>` : ""}</p>
        <div class="daily-theme"><span class="gallery-icon" aria-hidden="true">${esc(s.theme.icon)}</span><h1>${esc(s.theme.name)}</h1></div>
        <p>${Daily.QUESTIONS} wildlife photos from iNaturalist${s.theme.taxon_id ? (s.theme.place ? `, all seen in ${esc(s.theme.place)}` : ", from all over the world") : ""}:
          <b>${past ? `the ones everyone got on ${esc(formatDate(s.key))}` : "the same ones for everyone today"}</b>. Name each one,
          then share your score and see how your friends did.</p>
        <ul class="small daily-rules">
          ${past ? `<li>A past challenge: one go, and it doesn't count towards your streak.</li>`
                 : `<li>One go a day. A new challenge every midnight, from easy to expert.</li>`}
          <li>Just for fun: it doesn't change your decks or when species come back.</li>
        </ul>
        ${streak && !past ? `<p class="small">🔥 ${streak} day${streak === 1 ? "" : "s"} in a row</p>` : ""}
        <div class="row"><button class="btn primary big" id="daily-go">Start <kbd>Enter</kbd></button>
          <a class="btn" href="#/daily/past">${past ? "All past challenges" : "Past challenges"}</a></div>
      </div>`;
    document.getElementById("daily-go").onclick = startQuiz;
  }

  function startQuiz() {
    if (!alive) return;
    startedTheQuiz = true;
    document.body.classList.add("quiz-page");
    app.innerHTML = `
      <div class="row between quiz-head">
        <a href="${past ? "#/daily/past" : "#/"}" class="muted">← ${past ? "Past challenges" : "Decks"}</a>
        <span class="muted daily-title">Daily #${s.number}${s.theme.level ? ` (${esc(Daily.LEVEL_LABEL[s.theme.level].toLowerCase())})` : ""} · ${esc(s.theme.icon)} ${esc(s.theme.name)}</span>
        <span id="score" class="muted"></span>
      </div>
      <div id="quiz" class="quiz"></div>`;
    showQuestion();
  }

  function scoreLine() {
    const n = s.answers.filter(Boolean).length;
    document.getElementById("score").textContent = `${Math.min(i + 1, Daily.total(s))} of ${Daily.total(s)} · ${Daily.score(s)} right`;
    return n;
  }

  async function showQuestion() {
    const quiz = document.getElementById("quiz");
    quiz.innerHTML = `<div class="loading-box" role="status"><p class="loading-text">Finding ${past ? "" : "today's "}photo ${i + 1} on iNaturalist…</p>
      <div class="lbar"><span style="width:50%"></span></div></div>`;
    let q;
    try { q = await Daily.question(s, i); } catch (e) {
      if (!alive) return;
      quiz.innerHTML = `<p class="error">${esc(e.message)}</p><button class="btn" id="retry">Try again</button>`;
      document.getElementById("retry").onclick = showQuestion;
      return;
    }
    if (!alive) return;
    if (!q) return showResult();                 // fewer usable species than questions today
    await new Promise((r) => { const im = new Image(); const t = setTimeout(r, 8000); im.onload = im.onerror = () => { clearTimeout(t); r(); }; im.src = q.obs.photos[0].url; });
    if (!alive) return;
    Daily.question(s, i + 1).catch(() => {});    // get the next one ready
    answered = false;
    scoreLine();
    const o = q.obs, loc = o.location;
    quiz.innerHTML = `
      <section class="photos">
        <div class="main-photo" title="Click to zoom (Z)"><img id="main-img" src="${esc(o.photos[0].url)}" alt="Mystery organism">
          <p class="photo-meta">${loc.place_guess ? `📍 ${esc(loc.place_guess)}` : ""}${o.observed_on ? `${loc.place_guess ? " · " : ""}${esc(formatDate(o.observed_on))}` : ""}</p>
          <button class="zoom-btn" id="zoom-btn" title="Zoom (Z)">⤢ Zoom</button></div>
        <p class="photo-credit muted small" id="photo-credit">${photoCredit(o.photos[0])}</p>
        ${o.photos.length > 1 ? `<div class="thumbs">${o.photos.map((p, k) =>
          `<img src="${esc(p.url)}" data-i="${k}" class="${k === 0 ? "active" : ""}" alt="Photo ${k + 1}">`).join("")}</div>` : ""}
      </section>
      <aside class="side">
        <div id="map" class="map"></div>
        <p class="meta">${o.observed_on ? `<strong>${esc(formatDate(o.observed_on))}</strong><br>` : ""}${loc.place_guess ? esc(loc.place_guess) : ""}
          ${loc.obscured ? `<br><span class="muted small">Location obscured</span>` : ""}</p>
        <div class="choices">${q.choices.map((c, k) => `<button class="choice" data-id="${c.id}"><kbd>${k + 1}</kbd> ${taxonLabel(c)}</button>`).join("")}</div>
        <div id="reveal"></div>
      </aside>`;
    let photoIndex = 0;
    const setPhoto = (k) => {
      photoIndex = (k + o.photos.length) % o.photos.length;
      const p = o.photos[photoIndex];
      document.getElementById("main-img").src = p.large || p.url;
      document.getElementById("photo-credit").innerHTML = photoCredit(p);
      quiz.querySelectorAll(".thumbs img").forEach((x) => x.classList.toggle("active", +x.dataset.i === photoIndex));
    };
    current = { q, setPhoto, zoom: () => Viewer.open(o.photos.map((p) => ({ url: p.large || p.url, credit: photoCredit(p) })), photoIndex, setPhoto) };
    quiz.querySelectorAll(".thumbs img").forEach((im) => im.addEventListener("click", () => setPhoto(+im.dataset.i)));
    quiz.querySelector(".main-photo").addEventListener("click", (e) => { if (!e.target.closest("#map")) current.zoom(); });
    quiz.querySelectorAll(".choice").forEach((b) => b.addEventListener("click", () => pick(+b.dataset.id)));
    const big = new Image(); big.onload = () => { if (current && current.q === q && photoIndex === 0) document.getElementById("main-img").src = o.photos[0].large; }; big.src = o.photos[0].large;
    map = quizDrawMap(loc, map);
    quizPlaceMap(map);
    if (window.scrollY > 0) window.scrollTo({ top: 0 });
    quizFit(map);
  }
  function pick(id) {
    if (answered || !current) return;
    answered = true;
    const q = current.q, a = Daily.answer(s, i, id);
    scoreLine();
    document.querySelectorAll(".choice").forEach((b) => {
      const bid = +b.dataset.id;
      b.disabled = true;
      if (bid === q.answer.id) b.classList.add("right");
      else if (bid === a.pick) b.classList.add("wrong");
    });
    const last = i + 1 >= Daily.total(s);
    const sheet = document.getElementById("reveal");
    sheet.className = `sheet ${a.right ? "ok" : "bad"}`;
    sheet.innerHTML = `
      <div class="reveal ${a.right ? "ok" : "bad"}">
        <div class="rv-main">
          <h3>${a.right ? "Correct!" : "Not quite."}</h3>
          <p>It's ${taxonLabel(q.answer)}</p>
        </div>
        <div class="rv-side">
          <div class="row"><button class="btn primary" id="daily-next">${last ? "See your result" : "Next"} <kbd>Enter</kbd></button></div>
          <p class="small links"><a href="${esc(q.obs.uri)}" target="_blank" rel="noopener">View observation on iNaturalist</a> ·
            <a href="https://www.inaturalist.org/taxa/${q.answer.id}" target="_blank" rel="noopener">About this species</a></p>
          <p class="muted small attribution">Photos: ${photoCredits(q.obs)}</p>
        </div>
      </div>`;
    document.getElementById("daily-next").onclick = next;
    document.getElementById("daily-next").focus({ preventScroll: true });
    quizFit(map);
    requestAnimationFrame(() => sheet.classList.add("open"));
  }

  function next() {
    if (!answered) return;
    i++;
    current = null;
    if (Daily.finished(s) || i >= Daily.total(s)) return showResult();
    showQuestion();
  }

  function showResult() {
    current = null; startedTheQuiz = false;
    if (map) { map.remove(); map = null; }
    document.body.classList.remove("quiz-page");
    const text = Daily.shareText(s), streak = Daily.streak();
    const n = s.answers.length, right = Daily.score(s);
    const verdict = right === n ? "Perfect! 🏆" : right >= n * 0.8 ? "Brilliant!" : right >= n * 0.5 ? "Well done!" : "Good effort!";
    app.innerHTML = `
      <div class="card daily-result">
        <p class="muted small">Daily challenge #${s.number} · ${esc(s.theme.icon)} ${esc(s.theme.name)}${s.theme.level
          ? ` · <span class="level level-${esc(s.theme.level)}">${esc(Daily.LEVEL_LABEL[s.theme.level])}</span>` : ""}</p>
        <h1>${verdict} ${right} out of ${n}</h1>
        <p class="daily-squares" aria-label="${right} right, ${n - right} wrong">${s.answers.map((a) => (a && a.right ? "🟩" : "🟥")).join("")}</p>
        ${streak > 1 && !past ? `<p class="small">🔥 ${streak} days in a row</p>` : ""}
        ${s.late ? `<p class="muted small">Played late, on a later day: it doesn't count towards your streak.</p>` : ""}
        <div class="row wrap">
          <button class="btn primary big" id="daily-copy">Copy result</button>
          ${navigator.share ? `<button class="btn big" id="daily-share">Share…</button>` : ""}
          <a class="btn" href="#/daily/past">Past challenges</a>
        </div>
        <p class="muted small">Paste it anywhere to compare with friends: it shows your score, not the answers.
          ${past ? "" : "A new challenge tomorrow. "}Missed a day? Play it from <a href="#/daily/past">past challenges</a>.</p>
        <ol class="daily-list small">${s.questions.slice(0, n).map((q, k) => `
          <li class="${s.answers[k] && s.answers[k].right ? "ok" : "bad"}">${s.answers[k] && s.answers[k].right ? "✓" : "✗"}
            <a href="${esc(q.obs.uri)}" target="_blank" rel="noopener">${esc(q.answer.common_name || q.answer.name)}</a></li>`).join("")}</ol>
      </div>`;
    document.getElementById("daily-copy").onclick = async () => toast((await copyText(text)) ? "Result copied. Paste it to share." : "Couldn't copy, sorry.");
    const sh = document.getElementById("daily-share");
    if (sh) sh.onclick = () => navigator.share({ text }).catch(() => {});
  }

  function onKey(e) {
    if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
    if (!startedTheQuiz && e.key === "Enter" && document.getElementById("daily-go")) { e.preventDefault(); startQuiz(); return; }
    if (!current) return;
    if (!answered && /^[1-6]$/.test(e.key)) { const c = current.q.choices[+e.key - 1]; if (c) pick(c.id); }
    else if (answered && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); next(); }
    else if (e.key === "z" || e.key === "Z") current.zoom();
    else if (e.key === "ArrowLeft") current.setPhoto(-1 + (+document.querySelector(".thumbs img.active")?.dataset.i || 0));
    else if (e.key === "ArrowRight") current.setPhoto(1 + (+document.querySelector(".thumbs img.active")?.dataset.i || 0));
  }
  document.addEventListener("keydown", onKey);
}

// A challenge you've played whose photos are no longer kept (only the last few are): the
// saved score, to look at or share again.
function savedResult(app, s, r) {
  const text = Daily.shareTextFor(r);
  app.innerHTML = `
    <div class="card daily-result">
      <p class="muted small">Daily challenge #${r.n} · ${esc(formatDate(s.key))} · ${esc(r.icon || "")} ${esc(r.theme)}${r.level && Daily.LEVEL_LABEL[r.level]
        ? ` · <span class="level level-${esc(r.level)}">${esc(Daily.LEVEL_LABEL[r.level])}</span>` : ""}</p>
      <h1>You got ${r.right} out of ${r.of}</h1>
      ${r.sq ? `<p class="daily-squares">${r.sq.split("").map((x) => (x === "1" ? "🟩" : "🟥")).join("")}</p>` : ""}
      <p class="muted small">You've played this one${r.late ? " (late)" : ""}: one go each.</p>
      <div class="row wrap">
        <button class="btn primary" id="daily-copy">Copy result</button>
        <a class="btn" href="#/daily/past">Past challenges</a>
      </div>
    </div>`;
  document.getElementById("daily-copy").onclick = async () => toast((await copyText(text)) ? "Result copied. Paste it to share." : "Couldn't copy, sorry.");
}

// Past challenges (#/daily/past, 0.14.0): every day since #1, newest first, with your score
// where you played it. Worked out from the dates, so it needs nothing from iNaturalist.
async function DailyPastView() {
  const app = document.getElementById("app");
  app.innerHTML = `<div class="card"><p class="muted">Loading past challenges…</p></div>`;
  const here = stillHere();
  let days;
  try { days = await Daily.archive(); } catch (e) { app.innerHTML = `<p class="error">${esc(e.message)}</p>`; return; }
  if (!here()) return;
  const played = days.filter((d) => d.result).length;
  const row = (d, k) => {
    const r = d.result, lv = d.theme.level;
    const label = k === 0 ? "Today" : formatDate(d.key);
    return `<li><a class="daily-day${r ? " played" : ""}" href="#/daily/${d.number}">
      <span class="gallery-icon" aria-hidden="true">${esc(r ? r.icon || d.theme.icon : d.theme.icon) || "🗓"}</span>
      <span class="dd-text"><b>#${d.number} · ${esc(r ? r.theme : d.theme.name)}</b>
        <span class="muted small">${esc(label)}${lv ? ` · <span class="level level-${esc(lv)}">${esc(Daily.LEVEL_LABEL[lv])}</span>` : ""}</span></span>
      <span class="dd-score">${r ? `<b>${r.right}/${r.of}</b>${r.sq ? `<span class="small">${r.sq.split("").map((x) => (x === "1" ? "🟩" : "🟥")).join("")}</span>` : ""}`
        : `<span class="btn${k === 0 ? " primary" : ""}">Play</span>`}</span></a></li>`;
  };
  app.innerHTML = `
    <div class="card daily-archive">
      <h1>Past challenges</h1>
      <p class="muted">Every daily challenge so far, the same photos everyone got on the day. Played late,
        they don't count towards your streak. You've played ${played} of ${days.length}.</p>
      <ol class="daily-days">${days.map(row).join("")}</ol>
    </div>`;
}

// The daily challenge's box at the top of the Decks page.
async function dailyTeaser(el) {
  try {
    const s = await Daily.state();
    const done = Daily.finished(s), started = s.answers.filter(Boolean).length;
    el.innerHTML = `
      <a class="card daily-teaser" href="#/daily">
        <span class="gallery-icon" aria-hidden="true">${esc(s.theme.icon || "🗓")}</span>
        <span class="dt-text"><b>Daily challenge #${s.number}: ${esc(s.theme.name)}${s.theme.level
          ? ` <span class="level level-${esc(s.theme.level)}">${esc(Daily.LEVEL_LABEL[s.theme.level])}</span>` : ""}</b>
          <span class="muted small">${done ? `You got ${Daily.score(s)} out of ${s.answers.length}. Share it, then come back tomorrow.`
            : started ? `${started} of ${Daily.total(s)} done: carry on` : "10 photos, the same for everyone today"}</span></span>
        <span class="btn ${done ? "" : "primary"}">${done ? "Your result" : started ? "Carry on" : "Play"}</span>
      </a>`;
  } catch { el.innerHTML = ""; }
}
