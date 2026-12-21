# 09 Decks: big lists and editing

## Building a deck

**New deck** offers three sources:

| Source | You give | Notes |
|---|---|---|
| A group (taxon) (default since 0.6.4) | e.g. *Turdus*, Odonata, Fungi, or **several groups** (0.9.11), e.g. Geometridae and Noctuidae | The most-observed species in it (optionally in a place). With several groups, their species are ranked together, so "30 species" means the 30 most observed across all of them. |
| A species list | Names, one per line, or a **.txt / .csv file** | Scientific names, common names or iNat taxon ids. For CSV the first column is used; a header row and `#` comments are skipped; duplicates removed. |
| Common species in a place | e.g. United Kingdom | Optionally only some groups, e.g. Odonata in Norfolk. |

Up to **5,000 species** per deck (`MAX_DECK_SPECIES` in `app/config.py`).

### Introduced species, and rare visitors

Group and place decks take the most-observed species. **Leave out introduced species**
(under **More options**, on by default) asks iNaturalist only for observations of species
that aren't marked *introduced* where they were seen (its place checklists record whether a
species is native, endemic or introduced). Species with no status recorded stay in, which is
why this is "leave out introduced" rather than "native only": in many places most species
have no status recorded yet. It decides which species go in when the deck is built, so it
isn't on the Edit page. Lists you type in are never filtered.

