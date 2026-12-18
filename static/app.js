// Choices for the deck setting "New species order" (New deck and Edit pages).
const NEW_ORDER_OPTIONS = [["common", "Common species first"], ["random", "Mixed up (random)"],
    ["added", "In the order added"], ["rare", "Rare species first"],
    ["hard", "Relatives of the ones you find hardest"], ["easy", "Relatives of the ones you know best"],
    ["grouped", "One group at a time (genus by genus)"], ["varied", "Variety first (unlike any you've started)"]];

// Hash router: #/  #/daily  #/daily/past  #/daily/12  #/shared?...  #/updates  #/new  #/deck/3  #/deck/3/edit  #/quiz/3  #/stats  #/stats/3  #/settings
const routes = [
  [/^#?\/?$/, () => DecksView()],
  [/^#\/new$/, () => NewDeckView()],
  [/^#\/gallery$/, () => GalleryView()],
  [/^#\/daily$/, () => DailyView()],                       // daily challenge (0.10.0)
  [/^#\/daily\/past$/, () => DailyPastView()],              // past challenges (0.14.0)
  [/^#\/daily\/(\d+)$/, (m) => DailyView(+m[1])],            // challenge #12, today's or a past one
  [/^#\/shared\?(.*)$/, (m) => SharedDeckView(m[1])],      // a deck shared as a link (0.10.0)
  [/^#\/deck\/(\d+)$/, (m) => DeckDetailView(+m[1])],
  [/^#\/deck\/(\d+)\/edit$/, (m) => EditDeckView(+m[1])],
  [/^#\/quiz\/(\d+)$/, (m) => QuizView(+m[1])],
  [/^#\/stats(?:\/(\d+))?$/, (m) => StatsView(m[1] ? +m[1] : null)],
  // Website version only (web/index.html loads views/settings.js).
  [/^#\/updates$/, () => UpdatesView()],
  [/^#\/settings$/, () => (typeof SettingsView === "function" ? SettingsView() : DecksView())],
];

// Each page visit gets a number, so a page whose data arrives after you've
// already moved on doesn't draw over the new page (see stillHere()).
window.routeToken = 0;

function route() {
  window.routeToken++;
  const app = document.getElementById("app");
  if (window.currentCleanup) { window.currentCleanup(); window.currentCleanup = null; }
  const hash = location.hash || "#/";
  document.querySelectorAll(".topbar nav a").forEach((a) =>
    a.classList.toggle("active", a.getAttribute("href") !== "#" && (hash === a.getAttribute("href") ||
      (a.getAttribute("href") === "#/stats" && hash.startsWith("#/stats")) ||
      (a.getAttribute("href") === "#/daily" && hash.startsWith("#/daily/")))));
  for (const [re, view] of routes) {
    const m = hash.match(re);
    if (m) { app.innerHTML = ""; view(m); window.scrollTo(0, 0); return; }
  }
  app.innerHTML = `<div class="card"><h1>Page not found</h1>
    <p>That address doesn't lead anywhere here. It may be an old or mistyped link.</p>
    <div class="row wrap"><a class="btn primary" href="#/">Your decks</a><a class="btn" href="#/daily">Today's daily challenge</a></div></div>`;
}

document.getElementById("nav-help").addEventListener("click", (e) => { e.preventDefault(); Shortcuts.toggle(); });
window.addEventListener("hashchange", route);
Updates.refreshDot();
if (typeof Tutorial !== "undefined") Tutorial.resume();    // carry on a tour that was under way
route();
