# Changelog

## 0.17.0 (2026-12-21) - pick the photo

- **Pick the photo**, a new choice under **How you answer** (New deck > More options, and Edit):
  the question names a species ("Which photo is the Song Thrush?") and shows as many photos as
  **Choices per question**: its own and one of each lookalike (the same wrong answers multiple choice
  would use). Tap one or press its number; ⤢ zooms. After answering, the right photo is green, your
  pick red, and every photo is named with where it was taken and a link to its observation.
- Answers count exactly like multiple choice (ratings, mix-ups, pick-back, guess first then meet).
- Every photo is from a real observation chosen like the question's own (deck's place first, Which
  photos, no dead organisms), never a species' default photo, which would stand out. Lookalikes with
  no usable photo are skipped (two spares are picked: `PHOTO_SPARE_LOOKALIKES`).
- The photos are laid out in whichever number of columns makes them biggest, so it fits one screen
  from a small phone to a big laptop, with the result panel open too.
- Warm-up also fetches photos of the lookalikes it expects (10 species per request).
- Share links keep the setting (`pp=1`). No database change: `answer_mode` is now
  `choices`, `typed` or `photos`.
- Code: `photoTiles` in `static/local/quiz.js` and `_photo_tiles` in `app/quiz.py` (both versions),
  `showPhotoQuestion` / `fitPhotos` in `static/views/quiz.js`, `.pp-*` styles in `static/style.css`.
- Tests: `tests/test_pick_photo.py` (including laptop and phone sizes in the browser).

## 0.16.1 (2026-12-20) - visit counts on the About and Tell them apart pages

- The About page and the Tell them apart pages now load the visit counter (`static/local/visits.js`),
  so GoatCounter shows whether search engines send people to them. They're counted as `/about`,
  `/compare` and `/compare/<pair>` (e.g. `/compare/stoat-vs-weasel`); the game's screens are counted
  as before. Same rules: no cookies, off on your own computer and with Do Not Track.
- `visits.js` works out which page it's on from where it was loaded from, so it works on GitHub
  Pages and in the local preview (`/play/`). `tools/build_compare.py` adds it to every page it makes.
- Test: `test_about_and_compare_pages_count_visits` in `tests/test_getting_found.py`.

## 0.16.0 (2026-12-18) - Tell them apart pages

- **Tell them apart** (`web/compare/`): 10 pages for species people often mix up, for search engines
  and for people: Carrion Crow vs Rook, Common Frog vs Common Toad, Small White vs Green-veined White,
  Song Thrush vs Mistle Thrush, Stoat vs Weasel, Chiffchaff vs Willow Warbler (Britain); Downy vs Hairy
  Woodpecker, House Finch vs Purple Finch, American Crow vs Common Raven, Monarch vs Viceroy (North
  America). Photos, "Check this first", a side-by-side table, "Watch out for", numbered sources, and
  **Practise this pair** (a shared-deck link). Every statement is from a listed source.
- Made by `tools/build_compare.py` from `tools/compare_pairs.py`, which also writes `web/sitemap.xml`.
  Linked from the About page and llms.txt; published by the workflow; served at `/play/compare/` in the
  local preview. See docs/14-getting-found.md.
- Tests in `tests/test_getting_found.py`.

## 0.15.1 (2026-12-18) - photo fix

- After a mix-up, the comparison showed "No photo" for a species whose default iNaturalist photo
  isn't openly licensed (e.g. European Robin). It now uses one of that species' saved photos,
  preferably not the one just shown (`choiceOf` in `static/local/quiz.js`).
- Test: "compare after a mix-up: a species whose iNaturalist photo isn't open gets one of its own
  saved photos" in `web/tests/tests.js`.

## 0.15.0 (2026-12-18) - spaced repetition tuned to you, and polish

- **Spaced repetition tuned to you** (website): with at least 400 answers, 100 of them a day or
  more apart, FSRS's 19 weights are fitted to the player's own answers, so species come back
  sooner for someone who forgets fast and later for someone who doesn't. Automatic (in the
  background a few seconds after the page opens; again every 14 days once there are a fifth more
  answers), kept only if it fits better than the standard weights, and applied from each species'
  next answer (nothing is rescheduled). **Settings → Spaced repetition tuned to you** shows the
  status, with Tune now, Use the standard settings and an on/off switch. Forgotten after restoring
  a backup or deleting everything, then tuned again. See docs/07-spaced-repetition.md.
- How: a lean replay of every answer scores weights by log loss; Adam with finite-difference slopes,
  FSRS-5's limits, a pull towards the standard weights with little data. 0.5 s for 500 answers.
- `fsrs.js` reads its weights from `f.w`, so they can change while the page is open;
  `scheduler.useWeights`, `scheduler.scheduleWith`.
