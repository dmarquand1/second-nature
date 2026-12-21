# Requested changes

Wish list. Each item moves to the CHANGELOG when it ships.
Status: **Planned** (agreed, not started), **In progress**, **Done (version)**.

## Shipped in v0.3

### 1. Faster loading between questions
*Requested 2026-11-27.* Status: **Done (0.3.0)**.

Why it's slow now: the next question is only prepared after you answer; the
first question for each species needs about 5-6 iNaturalist calls at 1 per
second; the "related species found nearby" lookup depends on each photo's
exact location, so it repeats almost every question; photos only download
once shown.

Plan:
- Keep 2-3 questions ready ahead while you look at the current one, and
  download their photos in the background.
- When a deck is opened, fetch photos and look-alikes for all its species in
  the background ("warm-up"), with a small progress indicator.
- Group nearby locations into a coarser grid so the "found nearby" lookup is reused.

### 2. Edit a deck
*Requested 2026-11-27.* Status: **Done (0.3.0)**.

A proper edit page: rename; add species with a search box (same as New deck)
or by pasting a list; remove species (one at a time or several at once);
change or clear the focus place; new species per day; choices per question.

### 3. Much bigger species lists
*Requested 2026-11-27.* Status: **Done (0.3.0)**.

Now: pasted lists are looked up one name per second while the page waits,
and group/place decks stop at 200 species.

Plan:
- Build decks in the background with a progress bar, so lists of hundreds or
  thousands of names work and the page never times out.
- Look up iNat taxon ids in batches (many per request) when ids are given.
- Group/place decks up to 1,000+ species (paged requests).
- Upload a text or CSV file of names as well as pasting.
- Deck page copes with big decks: search/filter box and paging instead of one huge grid.
- Report names that weren't found or matched more than one species, so you can fix them.

### 4. Stats page
*Requested 2026-11-27.* Status: **Done (0.3.0)** (step 7 of the original plan).

- Overall: answers, accuracy, study streak, reviews per day chart.
- Progress: species by state (new / learning / known / mature), how this changes over time.
- Species you struggle with: lowest accuracy, most lapses, highest FSRS difficulty.
- Confusion pairs: "you picked X when it was Y" most often, with links to compare.
- Upcoming reviews: how many are due over the next days.
- Per deck and across all decks.

### 5. Zoom into photos
*Requested 2026-11-27.* Status: **Done (0.3.0)**.

Click the photo (or press `Z`) to open it full screen; zoom with the mouse
wheel or pinch, drag to pan, double-click to reset; arrow keys switch photos.
Loads the original-resolution image when zoomed in.

### 6. Polish (step 8 of the original plan)
*Requested 2026-11-27.* Status: **Done (0.3.0)**.

Keyboard shortcuts help (`?`), photo licences with links, offline photo cache,
your past mix-ups used as wrong-answer options.

### 7. Tests for every new feature
*Requested 2026-11-27.* Status: **Done (0.3.0)**. See [11 Testing](11-testing.md).

## Shipped in v0.3.1

### 8. Even faster
*Requested 2026-11-27.* Status: **Done (0.3.1)**.

Batched lookups, fewer fallback lookups, medium photos first, first question
sooner on a new deck, optional live iNaturalist checks. See [08](08-speed-and-offline.md).

### 9. Tests on a locked-down work laptop
*Reported 2026-11-27.* Status: **Done (0.3.1)**.

Browser tests are skipped instead of erroring when Playwright is blocked.

## Shipped in v0.4.0

### 10. A website version
*Requested 2026-11-27.* Status: **Done (0.4.0)**. See [12 The website version](12-website.md).

Runs entirely in the browser: each player's browser talks to iNaturalist
directly, progress is kept in the browser with backup/restore, free hosting on
GitHub Pages. The local app keeps working.

### 11. Photo licences
*Discussed 2026-11-27.* Status: **Done (0.4.0)**.

The website version doesn't copy photos (they load from iNaturalist) and uses
open-licence photos only by default, switchable in Settings.

## Shipped in v0.4.2

### 57. Count visits on the About and Tell them apart pages
*Requested 2026-12-20.* Status: **Done (0.16.1)**.

The GoatCounter export showed about 144 visitors in the first 17 days and none from search
engines, but the About and compare pages (the ones meant to be found by search) weren't counted
at all. They now are, each under its own name (`/about`, `/compare/stoat-vs-weasel`).

### 56. More than one group in a deck
*Requested 2026-12-04.* Status: **Done (0.9.11)**.

