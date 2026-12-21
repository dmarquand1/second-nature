// "What's new" page: tells players about new features (local app and website).
//
// Add an entry at the top of UPDATES for each version with something players
// would notice. The "What's new" link shows a dot until the player has seen the
// newest entry (remembered in this browser only).
const UPDATES = [
  {
    version: "0.17.0", date: "21 December 2026", items: [
      "<b>Pick the photo</b>: a new way to answer. The question names a species and shows several photos: one of it and the rest of its lookalikes. Pick the right one. After you answer, every photo says what it is and where it was taken. Turn it on for a deck under <b>Edit</b> → <b>How you answer</b> (or in <b>More options</b> when you make a deck).",
    ],
  },
  {
    version: "0.16.0", date: "18 December 2026", items: [
      "<b>Tell them apart</b>: guides to species people often mix up, like Carrion Crow and Rook, Stoat and Weasel, or Monarch and Viceroy. Each has photos, the one thing to check first, the differences side by side, and a <b>Practise this pair</b> button that adds a small deck of them and their lookalikes. They're linked from the About page.",
    ],
  },
  {
    version: "0.15.1", date: "18 December 2026", items: [
      "Fixed: after a mix-up, the side-by-side comparison sometimes said \"No photo\" for a species (like the European Robin). It now always shows one of its photos.",
    ],
  },
  {
    version: "0.15.0", date: "18 December 2026", items: [
      "<b>Spaced repetition tuned to you</b>: once you've answered 400 times, the site learns how quickly <i>you</i> forget, from your own answers, and brings species back at the right moment for you: sooner if you tend to forget them, later if you don't. It happens by itself; see <b>Settings</b> to check it or go back to the standard settings.",
      "Small fixes: the Stats page fits a phone screen, and a few bits of wording are clearer.",
    ],
  },
  {
    version: "0.14.0", date: "18 December 2026", items: [
      "<b>Past challenges</b>: missed a day? Every daily challenge since the first is now in a list, with your score for the ones you've played. Play any of them: the same photos everyone got on the day. (Played late, they don't count towards your streak.) Find it on the daily challenge's start and result screens.",
      "A shared daily result now links to that day's challenge, so friends who open it the next day still get the same photos.",
    ],
  },
  {
    version: "0.13.1", date: "15 December 2026", items: [
      "<b>Where it's been seen</b>: when you meet a new species, a small map now shows where people have recorded it on iNaturalist, all over the world. Zoom in or drag it to look closer.",
    ],
  },
  {
    version: "0.12.0", date: "15 December 2026", items: [
      "<b>Type your answer</b>: a harder way to play. Instead of multiple choice, type the species' name (common or scientific) and pick it from the list. Get it wrong and you'll see what you got right, like the family or genus, and have another go (3 goes in all). Switch it on for any deck under <b>Edit deck</b> → <b>How you answer</b>, or in <b>More options</b> on New deck.",
    ],
  },
  {
    version: "0.11.0", date: "5 December 2026", items: [
      "<b>How you did today</b>: when you've finished a deck for the day, you'll see the new species you met, which ones were easy and which were hard. If you keep mixing up two species, it suggests reading up on how to tell them apart, with links to both on iNaturalist.",
    ],
  },
  {
    version: "0.10.4", date: "5 December 2026", items: [
      "The <b>daily challenge</b> now picks a new theme each day: a group from all over the world, like hawks, gulls or swallowtails, or all the birds or butterflies of one country, like Sri Lanka or Costa Rica. Each is marked <b>Easy</b>, <b>Medium</b>, <b>Hard</b> or <b>Expert</b> so you know what to expect.",
    ],
  },
  {
    version: "0.10.1", date: "5 December 2026", items: [
      "<b>Scientific names only</b>: a new deck setting (Edit deck, or More options on New deck) hides common names, to learn the scientific ones.",
      "<b>Keep practising</b> now goes round all the species you've studied, instead of the same few.",
    ],
  },
  {
    version: "0.10.0", date: "5 December 2026", items: [
      "<b>Daily challenge</b>: the same 10 photos for everyone each day, with a new theme every day. Find it under <b>Daily</b>, then copy your score to share with friends.",
      "<b>Share a deck</b> as a link: open a deck and press <b>Share</b>. Whoever opens the link can add it to their decks in one tap.",
    ],
  },
  {
    version: "0.9.12", date: "4 December 2026", items: [
      "The website has a new <b>About page</b> (link at the bottom), and links to Second Nature now show a picture when you share them.",
    ],
  },
  {
    version: "0.9.11", date: "4 December 2026", items: [
      "Make a deck from <b>more than one group</b>, like geometrid and noctuid moths together: on the New deck page, just pick another group.",
    ],
  },
  {
    version: "0.9.10", date: "4 December 2026", items: [
      "Mix two species up and <b>your pick comes back soon too</b>, if you've already learned it, to check you still know it.",
    ],
  },
  {
    version: "0.9.9", date: "4 December 2026", items: [
      "Get a new species right first time and it <b>counts as a normal answer</b>, then you meet it. Get it wrong and it doesn't count against you.",
    ],
  },
  {
    version: "0.9.6", date: "3 December 2026", items: [
      "The website now counts visits anonymously, so we can see how much it's used: no cookies, nothing saved in your browser, and nothing that follows you around. Details in Settings, Privacy.",
    ],
  },
  {
    version: "0.9.5", date: "3 December 2026", items: [
      "<b>Guess first, then meet.</b> A new species now comes up as a normal question: have a guess, then meet it properly. Guessing first helps it stick, even when you're wrong, and that first guess doesn't count.",
    ],
  },
  {
    version: "0.9.3", date: "3 December 2026", items: [
      "A <b>loading bar</b> while the next photo is fetched from iNaturalist, and the question appears once its photo is ready.",
      "New players: the starter deck's first big cat photos are ready sooner.",
    ],
  },
  {
    version: "0.9.2", date: "3 December 2026", items: [
      "Meeting a new species on a laptop: three equal square photos in a row.",
      "Phones: the map is back below the answers, full size. Scroll down to see it.",
    ],
  },
  {
    version: "0.9.1", date: "3 December 2026", items: [
      "Meeting a new species now has two steps, so the photos are big on every screen: first the species, then <b>Often confused with</b> side by side. Press Enter to go on.",
    ],
  },
  {
    version: "0.9.0", date: "3 December 2026", items: [
      "<b>Red List status</b>: species show their IUCN Red List status, and species <b>threatened with extinction</b> get a clear warning when you meet them and when you answer.",
      "Get one wrong and the <b>comparison now fills the photo area</b>: this photo, the right answer and your pick, big enough to see the differences. Press C to hide it.",
      "Bigger photos in <b>Often confused with</b> on the meet card.",
      "Phones: the menu now says <b>Create</b> (new deck) and <b>Updates</b>, which are easier to tell apart.",
      "Fixed: on iPhones the quiz was wider than the screen, so you had to scroll sideways to see all the answers.",
    ],
  },
  {
    version: "0.8.1", date: "3 December 2026", items: [
      "<b>Everything on one screen</b>: the photo, place and all the answers fit without scrolling, and the result slides up from the bottom. On phones the map sits in the corner of the photo (tap it to make it bigger).",
      "The <b>meet a new species</b> card fits on one screen too, with \"Often confused with\" beside the photos.",
    ],
  },
  {
    version: "0.8.0", date: "2 December 2026", items: [
      "<b>Gallery</b>: about 30 ready-made decks, from garden birds and British fungi to safari mammals, proteas and reef fish. One tap adds one. Find it in the menu.",
    ],
  },
  {
    version: "0.7.0", date: "2 December 2026", items: [
      "<b>Compare after a mix-up</b>: get one wrong and you'll see the right answer and your pick side by side, straight away.",
    ],
  },
  {
    version: "0.6.5", date: "2 December 2026", items: [
      "You're tested sooner: after meeting 3 new species you're quizzed on them before meeting more, instead of seeing a long run of new species first.",
      "Fixed: you could meet the same new species twice in a row.",
    ],
  },
  {
    version: "0.6.4", date: "2 December 2026", items: [
      "<b>New deck</b> now starts on <b>A group</b>: pick something like thrushes, orchids or fungi and get its most-seen species.",
    ],
  },
  {
    version: "0.6.3", date: "2 December 2026", items: [
      "New decks start with the <b>most common species</b> first, so rarities only turn up once you know the common ones. (Leaving out rare visitors couldn't tell them apart from scarce local species, so it's gone.) Change the order under <b>Edit</b>.",
      "The New deck page is centred on wide screens.",
      "Photos are now fetched as typical field photos rather than most-favourited first, so you shouldn't see white Moorhens and Sparrows as first examples any more. Photos saved earlier are swapped for new ones as you study.",
    ],
  },
  {
    version: "0.6.2", date: "2 December 2026", items: [
      "Decks made from a group or a place now leave out <b>introduced species</b> and <b>rare visitors</b> (vagrants) by default, so a Europe birds deck isn't full of rarities. Both can be turned off under <b>More options</b> on the New deck page.",
    ],
  },
  {
    version: "0.6.1", date: "2 December 2026", items: [
      "The question straight after meeting a new species is now a warm-up that doesn't count. The species comes back a few minutes later for real.",
      "Photos are now a typical mix rather than favouring the most-favourited ones, which are often unusual individuals (like a white sparrow). Your decks have been switched to <b>Any</b>; change it under <b>Edit</b> if you prefer.",
      "The meet-a-species page is centred on wide screens.",
    ],
  },
  {
    version: "0.6.0", date: "2 December 2026", items: [
      "<b>Meet new species first</b>: before you're quizzed on a species you haven't seen, you meet it: photos, a short description, a link to iNaturalist, and the species it's most often confused with, side by side. Turn it off under <b>Edit</b> on any deck.",
    ],
  },
  {
    version: "0.5.5", date: "2 December 2026", items: [
      "A simpler <b>New deck</b> page: the extra settings are tucked under <b>More options</b>.",
      "New decks have <b>4 choices</b> per question by default (change it under More options or Edit).",
    ],
  },
  {
    version: "0.5.4", date: "1 December 2026", items: [
      "If your phone closes the page while a deck is still finding its species, it now carries on next time you open Second Nature.",
      "A new deck waits until it has a few species before you start, so you don't see the same one over and over.",
      "Fixed: practising a species again and again could push its next review years away. Practice now leaves the schedule alone, and any species affected have been put right.",
    ],
  },
  {
    version: "0.5.3", date: "1 December 2026", items: [
      "New players' starter deck is now <b>big cats of the world</b>: can you tell a leopard from a jaguar?",
    ],
  },
  {
    version: "0.5.2", date: "1 December 2026", items: [
      "The welcome tour shows you the photo first again, before asking what it is.",
    ],
  },
  {
    version: "0.5.1", date: "1 December 2026", items: [
      "The starter deck's first photo is now ready almost as soon as you open Second Nature, and the welcome tour is a step shorter.",
      "The tours fit phones better: the tips sit at the bottom or top of the screen, out of the way of what you need to tap.",
    ],
  },
  {
    version: "0.5.0", date: "1 December 2026", items: [
      "New players get a <b>starter deck</b> of twelve well-known species, so there's something to play straight away.",
      "The <b>welcome tour</b> now walks you through your first question step by step, and a second short tour explains the <b>New deck</b> page. Both can be skipped, and replayed from <b>Settings</b>.",
      "<b>Better on phones</b>: the answer choices come straight after the photo, buttons are bigger, and the menu sits at the bottom of the screen. You can also add Second Nature to your home screen.",
      "A little <b>\"N in a row!\"</b> cheer when you get three or more right in a row.",
    ],
  },
  {
    version: "0.4.9", date: "27 November 2026", items: [
      "Big decks no longer flood iNaturalist with requests: the next 30 species are prepared at a time, and if iNaturalist asks for a break, Second Nature waits before trying again. This fixes \"Could not reach iNaturalist\" errors with big decks.",
    ],
  },
  {
    version: "0.4.8", date: "27 November 2026", items: [
      "Species with no research-grade photos on iNaturalist that we can show (often very rare ones) are now taken out of the deck automatically, instead of stopping the quiz. The deck page lists any that were taken out.",
    ],
  },
  {
    version: "0.4.7", date: "27 November 2026", items: [
      "Fixed: a new deck's species could take a long time to appear while another deck was still getting its photos ready. New decks now go first.",
    ],
  },
  {
    version: "0.4.6", date: "27 November 2026", items: [
      "<b>New species order</b>: choose the order new species are introduced in each deck, such as common or rare species first, relatives of the ones you find hardest or know best, one group at a time, or variety first. Find it under <b>Edit</b> on any deck.",
      "This <b>What's new</b> page, so you can see what has changed.",
    ],
  },
  {
    version: "0.4.5", date: "27 November 2026", items: [
      "<b>Wrong answers from</b>: keep the wrong answers to species in your deck (<b>Only this deck</b> or <b>Mostly this deck</b>), or keep the default of lookalikes from anywhere.",
    ],
  },
  {
    version: "0.4.4", date: "27 November 2026", items: [
      "A short <b>welcome tour</b> for new players. See it again from the <b>?</b> help.",
    ],
  },
  {
    version: "0.4.3", date: "27 November 2026", items: [
      "The website saves much less in your browser, and keeps all your progress. <b>Settings → Free up space</b> clears saved photo lists and results whenever you like.",
    ],
  },
  {
    version: "0.4.2", date: "27 November 2026", items: [
      "<b>Which photos</b>: show the photos the iNaturalist community likes most more often, or first.",
    ],
  },
  {
    version: "0.4.1", date: "27 November 2026", items: [
      "Photos of dead organisms are hidden by default. Change it under <b>Edit</b> on any deck.",
    ],
  },
  {
    version: "0.4.0", date: "27 November 2026", items: [
      "Second Nature is on the web: no installing, and your progress is saved in your browser (back it up from <b>Settings</b>).",
    ],
  },
];

const Updates = (() => {
  const KEY = "sn.updatesSeen";
  const latest = () => UPDATES[0].version;
  function seen() { try { return localStorage.getItem(KEY) === latest(); } catch { return true; } }
  function markSeen() { try { localStorage.setItem(KEY, latest()); } catch {} refreshDot(); }
  function refreshDot() {
    const a = document.getElementById("nav-updates");
    if (a) a.classList.toggle("has-news", !seen());
  }
  return { seen, markSeen, refreshDot, KEY };
})();

function UpdatesView() {
  const app = document.getElementById("app");
  app.innerHTML = `
    <h1>What's new</h1>
    ${UPDATES.map((u) => `
      <section class="card update">
        <h2>Version ${esc(u.version)} <span class="muted small">${esc(u.date)}</span></h2>
        <ul>${u.items.map((i) => `<li>${i}</li>`).join("")}</ul>
      </section>`).join("")}`;
  Updates.markSeen();
}
