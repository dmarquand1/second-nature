// Share a deck as a link (0.10.0).
//
// The whole deck travels inside the link itself, so nothing is stored on any server:
//   …/second-nature/#/shared?v=1&n=British%20moths&s=2s1k.3.1f…&c=4&d=20&o=common…
//   n  = deck name (checked by WordFilter when the link is made AND when it's opened)
//   s  = the species, as iNaturalist ids: sorted, each written as the gap from the one
//        before, in base 36, separated by dots (so 1,000 species is about 4,000 characters)
//   p  = place id for photos (pn = its name, also checked), then the deck's settings:
//   c  = answers per question, d = new species a day, o = new species order,
//   a  = where wrong answers come from, ph = photo choice, hd = hide dead (1/0), in = meet new species (1/0)
// Opening one (#/shared?...) shows the deck with a few of its species and "Add to my decks".
const DeckLink = (() => {
  const NAME_FALLBACK = "Shared deck";
  const ORDERS = ["random", "added", "common", "rare", "hard", "easy", "grouped", "varied"];
  const SOURCES = ["anywhere", "mostly_deck", "deck"];
  const PHOTOS = ["mixed", "best", "any"];
  const MAX_SPECIES = 5000;

  function packIds(ids) {
    const sorted = [...new Set(ids.map(Number).filter((n) => Number.isInteger(n) && n > 0))].sort((a, b) => a - b);
    let prev = 0;
    return sorted.map((n) => { const s = (n - prev).toString(36); prev = n; return s; }).join(".");
  }
  function unpackIds(s) {
    const out = [];
    let prev = 0;
    for (const part of String(s || "").split(".")) {
      if (!/^[0-9a-z]{1,8}$/.test(part)) return null;
      prev += parseInt(part, 36);
      if (!Number.isSafeInteger(prev)) return null;
      out.push(prev);
      if (out.length > MAX_SPECIES) return null;
    }
    return out.length ? out : null;
  }

  // A short fingerprint of a link's species, to spot a deck you've already added from it.
  function fingerprint(packed) {
    let h = 0x811c9dc5;
    for (let i = 0; i < packed.length; i++) { h ^= packed.charCodeAt(i); h = Math.imul(h, 0x01000193); }
    return "s" + (h >>> 0).toString(36) + "-" + packed.length.toString(36);
  }

  // The link for a deck (as GET /api/decks/{id} returns it). nameOk says whether the name passed.
  function make(d) {
    const packed = packIds(d.cards.map((c) => c.taxon_id));
    const name = WordFilter.safeName(d.name, NAME_FALLBACK);
    const q = new URLSearchParams({ v: "1", n: name, s: packed });
    if (d.place_id) {
      q.set("p", d.place_id);
      if (d.place_name && WordFilter.isClean(d.place_name)) q.set("pn", String(d.place_name).slice(0, 80));
    }
    q.set("c", d.num_choices); q.set("d", d.new_per_day); q.set("o", d.new_order || "common");
    q.set("a", d.answer_source || "anywhere"); q.set("ph", d.photo_choice || "any");
    q.set("hd", d.hide_dead === false || d.hide_dead === 0 ? "0" : "1");
    q.set("in", d.introduce_new === false || d.introduce_new === 0 ? "0" : "1");
    if (d.scientific_names) q.set("sci", "1");
    if (d.answer_mode === "typed") q.set("ty", "1");      // type your answer (0.12.0)
    if (d.answer_mode === "photos") q.set("pp", "1");     // pick the photo (0.17.0)
    return { url: `${siteUrl()}#/shared?${q.toString()}`, nameOk: name === String(d.name || "").trim(), name,
             count: packed ? packed.split(".").length : 0 };
  }

  // Read a link's query (the part after "#/shared?"). Anything odd is ignored or replaced
  // with a safe default, since anyone can type a link by hand. null if it holds no species.
  function read(query) {
    const q = new URLSearchParams(query || "");
    const ids = unpackIds(q.get("s"));
    if (!ids) return null;
    const int = (k, lo, hi, dflt) => { const n = parseInt(q.get(k), 10); return Number.isNaN(n) ? dflt : Math.max(lo, Math.min(n, hi)); };
    const pick = (k, list, dflt) => (list.includes(q.get(k)) ? q.get(k) : dflt);
    const placeId = /^\d{1,9}$/.test(q.get("p") || "") ? +q.get("p") : null;
    const pn = q.get("pn");
    return {
      name: WordFilter.safeName(q.get("n"), NAME_FALLBACK),
      ids, key: fingerprint(q.get("s")),
      place_id: placeId,
      place_name: placeId ? (pn && WordFilter.isClean(pn) ? WordFilter.safeName(pn, "the chosen place") : "the chosen place") : null,
      num_choices: int("c", 4, 6, 4), new_per_day: int("d", 0, 500, 20),
      new_order: pick("o", ORDERS, "common"), answer_source: pick("a", SOURCES, "anywhere"),
      photo_choice: pick("ph", PHOTOS, "any"), hide_dead: q.get("hd") !== "0", introduce_new: q.get("in") !== "0",
      scientific_names: q.get("sci") === "1", answer_mode: q.get("ty") === "1" ? "typed" : q.get("pp") === "1" ? "photos" : "choices",
    };
  }

  // Add a shared deck to this browser's (or this computer's) decks.
  function add(s) {
    return api.post("/api/decks", {
      name: s.name, source_type: "list", species: s.ids.map(String), shared: s.key,
      ...(s.place_id ? { place_id: s.place_id, place_name: s.place_name } : {}),
      num_choices: s.num_choices, new_per_day: s.new_per_day, new_order: s.new_order,
      answer_source: s.answer_source, photo_choice: s.photo_choice, hide_dead: s.hide_dead, introduce_new: s.introduce_new,
      scientific_names: s.scientific_names, answer_mode: s.answer_mode,
    });
  }

  return { make, read, add, packIds, unpackIds, fingerprint, NAME_FALLBACK };
})();