- **Polish** (from a walk through the whole site as a new player, laptop and phone):
  - The Stats page's table of decks no longer makes the page wider than a phone (it scrolls in its card).
  - "1 day studied", not "1 days"; time answering says "under 1 min" instead of "0 min" after a quick answer.
  - "Page not found" is a proper card with ways back (Your decks, today's daily challenge).
  - Keyboard hints on buttons ("Enter") are hidden on touch screens, like the other key hints.
  - The welcome tour says "Tap Study to start" (there are two green buttons on the Decks page).
  - The Edit page's place box hint no longer gets cut off on a phone.
- Tests: tuning (pretend learners, the lean replay against FSRS itself, enough answers, undo) in
  `web/tests/tests.js`; `test_spaced_repetition_tuned_to_you`, `test_small_wording_fixes`, and
  `test_phone_never_scrolls_sideways` now visits every page, in `tests/test_web.py`.

## 0.14.0 (2026-12-18) - past challenges

- **Past challenges** (`#/daily/past`, linked from the daily challenge's start and result screens):
  every daily challenge since #1, newest first, with its theme and level, and your score and
  squares for the ones you've played. Nothing is asked of iNaturalist to draw the list.
- **Play any past day** (`#/daily/12`): worked out from its date like today's, so it's the photos
  everyone got. One go each. Played late, it's marked so, and doesn't count towards the streak; a
  result from the day itself is never replaced. A day that hasn't come yet says so.
- The last 7 past challenges you played keep their photos and answers (`sn.dailyPast`), including
  yesterday's, which moves there at midnight; older ones show their saved score and squares.
- **A shared result links to its own day** (`#/daily/3` instead of `#/daily`), so a friend who
  opens it tomorrow still plays the same challenge.
- The Daily menu item stays highlighted on these pages.
- Code: `keyFor`, `archive`, `result`, `shareTextFor`, `saveState` in `static/daily.js`;
  `DailyPastView`, `savedResult` in `static/views/daily.js`; routes in `static/app.js`.
  Tests: "daily challenge: past challenges..." in `web/tests/tests.js`, `test_past_challenges` in
  `tests/test_share_and_daily.py`.

## 0.13.2 (2026-12-18) - lower daily request limits

- **Lower daily iNaturalist request limits per browser**, before sharing the site more widely:
  everything stops at **2,000** a day (was 9,000) and background work (warm-up, building decks)
  at **1,500** (was 7,000). iNaturalist's 10,000-a-day guidance is for the whole site, and every
  player's browser counts towards it. A normal day of studying needs a few hundred.
- **Fixed: a deck build that reached the limit now pauses and carries on the next day**, as its
  message always said. Before, a list build marked every remaining name "not found (error: ...)"
  and finished, and other builds were marked failed and never carried on. Now it keeps the species
  found so far, the deck page says "Finding species is paused for today", and the build carries on
  from where it got to when the page is next opened on a new day.
- Code: `DAILY_REQUEST_LIMIT`, `DAILY_BACKGROUND_LIMIT` in `static/local/config.js`; `e.budget` in
  `static/local/inat.js`, `static/local/decks.js`, `static/local/jobs.js`; `jobResultHtml` in
  `static/api.js`. Test: "daily request limit: a deck build pauses..." in `web/tests/tests.js`.

## 0.13.1 (2026-12-15) - range map shows the whole world

- The meet card's range map now shows **the whole world** (60°S to 75°N) instead of starting on the
  place the photo was taken, so the range is clear at a glance. The box has the world map's shape
  (`aspect-ratio: 1.9`) and the map fits the world into it (`fitBounds`, in-between zooms allowed).
- Only one iNaturalist tile (the whole world) is fetched ahead while you answer, instead of 4.
- The map credits wrap onto two lines on a laptop too, so they're never cut off; the photos give up
  about 15 px more for it. Still one screen, no scrolling.

## 0.13.0 (2026-12-15) - range map on the meet card

- **"Where it's been seen"**: step 1 of the meet card has a small map beside the description,
  showing iNaturalist's map squares for the species (research-grade, wild records; darker = more)
  over a pale OpenStreetMap. It opens on the place the question's photo was taken (zoom 2 on a
  laptop, 1 on a phone); drag or zoom to see more. Works for any species, anywhere, with no key.
- **Fast by design**: the map is drawn 0.1 s after the card, so it never holds up the photos or
  the button, and the 4 iNaturalist squares it opens on are fetched while you answer the question
  (base map tiles are not fetched ahead, as OpenStreetMap asks). No extra iNaturalist API request.
- Still one screen, no scrolling: the photos give up a little height (about 30 px on a laptop,
  40 px on a phone). Credits for both maps are written under it.
- Code: `quizRangeMap`, `quizPrefetchRange` in `static/views/quiz.js`; styles at the end of
  `static/style.css`. Test: `test_meet_card_range_map` in `tests/test_ui.py`.

## 0.12.0 (2026-12-15) - type your answer

- **New deck setting "How you answer"**: Multiple choice (default, as before) or **Type the name**.
  On New deck it's under More options; on any existing deck under Edit, and you can switch back and
  forth (progress is shared: it's the same deck). Shared deck links carry it (`ty=1`).
- **Typing**: type a common or scientific name and pick the species from the list that appears
  (iNaturalist's own name search, species only; arrow keys and Enter on a laptop). With "Scientific
  names only" on, only scientific names match and are shown. If iNaturalist can't be reached, species
  already saved on your computer are searched instead.
- **The ladder**: a wrong guess shows the ranks it shares with the right answer (kingdom, phylum,
  class, order, family, genus), each in its own colour, and says e.g. "is in the right family". You
  get 3 goes (`TYPED_GUESSES`), or press **Give up**. When it ends, the whole ladder is named, and the
  comparison shows the right answer beside your first wrong guess.
- **Scoring (spaced repetition)**: only the **first guess** counts, exactly like a multiple-choice pick.
  Right first time is rated Good (whatever the time: typing takes longer than clicking); a wrong
  first guess, or giving up, is Again, even if a later guess gets it ("Got it on guess 2!"). The later
  goes are for learning. A brand-new species' first question still doesn't count if you get it wrong.
- **Every wrong guess counts as a mix-up** (`app/mixups.py`, `IQ.util.wrongPicks`): the stats page,
  the "pairs you keep mixing up" tip, and the lookalikes chosen as wrong answers in multiple choice.
  The first wrong guess is the review's pick as before; later ones are saved in `reviews.more_picks`.
- Phones: the list of names opens upwards, so the keyboard doesn't cover it; the ladder only shows the
  ranks found so far and the next one; the box isn't focused automatically (no keyboard over the photo).
- Typed decks skip preparing wrong answers in the warm-up, and look up each species' family, genus etc.
  with the question instead (one shared, cached request).
- New addresses: `GET /api/search/species?q=&sci=`, `POST /api/questions/{id}/guess` (`taxon_id`, or
  none to give up). Database migration 15 (`decks.answer_mode`, `questions.guesses`,
  `reviews.more_picks`). Tests: `tests/test_typed_answers.py`.

## 0.11.0 (2026-12-05) - how you did today

- **When you've finished a deck for the day, the "All done for now" card says how the day went**:
  how many you answered and got right, the **new species** you met, which were **easy** (right every
  time and not slow) and which were **hard** (wrong at least once, or slow, with "wrong 2×" or "slow"
  next to each on a laptop).
- **Pairs you keep mixing up**: if you've mixed up two species at least twice in this deck (either way
  round, counting every day, `CONFUSED_PAIR_MIN`), the card shows both photos and suggests a field guide
  or species description to learn how to tell them apart, with links to both on iNaturalist. Pairs
  mixed up today come first; up to 2 on a laptop, 1 on a phone.
- Fits one screen on laptop and phone: up to 5 names a list on a laptop and 2 on a phone (then
  "+3 more"); a long name shortens with "…" on a phone.
- New address `GET /api/decks/{id}/today` (`app/stats.py` `today_summary`, `static/local/stats.js`
  `today`). The first guess at a brand-new species still doesn't count, so it isn't in the lists.
- The daily challenge is unchanged: its result screen already lists each answer.

## 0.10.8 (2026-12-05)

- The daily challenge uses the theme list from challenge #1 (today), not only from #2. Anyone who
  already played today keeps their result.

## 0.10.7 (2026-12-05) - more daily themes

- `tools/find_daily_themes.py` has a hand-picked list of classics (`EXTRA_THEMES`), always included if
  iNaturalist has enough photos: small cats, owls, hummingbirds, woodpeckers, kingfishers, penguins,
  parrots, Calidris sandpipers, leaf warblers, swallows, grebes, seals, whales and dolphins, weasels and
  otters, bats, sea turtles, chameleons, geckos, tree frogs, newts, bumble bees, hawk moths, silk moths,
  ladybirds, hoverflies, wasps, ants, jumping spiders, sea slugs, oaks, maples, palms, morels,
  brittlegills, milkcaps and webcaps. The automatic groups leave out anything that repeats them.
- More starting groups (flies, wasps, heathers, buttercups, grasses, oaks and beeches, carrots, mosses,
  snails, turtles, lizards and snakes), 26 more countries (United States, much of Europe, Africa, Asia
  and Latin America), and more country groups (bees, spiders, fungi, fishes, turtles, ladybirds).
- The same group is never chosen twice.

## 0.10.6 (2026-12-05)

- Country theme names read properly: "Birds of the United Kingdom", "Butterflies of the Netherlands" (`THE_PLACES`).

## 0.10.5 (2026-12-05) - fewer near-repeat daily themes

- `tools/find_daily_themes.py`: at most one pair of a broad group and a lookalike group inside it
  (like "Hawks" and "Buteos") per starting group (`MAX_NESTED`), so a cycle feels less repetitive.
- Turkey is now found (iNaturalist calls it Türkiye; `PLACE_ALIASES`).

## 0.10.4 (2026-12-05) - difficulty levels for the daily challenge

- **Every daily theme has a level: Easy, Medium, Hard or Expert**, shown next to it (Decks page box, start
  and result screens, the header while playing) and in the shared score ("Gulls of the world (hard): 8/10"),
  so players know what to expect. `tools/find_daily_themes.py` sets it from how alike the group's 10
  most-seen species are: 6+ genera and well known easy, 3 to 5 medium, 2 hard, 1 expert. It now also accepts
  broader groups (up to 8 genera, up to 80 species), so there are easy themes, and gives each level about a
  quarter of each starting group's themes.
- **Easy themes have gentler wrong answers**: 1 close relative and 2 others from the theme (medium: 2 and 1;
  hard and expert: the 3 closest).
- The levels take turns through each cycle in a shuffled order, so there's never a long run of one level.
- Theme names that already say where ("North American toads") no longer get "of the world".
- **Country themes**: either the group is broad or the place is, never both. Besides narrow groups from all
  over the world ("Hawks of the world"), the finder now makes broad groups in one country ("Birds of Sri
  Lanka", "Butterflies of Costa Rica"): native species only, photos from that country. Lists `PLACES` and
  `PLACE_GROUPS` at the top of the script; at most 2 per country.
- Worldwide groups can be broader: up to 300 species, and orders as well as families (owls). A lookalike
  group inside a broad one can now stay if their levels are far apart ("Hawks" easy, "Buzzards" expert).

## 0.10.3 (2026-12-05) - better daily challenge themes

Tuned `tools/find_daily_themes.py` after its first real run, which found some themes too obscure
("Sceloporine Lizards", "Leptodactylinae"), some inside others ("Hares and Jackrabbits" within "Hares and
Rabbits"), and as many frog themes as bird ones.

- **Best-known groups first**: candidates are ranked by how much they're observed (their 10 most-seen
  species added up, half for a group with no common name), and groups under 5,000 observations are left out.
- **Only groups with a common name** on iNaturalist (`REQUIRE_COMMON_NAME`), which leaves out tribes and
  subtribes only experts know by name ("Callophryidina", "Melanoplini").
- **No groups inside groups**: a group is skipped if most of its species (either way round) are in one
  already chosen.
- **Each starting group has its own limit** (`ROOTS`): birds 12, mammals 8, butterflies 8, fish 7, reptiles
  6, frogs 4, and so on down to 2 for niche groups.
- **Names in sentence case**: "Mallards, pintails and allies of the world", keeping capitals for places
  ("Old World fruit bats") and genus names ("Setophaga warblers").

## 0.10.2 (2026-12-05) - worldwide daily challenge themes, found automatically

- **The daily challenge now uses worldwide groups of similar-looking species** (like small cats or
  swallowtails) instead of the gallery decks. They're listed in `static/daily-themes.json`, which is made by
  a new script, `tools/find_daily_themes.py`: it searches iNaturalist for genera, tribes, subfamilies and
  families that have 10 to 40 well-photographed species, whose 10 most-seen species come from at most 4
  genera (so they look alike), skipping near-repeats. Run it on your own computer, look the list over, and
  commit it. Challenge #1 (5 December) is unchanged, and the gallery decks are still used while the list has
  fewer than 7 themes.
- The daily challenge looks up each species' relatives when iNaturalist's answer leaves them out, so the
  wrong answers are always the closest relatives.
- Tests: `tests/test_daily_themes.py`, a worldwide theme in `tests/test_share_and_daily.py`, and a
  JavaScript test. Guide: [docs/15-sharing-and-daily.md](docs/15-sharing-and-daily.md#choosing-the-themes).

## 0.10.1 (2026-12-05) - scientific names only, and practice goes round the whole deck

Both asked about on the iNaturalist forum.

- **Scientific names only** (deck setting, under **More options** on New deck and on **Edit**, off by
  default): the answers show just the scientific name; after answering, and on the meet card, the common
  name follows in brackets. Shared deck links carry it (`sci=1`). Database upgrade 14 adds
  `decks.scientific_names`. Local app and website.
- **Fixed: Keep practising showed the same 3 species over and over.** Practice took the few species due
  soonest, which were the (up to 3) species still being learned. Now a species being learned only comes
  first when it's really due; otherwise every studied species takes its turn, the one asked longest ago
  first. Local app and website.
- Tests: `tests/test_scientific_names.py`, `tests/test_practice_variety.py`, and two JavaScript tests.

## 0.10.0 (2026-12-05) - share a deck as a link, and a daily challenge

- **Share a deck as a link**: a **Share** button on each deck's page gives a link (Copy link, or
  Share… on phones). The whole deck is inside the link (name, species as packed iNaturalist ids, place
  and settings), so nothing is uploaded or stored anywhere. Opening it shows the deck, its species count
  and a few photos, and **Add to my decks** makes the player's own copy. Opening it again says "You
  already have it". Links made in the local app point at the website (`PUBLIC_SITE` in `static/api.js`).
- **Word filter for shared names** (`static/wordfilter.js`): the deck name is checked when the link is
  made and again when it's opened, and a rude name becomes "Shared deck". It catches look-alike letters,
  leetspeak, spaced, dotted and stretched letters, hidden characters, masked letters (`f*ck`) and web
  addresses, while letting nature names through (Great tit, booby, woodcock, bastard toadflax, oilseed
  rape, Sussex, Amanita vaginata...).
- **Daily challenge** (`#/daily`, **Daily** in the menu, and a box at the top of Decks): the same 10
  photos for everyone each day, from a theme picked from the gallery. Every browser works out the same set
  from the date alone, with no server. One go a day; it carries on after a reload; it doesn't touch your
  decks or spaced repetition. At the end, **Copy result** gives a Wordle-style score with coloured squares
  and the link, plus a "days in a row" count. Challenge #1 is 5 December 2026.
- New `GET /api/taxa?ids=` (local app and website) for the shared deck preview. The quiz's
  one-screen layout code is now shared with the daily challenge (`quizFit`, `quizPlaceMap`, `quizDrawMap`).
- About page and llms.txt mention both. README rewritten. New guide:
  [docs/15-sharing-and-daily.md](docs/15-sharing-and-daily.md).
- Tests: `tests/test_share_and_daily.py`, `tests/test_shared_api.py`, and new JavaScript tests in
  `web/tests/tests.js` (word filter, link packing, daily picks).

## 0.9.12 (2026-12-04) - getting found

- **Search engines and link previews**: a clearer page title and description, the site's one true
  address (canonical link), link-preview tags with a picture (`static/share.png`), so pasting the link
  into WhatsApp, Reddit, Bluesky and so on shows a card, and a note in Google's format giving the site's
  name ("Second Nature" instead of "github.io").
- **Readable text in the page**: a heading and two short paragraphs about the site, shown for a moment
  while the quiz loads, for search engines and anyone without JavaScript.
- **About page** (`web/about.html`, linked from the footer): what it is, how it works, who it's for,
  privacy and credits. No JavaScript needed.
- **Sitemap** (`web/sitemap.xml`) and **llms.txt** (`web/llms.txt`, a proposed summary file for AI
  models; few read it yet). The publish workflow copies them, and Google's verification file if you add
  one to `web/`. Local preview: `/play/about.html`.
- New guide: [docs/14-getting-found.md](docs/14-getting-found.md), with the steps for Google Search
  Console, Bing, the GitHub repo page and getting linked.
- Tests: `tests/test_getting_found.py`.

## 0.9.11 (2026-12-04) - more than one group in a deck

- **A deck can now be made from several groups**, e.g. geometrid and noctuid moths: on the New deck page,
  pick a group, then search and pick another (each has a × to take it out). Their species are ranked
  together by how often they're observed, so "30 species" means the 30 most seen across all of them. The
  deck is named after its groups ("Geometrid Moths and Owlet Moths") unless you type your own name. Works
  for place decks too ("Only these groups"). Local app and website; decks made before are unchanged.
- Tests: `tests/test_multi_group.py`.

## 0.9.10 (2026-12-04) - your wrong pick comes back too

- **After a mix-up, the species you wrongly picked comes back soon too**, if it's in the deck and you've
  already learned it: within 10 minutes (`PICK_BACK_SECONDS`), so you're checked on it with a real answer.
  Its score is left alone: get it right and it goes up as normal, get it wrong and it drops as normal. (A
  mix-up alone can't tell whether you don't know your pick or the right answer.) The result says "Your pick
  (…) comes back soon too". Species still being learned, or not met yet, are left alone. Local app and
  website. See docs/07-spaced-repetition.md.
- Tests: `tests/test_pick_back.py`.

## 0.9.9 (2026-12-04) - a right first answer counts

- **A right first answer to a new species now counts like any other answer**: you rate it as usual (the
  suggested rating is kept with Enter), it's in your stats, and it's scheduled as normal. The result says
  "New species! Meet it properly next", and after rating, its meet card opens. Note that FSRS takes a new
  species answered Good straight to a few days away (Hard: a few minutes), so choose Hard if it was a lucky
  guess.
- A wrong first answer still doesn't count against you, now worded "That was a new species, so this one
  doesn't count against you". No more talk of "guesses". The setting is now **Meet each new species after
  its first question**.
- Local app and website. Tests: a right first answer counts (API and website); the tests that need the
  "doesn't count" path now pick a wrong answer on purpose.

## 0.9.8 (2026-12-03) - screen sizes in visit counts

- Visit counts now include the **screen size** (width, height and pixel density, as GoatCounter's own script
  sends it), so GoatCounter can show how many visitors use phones, tablets or computers instead of
  "unknown". Settings → Privacy and the docs say so.

## 0.9.7 (2026-12-03) - starter deck starts with the Leopard

- New players' starter deck now starts with the **Leopard**. The Tiger's first iNaturalist photo, a new
  player's very first photo, was of a paw print in sand, which gives the wrong idea of the game. The Tiger
  is now fifth (after the Cheetah) and the Lion sixth. Only affects starter decks made from now on.

## 0.9.6 (2026-12-03) - anonymous visit counts

- **The website can count visits**, so you can see how much it's used, with GoatCounter (free for
  non-commercial sites, no cookies, nothing saved in the browser, can't follow anyone between visits). Each
  screen opened sends only its name, with deck numbers taken out (`/quiz`, `/new`...), and the referring site
  on the first screen. Off until the site's GoatCounter code is filled in (`static/local/visits.js`; steps in
  docs/12-website.md). Never counts on localhost, nor for browsers that send Do Not Track or Global Privacy
  Control. Website only: the local app has no counting.
- The footer now says "No accounts, no cookies, nothing that follows you around: just anonymous visit counts".
  **Settings → Privacy** lists GoatCounter once it's switched on. docs/13-compliance.md updated.
- Tests: `tests/test_visits.py`.

## 0.9.5 (2026-12-03) - guess first, then meet

- **A new species is now guessed first, then met.** Its first question looks like any other (marked "New
  species"); you take a guess, the result says "That was a new species" and doesn't count, and **Meet the …**
  (or Enter) opens its meet card (the species, then "often confused with"). It comes back a few minutes later
  for real. Guessing before being taught makes the lesson stick better even when the guess is wrong (the
  "pretesting effect"), and it's more of a game than being handed the answer first. Before, the meet card came
  first and the question straight after it was a warm-up. Local app and website; the stored data is the same.
- The setting is now called **Meet each new species after a first guess**. The welcome tour follows the new
  order.
- Tests: the meet card, Red List, one-screen, meet-once and welcome tour tests follow the new order (guess,
  then meet).

## 0.9.4 (2026-12-03) - starter deck starts with the Tiger

- New players' starter deck now starts with the **Tiger** instead of the Lion, whose main iNaturalist photo
  (the first photo a new player saw) showed it eating a carcass. The Lion is now sixth. Only affects starter
  decks made from now on.

## 0.9.3 (2026-12-03) - loading bar

- **A loading bar while a question is prepared**, instead of a line of grey text. It shows the real steps,
  "Finding a photo on iNaturalist…" then "Downloading the photo…", and eases along within each step so it
  always looks alive, but only reaches the end when the question is ready (it slows down rather than
  pretending to be done). It appears only if the wait lasts more than a moment, so quick questions don't
  flicker. After 6 seconds it says iNaturalist is taking longer than usual.
- **The starter deck's first photos are ready sooner.** A new player's first screen is the meet card for the
  first big cat, but only the question's photo was downloaded ahead of time, so the meet card's photos and
  lookalikes only started downloading when it opened. Now they're all fetched in the background while the
  player reads the welcome. If the deck is still finding its species when Study is tapped, the same bar says
  so ("Finding the species for this deck…") instead of grey text.
- The question now appears once its photo has downloaded (up to 10 seconds), so you no longer see a black box
  where the photo will be.
- Tests: `test_loading_bar_while_the_photo_downloads` holds the photo back and checks the bar moves, stays
  short of the end, and the question appears once the photo arrives.

## 0.9.2 (2026-12-03) - square photos, map back below on phones

- **Meet card, laptops: the species' photos are three equal squares in one row**, as big as the screen allows
  (instead of one wide photo and two thin strips). Phones keep one big photo and two small ones beside it.
- **Phones: the map is back below the answers**, full width (scroll down to see it). In the photo's corner it
  was too small or hidden, and you rarely need it to answer.
- Tests: the phone layout test checks the big map below the answers.

## 0.9.1 (2026-12-03) - meet card in two steps

- **Meeting a new species has two steps**, so the photos can be big on any screen (on laptops and phones the
  lookalikes were still squashed in 0.9.0). Step 1 is the species itself: photos, description, Red List status.
  Enter (or "Next: often confused with") shows step 2: this one beside the species it's most often confused
  with, filling the screen (a row of four on a laptop, two by two on a phone). Enter again starts the quiz.
  Nobody skips the comparison; a species with no lookalikes has just the first step. The welcome tour mentions
  the extra step. Lookalike photos at a small laptop size went from 216 x 140 to 276 x 260 pixels, and on a
  phone from 80 x 93 to 164 x 164.
- Tests: the meet card tests go through both steps; each step fits one screen at laptop and phone sizes, with
  lookalike photos at least 150 pixels tall.

## 0.9.0 (2026-12-03) - Red List status, bigger comparisons

- **IUCN Red List status.** Each species now shows its worldwide IUCN Red List status as a coloured badge
  (e.g. "EN Endangered") on the meet card and the answer. Species **threatened with extinction** (Vulnerable,
  Endangered, Critically Endangered) get a banner that can't be missed: "Threatened with extinction. Listed as
  Endangered on the IUCN Red List", linking to the assessment. They also get a badge in the deck's species list.
  Never shown on the question itself, where it could give the answer away. Only the worldwide assessment is used
  (national lists are left out). Comes from iNaturalist (`conservation_statuses`) with the rest of a species'
  details, so no extra requests; species saved by older versions are looked up again once (database migration
  13 in the local app; on the website, saved iNaturalist answers without the status are fetched again).
- **Compare after a mix-up, big.** After a wrong answer, the photo area shows this photo, the right answer and
  your pick side by side, as big as the photo (phones: the right answer and your pick). "Hide comparison" or C
  brings the question's photos back. The result panel is shorter, with the ratings and links on the right.
- **Meet card: bigger lookalikes.** On a laptop "Often confused with" fills the full height beside the photos,
  so the lookalike photos are tall instead of thin strips. Their credits take one line.
- **Fixed: on iPhones the quiz was wider than the screen**, so you had to scroll sideways to see the answers
  and the map. Safari counted the photo's full pixel width when sizing the page; the layout now always fits
  the screen, and long names, places and credits wrap or are cut short.
- Phones: the menu now says **Create** and **Updates** (instead of New and News, which looked too alike).
  The welcome tour names the right button on each screen size.
- Tests: new `tests/test_red_list.py` (API and browser), updated `tests/test_compare.py`, `test_phone_never_scrolls_sideways` (fails on 0.8.1's layout), and a live check
  (`pytest -m live`) that iNaturalist still gives the Red List status (Tiger: Endangered).

## 0.8.1 (2026-12-03) - everything on one screen

- **No scrolling to play.** The quiz photo is sized to the space left, so the photo, the place and date, and all the
  answers fit on one screen, on a laptop or a phone. Phones show the answers as a 2 x 2 grid of big buttons.
- **The result slides up from the bottom** (like a game's feedback bar): verdict, name, the side-by-side comparison,
  ratings and Next, always in view. On a laptop the photo shrinks to make room, so the coloured answers stay visible.
- **Phones: the map sits in the photo's corner** (tap to enlarge), and the place and date are written on the photo.
- **The meet card fits on one screen**: photos and description on the left, "Often confused with" on the right
  (stacked on phones, lookalikes in one row), and "Got it, quiz me" always in view.
- New deck: the Create button stays in view. Phones: shorter menu labels (New, News) so the tab bar fits on one line.
  The footer is hidden while you play.
- Tests: the quiz, result and meet card fit without scrolling at laptop (1366 x 650) and phone (390 x 844) sizes.

## 0.8.0 (2026-12-02) - ready-made deck gallery

- **Gallery**: about 30 ready-made decks, to show you can learn any group of species, anywhere in the world:
  animals, plants and fungi, from Britain to Kenya, Costa Rica, Japan, Australia and New Zealand, plus whole
  groups worldwide (penguins, owls, sea slugs, ferns). Filter by Animals, Plants or Fungi. One tap adds one;
  it's built like any group deck. Linked from the menu, Your decks and New deck. List in `static/gallery.json`.
  See [09 Decks](docs/09-decks.md#ready-made-decks-gallery). Local app and website.
- Tests: new `tests/test_gallery.py` (file checks and browser), and a live check (`pytest -m live`) that every
  gallery deck's group and place can be found on iNaturalist.

## 0.7.0 (2026-12-02) - compare after a mix-up

- **Compare after a mix-up**: after a wrong answer, typical photos of the right answer and your pick appear side by
  side in the answer panel, with links to iNaturalist and photo credits. Instant: each choice comes with its photo
  and the page downloads them with the question, before you answer. See
  [06 Wrong answers](docs/06-distractors.md#compare-after-a-mix-up). Local app and website.
- Tests: new `tests/test_compare.py` (API and browser), and the website's question test checks the photos.

## 0.6.5 (2026-12-02) - tested sooner, meet each species once

- **Tested sooner**: a new deck no longer shows you a block of 20 new species with the answers before testing
  you. Once 3 new species are met but not yet learned (`MAX_NEW_IN_PROGRESS`), you're quizzed on those before
  meeting another. Local app and website.

- Fixed: a new species' meet card could come up twice in a row. Two questions were being prepared ahead at the
  same moment and both picked the same new species. They're now prepared one at a time.
- Tests: `tests/test_meet_once.py` (browser) and one more in `tests/test_meet_species.py`.

## 0.6.4 (2026-12-02) - a group by default

- The New deck page starts on **A group (taxon)** instead of A species list, and lists it first. The tours
  mention groups first too.

## 0.6.3 (2026-12-02) - common species first

- **Leave out rare visitors** (0.6.2) is gone. Tried on UK birds, it couldn't tell vagrants from scarce natives
  (it dropped Scottish Crossbill, Capercaillie and Honey-buzzard along with Red-eyed Vireo), and it needs to work
  for every group and place. Leave out introduced species stays.
- New decks now introduce **common species first**, so new players aren't thrown rarities straight away. For
  group and place decks "common" now means most seen *in that place* (the order they were added), not worldwide.
  Existing decks keep their setting.
- The New deck page is centred on wide screens, like the meet card.
- **Typical photos, properly this time**: each species' photos were still *fetched* most-favourited first
  (`order_by=votes`), so even with Which photos set to Any, the photos to choose from were mostly favourites,
  such as a leucistic Moorhen. Photos are now fetched in iNaturalist's normal order (newest first), and the
  photos saved before are retired once (kept for old questions, never shown again), so fresh ones are fetched
  as you go. Database upgrade (local app): migration 12 (`observations.retired`). "Mixed" and "Best first"
  still prefer favourites, among those photos.

## 0.6.2 (2026-12-02) - leave out introduced species and rare visitors

- Group and place decks have two new settings under **More options**, both on by default:
  **Leave out introduced species** (iNaturalist's `introduced=false`, using its place checklists) and
  **Leave out rare visitors** (place decks: species with under 0.005% of the deck's records there, so the cut-off
  scales with the size of the place; never fewer than 10 species are kept). The deck page lists the rare visitors
  left out. Lists you type in are never filtered. See [09 Decks](docs/09-decks.md#introduced-species-and-rare-visitors).
- Tests: new `tests/test_native_filter.py`, two new website tests, and a live check (`pytest -m live`) that
  Rose-ringed Parakeets (introduced in the UK) are left out.

## 0.6.1 (2026-12-02) - warm-up after meeting a species, typical photos

- Straight after the meet card you'd always get the species right, so that answer is now a **warm-up**: it says
  "doesn't count yet" with a **Next** button instead of ratings, FSRS is left alone, and it isn't saved as an
  answer (so it's not in stats or accuracy). The species comes back about 3 minutes later for its first real
  review, which counts as normal. It still uses up one of the day's new species. Local app and website.
  Database upgrade (local app): migration 10 (`cards.met_at`, `questions.introduced`, `questions.chosen_taxon_id`).
- The welcome tour explains the warm-up.
- **Typical photos, not favourites**: favourited observations are often unusual individuals (a white sparrow,
  a melanistic adder). The meet card now shows the species' main photo plus a fixed shuffle of ordinary
  observations, skipping the 3 most-favourited when there are 8 or more. The **Which photos** default for new
  decks is now **Any** (favourites make no difference), and decks still on the old default (Mixed) move to Any
  once. Database upgrade (local app): migration 11. Website: a one-off update when the page loads.
- The meet card is centred on wide screens (it was sitting in the question's left column).
- Tests: one more in `tests/test_meet_species.py` and `tests/test_photo_choice.py`; tests of the spaced repetition maths use decks without meet cards.

## 0.6.0 (2026-12-02) - meet new species first

- **Meet a new species**: before a species' first question, a card shows it: up to 3 photos (not the question's
  photo), a short description from the start of its Wikipedia article (when it has one), a link to its
  iNaturalist page, and **Often confused with**: up to 3 species people on iNaturalist most often mix it up with,
  side by side with it, each with a photo and credit. **Got it, quiz me** (or Enter) shows the question; on phones
  the button stays in reach as you scroll. See [09 Decks](docs/09-decks.md#meeting-new-species).
- Fast: the card comes with the question, which is prepared ahead as before; its photos are downloaded with the
  question's, and the warm-up prepares the cards (and downloads their photos) for the next new species.
- Deck setting **Meet each new species before it's quizzed** (on by default), under More options and Edit.
  Database upgrade: migration 9 (`decks.introduce_new`, `taxa.summary`, `taxa.photo_attribution`,
  `taxa.photo_license`).
- The welcome tour has a step for the meet card.
- The "Keep practising" note now says practice doesn't change when species come back (since 0.5.4).
- New **[ideas list](docs/ideas.md)**, kept up to date as features ship. The "Open" ideas moved there from
  requested-changes.md and the roadmap.
- Tests: `tests/test_meet_species.py` (4 tests) and one more browser test; browser tests carry on past meet cards.

## 0.5.5 (2026-12-02) - a simpler New deck page

- **More options**: the New deck page now shows just the name, where the species come from, the species (or group
  or place), and an optional focus place. New species per day, choices per question, which photos, new species
  order, wrong answers from and hiding dead organisms are under a **More options** section, closed at first, with
  a short summary next to it (e.g. "20 new a day · 4 choices", plus anything you've changed). All of them can
  still be changed later under **Edit**. The New deck tour's "Fine-tune it" step points at it.
- New decks now have **4 choices per question** by default (was 5). Existing decks keep theirs.
- Tests: updated for 4 choices; the New deck browser test checks More options starts closed and its summary.

## 0.5.4 (2026-12-01) - phones closing the tab, tiny decks, practice

A tester on Android got a starter deck with only the lion in it, so it kept showing lions, and
"next review in 2259 days". Three causes, all fixed, plus similar ones found while checking:

- **Deck builds carry on.** Phones often close a tab in the background; the starter deck's build stopped after
  2 of 12 names and only said "You can add the rest from Edit". Now, next time the site (or local app) opens,
  each deck's unfinished build carries on from where it got to (builds from more than a week ago are left alone).
- **No studying a deck that's still finding its species with fewer than 4 in.** The quiz says "Finding the
  species for this deck (N so far)" and starts as soon as there are a few. A deck that's finished building is
  never held back, even if it's small.
- **Practice no longer pushes species years away.** Answering a species right before it's due (e.g. "Keep
  practising" on a tiny deck) used to count as a review each time, and same-day reviews multiply the interval:
  six Easys in a row gave over 2000 days. Now a right answer to a species that isn't due is just practice and
  leaves its schedule alone (wrong answers still count). On the website, intervals already inflated this way are
  put right once, by re-running each species' answers with the new rule.
- Similar fixes: a dropped connection while finding species (a phone waking up) is retried twice before a name
  is reported as not found; the starter deck is only marked as made once it really has been (a tab closed at
  the wrong moment could mean a new player never got one).
- Website publishing: re-running a failed "Publish website" run now works (each attempt's package gets its own
  name), and `actions/checkout` is updated to v5.
- Tests: `tests/test_tiny_decks.py` (5 tests) and two more browser tests (interrupted build carries on, inflated
  intervals put right).

## 0.5.3 (2026-12-01) - a more exciting starter deck

- The starter deck is now **"Starter: big cats of the world"**: lion, tiger, leopard, jaguar, snow leopard,
  cheetah, puma, clouded leopard, Eurasian lynx, caracal, serval and ocelot. Wrong answers still come only from
  these twelve. Players who already have the old starter deck keep it.

## 0.5.2 (2026-12-01) - tour photo step back, test fix

- The welcome tour's photo step is back (without the zoom tip): it highlights the photo and explains it's a real
  observation shared on iNaturalist, before asking what it is.
- Fix: `test_rate_limiter_spaces_calls` could fail on Windows, whose clock only ticks about every 16 ms, so a
  0.4 s wait could measure a hair under 0.39 s. It now allows a little slack. (The app itself was fine.)

## 0.5.1 (2026-12-01) - the first photo is ready sooner

- The starter deck's first question is now prepared in the background as soon as the website opens, so its
  photo is usually ready by the time a new player taps the green button. The starter deck (only twelve species)
  is also built and warmed up at normal speed instead of background speed, and starts with the first species
  in the list.
- The welcome tour no longer has the "A real wildlife photo" step (tap to zoom): it goes straight from starting
  the deck to picking an answer.
- Tapping **New deck** while the welcome tour points it out now starts the New deck tour (before, the welcome tour
  was still "open", so the New deck tour never started). "Make your own decks" is now the welcome tour's last step.
- On phones the tour's text box is a compact bar at the bottom of the screen (above the menu), or at the top when
  that would cover the highlighted thing, so it no longer hides the photo or the buttons you need to tap.
- Tests: the starter deck test checks the first question is prepared before the player taps anything; two new
  browser tests (New deck tour after tapping New deck in the welcome tour, tour bubble out of the way on a phone).

## 0.5.0 (2026-12-01) - a starter deck, guided tours, and phone-friendly

- **Starter deck**: a first-time player now gets a small, easy deck straight away ("Starter: familiar wildlife",
  twelve well-known species such as a red fox, a ladybird and a fly agaric, with wrong answers only from those
  twelve), instead of an empty page. It's made once per browser; delete it whenever you like.
- **Guided welcome tour**: instead of a page of text, the tour now walks new players through their first question
  step by step, highlighting each part of the screen (the photo, the choices, how well you knew it, the queue,
  making decks, keeping progress) and waiting for them to do each step. **Skip tour** is on every step, and the tour
  carries on where it was after a reload.
- **New deck tour**: the first time a player opens **New deck**, a second short tour explains each part of the
  form (name, where the species come from, place, settings, create). Also skippable.
- Both tours can be replayed from **Settings → Getting started** (and the welcome tour from the **?** help).
- **Phones and tablets**: on narrow screens the answer choices now come straight after the photo (map last), with
  bigger buttons; the page scrolls to the result after answering and back to the photo for the next question; the
  menu becomes a bar at the bottom of the screen; keyboard hints are hidden on touch screens.
- **"N in a row!"** shows after three or more correct answers in a row.
- The website can be **added to the home screen** (app icon and name).
- The deck list updates by itself while a deck is still getting its species.
- Tests: four new browser tests (starter deck and guided tour, skipping and reloading, New deck tour, phone layout).

## 0.4.9 (2026-11-27) - gentler on iNaturalist

- Fix: big decks could make iNaturalist answer "429 Too Many Requests", which showed as "Could not reach
  iNaturalist". The warm-up used to prepare photos and look-alikes for every species in a deck (around 4 requests
  each, so thousands for a 970-species deck). Now:
  - the warm-up prepares only the next 30 species, in the order you'll study them (the rest are prepared as you
    get to them, and again each time you study);
  - background requests go at half speed (one every 2 seconds), so the quiz always has room;
  - on "too many requests", every request from the browser waits (15 s, then 30 s, 60 s... up to 5 minutes), and
    the warm-up stops until next time; the message now says iNaturalist wants fewer requests;
  - new species with the same priority come in a fixed shuffled order (instead of a fresh shuffle each time), so
    the warm-up prepares the ones the quiz will actually pick.
  Local app: the same warm-up limit, and longer waits after "too many requests".
- Tests: two more browser tests and one more in `tests/test_new_order.py`.

## 0.4.8 (2026-11-27) - species with no usable photos are taken out

- Species with no research-grade photos on iNaturalist that can be shown (often very rare species, and on the
  website ones with no openly licensed photos) used to stop the quiz with an error, especially with **Rare species
  first**. Now they're taken out of the deck, by the warm-up or as soon as the quiz meets one, and the next species
  is shown instead. The deck page lists them ("N species taken out"), with links to iNaturalist. Network trouble
  never takes species out. Local app and website. Database upgrade: migration 8 (`decks.no_photos`).
- Tests: `tests/test_no_photos.py` (4 tests) and one more browser test.

## 0.4.7 (2026-11-27) - new decks no longer wait

- Fix: a new deck's species could take minutes to appear (or seem not to arrive at all) when another deck was
  still getting its photos and look-alikes ready, because background jobs ran strictly one after another.
  Now building a deck always goes first, and a running warm-up pauses between species to let it, then carries on.
  Local app and website.
- Tests: `tests/test_job_priority.py` and one more browser test.

## 0.4.6 (2026-11-27) - order of new species, What's new page

- **New species order** deck setting (New deck and Edit pages): **Mixed up** (default, as before), **In the order
  added**, **Common first**, **Rare first** (by observations on iNaturalist), **Relatives of the ones you find hardest**,
  **Relatives of the ones you know best** (by FSRS difficulty, genus > family > order), **One group at a time** and
  **Variety first**. Species saved earlier get their observation count looked up (30 per request) when you choose
  common or rare. Works in the local app and the website. Database upgrade: migration 7 (`decks.new_order`,
  `taxa.obs_count`). Website: saved iNaturalist results are cleared once (storage version 3) to pick up the counts.
- **What's new** page (`#/updates`, `static/updates.js`) with a dot on the menu link until you've seen the latest
  changes. New players who see the welcome tour don't get the dot.
- Tests: `tests/test_new_order.py` (6 tests), one more JS test and two more browser tests.

## 0.4.5 (2026-11-27) - choose where wrong answers come from

- **Wrong answers from** deck setting (New deck and Edit pages): **Lookalikes from anywhere** (default, as before),
  **Mostly this deck** (deck species first, outside lookalikes only if the deck runs short) or **Only this deck**
  (small decks show fewer choices). Deck species are still ranked by how alike they are. Warm-up only looks up what
  the setting needs. Works in the local app and the website. Database upgrade: migration 6 (`decks.answer_source`).
- Tests: `tests/test_answer_source.py` (7 tests) and one more browser test.

## 0.4.4 (2026-11-27) - welcome tour

- **Welcome tour** for new players: six short steps (making a deck, answering, ratings and spaced repetition,
  due and new, where progress is saved). It opens by itself on the Decks page when there are no decks yet,
  and can be skipped at any point (**Skip tutorial**, Esc, or clicking outside it). Once finished or skipped it
  isn't shown again in that browser. Open it again from **New here? Take the quick tour** on an empty Decks page,
  **Show the tour** in the **?** help, or **Settings → Getting started** (website). Works in the local app and the website.
- New file `static/tutorial.js`; styles in `static/style.css`.
- Tests: three more browser tests (tour shown, skipped, reopened; not shown to players with decks; local app).

## 0.4.3 (2026-11-27) - lighter website storage

Website only (the local app is unchanged). Saves much less in the browser, and keeps all progress.
- Saved iNaturalist answers keep only the fields the app uses (not identifications, comments, profiles and so on),
  so each one is a small fraction of its old size. Search-as-you-type answers aren't saved at all.
- Saved answers are deleted after 14 days (was 60), and only the newest 1,500 are kept. The old, larger saved
  answers are deleted once when the new version first opens (storage version 2).
- Photo lists: 12 observations per species (was 20) and at most 4 photos each; fewer fields per observation.
- Tidied when the page opens: prepared questions older than 2 days, finished background jobs, photo lists for
  species no longer in a deck, and extra copies on old answers. Every deck, species card and answer is kept, so
  progress, statistics and backups are unchanged.
- Settings: new **Free up space (keeps your progress)** button, and a short note on what is saved.
- Publish workflow comment updated (it runs on `main` or `master`).
- Tests: four more browser tests (slim saved answers, trimming, tidying keeps progress, free up space).

## 0.4.2 (2026-11-27) - favour well-liked photos

- **Which photos** deck setting (New deck and Edit pages): **Mixed** (default, favourited photos likelier first),
  **Best first** (most favourites first) or **Any**. Photos are fetched most-favourited first (`order_by=votes`,
  with a fallback if iNaturalist ever refuses it). Least-seen photos still always come first, so every photo comes round.
  Works in the local app and the website. Database upgrade: migration 5 (`decks.photo_choice`, `observations.faves`).
- Tests: `tests/test_photo_choice.py` (7 tests) and one more browser test; live checks confirm the favourites order.

## 0.4.1 (2026-11-27) - hide dead organisms

- **Hide photos of dead organisms**: new deck setting (on by default, New deck and Edit pages) that skips
  observations iNaturalist users annotated "Alive or Dead: Dead". Works in the local app and the website.
  Photos saved by earlier versions are checked once. Database upgrade: migration 4 (`decks.hide_dead`,
  `observations.dead`); nothing to delete.
- `python run.py` explains in plain words when the app is already running, instead of "[Errno 10048]".
- Website: asks the browser to keep saved progress permanently, and Settings says whether it agreed.
- Tests: `tests/test_dead.py` (6 tests) and one more browser test; live checks confirm iNaturalist sends annotations.

## 0.4.0 (2026-11-27) - website version

- **New name: Second Nature** ("learn to identify species until it's second nature"), replacing "iNat Quiz" so the
  name doesn't use iNaturalist's trademark. Saved progress, backups and the project folder name are unchanged.
- **Runs as a website**: `web/index.html` + `static/` work on any static web host with no Python server.
  The backend is translated to JavaScript in `static/local/` (same rules as `app/`); the screens are shared
  and `static/api.js` sends their requests to `static/local/router.js` in the website version.
- **Each player's browser talks to iNaturalist directly**: 1 request per second per browser, quiz first,
  IndexedDB cache with the same freshness times, one request for duplicate lookups, old copy when offline.
- **Photos straight from iNaturalist** (not copied). The website shows open-licence photos only (`photo_license`
  filter plus a check per photo).
- **Compliance** (docs/13-compliance.md): photographer and licence shown under every photo and in the zoom viewer
  (both versions); daily request budget per browser (background pauses at 7,000, all at 9,000); OpenStreetMap tiles
  from the exact address with a linked credit; "not endorsed by iNaturalist" and a privacy section listing the
  services the browser connects to (no accounts, cookies or tracking).
- **Progress kept in the browser**, with **Settings**: download a backup, restore it (also to move between
  computers), privacy, requests today, storage used, delete everything.
- **Try it locally** at `http://127.0.0.1:8000/play/`; **publish on GitHub Pages** with
  `.github/workflows/pages.yml` (see docs/12-website.md).
- **Tests**: `web/tests.html` runs 22 JavaScript tests in any browser (also `?live` for 4 real-iNaturalist
  checks); `tests/test_web.py` runs them and a click-through automatically when Playwright is available.
  Version numbers are checked to match everywhere.

## 0.3.1 (2026-11-27) - speed-ups

- **Batched lookups**: taxonomy for 30 species per request (`taxa.ensure_details_many`), photos for
  10 species per request (`quiz.fill_pools_batched`). Species with too few photos in a batch are
  fetched on their own. A new species now needs about 1-2 requests instead of 4-6.
- **Fewer fallback lookups**: "same family / same order" requests are skipped when there are already
  a couple more good look-alikes than needed.
- **Medium photos first**: the quiz shows the medium photo (about 3x smaller) immediately, swaps in the
  large one once loaded; the zoom viewer starts from large and loads the original when zoomed in.
  The warm-up downloads medium photos.
- **First question sooner**: when building a deck from a list, the first species found is added
  straight away. Simulated at iNat's real speed: first question 21 s → 7 s.
- **Live checks**: `pytest -m live` runs a few tests against the real iNaturalist (skipped normally).
- Background jobs always find their handlers (fixes a warm-up that could fail as "Unknown job kind").
- Browser tests are skipped (not errors) when Playwright is blocked, e.g. by a work laptop's
  Application Control policy. Playwright moved out of `requirements-dev.txt` into optional `requirements-ui.txt`.
- Hide the harmless httpx/Starlette deprecation warning (`pytest.ini`).

## 0.3.0 (2026-11-27) - speed, big decks, editing, stats, zoom, polish

- **Faster**: 2 questions are prepared ahead (with photos downloaded) while you answer; each deck is
  warmed up in the background (taxonomy, photo pool, look-alikes, first photos); "nearby" lookups are
  shared within 1° grid cells; quiz requests jump ahead of background ones in the 1 req/s queue.
- **Offline photo cache** in `data/images/` via `/api/img`, trimmed to 1.5 GB (least recently used first).
- **Big species lists**: decks are built in the background with a progress bar; upload .txt/.csv; taxon
  ids looked up 30 at a time; known species need no lookup; up to 5,000 species; report of names not
  found, best-guess matches and non-species. Deck page has search, sort and paging.
- **Edit deck page**: rename, description, focus place (set/clear), new per day, choices, add by search
  / paste / file, multi-select remove, delete.
- **Stats page** (all decks or one): totals, streak, progress states, answers per day, upcoming reviews,
  species you struggle with, pairs you mix up, strongest species, per-deck table.
- **Photo zoom**: click the photo or press Z; wheel/pinch zoom, drag, double-click, full-resolution photo.
- **Polish (step 8)**: `?` keyboard shortcuts help, arrow keys switch photos, `G D` / `G S` navigation,
  licence name + link for every photo, your past mix-ups are used as wrong-answer options.
- Database upgrade 3 (`jobs` table, extra indexes). Browser tests with Playwright (optional).

## 0.2.0 (2026-11-27) - spaced repetition

- FSRS-5 scheduler (`app/fsrs.py`): stability, difficulty and intervals per species, 90% target retention.
- Queue like Anki: due cards first, mixed with new species up to a daily limit per deck (default 20),
  learning steps of 1 and 5 minutes, relearning after 10 minutes.
- After each answer: Again / Hard / Good / Easy buttons showing the next interval. A rating is suggested
  from correctness and answer speed; wrong answers are always Again.
- "All done for now" screen with time of next review, plus a Keep practising mode.
- Due / new counts on the decks page, deck page and quiz header. Deck settings (name, new per day, choices).
- Database upgrades itself on start (keeps existing decks); answers from 0.1 are kept, those cards start as new.
- New endpoints: `POST /api/questions/{id}/rate`, `PATCH /api/decks/{id}`, `?practice=true` on `/next`.

## 0.1.0 (2026-11-27) - first local version

- Project setup: FastAPI backend, SQLite database, plain HTML/JS frontend, `python run.py` to start.
- iNaturalist API client with SQLite response cache and 1 request/second rate limit.
- Decks from a species list, a taxon, or common species in a place; optional place focus.
- Hard distractors: iNat similar species, same genus, related deck members, same family nearby.
- Quiz screen: up to 4 photos, map, date, 4-6 choices, keyboard shortcuts, reveal with links and attribution.
- Data model ready for FSRS spaced repetition (step 6) and stats (step 7).
- Offline test suite with a fake iNaturalist client.