"Can we make it possible to add multiple taxa to a deck, like geometrid and noctuid moths in a
single deck?" Pick as many groups as you like on the New deck page; their species are ranked
together by how often they're observed.

### 55. A mix-up counts against your pick too
*Requested 2026-12-04.* Status: **Done (0.9.10)**.

"If someone picks the wrong answer, is there a way that could also lower their score on that
false positive as well?" Of three ways explored, Dan chose: the wrong pick, if it's a learned
species in the deck, comes back within 10 minutes with its score unchanged, so it's judged on
a real answer.

### 54. A right first answer counts
*Requested 2026-12-04.* Status: **Done (0.9.9)**.

"I think it should count as normal and there's no need to call it a guess." A right first
answer to a new species is now rated and scheduled like any other, then you meet the species.
A wrong one still doesn't count against you.

### 53. Screen sizes in visit counts
*Requested 2026-12-03.* Status: **Done (0.9.8)**.

GoatCounter showed every screen size as "unknown": the count now sends it.

### 52. Friendlier first photo (again)
*Requested 2026-12-03.* Status: **Done (0.9.7)**.

The Tiger's first photo was a paw print in sand. The starter deck now starts with the Leopard.

### 51. See activity on the website
*Requested 2026-12-03.* Status: **Done (0.9.6)**.

"Is there any way for me to see activity on my site?" Anonymous visit counts with GoatCounter:
free for non-commercial sites, no cookies, nothing that follows a person around. Off until the
site's GoatCounter code is filled in (docs/12-website.md, "Visit counts").

### 50. Guess first, then meet
*Requested 2026-12-03.* Status: **Done (0.9.5)**.

Instead of the meet card then a warm-up that doesn't count, quiz first without introducing
the species, then meet it: "That was a new species…". The first guess doesn't count.

### 49. Friendlier first photo
*Requested 2026-12-03.* Status: **Done (0.9.4)**.

A new player's very first photo was the Lion's main iNaturalist photo, of it eating a carcass.
The starter deck now starts with the Tiger.

### 48. Loading bar
*Requested 2026-12-03.* Status: **Done (0.9.3)**.

Waiting for a photo with only a line of text is boring and people may leave. A progress bar,
kept honest: its steps are real (finding a photo, downloading it), it eases along within a step
and only reaches the end when the question is ready.

### 47. Map below the answers on phones
*Requested 2026-12-03.* Status: **Done (0.9.2)**.

In the photo's corner (0.8.1) the map was too small or not shown. You rarely need it to answer,
so it's back below the answers, full width.

### 46. Square photos on the meet card
*Requested 2026-12-03.* Status: **Done (0.9.2)**.

On a laptop the species' photos were one wide photo and two long thin ones. Now three equal
squares in one row.

### 45. Phone page wider than the screen
*Reported 2026-12-03.* Status: **Done (0.9.0)**.

On an iPhone the quiz needed scrolling sideways to see the answers and the map. Safari let the
photo's own width stretch the page's column; the column can now never be wider than the screen.

### 44. Bigger photos when comparing
*Requested 2026-12-03.* Status: **Done (0.9.0, meet card 0.9.1)**.

