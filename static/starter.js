// The starter deck: a first-time player gets a small, easy deck straight away,
// so they can start playing instead of facing an empty page (local app and website).
//
// Twelve well-known, very different species (a fox, a ladybird, a mushroom...), and the
// wrong answers come only from these twelve, so it's easy and quick to get hooked.
// It's made once per browser; deleting it doesn't bring it back.
//
// So the first photo is ready by the time the player taps Study, the deck is built at
// normal speed (it's small), and its first question is prepared in the background as
// soon as the first species is in. The quiz screen then picks that question up.
const Starter = (() => {
  const KEY = "sn.starterMade";
  const NAME = "Starter: familiar wildlife";
  const SPECIES = [
    "Vulpes vulpes",              // Red Fox
    "Erinaceus europaeus",        // European Hedgehog
    "Sciurus vulgaris",           // Eurasian Red Squirrel
    "Erithacus rubecula",         // European Robin
    "Anas platyrhynchos",         // Mallard
    "Cygnus olor",                // Mute Swan
    "Coccinella septempunctata",  // Seven-spot Ladybird
    "Apis mellifera",             // Western Honey Bee
    "Vanessa atalanta",           // Red Admiral
    "Rana temporaria",            // Common Frog
    "Amanita muscaria",           // Fly Agaric
    "Bellis perennis",            // Common Daisy
  ];

  let first = null;   // { deckId, promise } for the first question, prepared ahead

  function made() { try { return localStorage.getItem(KEY) === "1"; } catch { return true; } }
  function markMade() { try { localStorage.setItem(KEY, "1"); } catch {} }

  // Make the starter deck if this is a first visit (no decks, never made one, tour not seen).
  async function maybeCreate(decks) {
    if (decks.length || made() || (typeof Tutorial !== "undefined" && Tutorial.seen())) return null;
    markMade();
    const deck = await api.post("/api/decks", {
      name: NAME, source_type: "list",
      species: window.SN_STARTER_SPECIES || SPECIES,     // tests swap in species their fake iNaturalist knows
      description: "An easy warm-up: twelve well-known animals, plants and fungi. Delete it whenever you like.",
      num_choices: 4, new_per_day: 12, answer_source: "deck", new_order: "added",
      quick: true,                                         // a small deck: build it at normal speed
    });
    if (deck && deck.id) prepareFirst(deck.id);
    return deck;
  }

  // Wait (up to a minute) for the first species to be in, then prepare the first question
  // and start downloading its photos.
  async function prepareFirst(deckId) {
    for (let i = 0; i < 120; i++) {
      let d = null;
      try { d = await api.get(`/api/decks/${deckId}`); } catch { return; }
      if (d && d.num_cards > 0) {
        const promise = api.get(`/api/decks/${deckId}/next`);
        promise.then((q) => (q.photos || []).slice(0, 1).forEach((p) => { const im = new Image(); im.src = p.url; }), () => {});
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
