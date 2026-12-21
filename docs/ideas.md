# Ideas

The list of ideas for Second Nature, kept up to date as we go: ticked when they ship
(with the version), removed when they no longer make sense. Finished work is logged in
[requested-changes.md](requested-changes.md) and the [CHANGELOG](../CHANGELOG.md).

## Now, one at a time

- [ ] **Featured community decks**: players send in decks they've shared as links, and the best go
  in the gallery, picked by hand (so there's nothing to moderate).

## Later

- [ ] **Daily challenge extras**: a "hard mode" day each week.
- [ ] **Gentle daily goal**: e.g. "10 minutes a day", shown with your streak.
- [ ] **Bird sounds**: "Which bird is singing?" using iNaturalist sound recordings.
- [ ] **In season now** new-species order: species most often seen at this time of year
  (one extra iNaturalist request per species for its monthly pattern).
- [ ] **Near me** new-species order: species most seen near you (needs location permission).
- [ ] **Works offline**: keep the website working with patchy signal, using photos it has
  already loaded.
- [ ] **Rare visitors from checklists**: if iNaturalist ever lets searches filter by a
  checklist's "occurrence" (e.g. vagrant), use that instead of the record-count rule.
- [ ] **Harder modes**: hide the place name until the answer.
- [ ] **Own domain name**: easier to remember and share; best done early if at all, since the address
  changes (GitHub Pages supports it).
- [ ] **Sign-in so progress follows you between devices** (needs a small server; for now,
  Settings → Back up / Restore).

## Before sharing more widely

- [ ] **Tell Google and Bing about the site**: Search Console verification, sitemap, Bing import,
  GitHub repo "About" box ([14 Getting found](14-getting-found.md), steps 1 to 4; only you can do these).
- [ ] **Ask for links**: iNatGuessr's maker, identifi.life, ID course tutors, natural history
  societies ([14 Getting found](14-getting-found.md), step 5).

- [x] Lower the daily iNaturalist request limits per browser (0.13.2: 2,000 a day, background 1,500)
- [ ] Email iNaturalist (help@inaturalist.org) to tell them about the site (only you can do this).
- [ ] Update the remaining GitHub Actions in the publish workflow off Node.js 20 (the
  warning on each run).

## Done

- [x] Phone-friendly layout, bottom menu, add to home screen (0.5.0)
- [x] Starter deck and guided tours (0.5.0, big cats in 0.5.3)
- [x] Re-running a failed publish works (0.5.4)
- [x] More options on the New deck page, 4 choices by default (0.5.5)
- [x] Meet new species first: photos, Wikipedia description, iNaturalist link, lookalikes side by side (0.6.0); the answer straight after it is a warm-up that doesn't count, and it shows a typical mix of photos (0.6.1)
- [x] Leave out introduced species from group and place decks (0.6.2); new decks start with common species (0.6.3)
- [x] Compare after a mix-up: the right answer and your pick side by side, instantly (0.7.0)
- [x] Ready-made deck gallery: about 30 decks, animals, plants and fungi, all over the world (0.8.0)
- [x] Everything on one screen while playing: result panel at the bottom, map in the photo on phones (0.8.1; back below the answers in 0.9.2)
- [x] IUCN Red List status, with a clear warning for species threatened with extinction (0.9.0)
- [x] Bigger comparisons: after a mix-up the comparison fills the photo area (0.9.0); meet card in two steps, the species then its lookalikes (0.9.1), square photos (0.9.2)
- [x] Loading bar while the next question and its photo are fetched, honest steps (0.9.3)
- [x] Guess first, then meet a new species (0.9.5)
- [x] Anonymous visit counts on the website, with GoatCounter (0.9.6); on the About and
  Tell them apart pages too (0.16.1)
- [x] A right first answer to a new species counts as normal (0.9.9)
- [x] After a mix-up, your wrong pick comes back soon too, score unchanged (0.9.10)
- [x] Decks from more than one group, e.g. two moth families (0.9.11)
- [x] Getting found: title, description, link previews, About page, sitemap, llms.txt (0.9.12). Your steps: [14 Getting found](14-getting-found.md)
- [x] Share a deck as a link, with a strong word filter on its name; daily challenge with a shareable score (0.10.0)
- [x] Scientific names only (deck setting); Keep practising goes round the whole deck (0.10.1)
- [x] Daily challenge themes: worldwide groups, found by a script (0.10.2), with Easy to Expert levels and country themes like "Birds of Sri Lanka" (0.10.4)
- [x] How you did today (0.11.0)
- [x] Type your answer (deck setting): pick from a list of names as you type; a wrong guess shows the ranks you got right, 3 goes, only the first counts (0.12.0)
- [x] A small range map ("where it's been seen") on the meet card, drawn without holding the card up (0.13.0)
- [x] Lower daily iNaturalist request limits per browser; a deck build stopped by the limit carries on the next day (0.13.2)
- [x] Past challenges: play any daily challenge since #1, outside the streak; shared results link to their own day (0.14.0)
- [x] Spaced repetition tuned to you: FSRS weights fitted to your own answers (0.15.0)
- [x] Pick the photo (deck setting): the question names a species and you pick its photo from its lookalikes' (0.17.0)
