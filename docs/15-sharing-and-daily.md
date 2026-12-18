# 15 Sharing decks and the daily challenge

Version 0.10.0 adds two ways for players to share Second Nature with each other, without
accounts, a server, or anything stored about anyone:

1. **Share a deck as a link.** The whole deck travels inside the link.
2. **The daily challenge.** The same 10 photos for everyone each day, and a score to share.

Why not a leaderboard or a public deck library? Both would need a server, player accounts
and someone to moderate what people post. That would break the site's "no accounts, no
tracking" promise, and even strong filters can be got round with usernames. The daily
challenge gives the "how did you do today?" fun, and players share their scores themselves
(Reddit, WhatsApp, a forum), where those communities already moderate.

## 1. Share a deck as a link

### For players

1. Open a deck (**Decks → Species**) and press **Share**.
2. Press **Copy link** (or **Share…** on a phone), and send it however you like.
3. Whoever opens it sees the deck's name, how many species it has and a few of their photos,
   and can press **Add to my decks**. They get their own copy: their progress is their own,
   and they can rename or change it.

Opening the same link again says "You already have it".

### How it works

The link carries everything about the deck:

```
https://dmarquand1.github.io/second-nature/#/shared?v=1&n=British%20moths&s=2s1k.3.1f…&c=4&d=20&o=common…
```

| Part | What it is |
|---|---|
| `n` | the deck's name |
| `s` | its species, as iNaturalist ids: sorted, each written as the gap from the one before, in base 36, separated by dots. A 1,000-species deck makes a link of about 4,000 characters |
| `p`, `pn` | the place its photos come from (id and name), if it has one |
| `c`, `d`, `o`, `a`, `ph`, `hd`, `in`, `sci` | settings: answers per question, new species a day, new species order, where wrong answers come from, which photos, hide dead, meet new species, scientific names only (0.10.1) |

Everything after the `#` stays in the browser: it is never sent to GitHub or anyone else.
Anything odd in a link (typed by hand, or cut short) is ignored or replaced with a safe
default; a link with no readable species says "This deck link doesn't work".

Links made in the **local app** point at the website, since nobody else can open your
computer's copy. The address is `PUBLIC_SITE` in `static/api.js`: change it if the site
ever moves (for example to its own domain name).

Code: `static/views/share.js` (making and reading links, the Share box, the page a link
opens). The preview asks for a few species with `GET /api/taxa?ids=…`.

### The word filter

The deck's name is the only text one player can show another, so it goes through a strong
word filter (`static/wordfilter.js`) twice: when the link is made, and again when it's
opened (anyone can type a link by hand, so the check on opening is the one that matters).
A name that fails becomes **Shared deck**. A place name that fails becomes "the chosen place".

It catches the usual tricks: capitals, accents and look-alike letters from other alphabets,
leetspeak (`5h1t`, `@`), spaced or dotted letters (`f u c k`, `f.u.c.k`), stretched letters
(`fuuuck`), invisible characters, letters hidden behind `*` or `#`, and web addresses or
@handles (spam).

It also has to let nature through: "Great tits", "Blue-footed boobies", "Woodcock",
"Bastard toadflax", "Oilseed rape", "Sussex", "Amanita vaginata", "Dickcissel" all pass.
So there are two lists: words that are never innocent (caught even inside another word), and
words that only count as a whole word. The lists are stored in ROT13 (each letter moved 13
places along) so the file doesn't read as a page of swear words; to add a word, ROT13 it
(rot13.com does this) and add it to the right list. The tests in `web/tests/tests.js` check
both rude names and nature names, so add any name that was wrongly blocked there too.

## 2. The daily challenge

### For players

1. Press **Daily** in the menu, or the daily challenge box at the top of **Decks**.
2. Press **Start**: 10 photos, the same for everyone today, from that day's theme: a group
   of similar-looking species from all over the world, such as small cats or swallowtails.
3. At the end, press **Copy result** (or **Share…** on a phone) and paste it anywhere:

   ```
   Second Nature daily #3 🌿
   🦋 British butterflies: 8/10
   🟩🟩🟥🟩🟩🟩🟥🟩🟩🟩
   https://dmarquand1.github.io/second-nature/#/daily/3
   ```

   The link opens that day's challenge (0.14.0), so a friend who opens it the next day
   still gets the same photos.

