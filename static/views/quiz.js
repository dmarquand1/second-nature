// The quiz screen: photos, map + date, multiple choice, reveal and rating.
//
// Speed: the next AHEAD questions are requested while you look at the current
// one, and their photos are downloaded in the background, so "Next" is instant.
const RATINGS = { 1: "Again", 2: "Hard", 3: "Good", 4: "Easy" };
const AHEAD = 2;

function QuizView(deckId) {
  const app = document.getElementById("app");
  document.body.classList.add("quiz-page");      // no footer: the quiz fills the screen
  app.innerHTML = `
    <div class="row between quiz-head">
      <a href="#/deck/${deckId}" class="muted">← Deck</a>
      <span id="queue" class="muted"></span>
      <span class="row"><span id="score" class="muted">0 / 0 this session</span>
        <button class="btn small-btn" id="help-btn" title="Keyboard shortcuts (?)">?</button></span>
    </div>
    <div id="warmup" class="warmup muted small hidden"></div>
    <div id="quiz" class="quiz"></div>`;

  const session = { right: 0, total: 0, streak: 0 };
  const narrow = () => window.matchMedia("(max-width: 800px)").matches;
  let current = null, result = null, startedAt = 0, answered = false, map = null;
  let practice = false, photoIndex = 0, alive = true;
  // Deck setting "Scientific names only" (0.10.1): questions show just the scientific name;
  // after you answer, and on the meet card, the common name follows in brackets.
  let sciMode = false;
  const nameLabel = (t, withCommon = false) => sciMode
    ? `<i class="sci-main">${esc(t.name)}</i>${withCommon && t.common_name ? ` <span class="muted">(${esc(t.common_name)})</span>` : ""}`
    : taxonLabel(t);
  const shortName = (t) => (sciMode ? t.name : t.common_name || t.name);
  let ahead = [];   // promises for questions prepared in advance

  const loadQuestion = () => api.get(`/api/decks/${deckId}/next${practice ? "?practice=true" : ""}`);

  function preloadPhotos(q) {
    if (!q || q.done) return;
    const urls = q.photos.map((p) => p.url);
    if (q.intro) urls.push(...q.intro.photos.map((p) => p.url), ...q.intro.lookalikes.map((l) => l.photo_url));
    urls.push(...q.choices.filter((c) => c.photo).map((c) => c.photo.url));   // for "compare after a mix-up"
    urls.forEach((u) => { const im = new Image(); im.src = u; });
    if (q.intro) quizPrefetchRange(q.intro.taxon.id);   // the meet card's range map
  }

  // Keep AHEAD questions in preparation. Stop at the first "done".
  // One at a time: two of these running at once (e.g. from the meet card and the question
  // after it) could both pick the same species, so you'd meet it twice.
  let filling = false;
  async function fillAhead() {
    if (filling) return;
    filling = true;
    try {
      while (alive && ahead.length < AHEAD) {
        const last = ahead[ahead.length - 1];
        if (last && (await last.then((q) => q.done, () => true))) return;
        const p = loadQuestion();
        p.then(preloadPhotos, () => {});
        ahead.push(p);
        await p.catch(() => {});     // the next pick must know this one is taken
      }
    } finally { filling = false; }
  }

  async function nextFromQueue() {
    if (!ahead.length) return loadQuestion();
    const p = ahead.shift();
    let q;
    try { q = await p; } catch (e) { return loadQuestion(); }
    // A "done" prepared earlier may be out of date (e.g. you rated something Again since).
    if (q.done) { ahead = []; return loadQuestion(); }
    return q;
  }

  // Show deck warm-up progress (photos and look-alikes being fetched in the background).
  async function watchWarmup() {
    const box = document.getElementById("warmup");
    while (alive) {
      let w;
      try { w = await api.get(`/api/decks/${deckId}/warmup`); } catch { return; }
      if (!w || !["queued", "running"].includes(w.status)) { box.classList.add("hidden"); return; }
      box.classList.remove("hidden");
      box.innerHTML = `Getting species ready: ${w.done} of ${w.total || "?"}
        <span class="bar"><span style="width:${w.total ? (100 * w.done / w.total) : 0}%"></span></span>`;
      await new Promise((r) => setTimeout(r, 2000));
    }
  }

  function showQueue(c) {
    if (!c) return;
    document.getElementById("queue").innerHTML = practice
      ? `<span class="pill">Practice</span>`
      : `<span class="pill due">${c.due} due</span> <span class="pill new">${c.new_available} new</span>`;
  }

  // Loading bar (0.9.3). Honest: its steps are real (finding a photo on iNaturalist, then
  // downloading it), and it only reaches the end when the question is ready. Within a step it
  // eases towards that step's end, so it always looks alive, slowing down rather than lying
  // about being done. It only appears if the wait lasts more than a moment (no flicker), and
  // after a few seconds it says that iNaturalist is being slow, which is then true.
  function startLoading(quiz, text) {
    quiz.innerHTML = `<div class="loading-box" role="status"><p class="loading-text">${esc(text)}</p>
      <div class="lbar"><span></span></div><p class="loading-hint muted small"></p></div>`;
    const bar = quiz.querySelector(".lbar span"), label = quiz.querySelector(".loading-text"),
      hint = quiz.querySelector(".loading-hint");
    const t0 = performance.now();
    let from = 0, to = 60, stageStart = t0, pos = 0, done = false;
    const tick = () => {
      if (done || !bar.isConnected) return;
      const s = (performance.now() - stageStart) / 1000;
      pos = from + (to - from) * (1 - Math.exp(-s / 1.2));
      bar.style.width = `${pos}%`;
      if (performance.now() - t0 > 6000 && !hint.textContent) {
        hint.textContent = "iNaturalist is taking a little longer than usual. Nearly there…";
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    return {
      step(text, end) { from = pos; to = end; stageStart = performance.now(); label.textContent = text; },
      finish() { done = true; if (bar.isConnected) bar.style.width = "100%"; },
    };
  }
  // Resolves once a photo has downloaded (or failed, or after `ms`: never wait forever).
  function photoReady(url, ms = 10000) {
    return new Promise((resolve) => {
      if (!url) return resolve();
      const im = new Image(), t = setTimeout(resolve, ms);
      im.onload = im.onerror = () => { clearTimeout(t); resolve(); };
      im.src = url;
    });
  }

  async function show(promise, loading) {
    const quiz = document.getElementById("quiz");
    // One bar for the whole wait, even while the deck is still finding its species.
    if (!loading || !document.querySelector("#quiz .lbar")) loading = startLoading(quiz, "Finding a photo on iNaturalist…");
    let q0;
    try { q0 = await (promise || nextFromQueue()); } catch (e) {
      if (!alive) return;
      if (/no species yet|still finding its species/i.test(e.message) && alive) {
        // The deck is still being built in the background: wait for its first few species.
        const n = (e.message.match(/\((\d+) so far\)/) || [])[1];
        loading.step(`Finding the species for this deck on iNaturalist${n ? ` (${n} so far)` : ""}…`, 40);
        setTimeout(() => alive && show(loadQuestion(), loading), 1000);
        return;
      }
      quiz.innerHTML = `<p class="error">${esc(e.message)}</p><button class="btn" id="retry">Try again</button>`;
      document.getElementById("retry").onclick = () => { ahead = []; show(loadQuestion()); };
      return;
    }
    if (!alive) return;
    if (!q0.done) {
      // Wait for the first photo, so the question appears whole rather than as a black box.
      loading.step(q0.answer_mode === "photos" ? "Downloading the photos…" : "Downloading the photo…", 95);
      if (q0.answer_mode === "photos") await Promise.all(q0.choices.map((c) => photoReady(c.photo && c.photo.url)));
      else await photoReady(q0.photos[0].url);
      if (!alive) return;
    }
    loading.finish();
    current = q0;
    if (!q0.done) sciMode = !!q0.scientific_names;
    showQueue(current.counts);
    if (current.done) return showDone(current.counts);
    if (current.intro) quizPrefetchRange(current.intro.taxon.id);   // if not already
    // A new species (0.9.5): you guess first, then meet it (see rateAndNext).

    answered = false; result = null; photoIndex = 0;
    const q = current;
    typedMode = q.answer_mode === "typed";
    photoMode = q.answer_mode === "photos";
    ladderKnown = {}; guessLog = []; guessing = false;
    quiz.classList.toggle("pp-mode", photoMode);
    quiz.classList.remove("pp-revealed");
    if (photoMode) return showPhotoQuestion(q, quiz);
    const loc = q.location || {};
    quiz.innerHTML = `
      <section class="photos">
        <div class="main-photo" title="Click to zoom (Z)"><img id="main-img" src="${esc(q.photos[0].url)}" alt="Mystery organism">
          <p class="photo-meta">${q.is_new ? `<span class="pill new">New</span> ` : ""}${loc.place_guess ? `📍 ${esc(loc.place_guess)}` : ""}${
            q.observed_on ? `${loc.place_guess ? " · " : ""}${esc(formatDate(q.observed_on))}` : ""}</p>
          <button class="zoom-btn" id="zoom-btn" title="Zoom (Z)">⤢ Zoom</button></div>
        <p class="photo-credit muted small" id="photo-credit"></p>
        ${q.photos.length > 1 ? `<div class="thumbs">${q.photos.map((p, i) =>
          `<img src="${esc(p.url)}" data-i="${i}" class="${i === 0 ? "active" : ""}" alt="Photo ${i + 1}">`).join("")}</div>` : ""}
      </section>
      <aside class="side">
        <div id="map" class="map"></div>
        <p class="meta">
          ${q.is_new ? `<span class="pill new">New species</span><br>` : ""}
          ${q.observed_on ? `<strong>${esc(formatDate(q.observed_on))}</strong><br>` : ""}
          ${loc.place_guess ? esc(loc.place_guess) : ""}
          ${loc.obscured ? `<br><span class="muted small">Location obscured</span>` : ""}
        </p>
        ${typedMode ? typedBoxHtml(q) : `<div class="choices">
          ${q.choices.map((c, i) => `<button class="choice" data-id="${c.id}"><kbd>${i + 1}</kbd> ${nameLabel(c)}</button>`).join("")}
        </div>`}
        <div id="reveal"></div>
      </aside>`;

    quiz.querySelectorAll(".thumbs img").forEach((img) => img.addEventListener("click", () => setPhoto(+img.dataset.i)));
    quiz.querySelector(".main-photo").addEventListener("click", (e) => {
      if (e.target.closest("#compare")) {
        if (e.target.closest("#cmp-hide")) toggleCompare(false);
        return;
      }
      if (!e.target.closest("#map")) openZoom();
    });
    quiz.querySelectorAll(".choice").forEach((b) => b.addEventListener("click", () => answer(+b.dataset.id)));
    if (typedMode) wireTyped();
    drawMap(loc);
    placeMap();
    showSharp(0);
    if (window.scrollY > 0) window.scrollTo({ top: 0 });
    fit();
    startedAt = performance.now();
    // Typed answers: ready to type straight away on a computer. Not on a phone, where the
    // keyboard would pop up over the photo before you've had a look.
    if (typedMode && window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
      document.getElementById("guess-in").focus({ preventScroll: true });
    }
    fillAhead();
  }

  // ---- Pick the photo (0.17.0) --------------------------------------------------------
  // The question names a species; you pick its photo from several. The others are photos of
  // the lookalikes multiple choice would offer, each from a real observation. Tap (or press
  // its number) to answer; the small ⤢ zooms. After answering, each photo says what it is
  // and where it was taken. The photos fill whatever room there is, so it all fits one screen.
  let photoMode = false;
  function showPhotoQuestion(q, quiz) {
    quiz.innerHTML = `
      <section class="pp">
        <div class="pp-ask">
          ${q.is_new ? `<span class="pill new">New species</span>` : ""}
          <span class="muted">Which photo is</span>
          <h2>${nameLabel(q.ask)}?</h2>
        </div>
        <div class="pp-grid" id="pp-grid">
          ${q.choices.map((c, i) => `
          <div class="pp-tile" data-id="${c.id}" data-i="${i}" role="button" tabindex="0" aria-label="Photo ${i + 1}">
            <img src="${esc(c.photo.url)}" alt="Photo ${i + 1}">
            <kbd>${i + 1}</kbd>
            <button class="pp-zoom" type="button" title="Zoom" aria-label="Zoom photo ${i + 1}">⤢</button>
            <div class="pp-cap"><span class="pp-name"></span><span class="pp-credit">${esc(c.photo.attribution || "")}${
              c.photo.license_url ? ` · <a href="${esc(c.photo.license_url)}" target="_blank" rel="noopener">${esc(c.photo.license_name)}</a>` : ""}</span></div>
          </div>`).join("")}
        </div>
      </section>
      <div id="reveal"></div>`;
    quiz.querySelectorAll(".pp-tile").forEach((t) => {
      t.addEventListener("click", (e) => {
        if (e.target.closest("a")) return;
        if (e.target.closest(".pp-zoom")) { e.stopPropagation(); return openZoom(+t.dataset.i); }
        if (!answered) answer(+t.dataset.id);
      });
      t.addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && !answered) { e.preventDefault(); e.stopPropagation(); answer(+t.dataset.id); } });
    });
    if (map) { map.remove(); map = null; }
    if (window.scrollY > 0) window.scrollTo({ top: 0 });
    fit();
    startedAt = performance.now();
    fillAhead();
  }

  // After answering: right and wrong photos marked, and every photo named, with a link to its
  // observation on iNaturalist and where it was taken.
  function revealPhotos(r, taxonId) {
    document.getElementById("quiz").classList.add("pp-revealed");
    document.querySelectorAll(".pp-tile").forEach((t) => {
      const id = +t.dataset.id, c = current.choices[+t.dataset.i];
      t.setAttribute("aria-disabled", "true");
      t.classList.add("pp-answered");
      if (id === r.answer.id) t.classList.add("right");
      else if (id === taxonId) t.classList.add("wrong");
      const where = c.photo.place_guess ? ` <span class="pp-where">· ${esc(c.photo.place_guess)}</span>` : "";
      t.querySelector(".pp-name").innerHTML = `${id === r.answer.id ? "✓ " : id === taxonId ? "✗ " : ""}<a
        href="https://www.inaturalist.org/observations/${esc(c.photo.observation_id)}" target="_blank" rel="noopener">${nameLabel(c)}</a>${where}`;
    });
  }

  // Lay the photos out in whichever number of columns gives the biggest photos (roughly 4:3)
  // in the room left once the question and the result panel have theirs.
  function fitPhotos() {
    const grid = document.getElementById("pp-grid");
    if (!grid) return;
    const n = grid.children.length, gap = 8;
    const sheet = document.querySelector("#reveal.sheet");
    const sheetH = sheet ? sheet.offsetHeight : 0;
    const nav = narrow() && window.matchMedia("(max-width: 600px)").matches ? 64 : 0;   // bottom tab bar
    const top = grid.getBoundingClientRect().top + window.scrollY;
    const W = grid.parentElement.clientWidth;
    // With the result showing, the photos may get small on a small phone, but stay in view.
    const H = Math.max(sheetH ? 110 : narrow() ? 220 : 260, window.innerHeight - top - sheetH - nav - 12);
    let best = { area: -1, cols: 1 };
    for (let cols = 1; cols <= n; cols++) {
      const rows = Math.ceil(n / cols);
      const w = (W - gap * (cols - 1)) / cols, h = (H - gap * (rows - 1)) / rows;
      const area = Math.min(w, h * 4 / 3) * Math.min(h, w * 3 / 4);
      if (area > best.area) best = { area, cols, h };
    }
    grid.style.gridTemplateColumns = `repeat(${best.cols}, minmax(0, 1fr))`;
    grid.style.gridAutoRows = `${Math.floor(best.h)}px`;
    // Whatever else is on the page (padding, margins) mustn't make it scroll: take any overflow
    // off the photos.
    const over = document.documentElement.scrollHeight - window.innerHeight;
    if (over > 0 && !sheetH) {
      const rows = Math.ceil(n / best.cols);
      grid.style.gridAutoRows = `${Math.max(60, Math.floor(best.h - over / rows) - 1)}px`;
    }
  }

  // ---- Typed answers (0.12.0) ---------------------------------------------------------
  // Type the species' name, common or scientific, and pick it from the list that appears
  // (iNaturalist's own name search, species only). A wrong guess fills in the "ladder": the
  // ranks it shares with the right answer, like a family or genus. A few goes; only the first
  // counts for spaced repetition, and every wrong guess counts as a mix-up.
  let typedMode = false, ladderKnown = {}, guessLog = [], guessing = false;
  const RANK_LABEL = { kingdom: "Kingdom", phylum: "Phylum", class: "Class", order: "Order", family: "Family",
                       genus: "Genus", species: "Species" };
  const goesText = (n) => `${n} ${n === 1 ? "guess" : "guesses"} left`;

  function typedBoxHtml(q) {
    return `
        <div class="typed" id="typed">
          <ol class="ladder hidden" id="ladder" aria-label="What your guesses got right"></ol>
          <p class="guess-note small hidden" id="guess-note" aria-live="polite"></p>
          <div class="guess-row">
            <div class="guess-wrap">
              <input id="guess-in" type="text" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false"
                enterkeyhint="go" role="combobox" aria-expanded="false" aria-controls="suggest" aria-autocomplete="list"
                placeholder="${sciMode ? "Type a scientific name" : "Type a species name"}">
              <ul class="suggest hidden" id="suggest" role="listbox"></ul>
            </div>
            <button class="btn" id="give-up" type="button">Give up</button>
          </div>
          <p class="muted small typed-help"><span id="goes-left">${goesText(q.guesses || 3)}</span> · only your first guess counts</p>
        </div>`;
  }

  function wireTyped() {
    const input = document.getElementById("guess-in"), list = document.getElementById("suggest");
    let items = [], active = 0, seq = 0, timer = null;
    const close = () => { list.classList.add("hidden"); list.innerHTML = ""; items = []; input.setAttribute("aria-expanded", "false"); };
    const draw = () => {
      if (!items.length) {
        list.innerHTML = `<li class="none muted">No species found${sciMode ? " (scientific names only)" : ""}</li>`;
      } else {
        list.innerHTML = items.map((t, i) => `<li role="option" data-i="${i}" class="${i === active ? "active" : ""}"
          aria-selected="${i === active}">${nameLabel(t)}</li>`).join("");
      }
      list.classList.remove("hidden");
      input.setAttribute("aria-expanded", "true");
    };
    const search = async () => {
      const text = input.value.trim(), mine = ++seq;
      if (text.length < 2) { close(); return; }
      let found;
      try { found = await api.get(`/api/search/species?q=${encodeURIComponent(text)}${sciMode ? "&sci=true" : ""}`); }
      catch (e) { if (mine === seq) toast(e.message, true); return; }
      if (mine !== seq || answered || document.activeElement !== input) return;   // out of date
      items = found; active = 0; draw();
    };
    input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(search, 220); });
    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        if (!items.length) return;
        e.preventDefault();
        active = (active + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
        draw();
      } else if (e.key === "Enter") {
        e.preventDefault();
        if (items[active]) { const t = items[active]; close(); typedGuess(t); }
        else if (input.value.trim().length >= 2) { clearTimeout(timer); search(); }
      } else if (e.key === "Escape") {
        if (items.length || !list.classList.contains("hidden")) close(); else input.blur();
      }
    });
    // pointerdown, not click: picking must happen before the box loses focus.
    list.addEventListener("pointerdown", (e) => {
      const li = e.target.closest("li[data-i]");
      if (!li) return;
      e.preventDefault();
      const t = items[+li.dataset.i];
      close();
      typedGuess(t);
    });
    input.addEventListener("blur", () => setTimeout(close, 150));
    document.getElementById("give-up").onclick = () => typedGuess(null);
  }

  const ladderLabel = (row) => (sciMode || !row.common_name
    ? `<i>${esc(row.name)}</i>` : `${esc(row.common_name)} <span class="muted">(<i>${esc(row.name)}</i>)</span>`);

  function drawLadder(rows, reveal) {
    const box = document.getElementById("ladder");
    if (!box || !rows.length) return;
    for (const r of rows) if (r.known) ladderKnown[r.rank] = r;
    let next = true;      // the first rank still to find (phones show only that one of the unknown ranks)
    box.innerHTML = rows.map((r) => {
      const k = ladderKnown[r.rank], shown = k || (reveal && r.name ? r : null);
      const isNext = !k && !shown && next;
      if (!k) next = false;
      return `<li class="lr r-${r.rank} ${k ? "known" : shown ? "shown" : "unknown"}${isNext ? " next" : ""}">
        <span class="mark" aria-hidden="true">${k ? "✓" : shown ? "" : "?"}</span>
        <span class="rk">${RANK_LABEL[r.rank] || esc(r.rank)}</span>
        <span class="nm">${shown ? ladderLabel(shown) : ""}</span></li>`;
    }).join("");
    box.classList.remove("hidden");
  }

  async function typedGuess(t) {
    if (answered || guessing || !current) return;
    guessing = true;
    const q = current, ms = Math.round(performance.now() - startedAt);
    let r;
    try { r = await api.post(`/api/questions/${q.question_id}/guess`, { taxon_id: t ? t.id : null, response_ms: ms }); }
    catch (e) { guessing = false; toast(e.message, true); return; }
    guessing = false;
    if (current !== q) return;
    if (t) guessLog.push(t);
    drawLadder(r.ladder || [], r.final);
    const note = document.getElementById("guess-note");
    const shortT = (x) => (sciMode ? `<i>${esc(x.name)}</i>` : esc(x.common_name || x.name));
    if (r.final) {
      // Your guesses, in order, under the ladder (the right one ticked).
      note.innerHTML = guessLog.length ? `Your guesses: ${guessLog.map((g) => g.id === (r.answer || {}).id
        ? `<span class="tick">✓</span> ${shortT(g)}` : `<span class="x">✗</span> ${shortT(g)}`).join(", ")}` : "";
      note.classList.toggle("hidden", !guessLog.length);
      return reveal(r, t ? t.id : null);
    }

    // Not right, and goes left: show what it got right, and try again.
    const input = document.getElementById("guess-in");
    input.value = "";
    document.getElementById("goes-left").textContent = goesText(r.guesses_left);
    const best = (r.ladder || []).filter((x) => x.known && x.rank !== "species").pop();
    note.innerHTML = `<span class="x">✗</span> ${t ? `<b>${shortT(t)}</b>` : ""}
      ${best ? `is in the right ${best.rank}. Keep going!` : "isn't closely related. Try again!"}`;
    note.classList.remove("hidden");
    fit();
    if (document.activeElement !== input) input.focus({ preventScroll: true });
  }

  // "Meet a new species": before its first question, show the species itself.
  // Two steps (0.9.1), so each can use the whole screen: first the species itself (photos,
  // description, Red List), then "Often confused with" (this one beside its lookalikes).
  // Enter (or the button) moves on; nobody skips the comparison. No lookalikes: one step.
  let meeting = false, introStep = 1, rangeMap = null;
  function showIntro(q) {
    meeting = true;
    introStep = 1;
    const i = q.intro, t = i.taxon;
    const me = i.photos[0];
    // Each step fits one screen, no scrolling, the button always in view: step 1 the photos,
    // Red List status and summary; step 2 "Often confused with" (this one and its lookalikes, big).
    const small = (p) => `${esc(p.attribution || "")}${p.license_url
      ? ` · <a href="${esc(p.license_url)}" target="_blank" rel="noopener">${esc(p.license_name)}</a>` : ""}`;
    document.getElementById("quiz").innerHTML = `
      <section class="card intro-card step-1">
        <div class="intro-top">
          <div><span class="pill new">New species</span><h2>${nameLabel(t, true)} ${redListBadge(t.red_list)}</h2></div>
          <button class="btn primary" id="intro-go">${i.lookalikes.length ? "Next: often confused with" : "Got it, carry on"} <kbd>Enter</kbd></button>
        </div>
        <div class="intro-body">
          <div class="intro-left">
            ${redListBanner(t.red_list)}
            ${i.photos.length ? `<div class="intro-photos n${Math.min(i.photos.length, 3)}">${i.photos.slice(0, 3).map((p) =>
              `<figure><img src="${esc(p.url)}" alt="${esc(t.common_name || t.name)}" loading="eager"><figcaption>${small(p)}</figcaption></figure>`).join("")}</div>` : ""}
            <div class="intro-info">
              <div class="intro-text">
                ${t.summary ? `<p class="intro-summary">${esc(t.summary)}</p>` : ""}
                <p class="small intro-links">${t.wikipedia_url ? `<a href="${esc(t.wikipedia_url)}" target="_blank" rel="noopener">Wikipedia</a> · ` : ""}<a
                  href="${esc(t.url)}" target="_blank" rel="noopener">See it on iNaturalist ↗</a></p>
              </div>
              ${t.id && typeof L !== "undefined" ? `<figure class="intro-range"><div id="range-map" class="range-map"
                role="img" aria-label="Map of where it has been seen"></div><figcaption>Where it's been seen <span class="map-credit">· ©
                <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>, <a
                href="https://www.inaturalist.org/observations?taxon_id=${esc(t.id)}&subview=map" target="_blank" rel="noopener">iNaturalist</a></span></figcaption></figure>` : ""}
            </div>
          </div>
          ${i.lookalikes.length ? `
          <div class="intro-right">
            <h3>Often confused with</h3>
            <p class="muted small">People on iNaturalist mix these up most.</p>
            <div class="lookalikes n${Math.min(i.lookalikes.length + (me ? 1 : 0), 4)}">
              ${me ? `<figure class="this-one"><img src="${esc(me.url)}" alt=""><figcaption><b>This one</b><br>${nameLabel(t)}</figcaption></figure>` : ""}
              ${i.lookalikes.map((l) => `<figure><a href="${esc(l.url)}" target="_blank" rel="noopener"><img src="${esc(l.photo_url)}" alt="${esc(l.common_name || l.name)}"></a>
                <figcaption>${nameLabel(l)}<span class="credit muted" title="${esc(l.attribution || "")}">${small(l)}</span></figcaption></figure>`).join("")}
            </div>
          </div>` : ""}
        </div>
      </section>`;
    document.getElementById("intro-go").onclick = introNext;
    if (window.scrollY > 0) window.scrollTo({ top: 0 });
    // The range map (0.13.0) comes a moment after the card, so it never holds up the photos
    // or the button. Its tiles were fetched ahead with the question (quizPrefetchRange).
    setTimeout(() => { if (meeting && current === q) rangeMap = quizRangeMap(t.id, rangeMap); }, 100);
    fillAhead();
  }
  function introNext() {
    const card = document.querySelector(".intro-card");
    if (meeting && introStep === 1 && card && card.querySelector(".intro-right")) {
      introStep = 2;
      card.classList.replace("step-1", "step-2");
      document.getElementById("intro-go").innerHTML = "Got it, carry on <kbd>Enter</kbd>";
      if (window.scrollY > 0) window.scrollTo({ top: 0 });
      return;
    }
    startAfterIntro();
  }
  function startAfterIntro() {
    if (!meeting || !current) return;
    meeting = false;
    if (rangeMap) { rangeMap.remove(); rangeMap = null; }
    current = null;
    show();
  }

  // Show the medium photo straight away, then swap in the large one once it has loaded.
  function showSharp(i) {
    const q = current, p = q.photos[i];
    const img = document.getElementById("main-img");
    img.src = p.url;
    const credit = document.getElementById("photo-credit");
    if (credit) credit.innerHTML = photoCredit(p);
    if (!p.large || p.large === p.url) return;
    const big = new Image();
    big.onload = () => { if (current === q && photoIndex === i) img.src = p.large; };
    big.src = p.large;
  }

  function setPhoto(i) {
    if (!current || current.done || photoMode) return;
    const n = current.photos.length;
    photoIndex = (i + n) % n;
    showSharp(photoIndex);
    toggleCompare(false);      // after a mix-up: looking through the photos hides the comparison
    document.querySelectorAll(".thumbs img").forEach((x) => x.classList.toggle("active", +x.dataset.i === photoIndex));
  }

  function openZoom(start = 0) {
    if (!current || current.done) return;
    if (photoMode) {
      // Before you answer, the viewer mustn't give the species away: photographer and licence only.
      return Viewer.open(current.choices.map((c) => ({ url: c.photo.large || c.photo.url, original: c.photo.original,
        credit: photoCredit(c.photo) })), start);
    }
    Viewer.open(current.photos.map((p) => ({ url: p.large || p.url, original: p.original, credit: photoCredit(p) })),
                photoIndex, (i) => setPhoto(i));
  }

  function showDone(c) {
    current = null;
    const when = c.next_due ? relativeTime(c.next_due) : null;
    const quiz = document.getElementById("quiz");
    const render = (sum) => {
      // Only fill in the summary if the "all done" card is still showing (not after Keep practising).
      if (!alive || current || (sum && !quiz.querySelector(".done"))) return;
      quiz.innerHTML = `
      <div class="card done">
        <h2>All done for now 🎉</h2>
        ${sum && sum.answered ? summaryHtml(sum) : `
        <p>${session.total ? `You answered ${session.total} (${session.right} right) this session. ` : ""}
           No species are due${c.new_total ? ` and you've had today's ${c.new_per_day} new ones` : ""}.</p>`}
        ${when ? `<p class="muted">Next review ${esc(when)}.</p>` : ""}
        <div class="row wrap">
          <button class="btn primary" id="practice-btn">Keep practising</button>
          <a class="btn" href="#/deck/${deckId}">Deck settings</a>
          <a class="btn all-decks" href="#/">All decks</a>
        </div>
        <p class="muted small practice-note">Practice doesn't change when species come back, unless you get one wrong.</p>
      </div>`;
      document.getElementById("practice-btn").onclick = () => { practice = true; ahead = []; show(loadQuestion()); };
    };
    render(null);
    // How today went (0.11.0): new species, easy ones, hard ones, and pairs you keep mixing up.
    api.get(`/api/decks/${deckId}/today`).then(render, () => {});
  }

  function summaryHtml(s) {
    // A phone shows fewer names and one pair, so it all fits on one screen.
    const cap = narrow() ? 2 : 5;
    const sci = !!s.scientific_names;
    const nm = (t) => (sci ? `<i>${esc(t.name)}</i>` : esc(t.common_name || t.name));
    const chips = (list, n, note) => {
      if (!list.length) return `<span class="muted">none</span>`;
      const shown = list.slice(0, cap);
      return shown.map((t) => `<span class="chip" title="${esc(sci ? t.name : t.common_name || t.name)}"><span class="nm">${nm(t)}</span>${
        note ? note(t) : ""}</span>`).join(" ") +
        (n > shown.length ? ` <span class="muted small">+${n - shown.length} more</span>` : "");
    };
    const why = (t) => ` <span class="muted why">${t.wrong ? `wrong ${t.wrong}×` : "slow"}</span>`;
    const inat = (t) => `<a href="https://www.inaturalist.org/taxa/${t.id}" target="_blank" rel="noopener">${nm(t)}</a>`;
    const pic = (t) => (t.photo_url ? `<img src="${esc(t.photo_url)}" alt="" loading="lazy">` : "");
    const pairs = s.pairs.slice(0, narrow() ? 1 : 2).map((p) => `
        <div class="pair-tip">
          <div class="pair-pics">${pic(p.a)}${pic(p.b)}</div>
          <p>You keep mixing up <b>${nm(p.a)}</b> and <b>${nm(p.b)}</b> (${p.count} times).
             A field guide or species description shows how to tell them apart: see
             ${inat(p.a)} and ${inat(p.b)} on iNaturalist.</p>
        </div>`).join("");
    return `
        <p class="today-line">Today: <b>${s.answered}</b> answered, <b>${s.right}</b> right${
          s.new_count ? `, <b>${s.new_count}</b> new species` : ""}.</p>
        <div class="today-lists">
          ${s.new_count ? `<div><h3>New today</h3><p>${chips(s.new, s.new_count)}</p></div>` : ""}
          <div><h3>Easy</h3><p>${chips(s.easy, s.easy_count)}</p></div>
          <div><h3>Hard</h3><p>${chips(s.hard, s.hard_count, why)}</p></div>
        </div>
        ${pairs}`;
  }

  // ---- One screen, no scrolling (see quizFit and friends below) ----------------------
  function placeMap() { quizPlaceMap(map); }
  function fit() { if (photoMode) fitPhotos(); else quizFit(map); }
  const onResize = () => { placeMap(); fit(); };
  window.addEventListener("resize", onResize);
  function drawMap(loc) { map = quizDrawMap(loc, map); }

  async function answer(taxonId) {
    if (answered || !current) return;
    answered = true;
    const ms = Math.round(performance.now() - startedAt);
    let r;
    try { r = await api.post(`/api/questions/${current.question_id}/answer`, { taxon_id: taxonId, response_ms: ms }); }
    catch (e) { answered = false; toast(e.message, true); return; }
    reveal(r, taxonId);
  }

  // The result panel, after a multiple-choice pick or the last typed guess.
  function reveal(r, taxonId) {
    answered = true;
    result = r;
    const typed = typedMode;

    session.total++; if (r.correct) session.right++;
    session.streak = r.correct ? session.streak + 1 : 0;
    document.getElementById("score").innerHTML = `${session.right} / ${session.total} this session` +
      (session.streak >= 3 ? `<span class="streak">${session.streak} in a row!</span>` : "");

    document.querySelectorAll(".choice").forEach((b) => {
      const id = +b.dataset.id;
      b.disabled = true;
      if (id === r.answer.id) b.classList.add("right");
      else if (id === taxonId) b.classList.add("wrong");
    });
    if (typed) {
      const input = document.getElementById("guess-in");
      if (input) { input.disabled = true; input.blur(); }
      document.getElementById("typed").classList.add("finished");
    }
    const o = r.observation;
    if (photoMode) revealPhotos(r, taxonId);
    const pair = photoMode ? null : typed ? r.compare
      : { right: current.choices.find((c) => c.id === r.answer.id), pick: current.choices.find((c) => c.id === taxonId) };
    const cmpCredits = r.correct || !pair ? "" : showCompare(pair.right, pair.pick);
    // Typed: right in the end, after a wrong first guess (still rated Again: only the first counts).
    const lateRight = typed && !r.correct && r.right && !r.warmup;
    const nGuesses = (r.guesses || []).length;
    const sheet = document.getElementById("reveal");
    sheet.className = `sheet ${r.correct ? "ok" : "bad"}`;
    sheet.innerHTML = `
      <div class="reveal ${r.correct ? "ok" : "bad"}">
        <div class="rv-main">
          <h3>${r.correct ? "Correct!" : r.right ? `Got it on guess ${nGuesses}!` : typed && r.guesses && r.guesses[r.guesses.length - 1] == null ? "Here's the answer." : "Not quite."}</h3>
          <p>It's ${nameLabel(r.answer, true)} ${r.answer.red_list && !r.answer.red_list.threatened ? redListBadge(r.answer.red_list) : ""}</p>
          ${redListBanner(r.answer.red_list)}
          ${r.warmup ? `<p class="small warmup-note"><b>That was a new species</b>, so this one doesn't count against you.
            Meet it now, and it comes back in a few minutes.</p>`
            : r.meet && current.intro ? `<p class="small warmup-note"><b>New species!</b> Meet it properly next.</p>` : ""}
          ${!r.correct && r.pick_back && r.chosen ? `<p class="small muted pick-back">Your pick
            (${esc(shortName(r.chosen))}) comes back soon too, to check you still know it.</p>` : ""}
        </div>
        <div class="rv-side">
          ${r.warmup ? `
          <div class="row"><button class="btn primary" id="warmup-next">${current.intro
            ? `Meet ${sciMode ? "" : "the "}${esc(shortName(r.answer))}` : "Next"} <kbd>Enter</kbd></button></div>` : `
          <p class="small muted rate-help">${r.correct ? "How well did you know it? Press Enter to keep the suggested rating."
            : lateRight ? "Only your first guess counts, so this is rated Again and you'll see it again soon."
            : "Wrong answers are rated Again, so you'll see it again soon."}</p>
          <div class="ratings">
            ${[1, 2, 3, 4].map((n) => `
              <button class="rating r${n} ${n === r.rating ? "suggested" : ""}" data-r="${n}" ${!r.correct && n !== 1 ? "disabled" : ""}>
                <span>${RATINGS[n]} <kbd>${n}</kbd></span>
                <small>${esc(r.intervals[n])}</small>
              </button>`).join("")}
          </div>`}
          <p class="small links">
            <a href="${esc(o.uri)}" target="_blank" rel="noopener">View observation on iNaturalist</a> ·
            <a href="${esc(r.answer.url)}" target="_blank" rel="noopener">About this species</a>
            ${r.chosen && !r.correct ? ` · <a href="${esc(r.chosen.url)}" target="_blank" rel="noopener">About ${esc(shortName(r.chosen))}</a>` : ""}
          </p>
          <p class="muted small attribution">${photoMode ? "Photos from iNaturalist: each one's photographer and licence are on it (tap its name for the observation)."
            : `Photos: ${photoCredits(o)}`}${cmpCredits ? `<br>Comparison photos: ${cmpCredits}` : ""}</p>
        </div>
      </div>`;
    document.querySelectorAll(".rating").forEach((b) => b.addEventListener("click", () => rateAndNext(+b.dataset.r)));
    const go = document.getElementById("warmup-next");
    if (go) go.onclick = () => rateAndNext(null);
    (document.querySelector(".rating.suggested") || go).focus({ preventScroll: true });
    // On a phone the answer is below the photo: bring it into view.
    fit();
    requestAnimationFrame(() => sheet.classList.add("open"));
  }

  // After a mix-up: typical photos of the right answer and your pick, side by side. The
  // photos came with the question and were downloaded with it, so this shows at once.
  // After a mix-up (0.9.0): the photo area shows this photo, the right answer and your pick
  // side by side, big (phones: the right answer and your pick). The typical photos came with
  // the question and were downloaded with it, so this shows at once. "Hide" (or C) brings the
  // question's photos back.
  function showCompare(right, pick) {
    const stage = document.querySelector("#quiz .main-photo");
    if (!right || !pick || (!right.photo && !pick.photo) || !stage) return "";
    const fig = (c, label, cls) => `
      <figure class="${cls}">
        ${c.photo ? `<img src="${esc(c.photo.url)}" alt="${esc(c.common_name || c.name)}" title="${esc(c.photo.attribution || "")}">` : `<span class="no-photo">No photo</span>`}
        <figcaption><b>${label}</b><br><a href="https://www.inaturalist.org/taxa/${c.id}" target="_blank" rel="noopener">${nameLabel(c)}</a></figcaption>
      </figure>`;
    const here = document.getElementById("main-img");
    stage.insertAdjacentHTML("beforeend", `
      <div class="compare" id="compare">
        <figure class="cmp-this"><img id="cmp-this-img" src="${esc(here ? here.src : "")}" alt="This photo"><figcaption><b>This photo</b></figcaption></figure>
        ${fig(right, "✓ Right answer", "cmp-right")}${fig(pick, "✗ Your pick", "cmp-pick")}
        <button class="cmp-hide" id="cmp-hide" title="Show the question's photos (C)">Hide comparison <kbd>C</kbd></button>
      </div>`);
    const credit = (c) => c.photo ? `${esc(c.common_name || c.name)}: ${esc(c.photo.attribution || "")}${c.photo.license_url
      ? ` · <a href="${esc(c.photo.license_url)}" target="_blank" rel="noopener">${esc(c.photo.license_name)}</a>` : ""}` : "";
    return [credit(right), credit(pick)].filter(Boolean).join("; ");
  }
  function toggleCompare(show) {
    const c = document.getElementById("compare");
    if (c) c.classList.toggle("hidden", show === undefined ? !c.classList.contains("hidden") : !show);
  }

  async function rateAndNext(rating) {
    if (!answered || !result) return;
    const r = result;
    result = null;   // block double presses
    if (!r.warmup && rating !== r.rating) {
      if (!r.correct && rating !== 1) { result = r; return; }
      try { await api.post(`/api/questions/${current.question_id}/rate`, { rating }); }
      catch (e) { toast(e.message, true); }
    }
    // A new species (0.9.5): asked first, then you meet it. Research on "pretesting" shows a
    // go before being taught makes the lesson stick better, even when it's wrong. A right
    // answer counts as normal (0.9.9); a wrong one doesn't count against you.
    if (r.meet && current && current.intro) {
      answered = false;
      return showIntro(current);
    }
    answered = false; current = null;
    show();
  }

  function onKey(e) {
    if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
    if (meeting) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); introNext(); } return; }
    if (current && !current.done && (e.key === "z" || e.key === "Z")) { openZoom(); return; }
    if (answered && (e.key === "c" || e.key === "C") && document.getElementById("compare")) { toggleCompare(); return; }
    if (current && !current.done && e.key === "ArrowLeft") { setPhoto(photoIndex - 1); return; }
    if (current && !current.done && e.key === "ArrowRight") { setPhoto(photoIndex + 1); return; }
    if (!answered && /^[1-6]$/.test(e.key) && current && !current.done) {
      const c = current.choices[+e.key - 1];
      if (c) answer(c.id);
    } else if (answered && result && /^[1-4]$/.test(e.key)) {
      rateAndNext(+e.key);
    } else if (answered && result && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault(); rateAndNext(result.rating);
    }
  }
  document.addEventListener("keydown", onKey);
  window.currentCleanup = () => {
    alive = false;
    document.removeEventListener("keydown", onKey);
    if (map) map.remove();
    if (rangeMap) rangeMap.remove();
    window.removeEventListener("resize", onResize);
    document.body.classList.remove("quiz-page");
    if (Viewer.isOpen()) Viewer.close();
  };
  document.getElementById("help-btn").onclick = () => Shortcuts.toggle();

  api.post(`/api/decks/${deckId}/warmup`).then(watchWarmup, () => {});
  // The starter deck's first question may already be ready (see starter.js).
  const head = typeof Starter !== "undefined" && Starter.takeFirst(deckId);
  show(head ? head.catch(() => loadQuestion()) : loadQuestion());
}

