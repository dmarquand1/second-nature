// The guided tour for new players (shared by the local app and the website).
//
// Instead of pages of text, it walks the player through their first real question:
// it highlights one thing at a time on the actual screen (Study button, photo, answers,
// ratings, menu) and waits for them to do it before moving on. Then it lets them go.
//
// There are two tours:
//   intro   - starts by itself for a first-time player (straight after the starter deck
//             is made) and walks through a first question;
//   newDeck - starts the first time the player opens the New deck page, and walks
//             through the form.
// Both can be skipped at any step (Skip, or Esc) and replayed from the "?" help or
// Settings. Where the player is in a tour, and which tours they've seen, is remembered
// in this browser only (localStorage), so it survives moving between pages.
const Tutorial = (() => {
  const SEEN = "sn.tutorialSeen", STEP = "sn.tourStep", TOUR = "sn.tour", DECK_SEEN = "sn.deckTourSeen";
  const website = () => typeof IQ !== "undefined" && !!IQ.router;
  const onQuiz = () => /^#\/quiz\//.test(location.hash);
  const onDecks = () => /^#?\/?$/.test(location.hash) || location.hash === "";
  const navLink = (href) => [...document.querySelectorAll(".topbar nav a")].find((a) => a.getAttribute("href") === href);
  // The menu says "Create" on a phone (short labels), "New deck" on bigger screens.
  const newDeckLabel = () => (window.matchMedia("(max-width: 600px)").matches ? "Create" : "New deck");

  // Each step: where it applies, what to highlight, what to say, and how it moves on:
  //   next: true      - a "Next" button
  //   done: () => ... - moves on by itself once this is true (the player did the thing)
//   doneEarly       - ...even if the step was never shown (e.g. its target never appeared)
//   noDim           - highlight without darkening the rest of the page
  const INTRO = [
    {
      when: onDecks,
      target: () => document.querySelector(".deck .btn.primary") || navLink("#/new"),
      title: "Welcome to Second Nature!",
      text: () => document.querySelector(".deck")
        ? "We've made you a starter deck to warm up: big cats of the world. Tap the green button to start."
        : `Start by making a deck: the species you want to learn. Tap <b>${newDeckLabel()}</b>.`,
      done: () => onQuiz() || location.hash === "#/new",
    },
    {
      when: onQuiz,
      target: () => document.querySelector(".main-photo"),
      title: "A real wildlife photo",
      text: () => "This is a real observation that someone shared on iNaturalist" +
        (document.querySelector(".thumbs") ? ". The small photos below show more of it." : "."),
      next: true,
    },
    {
      when: onQuiz,
      target: () => document.querySelector(".choices"),
      title: "What is it?",
      text: () => "Pick the species you think it is. You haven't met it yet, so have a go: trying first helps it stick, even when you're wrong.",
      done: () => !!document.querySelector(".reveal"),
    },
    {
      when: onQuiz,
      target: () => document.querySelector(".reveal"),
      title: () => document.querySelector(".ratings") ? "How well did you know it?" : "That was a new species",
      text: () => !document.querySelector(".ratings")
        ? "A wrong first answer doesn't count against you. Now meet it properly: tap the green button."
        : document.querySelector(".reveal.ok")
        ? "Well done! Now say how easy it was. We've picked a rating for you: tap it (or another) to carry on."
        : "Not this time, but now you know. Tap <b>Again</b> and it will come back soon.",
      done: () => !document.querySelector(".reveal") && !!document.querySelector(".choices, .card.done, .intro-card"),
    },
    {
      // Only when the first species was new to them (the deck setting is on): otherwise this
      // step finishes straight away, before it's shown.
      when: onQuiz,
      target: () => document.getElementById("intro-go"),
      title: "Meet the species",
      text: () => "Photos and a short description, then (tap <b>Next</b>) the species it's most often confused with. It comes back soon. Tap <b>Got it, carry on</b> when you're ready.",
      done: () => !document.querySelector(".intro-card") && !!document.querySelector(".choices, .card.done"),
      doneEarly: true, noDim: true,
    },
    {
      when: onQuiz,
      target: () => document.getElementById("queue"),
      title: "It remembers for you",
      text: () => "<b>New</b> species are ones you haven't met yet; <b>due</b> ones are ready to review. Species you find hard come back sooner, and ones you know come back after longer gaps. A few minutes a day is plenty.",
      next: true,
    },
    {
      target: () => website() ? navLink("#/settings") : navLink("#/stats"),
      title: website() ? "Your progress stays with you" : "Watch yourself improve",
      text: () => website()
        ? "There's no account: your progress is saved in this browser. Back it up now and then from <b>Settings</b>."
        : "<b>Stats</b> shows your progress and the species you mix up most.",
      next: true,
    },
    {
      target: () => navLink("#/new"),
      title: "Make your own decks",
      text: () => `When you're ready, make a deck of your own: pick a group (like thrushes or fungi), paste a list of species, or choose a place. Tap <b>${newDeckLabel()}</b> to try it now, or browse the <b>Gallery</b> of ready-made decks. Enjoy!`,
      next: true, last: true,
    },
  ];

  // The New deck page, the first time it's opened.
  const onNew = () => location.hash === "#/new";
  const source = () => (document.querySelector("input[name=source_type]:checked") || {}).value || "list";
  const NEW_DECK = [
    {
      when: onNew,
      target: () => document.querySelector("#deck-form input[name=name]"),
      title: "Make your own deck",
      text: () => "Let's make a deck of the species you want to learn. First, give it a name.",
      next: true,
    },
    {
      when: onNew,
      target: () => document.querySelector("#deck-form fieldset.tabs"),
      title: "Where do the species come from?",
      text: () => "<b>A group</b>: the most-seen species in, say, thrushes or fungi. <b>A species list</b>: type or paste the names you want. <b>A place</b>: the common species where you live or are going.",
      next: true,
    },
    {
      when: onNew,
      target: () => document.querySelector(source() === "list" ? "#deck-form textarea[name=species]"
        : source() === "taxon" ? "#taxon-q" : "#place-q"),
      title: () => source() === "list" ? "Add your species" : source() === "taxon" ? "Pick a group" : "Pick a place",
      text: () => source() === "list"
        ? "One name per line: common names (Song Thrush) or scientific names (Turdus philomelos) both work. You can also load a file."
        : source() === "taxon" ? "Start typing a group, like <i>Turdus</i>, <i>Odonata</i> or <i>Fungi</i>, and pick it from the list. You can pick more than one."
        : "Start typing a place, like <i>United Kingdom</i> or a national park, and pick it from the list.",
      next: true,
    },
    {
      when: () => onNew() && source() !== "place",
      target: () => document.getElementById("place-q"),
      title: "Optional: focus on a place",
      text: () => "Add a place and the photos and wrong answers come from there, so you learn what you'll really see. Leave it empty for the whole world.",
      next: true,
      skipIf: () => source() === "place",
    },
    {
      when: onNew,
      target: () => document.querySelector("#more-options > summary"),
      title: "Fine-tune it (or don't)",
      text: () => "<b>More options</b> has how many new species a day, how many answers to choose from, and more. The defaults are fine to start, and you can change them any time under <b>Edit</b>.",
      next: true,
    },
    {
      when: onNew,
      target: () => document.querySelector("#deck-form button[type=submit]"),
      title: "Create it",
      text: () => "Tap <b>Create deck</b>. Species are found in the background, so you can start studying straight away.",
      done: () => /^#\/deck\//.test(location.hash),
      next: true, nextLabel: "Got it", last: true,
    },
  ];

  const TOURS = { intro: { steps: INTRO, seen: SEEN }, newDeck: { steps: NEW_DECK, seen: DECK_SEEN } };
  let tour = "intro", STEPS = INTRO;

  let step = -1, spot = null, bubble = null, timer = null, shownStep = -1;

  const seenKey = (k) => { try { return localStorage.getItem(k) === "1"; } catch { return true; } };
  const seen = () => seenKey(SEEN);
  const save = () => { try { localStorage.setItem(STEP, String(step)); localStorage.setItem(TOUR, tour); } catch {} };
  function use(name) { tour = name; STEPS = TOURS[name].steps; }
  const isOpen = () => step >= 0;

  function finish() {
    try { localStorage.setItem(TOURS[tour].seen, "1"); localStorage.removeItem(STEP); localStorage.removeItem(TOUR); } catch {}
    if (tour === "intro" && typeof Updates !== "undefined") Updates.markSeen();   // new players don't need the list of changes
    step = -1; shownStep = -1;
    clearInterval(timer); timer = null;
    spot?.remove(); bubble?.remove(); spot = bubble = null;
    window.removeEventListener("keydown", onKey, true);
  }

  function go(n) { step = n; save(); shownStep = -1; tick(); }
  function next() {
    if (STEPS[step].last) return finish();
    let n = step + 1;
    while (STEPS[n] && STEPS[n].skipIf && STEPS[n].skipIf()) n++;
    if (n >= STEPS.length) finish(); else go(n);
  }

  function onKey(e) {
    if (e.key === "Escape" && isOpen()) { e.preventDefault(); e.stopPropagation(); finish(); }
  }

  function build() {
    if (spot) return;
    spot = document.createElement("div");
    spot.className = "guide-spot";
    bubble = document.createElement("div");
    bubble.className = "guide-bubble card";
    bubble.setAttribute("role", "dialog");
    bubble.setAttribute("aria-live", "polite");
    bubble.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      if (b.dataset.skip !== undefined) finish();
      else if (b.dataset.next !== undefined) next();
    });
    document.body.append(spot, bubble);
    window.addEventListener("keydown", onKey, true);
  }

  // Runs a few times a second: moves on when the player has done the step, and keeps
  // the highlight on its target as the page changes, scrolls or resizes.
  function tick() {
    if (!isOpen()) return;
    // Went to New deck during the welcome tour (e.g. tapped it when it was pointed out):
    // the welcome tour is over, and the New deck tour takes over.
    if (tour === "intro" && onNew()) {
      finish();
      if (!seenKey(DECK_SEEN)) start("newDeck");
      return;
    }
    const s = STEPS[step];
    if (s.done && (shownStep === step || s.doneEarly) && s.done()) return next();
    if (tour === "newDeck" && !onNew()) return finish();      // left the page: that's the same as skipping
    if (s.when && !s.when()) { spot.style.display = bubble.style.display = "none"; return; }
    const el = s.target();
    if (!el || !el.getClientRects().length) { spot.style.display = bubble.style.display = "none"; return; }
    if (shownStep !== step) {
      shownStep = step;
      spot.classList.toggle("no-dim", !!s.noDim);     // e.g. so the whole "meet" card can be read
      bubble.innerHTML = `
        <p class="guide-count muted small">Step ${step + 1} of ${STEPS.length}</p>
        <h3>${typeof s.title === "function" ? s.title() : s.title}</h3><p>${s.text()}</p>
        <div class="row between">
          ${s.last ? "<span></span>" : `<button class="btn link" data-skip>Skip tour</button>`}
          ${s.next ? `<button class="btn primary" data-next>${s.nextLabel || (s.last ? "Let's go" : "Next")}</button>` : ""}
        </div>`;
      // On phones the bubble sits at the top or bottom, so keep the target in the middle.
      el.scrollIntoView({ block: "center", behavior: "smooth" });
    } else {
      // Keep the words up to date (e.g. right/wrong after answering, or a different deck source).
      const h = bubble.querySelector("h3"), p = bubble.querySelector("p:not(.guide-count)");
      const title = typeof s.title === "function" ? s.title() : s.title, t = s.text();
      if (h && h.innerHTML !== title) h.innerHTML = title;
      if (p && p.innerHTML !== t) p.innerHTML = t;
    }
    place(el);
  }

  function place(el) {
    const r = el.getBoundingClientRect(), pad = 6;
    Object.assign(spot.style, { display: "block", top: `${r.top - pad}px`, left: `${r.left - pad}px`,
                                width: `${r.width + pad * 2}px`, height: `${r.height + pad * 2}px` });
    bubble.style.display = "block";
    const bw = bubble.offsetWidth, bh = bubble.offsetHeight, vw = window.innerWidth, vh = window.innerHeight;
    if (vw <= 600) {
      // Phones: a slim bar at the bottom of the screen (above the menu), or at the top if
      // that would cover the highlighted thing, so it doesn't hide what the player needs
      // to tap (and at the bottom it leaves the photo in view).
      const nav = document.querySelector(".topbar nav");
      const navH = nav && getComputedStyle(nav).position === "fixed" ? nav.offsetHeight : 0;
      const bottom = vh - bh - 8 - navH;
      const top = bottom >= r.bottom + pad ? bottom
        : bh + 8 <= r.top - pad ? 8
        : r.top + r.height / 2 > vh / 2 ? 8 : bottom;
      Object.assign(bubble.style, { top: `${top}px`, left: "8px" });
      return;
    }
    let top = r.bottom + pad + 10;                         // below the target if it fits...
    if (top + bh > vh - 8) top = r.top - pad - 10 - bh;    // ...otherwise above...
    if (top < 8) top = Math.max(8, vh - bh - 8 - (window.innerWidth <= 600 ? 64 : 0));   // ...or at the bottom
    const left = Math.min(Math.max(8, r.left + r.width / 2 - bw / 2), vw - bw - 8);
    Object.assign(bubble.style, { top: `${top}px`, left: `${left}px` });
  }

  function run() {
    build();
    clearInterval(timer);
    timer = setInterval(tick, 250);
    tick();
  }

  // Start (or replay) a tour from the beginning: the intro on the Decks page,
  // the New deck tour on the New deck page.
  function start(name = "intro") {
    if (isOpen()) finish();
    use(name);
    const home = name === "intro" ? "#/" : "#/new";
    if (location.hash !== home && !(name === "intro" && !location.hash)) location.hash = home;
    step = 0; save(); shownStep = -1;
    run();
  }

  // On page load: carry on a tour that was under way (e.g. after a reload).
  function resume() {
    let n = -1, name = "intro";
    try { n = parseInt(localStorage.getItem(STEP), 10); name = localStorage.getItem(TOUR) || "intro"; } catch {}
    if (!TOURS[name]) return;
    use(name);
    if (n >= 0 && n < STEPS.length && !seenKey(TOURS[name].seen)) { step = n; shownStep = -1; run(); }
  }

  // Called by the Decks page for a first-time player.
  function maybeStart(hasDecks, firstVisit) { if (!seen() && !isOpen() && (firstVisit || !hasDecks)) start("intro"); }
  // Called by the New deck page: the first time it's opened (and no other tour is running).
  function maybeStartNewDeck() { if (!seenKey(DECK_SEEN) && !isOpen()) start("newDeck"); }

  return { start, resume, maybeStart, maybeStartNewDeck, finish, close: finish, isOpen, seen,
           KEY: SEEN, DECK_KEY: DECK_SEEN, TOURS };
})();
