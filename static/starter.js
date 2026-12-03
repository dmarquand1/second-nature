// The starter deck: a first-time player gets a small, easy deck straight away,
// so they can start playing instead of facing an empty page (local app and website).
//
// Big cats of the world: twelve striking wild cats from every continent they live on,
// and the wrong answers come only from these twelve, so it's fun and quick to get hooked
// (with a few look-alikes, like leopard, jaguar and cheetah, to keep it interesting).
// It's made once per browser; deleting it doesn't bring it back.
//
// So the first photo is ready by the time the player taps Study, the deck is built at
// normal speed (it's small), and its first question is prepared in the background as
// soon as the first species is in. The quiz screen then picks that question up.
const Starter = (() => {
  const KEY = "sn.starterMade";
  const NAME = "Starter: big cats of the world";
  // In the order they're met. The first is a new player's very first photo, so it starts with
  // the Leopard (0.9.4: the Lion's first photo was of it eating a carcass; 0.9.7: the Tiger's
  // was a paw print in sand).
  const SPECIES = [
    "Panthera pardus",            // Leopard
    "Panthera onca",              // Jaguar
    "Panthera uncia",             // Snow Leopard
    "Acinonyx jubatus",           // Cheetah
    "Panthera tigris",            // Tiger
    "Panthera leo",               // Lion
    "Puma concolor",              // Puma (cougar, mountain lion)
    "Neofelis nebulosa",          // Clouded Leopard
    "Lynx lynx",                  // Eurasian Lynx
    "Caracal caracal",            // Caracal
    "Leptailurus serval",         // Serval
    "Leopardus pardalis",         // Ocelot
  ];

  let first = null;       // { deckId, promise } for the first question, prepared ahead
  let creating = false;   // making it right now (so it's only made once)

  function made() { try { return localStorage.getItem(KEY) === "1"; } catch { return true; } }
  function markMade() { try { localStorage.setItem(KEY, "1"); } catch {} }

  // Make the starter deck if this is a first visit (no decks, never made one, tour not seen).
  async function maybeCreate(decks) {
    if (creating || decks.length || made() || (typeof Tutorial !== "undefined" && Tutorial.seen())) return null;
    creating = true;
    const deck = await api.post("/api/decks", {
      name: NAME, source_type: "list",
      species: window.SN_STARTER_SPECIES || SPECIES,     // tests swap in species their fake iNaturalist knows
      description: "A warm-up: twelve big and wild cats from around the world. Can you tell a leopard from a jaguar? Delete it whenever you like.",
      num_choices: 4, new_per_day: 12, answer_source: "deck", new_order: "added",
      quick: true,                                         // a small deck: build it at normal speed
    });
    markMade();                                            // only once it's really made
    if (deck && deck.id) prepareFirst(deck.id);
    return deck;
  }

  // Wait (up to a minute) for the first few species to be in, then prepare the first question
  // and start downloading its photos.
  async function prepareFirst(deckId) {
    for (let i = 0; i < 120; i++) {
      let d = null;
      try { d = await api.get(`/api/decks/${deckId}`); } catch { return; }
      if (d && (d.num_cards >= 4 || (d.num_cards > 0 && !d.building))) {
        const promise = api.get(`/api/decks/${deckId}/next`);
        // Download its photos now, including the "meet a new species" card's (photos and
        // lookalikes), which is what a new player sees first (0.9.3: only the question's
        // photo was fetched ahead, so the big cats' meet card was slow to fill in).
        promise.then((q) => {
          if (!q || q.done) return;
          const urls = [...(q.intro ? q.intro.photos.map((p) => p.url) : []), ...(q.photos || []).slice(0, 1).map((p) => p.url),
                        ...(q.intro ? q.intro.lookalikes.map((l) => l.photo_url) : [])];
          urls.filter(Boolean).forEach((u) => { const im = new Image(); im.src = u; });
        }, () => {});
        first = { deckId, promise };
        return;
      }
      await new Promise((r) => setTimeout(r, 500));
    }
  }

  // The prepared first question for this deck, if there is one (only handed out once).
  function takeFirst(deckId) {
    if (!first || first.deckId !== deckId) return null;
    const p = first.promise;
    first = null;
    return p.then((q) => (q && !q.done ? q : Promise.reject(new Error("stale"))));
  }

  return { maybeCreate, takeFirst, made, NAME, SPECIES, KEY };
})();