// Credit shown under the photo while you answer: photographer and licence (the link to the
// observation comes after you answer, because it would give the species away).
function photoCredit(p) {
  if (!p.attribution && !p.license_name) return "";
  const lic = p.license_url
    ? `<a href="${esc(p.license_url)}" target="_blank" rel="noopener">${esc(p.license_name)}</a>`
    : esc(p.license_name || "");
  return `Photo: ${esc(p.attribution || "Unknown photographer")}${lic ? ` · ${lic}` : ""} · via iNaturalist`;
}

// "(c) Jane Doe, some rights reserved (CC BY-NC)" with the licence linked, once per photographer/licence.
function photoCredits(o) {
  const seen = new Set();
  return o.photos.filter((p) => {
    const k = (p.attribution || "") + p.license_name;
    if (seen.has(k)) return false;
    seen.add(k); return true;
  }).map((p) => {
    const lic = p.license_url
      ? `<a href="${esc(p.license_url)}" target="_blank" rel="noopener">${esc(p.license_name)}</a>`
      : esc(p.license_name || "");
    return `${esc(p.attribution || "Unknown photographer")} · ${lic}`;
  }).join("; ") + ` · <a href="${esc(o.uri)}" target="_blank" rel="noopener">source</a>`;
}

// ---- One screen, no scrolling (shared by the quiz and the daily challenge) --------
// The photo takes whatever height is left once everything else (choices, credit, and the
// result panel when it's open) has its room, so the whole question is always in view.
// On phones the map sits in a corner of the photo (tap to enlarge), with the place and
// date written on the photo, so nobody misses them.
function quizPlaceMap(map) {
const narrow = () => window.matchMedia("(max-width: 800px)").matches;
  const el = document.getElementById("map"), photo = document.querySelector("#quiz .main-photo");
  if (!el || !photo) return;
  // Phones (0.9.2): the map goes below the answers. You rarely need it to answer, and in the
  // photo's corner it was too small to be useful; scroll down to see it.
  const side = document.querySelector("#quiz .side");
  if (narrow()) { const ch = side.querySelector(".choices, .typed"); if (el.previousElementSibling !== ch) ch.after(el); el.classList.add("map-below"); }
  else { if (el.parentElement !== side || side.firstElementChild !== el) side.prepend(el); el.classList.remove("map-below"); }
  if (map) setTimeout(() => map && map.invalidateSize(), 0);
}
function quizFit(map) {
const narrow = () => window.matchMedia("(max-width: 800px)").matches;
  const photo = document.querySelector("#quiz .main-photo");
  if (!photo) return;
  const sheet = document.querySelector("#reveal.sheet");
  const sheetH = sheet ? sheet.offsetHeight : 0;
  const nav = narrow() && window.matchMedia("(max-width: 600px)").matches ? 64 : 0;   // bottom tab bar
  const top = photo.getBoundingClientRect().top + window.scrollY;
  const below = (el) => (el ? el.getBoundingClientRect().height + 8 : 0);
  let rest = below(document.getElementById("photo-credit")) + below(document.querySelector("#quiz .thumbs"));
  if (narrow()) {
    rest += below(document.querySelector("#quiz .choices, #quiz .typed")) + 8;
    // On a phone the result panel covers the choices (it names both answers), so only a
    // panel taller than the choices takes room from the photo.
    rest = Math.max(rest, sheetH + below(document.getElementById("photo-credit")));
  } else rest += sheetH;
  const h = Math.round(window.innerHeight - top - rest - nav - 12);
  photo.style.height = `${Math.max(narrow() ? 160 : 220, Math.min(h, 680))}px`;
  if (narrow()) {
    const m = document.getElementById("map");
    if (m) { m.style.display = ""; m.style.height = ""; }
  } else {
    // The side column must fit too: the map gives way (and hides while the result is shown).
    const m = document.getElementById("map");
    if (m) {
      const side = document.querySelector("#quiz .side");
      const other = side.getBoundingClientRect().height - m.getBoundingClientRect().height;
      const room = window.innerHeight - side.getBoundingClientRect().top - window.scrollY - other - sheetH - 16;
      const mh = Math.min(220, room);
      m.style.display = mh < 90 ? "none" : "";
      m.style.height = `${Math.max(mh, 90)}px`;
      if (map) map.invalidateSize();
    }
  }
}

