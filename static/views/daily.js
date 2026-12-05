// Daily challenge screen (#/daily, 0.10.0): today's 10 photos, then your result to share.
// The picking happens in static/daily.js. Uses the quiz's layout, so it fits one screen.
async function DailyView() {
  const app = document.getElementById("app");
  app.innerHTML = `<div class="card daily-start"><p class="muted">Loading today's challenge…</p></div>`;
  const here = stillHere();
  let s;
  try { s = await Daily.state(); } catch (e) { app.innerHTML = `<p class="error">${esc(e.message)}</p>`; return; }
  if (!here()) return;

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
      <div class="card daily-start">
        <p class="muted small">Daily challenge #${s.number} · ${esc(formatDate(s.key))}${s.theme.level
          ? ` · <span class="level level-${esc(s.theme.level)}">${esc(Daily.LEVEL_LABEL[s.theme.level])}</span>` : ""}</p>
        <div class="daily-theme"><span class="gallery-icon" aria-hidden="true">${esc(s.theme.icon)}</span><h1>${esc(s.theme.name)}</h1></div>
        <p>${Daily.QUESTIONS} wildlife photos from iNaturalist${s.theme.taxon_id ? (s.theme.place ? `, all seen in ${esc(s.theme.place)}` : ", from all over the world") : ""}:
          <b>the same ones for everyone today</b>. Name each one,
          then share your score and see how your friends did.</p>
        <ul class="small daily-rules">
          <li>One go a day. A new challenge every midnight, from easy to expert.</li>
          <li>Just for fun: it doesn't change your decks or when species come back.</li>
        </ul>
        ${streak ? `<p class="small">🔥 ${streak} day${streak === 1 ? "" : "s"} in a row</p>` : ""}
        <div class="row"><button class="btn primary big" id="daily-go">Start <kbd>Enter</kbd></button><a class="btn" href="#/">Your decks</a></div>
      </div>`;
    document.getElementById("daily-go").onclick = startQuiz;
  }

  function startQuiz() {
    if (!alive) return;
    startedTheQuiz = true;
    document.body.classList.add("quiz-page");
    app.innerHTML = `
      <div class="row between quiz-head">
        <a href="#/" class="muted">← Decks</a>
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
    quiz.innerHTML = `<div class="loading-box" role="status"><p class="loading-text">Finding today's photo ${i + 1} on iNaturalist…</p>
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
        ${streak > 1 ? `<p class="small">🔥 ${streak} days in a row</p>` : ""}
        <div class="row wrap">
          <button class="btn primary big" id="daily-copy">Copy result</button>
          ${navigator.share ? `<button class="btn big" id="daily-share">Share…</button>` : ""}
          <a class="btn" href="#/">Your decks</a>
        </div>
        <p class="muted small">Paste it anywhere to compare with friends: it shows your score, not the answers.
          A new challenge tomorrow.</p>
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