A big deck (say all the birds of Europe) still includes rare visitors (vagrants). There's no
reliable way to spot them for every group and place: in 0.6.2 we tried leaving out species
with very few records there, but on UK birds it also dropped scarce natives like Scottish
Crossbill and Capercaillie, and checklists are too patchy to rescue them everywhere. So
instead new decks introduce the **most-observed species first** (see
[New species order](#new-species-order)): rarities only come up once you've learned the
common ones, and you can remove any you don't want under **Edit**.

### Big lists take a while

Each name is one request at 1 per second, so 600 names take about 10 minutes.
This runs in the background:

- The deck page shows a progress bar.
- Species appear as they're found (in batches of 10), so you can **start
  studying straight away**.
- Faster cases: taxon ids are looked up 30 per request; species already known
  from another deck need no request.

When it finishes, the deck page reports:

- **added**
- **not found on iNaturalist**: check the spelling
- **matched by best guess**: no exact name match, so iNat's top result was used. Check these.
- **skipped (not a species)**: e.g. a genus name
- group and place decks: whether introduced species were left out

If you stop the app while a list is being looked up, the job is marked
"interrupted"; add the missing names again from **Edit deck**.

## Ready-made decks (Gallery)

**Gallery** (in the menu, and linked from Your decks and New deck) offers about 30 ready-made
decks, to show that you can learn any group of species, anywhere: birds, butterflies and fungi
of Britain, safari mammals of Kenya, rainforest birds of Costa Rica, proteas of South Africa,
reef fish of Hawaii, penguins, sea slugs, ferns and more. Each is labelled **Animals**,
**Plants** or **Fungi**, and the buttons at the top filter by that.

Tap **Add this deck** and it's built like any group deck: the species people see most in that
group and place. The list is `static/gallery.json`, by *name* (the group's scientific name and
the place's name); adding one looks them up on iNaturalist first (two quick searches). A deck
you've added shows **Added: open it**. To add or change one, edit `static/gallery.json`, then
run `pytest -m live` to check every group and place can still be found.

## The deck page

Search box, sort (A–Z, most mistakes, due soonest, new first) and "Show more"
paging, so decks with thousands of species stay quick.

## Editing a deck

Deck page > **Edit deck**:

| Section | What you can do |
|---|---|
| Details | Name, description, new species per day, choices per question, **focus place** (photos and look-alikes come from there; clear it for worldwide). |
| Add species | Search iNaturalist and click a result to add it; or paste names; or load a .txt/.csv file. |
| Species | Filter, tick species (or "Select all shown"), **Remove selected**. Removing deletes that species' history in this deck. |
| Delete deck | Deletes the deck and all its history. |

## Meeting new species

The first time a species comes up, you **answer first, then meet it** (0.9.5). The question
looks like any other, marked "New species".

* **Right first time:** it counts like any other answer (0.9.9): you rate it as usual, and
  the result says "New species! Meet it properly next". After rating, its meet card opens.
* **Wrong:** it doesn't count against you (no rating, no change to its spaced repetition
  schedule, not in your stats): the result says "That was a new species" and **Meet the …**
  (or Enter) opens its meet card.

Having a go before being taught makes the lesson stick better, even when the answer is wrong
(the "pretesting effect"), and it's more fun than being handed the answer. (Before 0.9.5 the
meet card came first, then a warm-up; in 0.9.5 a right first answer didn't count either.)

The meet card has two steps so the photos can be big on any screen (0.9.1). Step 1, the
species itself:

* up to 3 photos of it: its main iNaturalist photo, then a fixed shuffle of other
  observations (not the question's). The 3 most-favourited observations are skipped when
  there are at least 8 to choose from, because favourites are often unusual individuals
  (a white or melanistic one) rather than a typical example;
* a short description: the start of its Wikipedia article, when it has one, with a link;
* a link to its iNaturalist page;
* its IUCN Red List status (see [Red List status](#red-list-status));
* a small **range map**, "Where it's been seen" (0.13.0): iNaturalist's own map squares for
  the species (research-grade, wild records; darker means more records) over a pale
  OpenStreetMap, showing the whole world (60°S to 75°N) so you see the range at a glance
  (drag, or zoom with + and −, pinch or double-tap). It's drawn a moment after the card, so it
  never holds up the photos or the button, and the one iNaturalist tile it opens on (the whole
  world) was fetched while you answered the question. It shows where people have recorded the species,
  not a true range: well-watched countries look busier. Nothing extra is sent to anyone: the
  map pictures come from iNaturalist and OpenStreetMap, as the question's map already does.

**Next: often confused with** (or Enter) shows step 2:

* **Often confused with**: up to 3 species that people on iNaturalist most often mix up with
  it (iNaturalist's "similar species", which comes from real misidentifications), side by
  side with a photo of this one.

Then **Got it, carry on** (or Enter) moves on. After a wrong first answer the species
comes back about 3 minutes later (`MET_AGAIN_SECONDS`) for its first real review, which
counts as normal; after a right one it follows its normal schedule. It does use up one of the day's new species.
You meet at most 3 new species (`MAX_NEW_IN_PROGRESS`) before you're quizzed on them: once
3 are met but not yet learned, they come back (a little early if need be) before the next
new one, so you're never facing a long run of brand-new species. Everything on the card comes from
what the question needs anyway or from saved answers, and its photos are downloaded with
the question, so it appears at once. Turn it off with **Meet each new species after its
first question** (under **More options** on the New deck page, or **Edit**). It's on by default.

### Scientific names only

To learn scientific names, tick **Scientific names only** (under **More options** on the New
deck page, or **Edit**; off by default). The answers then show only the scientific name
(*Turdus merula*), and after you answer, and on the meet card, the common name follows in
brackets so you can link the two. It only changes the quiz: the deck page still lists both.
Asked for on the iNaturalist forum (0.10.1).

Not every species has a Wikipedia article, and none of this says which features to look
for; the side-by-side lookalikes are the most useful part for that.

## How you answer: multiple choice, pick the photo, or type the name

**How you answer** (under **More options** on the New deck page, or **Edit**) is **Multiple
choice** by default. Choose **Pick the photo** to be shown a name and pick its photo (0.17.0), or
**Type the name (harder)** to type each answer instead, a bit like identifi.life (0.12.0). You can
switch an existing deck any way at any time: it's the same deck, so your progress carries on.

### Pick the photo (0.17.0)

The question turns round: it names a species ("Which photo is the Song Thrush?") and shows
several photos (as many as **Choices per question**, 4 to start with). One is the species; each of
the others is a lookalike, the same wrong answers multiple choice would offer (so **Wrong answers
from** still applies).

1. Tap a photo (or press its number) to answer. The small ⤢ in its corner zooms in first.
2. The right photo is outlined green, your wrong pick red, and every photo is named, with where
   it was taken. Tap a name to open that observation on iNaturalist.
3. Rate it as usual. It counts exactly like a multiple-choice answer: same ratings, a wrong pick
   is a mix-up (and comes back soon), and a new species is still asked first, then met.

Every photo is from a real observation, chosen the same way as the question's photo (the deck's
place first, **Which photos**, dead organisms left out). Never the species' own iNaturalist photo:
that one is usually a polished shot and would stand out. A lookalike with no photo we can use is
skipped for the next one. Each photo's photographer and licence are on it, as the licences require.

Before you answer, the page doesn't show where the photos were taken: with lookalikes from
different places, that would give the answer away. The photos fill whatever room the screen has
(2 by 2 on a phone; a row or a square on a laptop, whichever makes them biggest), so it never
scrolls.

The deck's warm-up also fetches photos of the lookalikes it expects to use, 10 species per
request, so questions are quick. A lookalike it didn't expect costs one or two requests the first
time it comes up.

### Type the name (0.12.0)

1. Type the species' common or scientific name. After two letters a list of matching species
   appears (iNaturalist's own name search, species only). On a phone it opens upwards, so the
   keyboard doesn't hide it.
2. Tap a species in the list (or on a laptop use the arrow keys and **Enter**) to guess it.
3. **Wrong?** The **ladder** fills in the ranks your guess shares with the right answer: kingdom,
   phylum, class, order, family and genus, each in its own colour. "Song Thrush is in the right
   genus" tells you it's another *Turdus* thrush. Guess again: you get **3 goes**
   (`TYPED_GUESSES`), or press **Give up**.
4. At the end the result shows the answer, the whole ladder named, your guesses, and (after a
   wrong guess) the right answer beside your first wrong guess.

**What counts:** only your **first guess**, exactly like a multiple-choice pick. Right first time
is rated **Good** (typing is slower than clicking, so time doesn't make it Hard); a wrong first
guess or giving up is **Again**, even if a later go gets it. The later goes are there to learn
from. Every wrong guess, not just the first, counts as a mix-up on the Stats page and in the
"pairs you keep mixing up" tip, and makes that species likelier to turn up as a wrong answer
in multiple choice.

With **Scientific names only** on, only scientific names match and the list shows only them.
"Choices per question" and "Wrong answers from" don't apply while typing.

## Hiding photos of dead organisms

iNaturalist users can annotate an observation **Alive or Dead: Dead** (roadkill,
a bird found dead, pinned insects, shed skins). Each deck has a setting,
**Hide photos of dead organisms**, on the New deck and Edit pages. It's **on by
default**: those observations are skipped and the next photo is used instead.

* Only observations someone has annotated are recognised, so an occasional
  un-annotated dead one can still appear.
* If every photo of a species is annotated dead, one is shown anyway rather than
  leaving the species out.
* Photos saved by earlier versions are checked once, the first time each species
  comes up (usually from the saved iNaturalist answers, so no extra waiting).

## Which photos: favourites or not

iNaturalist users can **favourite** observations. Favourited ones tend to have sharp,
well-lit photos, but they're also often unusual individuals (a white sparrow, a
melanistic adder), which make poor first examples of a species. Each deck has a
**Which photos** setting (New deck page under More options, and Edit):

| Choice | What you see |
|---|---|
| **Any** (default since 0.6.1) | Favourites make no difference: a typical mix of real field photos. |
| **Mixed** | Favourited photos are likelier to come up first, but ordinary field photos still appear. (The default before 0.6.1. Decks still on it were moved to Any once, in 0.6.1; change it back under Edit if you prefer it.) |
| **Best first** | Most-favourited photos first, until you've seen them all. |

Each species' photos are fetched in iNaturalist's normal order (newest first), so they're a
typical sample; the setting only changes which of those come first. (Until 0.6.3 they were
fetched most-favourited first, so even **Any** mostly showed favourites; those saved
photos were retired once, in 0.6.3.)

Whatever you choose, a photo you've seen fewer times always comes before one you've
seen more, so you work through all of a species' photos. Many good photos have no
favourites at all, especially for less popular species, so favourites are a
preference, not a filter.

## Wrong answers from

Choose whether wrong answers are lookalikes from anywhere (default), mostly
from this deck, or only from this deck. See
[06 How the wrong answers are chosen](06-distractors.md#wrong-answers-from-deck-setting).

## New species order

Choose the order each deck introduces new species in (**New deck** and **Edit**).
Due reviews always come first; this only changes which *new* species comes next.

| Setting | Order |
|---|---|
| **Common species first** (default since 0.6.3) | Group and place decks: most seen in that group and place first (the order they were added). Species lists: most observations on iNaturalist worldwide first |
| **Mixed up** (default before 0.6.3) | Random |
| **In the order added** | As added |
| **Rare species first** | The reverse of Common species first |
| **Relatives of the ones you find hardest** | Species in the same genus (then family, then order) as the ones you find hardest, by FSRS difficulty. Tackles the tricky groups head on |
| **Relatives of the ones you know best** | Builds out from what you already know |
| **One group at a time** | Finishes the genus and family you've started, then moves on, genus by genus |
| **Variety first** | Species unlike any you've started, for a broad sweep before the fine detail |

Until you've studied a few species, the relative-based orders have nothing to go
on and behave like **Mixed up**. Ties are always in random order. Code:
`order_new` in `app/scheduler.py` and `orderNew` in `static/local/scheduler.js`.

## Species with no usable photos

Some species, usually very rare ones, have no research-grade photos on
iNaturalist (and on the website, only openly licensed photos can be shown).
These are taken out of the deck automatically, either by the warm-up after the
deck is built or as soon as the quiz meets one, and the next species is shown
instead. The deck page lists them under **"N species taken out"**, with links to
iNaturalist. If photos appear later, add them again from **Edit deck**. A failed
connection never takes a species out: only an answer from iNaturalist saying
there are no usable photos does.

## Red List status

Since 0.9.0 each species shows its worldwide **IUCN Red List** status, from iNaturalist, as a
coloured badge in the Red List's own colours (LC Least Concern, NT Near Threatened, VU Vulnerable,
EN Endangered, CR Critically Endangered, EW Extinct in the Wild, EX Extinct, DD Data Deficient).

* **Meet card and answer**: the badge next to the name. Species **threatened with extinction**
  (VU, EN, CR) get a banner: "Threatened with extinction. Listed as Endangered on the IUCN Red
  List", linking to the assessment.
* **A deck's species list**: a badge on threatened (and extinct in the wild) species only.
* **Never on the question**, where it could give the answer away.

Only the worldwide assessment is used: national or regional lists (which iNaturalist also has)
can call a species endangered in one country while it's common elsewhere. Species without an
IUCN assessment show nothing.
