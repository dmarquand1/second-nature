// The starter deck: a first-time player gets a small, easy deck straight away,
// so they can start playing instead of facing an empty page (local app and website).
//
// Twelve well-known, very different species (a fox, a ladybird, a mushroom...), and the
// wrong answers come only from these twelve, so it's easy and quick to get hooked.
// It's made once per browser; deleting it doesn't bring it back.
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

  function made() { try { return localStorage.getItem(KEY) === "1"; } catch { return true; } }
  function markMade() { try { localStorage.setItem(KEY, "1"); } catch {} }

  // Make the starter deck if this is a first visit (no decks, never made one, tour not seen).
  async function maybeCreate(decks) {
    if (decks.length || made() || (typeof Tutorial !== "undefined" && Tutorial.seen())) return null;
    markMade();
    return api.post("/api/decks", {
      name: NAME, source_type: "list",
      species: window.SN_STARTER_SPECIES || SPECIES,     // tests swap in species their fake iNaturalist knows
      description: "An easy warm-up: twelve well-known animals, plants and fungi. Delete it whenever you like.",
      num_choices: 4, new_per_day: 12, answer_source: "deck", new_order: "random",
    });
  }

  return { maybeCreate, made, NAME, SPECIES, KEY };
})();
