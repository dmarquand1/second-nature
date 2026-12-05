// Home page: list of decks.
async function DecksView() {
  const app = document.getElementById("app");
  app.innerHTML = `<div class="row between"><h1>Your decks</h1>
    <span><a class="btn" href="#/gallery">Browse ready-made decks</a> <a class="btn" href="#/new">New deck</a></span></div>
    <div id="daily-teaser"></div>
    <div id="deck-list" class="grid">Loading…</div>`;
  if (typeof dailyTeaser === "function") dailyTeaser(document.getElementById("daily-teaser"));
  const here = stillHere();
  let decks, starter = null;
  try {
    decks = await api.get("/api/decks");
    // First visit: make the starter deck, so there's something to play straight away.
    if (!decks.length && typeof Starter !== "undefined") {
      starter = await Starter.maybeCreate(decks).catch(() => null);
      if (starter) decks = await api.get("/api/decks");
    }
  } catch (e) { toast(e.message, true); return; }
  if (!here()) return;
  const list = document.getElementById("deck-list");
  if (typeof Tutorial !== "undefined") Tutorial.maybeStart(decks.length > 0, !!starter);
  if (!decks.length) {
    list.innerHTML = `<div class="empty">No decks yet. <a href="#/new" class="btn primary">Create your first deck</a>
      <p class="small"><a href="#" id="start-tour">New here? Take the quick tour</a></p></div>`;
    document.getElementById("start-tour").onclick = (e) => { e.preventDefault(); Tutorial.start(); };
    return;
  }
  renderDecks(list, decks);
  // While a deck is still finding its species (e.g. the starter deck), refresh the list now and then.
  while (decks.some((d) => d.building)) {
    await new Promise((r) => setTimeout(r, 2000));
    if (!here()) return;
    try { decks = await api.get("/api/decks"); } catch { return; }
    if (!here()) return;
    renderDecks(list, decks);
  }
}

function renderDecks(list, decks) {
  list.innerHTML = decks.map((d) => `
    <div class="card deck">
      <h2>${esc(d.name)}</h2>
      <p class="muted">${d.num_cards} species · ${esc(sourceLabel(d))}${d.building ? ` · <span class="pill">finding species…</span>` : ""}</p>
      <p class="queue-line"><span class="pill due">${d.queue.due} due</span> <span class="pill new">${d.queue.new_available} new</span></p>
      <p class="muted">${d.num_reviews ? `${d.num_reviews} answers · ${Math.round(d.accuracy * 100)}% correct` : "Not studied yet"}</p>
      <div class="row">
        <a class="btn primary" href="#/quiz/${d.id}">${d.queue.due + d.queue.new_available || d.building ? "Study" : "Practice"}</a>
        <a class="btn" href="#/deck/${d.id}">Species</a>
        <a class="btn" href="#/deck/${d.id}/edit">Edit</a>
      </div>
    </div>`).join("");
}

function sourceLabel(d) {
  const p = d.source_params || {};
  if (d.source_type === "list") return "from a species list";
  if (d.source_type === "taxon") return `top species in ${p.taxon_name || "taxon " + p.taxon_id}` + (d.place_name ? ` in ${d.place_name}` : "");
  if (d.source_type === "place") return `common ${p.taxon_name ? p.taxon_name + " " : "species "}in ${d.place_name || "a place"}`;
  return d.source_type;
}