// Draws the observation's map; returns the new map (removing the old one).
function quizDrawMap(loc, map) {
  if (map) { map.remove(); map = null; }
  const el = document.getElementById("map");
  if (loc.lat == null || typeof L === "undefined") { el.innerHTML = `<p class="muted small">No location</p>`; return null; }
  map = L.map(el, { zoomControl: true, attributionControl: true }).setView([loc.lat, loc.lng], loc.obscured ? 7 : 6);
  // OpenStreetMap tile policy: this exact address, and the credit must stay visible.
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors',
  }).addTo(map);
  const radius = loc.obscured ? 15000 : Math.max(loc.accuracy_m || 0, 500);
  L.circle([loc.lat, loc.lng], { radius, color: "#74ac00" }).addTo(map);
  L.circleMarker([loc.lat, loc.lng], { radius: 5, color: "#74ac00", fillOpacity: 1 }).addTo(map);
  return map;
}


// Range map on the meet card (0.13.0): where the species has been seen, from iNaturalist's own
// map tiles (squares coloured by how many research-grade, wild observations fall in each), over
// a pale OpenStreetMap. Works for any species anywhere, with no extra request: the tiles are
// pictures, like the photos. It shows the whole world (60°S to 75°N; the box has the same shape),
// so you see the range at a glance; zoom in or drag to see more. Not a true range map: it shows
// where people have recorded it, so well-watched countries look busier.
const RANGE_COLOUR = "#e8590c";
const RANGE_MAX_ZOOM = 7;
const RANGE_WORLD = [[-60, -180], [75, 180]];
function rangeGridUrl(taxonId) {
  return `https://api.inaturalist.org/v1/grid/{z}/{x}/{y}.png?taxon_id=${encodeURIComponent(taxonId)}`
    + `&verifiable=true&captive=false&color=${encodeURIComponent(RANGE_COLOUR)}`;
}
// Draws the range map in #range-map; returns it (removing the old one).
function quizRangeMap(taxonId, old) {
  if (old) old.remove();
  const el = document.getElementById("range-map");
  if (!el || !taxonId || typeof L === "undefined") return null;
  // The whole world fits a small box at a zoom below 0: zoomSnap 0 allows in-between zooms,
  // and the tiles of zoom 0 are shown smaller (minNativeZoom).
  // The credits are written under the map (the caption), where they fit better than on it.
  const m = L.map(el, { zoomControl: true, attributionControl: false, scrollWheelZoom: false,
                        zoomSnap: 0, zoomDelta: 1, minZoom: -2, maxZoom: RANGE_MAX_ZOOM })
    .fitBounds(RANGE_WORLD, { padding: [0, 0] });
  const tiles = { minZoom: -2, minNativeZoom: 0, maxZoom: RANGE_MAX_ZOOM };
  // OpenStreetMap tile policy: this exact address, and the credit must stay visible (caption).
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { ...tiles, className: "range-base" }).addTo(m);
  L.tileLayer(rangeGridUrl(taxonId), { ...tiles, className: "range-grid" }).addTo(m);
  return m;
}
// Fetch ahead the one iNaturalist tile (the whole world) the range map opens on, while you
// answer the question, so the map is there at once on the meet card. Base map tiles are left
// to load when shown (OpenStreetMap asks apps not to fetch its tiles ahead).
function quizPrefetchRange(taxonId) {
  if (!taxonId || typeof L === "undefined") return;
  const im = new Image();
  im.src = rangeGridUrl(taxonId).replace("{z}", 0).replace("{x}", 0).replace("{y}", 0);
}
