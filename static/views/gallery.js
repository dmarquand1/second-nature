// Ready-made decks (#/gallery): one tap adds a deck of the most-seen species in a group
// and place. The list is static/gallery.json, by NAME: the group and place are looked up
// on iNaturalist when you add one (two quick searches), then it's built like any group deck.
let galleryData = null;

async function loadGallery() {
  if (galleryData) return galleryData;
  const v = (window.IQ && IQ.VERSION) || "";
  const r = await fetch(new URL(`static/gallery.json?v=${v}`, document.baseURI));
  if (!r.ok) throw new Error("Couldn't load the gallery.");
  galleryData = await r.json();
  return galleryData;
}

// Find a gallery deck's group and place on iNaturalist, by name.
async function resolveGalleryDeck(g) {
  const taxa = await api.get(`/api/search/taxa?q=${encodeURIComponent(g.taxon)}`);
  const taxon = taxa.find((t) => t.name.toLowerCase() === g.taxon.toLowerCase());
  if (!taxon) throw new Error(`Couldn't find ${g.taxon} on iNaturalist.`);
  let place = null;
  if (g.place) {
    const places = await api.get(`/api/search/places?q=${encodeURIComponent(g.place)}`);
    const want = g.place.toLowerCase();
    place = places.find((p) => (p.name || "").toLowerCase() === want)
         || places.find((p) => (p.name || "").toLowerCase().split(",")[0].trim() === want);
    if (!place) throw new Error(`Couldn't find the place ${g.place} on iNaturalist.`);
  }
  return { taxon, place };
}

async function addGalleryDeck(g) {
  const { taxon, place } = await resolveGalleryDeck(g);
  return api.post("/api/decks", {
    name: g.name, source_type: "taxon", taxon_id: taxon.id, taxon_name: taxon.common_name || taxon.name,
    ...(place ? { place_id: place.id, place_name: place.name } : {}),
    limit: g.limit || 30, description: g.blurb || null, gallery: g.id,
  });
}

async function GalleryView() {
  const app = document.getElementById("app");
  app.innerHTML = `<div class="gallery-head"><h1>Ready-made decks</h1>
    <p class="lead">Learn <b>any group of species, anywhere in the world</b>: animals, plants and fungi,
      from your garden to the rainforest. Every deck is the species people see most there, with real
      photos from iNaturalist. Tap one to add it.</p>
    <p class="muted small">Want something else? <a href="#/new">Make your own deck</a>: any group, any place,
      from beetles in your county to birds of the Amazon.</p></div>
    <div class="row wrap gallery-filter" role="group" aria-label="Show">
      ${["All", "Animals", "Plants", "Fungi"].map((k, i) => `<button class="pill-btn${i ? "" : " on"}" data-kind="${k}">${k}</button>`).join("")}
    </div>
    <div id="gallery">Loading…</div>`;
  const here = stillHere();
  let data, decks;
  try { [data, decks] = await Promise.all([loadGallery(), api.get("/api/decks")]); }
  catch (e) { toast(e.message, true); return; }
  if (!here()) return;
  const have = new Map(decks.filter((d) => d.source_params && d.source_params.gallery).map((d) => [d.source_params.gallery, d.id]));
  document.getElementById("gallery").innerHTML = data.sections.map((s) => `
    <section class="gallery-section">
      <h2>${esc(s.title)}</h2>
      <p class="muted">${esc(s.blurb || "")}</p>
      <div class="grid gallery-grid">
        ${s.decks.map((g) => `
          <div class="card gallery-card" data-id="${esc(g.id)}" data-kind="${esc(g.kind || "Animals")}">
            <div class="gallery-icon" aria-hidden="true">${esc(g.icon || "")}</div>
            <h3>${esc(g.name)}</h3>
            <p class="small">${esc(g.blurb || "")}</p>
            <p class="muted small"><span class="kind kind-${esc((g.kind || "Animals").toLowerCase())}">${esc(g.kind || "Animals")}</span>
              · ${g.limit || 30} species · ${g.place ? esc(g.place) : "worldwide"}</p>
            ${have.has(g.id)
              ? `<a class="btn" href="#/deck/${have.get(g.id)}">Added: open it</a>`
              : `<button class="btn primary gallery-add">Add this deck</button>`}
          </div>`).join("")}
      </div>
    </section>`).join("");
  // Filter: all, or only animals, plants or fungi. Sections with nothing left are hidden.
  document.querySelectorAll(".gallery-filter .pill-btn").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll(".gallery-filter .pill-btn").forEach((x) => x.classList.toggle("on", x === b));
    const k = b.dataset.kind;
    document.querySelectorAll(".gallery-card").forEach((c) => { c.hidden = k !== "All" && c.dataset.kind !== k; });
    document.querySelectorAll(".gallery-section").forEach((s) => { s.hidden = !s.querySelector(".gallery-card:not([hidden])"); });
  }));
  document.querySelectorAll(".gallery-add").forEach((b) => b.addEventListener("click", async () => {
    const id = b.closest(".gallery-card").dataset.id;
    const g = data.sections.flatMap((s) => s.decks).find((x) => x.id === id);
    b.disabled = true; b.textContent = "Adding…";
    try {
      const deck = await addGalleryDeck(g);
      location.hash = `#/deck/${deck.id}`;     // the deck page shows its species arriving
    } catch (e) {
      toast(e.message, true);
      b.disabled = false; b.textContent = "Add this deck";
    }
  }));
}