The lookalike photos on the meet card and the side-by-side photos after a wrong answer were thin
strips, too small to compare, worst on laptops and phones. "Often confused with" stays part of
meeting a species (most people wouldn't open it if it were optional), but the meet card now has
two steps, each using the whole screen: the species, then its lookalikes (0.9.1). After a wrong
answer the comparison fills the photo area (0.9.0).

### 43. Red List status
*Requested 2026-12-03.* Status: **Done (0.9.0)**.

Show each species' IUCN Red List status, with special emphasis on telling the player when a
species is threatened with extinction.

### 42. Everything on one screen
*Requested 2026-12-03.* Status: **Done (0.8.1)**.

The result box appeared below the fold, phones showed only two answers without scrolling, the map
was easy to miss on phones, and "Often confused with" was below the fold on the meet card. Aim: no
scrolling to play. Reference pages (gallery, stats, settings, a deck's species list) still scroll.

### 41. Ready-made deck gallery
*Requested 2026-12-02.* Status: **Done (0.8.0)**.

A range from garden birds to exotic places, covering animals, plants and fungi, to show that
you can learn any group of species anywhere in the world.

### 40. Compare after a mix-up
*Requested 2026-12-02.* Status: **Done (0.7.0)**.

After a wrong answer, show your pick next to the right answer. It must be instant, with no
waiting for photos: they're prepared and downloaded with the question.

### 39. Test sooner after meeting new species
*Requested 2026-12-02.* Status: **Done (0.6.5)**.

A new deck showed 20 new species in a row (answers handed to you) before any real test. Now at
most 3 are met before you're quizzed on them.

### 38. Meeting the same species twice
*Found 2026-12-02 while checking a report.* Status: **Done (0.6.5)**.

Two questions prepared ahead at once could both pick the same new species.

### 37. A group by default on the New deck page
*Requested 2026-12-02.* Status: **Done (0.6.4)**.

### 36. Still shown unusual individuals first
*Requested 2026-12-02.* Status: **Done (0.6.3)**.

A leucistic Moorhen came up as a first photo even with Which photos on Any: the photos were
still fetched most-favourited first. Now fetched in iNaturalist's normal order, and old saved
photos retired.

### 35. Centre the New deck page
*Requested 2026-12-02.* Status: **Done (0.6.3)**.

### 34. Common species first instead of filtering vagrants
*Requested 2026-12-02.* Status: **Done (0.6.3)**.

The rare-visitor filter dropped scarce natives too, and it has to work for every group and place,
not just well-recorded UK birds. Dropped; new decks introduce common species first instead.

### 33. Leave out introduced species and rare visitors
*Requested 2026-12-02.* Status: **Done (0.6.2)**.

A Europe birds deck filled up with rare vagrants. Group and place decks now leave out introduced
species (by default) and rare visitors. Rare visitors are judged relative to the place's records,
so a small place doesn't lose all its species, and a deck is never cut below 10 species.

### 32. Centre the meet card on wide screens
*Requested 2026-12-02.* Status: **Done (0.6.1)**.

On a laptop the meet card sat in the question's left column, leaving empty space on the right.

### 31. Don't favour favourited photos by default
*Requested 2026-12-02.* Status: **Done (0.6.1)**.

Favourited photos are often unusual individuals (a leucistic House Sparrow came up as the
first example of the species). New decks now default to **Any**, and decks on the old default move to it.

### 30. Meet card: a mix of photos, not the top favourites
*Requested 2026-12-02.* Status: **Done (0.6.1)**.

Show a typical mix: the species' main photo, then shuffled ordinary observations, skipping the
most-favourited ones (often melanistic or otherwise unusual).

### 29. Don't count the answer straight after meeting a species
*Requested 2026-12-02.* Status: **Done (0.6.1)**.

After the meet card you'll always get it right, so that answer shouldn't count towards
spaced repetition. It's now a warm-up, and the species comes back a few minutes later for real.

### 28. Meet new species first
*Requested 2026-12-02.* Status: **Done (0.6.0)**.

Before quizzing a new species, show it: a link to its iNaturalist page, and the species it's
commonly mistaken for, side by side. There's no reliable source of "features to look for"
for every species, so the description is the start of its Wikipedia article where there is
one. It must be fast: prepare everything ahead.

### 27. Advanced options on the New deck page, 4 choices by default
*Requested 2026-12-02.* Status: **Done (0.5.5)**.

Put the less-used deck settings behind an optional "More options" area, and make
4 the default number of choices.

### 26. Starter deck stuck on lions on an Android phone
*Noted 2026-12-01.* Status: **Fixed (0.5.4)**.

A tester's starter deck had only the lion ("Finding species was interrupted... 2 of
12 names"), so it kept showing lions, with "next review in 2259 days". Interrupted
builds now carry on, decks still finding species wait for at least 4 before
studying, and practice answers no longer stretch the interval. Also checked for
similar bugs (dropped connections while finding species, starter deck marked as
made too early, re-running the publish workflow).

### 25. Starter deck: no wait for the first photo, shorter tour
*Noted 2026-12-01.* Status: **Done (0.5.1)**.

The starter deck's first photo took a while to appear. Prepare it in the
background as soon as the website opens. Also remove the tour step about zooming
into the photo; it isn't needed.

Also: tapping New deck when the welcome tour highlights it skipped the New deck
tour, and on phones the tour's text boxes got in the way.

### 24. A second tour on the New deck page
*Noted 2026-12-01.* Status: **Done (0.5.0)**.

A second stage of the tutorial the first time a player opens the make-a-deck
page, with the option to skip.

### 23. A starter deck and a hands-on tutorial for first-time players
*Noted 2026-12-01.* Status: **Done (0.5.0)**.

First-time players should get a ready-made, fun and easy introduction deck that
hooks them straight away instead of a blank screen. The tutorial should guide
them through each step instead of only showing text. Also look for other ways to
improve things, including for mobile users (choices above the map, bottom menu,
bigger buttons, add to home screen).

### 22. "Could not reach iNaturalist" with a big deck
*Noted 2026-11-27.* Status: **Fixed (0.4.9)**.

Studying a 970-species European birds deck kept saying it couldn't reach
iNaturalist. The browser's network log showed "429 Too Many Requests": the
warm-up was preparing look-alikes for every species. Now it prepares the next
30, background requests are slower, and everything backs off after a 429.

### 21. Remove species with no research-grade photos
*Noted 2026-11-27.* Status: **Done (0.4.8)**.

Species with no research-grade images cause problems, especially with rare
species first. They should be removed from the deck.

### 20. New decks not getting species
*Noted 2026-11-27.* Status: **Fixed (0.4.7)**.

Creating a new deck didn't seem to add any species. Cause: background jobs ran
one at a time, so a new deck's build waited behind another deck's warm-up
(photos and look-alikes), which can take minutes. Builds now go first.

### 19. Choose the order new species are shown, and a What's new page
*Noted 2026-11-27.* Status: **Done (0.4.6)**.

An option to change the order new species come in, e.g. rare species first,
species similar to the ones you find hardest or easiest. Also a page on the
website telling players about new features.

### 18. Option to keep wrong answers within the deck
*Noted 2026-11-27.* Status: **Done (0.4.5)**.

Should the possible answers be limited to species in the deck? It matters more
the smaller the deck is, so make it a deck option rather than the rule:
anywhere (default), mostly this deck, or only this deck.

### 17. Welcome tour for new players
*Noted 2026-11-27.* Status: **Done (0.4.4)**.

Add a tutorial for new users (those with no data), and make it possible to skip it.

### 16. Keep the website's saved data small
*Noted 2026-11-27.* Status: **Done (0.4.3)**.

The website may be saving more than most people would like. Cut right back on
what is saved, without losing progress: keep only the fields the app uses from
iNaturalist, delete saved results sooner, keep fewer photos per species, tidy
up old questions and jobs, and add a "Free up space" button.

### 15. Favour photos with more favourites
*Requested 2026-11-27.* Status: **Done (0.4.2)**. See [09 Decks](09-decks.md#which-photos-favouring-well-liked-photos).

A deck setting: Mixed (default), Best first, or Any.

## Shipped in v0.4.1

### 14. Hide photos of dead organisms
*Requested 2026-11-27.* Status: **Done (0.4.1)**. See [09 Decks](09-decks.md#hiding-photos-of-dead-organisms).

A deck setting, on by default, that skips observations annotated "Dead" on iNaturalist.

### 12. Friendlier message when the app is already running
*Noted 2026-11-27.* Status: **Done (0.4.1)**.

`python run.py` shows a confusing "[Errno 10048] error while attempting to bind"
when another copy is already using port 8000. It should say so in plain words
and suggest stopping the other copy or using `--port 8001`.

### 13. Ask the browser to keep progress permanently
*Noted 2026-11-27.* Status: **Done (0.4.1)**.

Call `navigator.storage.persist()` in the website version, so the browser
(especially Safari, which can clear sites unused for 7 days) is less likely to
delete saved progress. Show the result in Settings.

## Open

Ideas not built yet are kept in [ideas.md](ideas.md).

## Done

| Change | Version |
|---|---|
| Pick the photo (deck setting): a species' name, and its photo to find among photos of its lookalikes | 0.17.0 |
| Visit counts on the About and Tell them apart pages | 0.16.1 |
| Tell them apart pages: 10 commonly confused pairs, side by side, with sources and a deck to practise each | 0.16.0 |
| Fixed: compare after a mix-up showed "No photo" when a species' default photo isn't openly licensed | 0.15.1 |
| Spaced repetition tuned to you (FSRS weights from your own answers, automatic, Settings card); polish: Stats fits a phone, wording fixes, a proper "page not found", no keyboard hints on touch screens | 0.15.0 |
| Past challenges: a list of every daily challenge with your scores, play any past day (outside the streak); a shared result links to its own day | 0.14.0 |
| Lower daily iNaturalist request limits per browser (2,000; background 1,500), and a deck build stopped by the limit pauses and carries on the next day | 0.13.2 |
| Range map on the meet card ("where it's been seen"), drawn without holding the card up; whole world in 0.13.1 | 0.13.0 |
| Type your answer (deck setting): list of names as you type, the ladder of ranks you got right, 3 goes, every wrong guess counts as a mix-up | 0.12.0 |
| How you did today: new, easy and hard species, and pairs you keep mixing up (field guide tip) | 0.11.0 |
| Daily challenge difficulty levels (Easy, Medium, Hard, Expert) | 0.10.4 |
| Daily challenge country themes ("Birds of Sri Lanka") and broader worldwide groups ("Hawks of the world") | 0.10.4 |
| Daily challenge themes: worldwide groups of lookalikes, found automatically | 0.10.2 |
| Scientific names only (deck setting), from the iNaturalist forum | 0.10.1 |
| Fixed: Keep practising repeated the same 3 species (iNaturalist forum) | 0.10.1 |
| Share a deck as a link, with a word filter on its name | 0.10.0 |
| Daily challenge: same 10 photos for everyone, shareable score | 0.10.0 |
| Answer straight after meeting a species is a warm-up that doesn't count | 0.6.1 |
| Meet card shows a typical mix of photos; Which photos defaults to Any | 0.6.1 |
| Meet card centred on wide screens | 0.6.1 |
| Leave out introduced species (rare visitors tried, removed in 0.6.3) | 0.6.2 |
| New decks: common species first | 0.6.3 |
| A group by default on New deck | 0.6.4 |
| Tested sooner after meeting new species; no double meet cards | 0.6.5 |
| Compare after a mix-up | 0.7.0 |
| Ready-made deck gallery | 0.8.0 |
| Everything on one screen | 0.8.1 |
| Red List status, with a warning for species threatened with extinction | 0.9.0 |
| Bigger photos when comparing (comparison over the photo after a mix-up) | 0.9.0 |
| Meet card in two steps: the species, then its lookalikes, big | 0.9.1 |
| Meet card photos in equal squares (laptop); map below the answers on phones | 0.9.2 |
| Loading bar while a question is prepared | 0.9.3 |
| Starter deck starts with the Tiger (friendlier first photo) | 0.9.4 |
| Guess first, then meet a new species | 0.9.5 |
| Anonymous visit counts on the website (GoatCounter) | 0.9.6 |
| Starter deck starts with the Leopard (the Tiger's first photo was a paw print) | 0.9.7 |
| Screen sizes in visit counts | 0.9.8 |
| A right first answer to a new species counts as normal | 0.9.9 |
| After a mix-up, your wrong pick comes back soon too | 0.9.10 |
| More than one group in a deck (e.g. two moth families) | 0.9.11 |
| Getting found: search engine tags, link previews, About page, sitemap, llms.txt | 0.9.12 |
| Fixed: phone page wider than the screen (iPhone) | 0.9.0 |
| Meet new species first (photos, description, lookalikes side by side) | 0.6.0 |
| More options section on New deck, 4 choices by default | 0.5.5 |
| Interrupted builds carry on, wait for 4 species, practice no longer stretches intervals | 0.5.4 |
| Starter deck is now big cats of the world | 0.5.3 |
| Tour photo step back (no zoom tip), Windows timing test fix | 0.5.2 |
| Starter deck first photo prepared in the background, zoom step removed from the tour, New deck tour after tapping New deck, tour out of the way on phones | 0.5.1 |
| Starter deck, guided welcome and New deck tours, phone layout | 0.5.0 |
| Gentler on iNaturalist: warm-up 30 ahead, back-off after 429 | 0.4.9 |
| Species with no usable photos taken out of decks | 0.4.8 |
| New decks no longer wait behind warm-ups (fix) | 0.4.7 |
| New species order, What's new page | 0.4.6 |
| "Wrong answers from" deck setting | 0.4.5 |
| Welcome tour for new players (skippable) | 0.4.4 |
| Lighter website storage, Free up space button | 0.4.3 |
| Favour well-liked photos (Which photos setting) | 0.4.2 |
| Hide dead organisms, plain "already running" message, keep browser progress | 0.4.1 |
| Website version (browser only, GitHub Pages, backup, open-licence photos) | 0.4.0 |
| Batched lookups, medium photos first, live checks, skip blocked browser tests | 0.3.1 |
| Faster loading, offline photos, big lists, edit deck, stats, zoom, polish, tests | 0.3.0 |
| FSRS spaced repetition | 0.2.0 |
| First local version (decks, distractors, quiz) | 0.1.0 |
