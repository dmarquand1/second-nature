# Ideas

The list of ideas for Second Nature, kept up to date as we go: ticked when they ship
(with the version), removed when they no longer make sense. Finished work is logged in
[requested-changes.md](requested-changes.md) and the [CHANGELOG](../CHANGELOG.md).

## Now, one at a time

- [ ] **Compare after a mix-up**: after a wrong answer, show your pick next to the right
  answer. Must be instant (photos prepared with the question, no waiting).
- [ ] **Ready-made deck gallery**: one-tap decks, from garden birds to things on the other
  side of the world, to show off that you can learn any group of species, anywhere.
- [ ] **Share a deck as a link**: the link carries the deck (name, species, settings);
  opening it shows the deck and an "Add to my decks" button.

## Later

- [ ] **End-of-session summary**: "8 answered, 2 new species learned, 3-day streak", with a
  gentle daily goal.
- [ ] **Bird sounds**: "Which bird is singing?" using iNaturalist sound recordings.
- [ ] **In season now** new-species order: species most often seen at this time of year
  (one extra iNaturalist request per species for its monthly pattern).
- [ ] **Near me** new-species order: species most seen near you (needs location permission).
- [ ] **Works offline**: keep the website working with patchy signal, using photos it has
  already loaded.
- [ ] **Rare visitors from checklists**: if iNaturalist ever lets searches filter by a
  checklist's "occurrence" (e.g. vagrant), use that instead of the record-count rule.
- [ ] **Harder modes**: hide the place name until the answer, typed answers.
- [ ] **Tune FSRS to you**: optimise the spaced repetition settings from your own answers.
- [ ] **Sign-in so progress follows you between devices** (needs a small server; for now,
  Settings → Back up / Restore).

## Before sharing more widely

- [ ] Lower the daily iNaturalist request limits per browser, and email iNaturalist
  (help@inaturalist.org) to tell them about the site.
- [ ] Update the remaining GitHub Actions in the publish workflow off Node.js 20 (the
  warning on each run).

## Done

- [x] Phone-friendly layout, bottom menu, add to home screen (0.5.0)
- [x] Starter deck and guided tours (0.5.0, big cats in 0.5.3)
- [x] Re-running a failed publish works (0.5.4)
- [x] More options on the New deck page, 4 choices by default (0.5.5)
- [x] Meet new species first: photos, Wikipedia description, iNaturalist link, lookalikes side by side (0.6.0); the answer straight after it is a warm-up that doesn't count, and it shows a typical mix of photos (0.6.1)
- [x] Leave out introduced species from group and place decks (0.6.2); new decks start with common species (0.6.3)