// "Share" on a deck's page: a box with the link, Copy, and the phone's own Share menu.
function showSharePanel(d, box) {
  if (!box.hidden && box.innerHTML) { box.hidden = true; return; }
  const link = DeckLink.make(d);
  box.hidden = false;
  box.innerHTML = `
    <div class="card share-box">
      <div class="row between"><h2>Share this deck</h2><button class="btn small-btn" id="share-close" aria-label="Close">✕</button></div>
      <p class="small">Anyone with this link can add <b>${esc(link.name)}</b> (${link.count} species, with your
        settings) to their own decks. The whole deck is inside the link: nothing is uploaded, and your progress stays yours.</p>
      ${link.nameOk ? "" : `<p class="small warn-note">The deck's name didn't pass the word filter, so the link calls it
        “${esc(DeckLink.NAME_FALLBACK)}”.</p>`}
      <div class="row share-row">
        <input id="share-url" type="text" readonly value="${esc(link.url)}" aria-label="Link to this deck">
        <button class="btn primary" id="share-copy">Copy link</button>
        ${navigator.share ? `<button class="btn" id="share-native">Share…</button>` : ""}
      </div>
      ${link.url.length > 2000 ? `<p class="muted small">A big deck makes a long link. It works, but some apps cut long
        links short: if one does, paste it into an e-mail or a document instead.</p>` : ""}
    </div>`;
  const input = document.getElementById("share-url");
  input.addEventListener("focus", () => input.select());
  document.getElementById("share-close").onclick = () => { box.hidden = true; };
  document.getElementById("share-copy").onclick = async () => {
    toast((await copyText(link.url)) ? "Link copied. Paste it anywhere to share the deck." : "Couldn't copy: select the link and copy it yourself.", false);
  };
  const native = document.getElementById("share-native");
  if (native) native.onclick = () => navigator.share({ title: `${link.name} · Second Nature`, text: `A species deck to learn: ${link.name}`, url: link.url }).catch(() => {});
}

// #/shared?... : a deck someone shared with you.
async function SharedDeckView(query) {
  const app = document.getElementById("app");
  const s = DeckLink.read(query);
  if (!s) {
    app.innerHTML = `<div class="card shared-card"><h1>This deck link doesn't work</h1>
      <p>It may have been cut short when it was copied. Ask for the link again, or
      <a href="#/gallery">pick a ready-made deck</a>.</p></div>`;
    return;
  }
  const settings = [s.answer_mode === "typed" ? "type the names"
    : s.answer_mode === "photos" ? `pick the right photo from ${s.num_choices}` : `${s.num_choices} answers to choose from`,
    `${s.new_per_day} new species a day`,
    s.place_id ? `photos from ${esc(s.place_name)}` : null].filter(Boolean).join(" · ");
  app.innerHTML = `
    <div class="card shared-card">
      <p class="muted small">A deck shared with you</p>
      <h1>${esc(s.name)}</h1>
      <p class="muted">${s.ids.length} species · ${settings}</p>
      <div id="shared-preview" class="shared-preview" aria-label="Some of its species"></div>
      <div class="row wrap" id="shared-actions"><span class="muted">Checking your decks…</span></div>
      <p class="muted small">Adding it makes your own copy: your answers and progress stay in your browser, and you can
        rename or change it whenever you like.</p>
    </div>`;
  const here = stillHere();
  let decks = [];
  try { decks = await api.get("/api/decks"); } catch {}
  if (!here()) return;
  const have = decks.find((d) => d.source_params && d.source_params.shared === s.key);
  const actions = document.getElementById("shared-actions");
  actions.innerHTML = have
    ? `<a class="btn primary big" href="#/deck/${have.id}">You already have it: open it</a> <a class="btn" href="#/">Your decks</a>`
    : `<button class="btn primary big" id="shared-add">Add to my decks</button> <a class="btn" href="#/">Not now</a>`;
  const add = document.getElementById("shared-add");
  if (add) add.onclick = async () => {
    add.disabled = true; add.textContent = "Adding…";
    try { const deck = await DeckLink.add(s); location.hash = `#/deck/${deck.id}`; }
    catch (e) { toast(e.message, true); add.disabled = false; add.textContent = "Add to my decks"; }
  };
  // A few of its species, so you can see what you'd be learning.
  const show = s.ids.slice(0, 8);
  try {
    const taxa = await api.get(`/api/taxa?ids=${show.join(",")}`);
    if (!here()) return;
    document.getElementById("shared-preview").innerHTML = taxa.map((t) => `
      <figure>${t.photo_url ? `<img src="${esc(t.photo_url)}" alt="" loading="lazy">` : `<span class="noimg"></span>`}
        <figcaption>${esc(t.common_name || t.name)}</figcaption></figure>`).join("")
      + (s.ids.length > show.length ? `<p class="muted small more-sp">and ${s.ids.length - show.length} more</p>` : "");
  } catch { /* the preview is a nice extra: the deck can still be added */ }
}