One go a day, and a new challenge at midnight (your own midnight, like Wordle). If you
close the page halfway, it carries on where you were; answered photos can't be redone.
It's just for fun: it doesn't change your decks or when species come back.

### Past challenges (0.14.0)

**Past challenges** (on the start and result screens, or `#/daily/past`) lists every
challenge since #1, newest first, with its theme and level, and your score and squares where
you've played it. `#/daily/12` opens challenge #12.

* A past challenge is worked out from its date exactly like today's, so it's the photos
  everyone got on the day. Two small caveats: iNaturalist's species counts change slowly, so an
  old day can differ a little; and **changing `static/daily-themes.json` reshuffles which theme
  past days had**, so add or remove themes only if that's acceptable.
* One go each, like today's. Played late, it's marked `late` in the saved results and **doesn't
  count towards the streak**; a result played on the day is never replaced by a late one.
* Today's challenge is kept under `sn.daily`; past ones under `sn.dailyPast`, by date, the 7 most
  recently played (yesterday's moves there when a new day starts). Older ones keep just the score
  and squares in `sn.dailyResults`, and opening one shows that.

### How everyone gets the same photos without a server

Each browser works the set out from the date alone (`static/daily.js`):

1. **Theme.** The date picks one of the worldwide themes in `static/daily-themes.json` (see
   [Choosing the themes](#choosing-the-themes) below). Every theme comes once before any
   comes again, in an order shuffled from the date. A gallery deck is used instead on
   any day while the themes list has fewer than 7 themes.
2. **Species.** The theme's most-observed species come from iNaturalist. Each gets a number
   made by mixing the date with its id ("hashing"); the ten lowest that have a usable photo are
   the questions. If iNaturalist's list changes a little, the set only changes if a species
   that would have been one of the ten drops out.
3. **Photo.** For each species, the date gives a number, and the question uses the observation
   whose iNaturalist id is just below it. New observations always get higher ids, so the
   answer stays the same all day. Only open-licence photos are used, never dead organisms.
4. **Wrong answers.** The theme's species most closely related to the right one (same genus,
   then family...), with ties settled by the date.

### Choosing the themes

The themes are found automatically by a script, `tools/find_daily_themes.py`, which you run
on your own computer now and then (it asks iNaturalist a lot of questions, so it isn't run automatically):

1. In Git Bash, in the project folder, with the virtual environment active
   (`source .venv/Scripts/activate`):
   ```bash
   python tools/find_daily_themes.py
   ```
   It takes about 15-20 minutes and prints what it finds for each starting group. It
   remembers iNaturalist's answers, so stopping (Ctrl+C) and running it again is quick.
2. Open `static/daily-themes.json` and look down the `"name"` lines. Delete any theme you
   don't want (the whole `{ ... },` block). You can also change a `"name"` or `"icon"`.
3. Commit and push the file. The themes are shuffled by the date, so their order in the file
   doesn't matter. Changing the list changes which theme falls on which day from then on
   (a challenge someone has already started that day carries on as it was).

What it looks for, in each starting group (birds, mammals, reptiles, amphibians, fish,
sharks, butterflies, moths, dragonflies, beetles, bees, grasshoppers, bugs, spiders, molluscs,
crabs, starfish, corals, orchids, daisies, roses, mints, peas, cacti, conifers, ferns, fungi
and lichens):

| Rule | Why | Setting at the top of the script |
|---|---|---|
| A genus, tribe, subfamily or family, worldwide | a "global selection" | `RANKS` |
| 10 to 80 species with at least 100 research-grade observations (the challenge uses the 40 most seen) | enough good photos for 10 questions; "big cats" (5 species) is too few | `MIN_SPECIES`, `MAX_SPECIES`, `MIN_OBSERVATIONS` |
| Its 10 most-seen species come from at most 8 genera | not hopelessly broad ("all birds" no) | `MAX_GENERA` |
| Each level gets about a quarter of a starting group's themes | a mix of easy to expert from every group (0.10.4) | (in `pick`) |
| Well known: the best-known groups are taken first (the 10 most-seen species' observations added up; half for a group with no common name), and groups below 5,000 are left out | "Gulls" before "Sceloporine lizards" (0.10.3) | `MIN_GROUP_OBSERVATIONS` |
| Has a common name on iNaturalist | leaves out tribes only experts know by name, like "Callophryidina" or "Melanoplini" (0.10.3) | `REQUIRE_COMMON_NAME` |
| Not mostly the same species as a theme already chosen, either way round | no near-repeats, no "Hares" as well as "Hares and rabbits" (0.10.3) | (in `overlaps`) |
| Each starting group has its own limit, e.g. birds 12, frogs 4 | popular groups get more days than niche ones (0.10.3) | the numbers in `ROOTS` |

#### Hand-picked themes (0.10.7)

`EXTRA_THEMES` at the top of the script is a list of classics (small cats, owls, hummingbirds,
oaks, morels...), each as (scientific name, name to show, icon). They're always included if at
least 10 species have `MIN_OBSERVATIONS`, with their level worked out as usual, and the automatic
groups leave out anything that repeats them. Add your own ideas there.

#### Country themes (0.10.4)

Either the group is broad or the place is, never both: "Hawks of the world" (a narrow group,
everywhere) and "Birds of Sri Lanka" (a broad group, one country), but not "Birds of the world"
(too vague) or "Buzzards of Sri Lanka" (too few). Country themes come from two lists at the top
of the script: `PLACES` (country names as on iNaturalist) and `PLACE_GROUPS` (birds, mammals,
butterflies, dragonflies, reptiles, amphibians, orchids, each with its own limit). A pair is kept
if at least `PLACE_MIN_SPECIES` (25) native species there have `PLACE_MIN_OBSERVATIONS` (20)
research-grade observations. Each country gets at most `PLACE_PER_COUNTRY` (2), best-recorded
first, and every country's best before any country's second. In the file a country theme has
`place_id` and `place`; the challenge then takes the 40 most-seen native species there, and
photos from there.

Worldwide groups may have up to 300 species (the challenge uses the 40 most seen) and be
orders as well as families. A group inside another one already chosen is skipped as a repeat
only when their levels are the same or next to each other, so "Hawks of the world" (easy) and
"Buzzards" (expert) can both stay, but only one such pair per starting group (`MAX_NESTED`, 0.10.5).
A place iNaturalist knows by another name goes in `PLACE_ALIASES` (Turkey is "Türkiye").

#### Difficulty levels (0.10.4)

Each theme gets a level, shown next to it on the Decks page, the start and result screens and
in the shared score, so players know what to expect:

| Level | The group's 10 most-seen species come from | Wrong answers |
|---|---|---|
| Easy | 6 or more genera, and a well-known group (`EASY_MIN_OBSERVATIONS`) | 1 close relative, 2 others from the theme |
| Medium | 3 to 5 genera | 2 close relatives, 1 other |
| Hard | 2 genera | the 3 closest relatives |
| Expert | 1 genus: true lookalikes | the 3 closest relatives |

Days aren't tied to a level: the levels take turns through each cycle, in a shuffled order,
so there's never a long run of one level. You can change a theme's `"level"` in the file by hand.

A theme is named from iNaturalist's common name for the group in sentence case, e.g.
"Mallards, pintails and allies of the world" (places like "Old World" keep their capitals), or
its scientific name if it has none. A name that already says where ("North American toads")
gets no "of the world".

Challenge #1 was 5 December 2026 (`FIRST_DAY` in `static/daily.js`); it starts the theme list's first cycle (0.10.8; before that it was a gallery deck). Results are kept only
in the browser (`localStorage`: `sn.daily` for today's game, `sn.dailyResults` for past
scores, used for the "days in a row" count).

In the local app the challenge asks iNaturalist directly from the browser (one request a
second); on the website it goes through the same polite iNaturalist client as everything else.

## Tests

- `web/tests/tests.js` (run by `tests/test_web.py`): the word filter, packing species into a
  link, and the daily picks being the same whatever order iNaturalist lists things in.
- `tests/test_share_and_daily.py`: clicks through sharing, opening a link, a rude name, a
  whole daily challenge, and a past one from the list (0.14.0), on laptop and phone sizes, checking each screen fits. Set
  `SN_SCREENSHOTS=some/folder` to save pictures of each screen.
- `tests/test_shared_api.py`: the local app's side (preview, adding a shared deck).
