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
2. Press **Start**: 10 photos, the same for everyone today, from that day's theme (one of
   the ready-made gallery decks, such as British butterflies or Fungi of Britain).
3. At the end, press **Copy result** (or **Share…** on a phone) and paste it anywhere:

   ```
   Second Nature daily #3 🌿
   🦋 British butterflies: 8/10
   🟩🟩🟥🟩🟩🟩🟥🟩🟩🟩
   https://dmarquand1.github.io/second-nature/#/daily
   ```

One go a day, and a new challenge at midnight (your own midnight, like Wordle). If you
close the page halfway, it carries on where you were; answered photos can't be redone.
It's just for fun: it doesn't change your decks or when species come back.

### How everyone gets the same photos without a server

Each browser works the set out from the date alone (`static/daily.js`):

1. **Theme.** The date picks one of the gallery decks (`static/gallery.json`). Every theme
   comes once before any comes again, in an order shuffled from the date.
2. **Species.** The theme's most-observed species come from iNaturalist. Each gets a number
   made by mixing the date with its id ("hashing"); the ten lowest that have a usable photo are
   the questions. If iNaturalist's list changes a little, the set only changes if a species
   that would have been one of the ten drops out.
3. **Photo.** For each species, the date gives a number, and the question uses the observation
   whose iNaturalist id is just below it. New observations always get higher ids, so the
   answer stays the same all day. Only open-licence photos are used, never dead organisms.
4. **Wrong answers.** The theme's species most closely related to the right one (same genus,
   then family...), with ties settled by the date.

Challenge #1 was 5 December 2026 (`FIRST_DAY` in `static/daily.js`). Results are kept only
in the browser (`localStorage`: `sn.daily` for today's game, `sn.dailyResults` for past
scores, used for the "days in a row" count).

In the local app the challenge asks iNaturalist directly from the browser (one request a
second); on the website it goes through the same polite iNaturalist client as everything else.

## Tests

- `web/tests/tests.js` (run by `tests/test_web.py`): the word filter, packing species into a
  link, and the daily picks being the same whatever order iNaturalist lists things in.
- `tests/test_share_and_daily.py`: clicks through sharing, opening a link, a rude name, and a
  whole daily challenge, on laptop and phone sizes, checking each screen fits. Set
  `SN_SCREENSHOTS=some/folder` to save pictures of each screen.
- `tests/test_shared_api.py`: the local app's side (preview, adding a shared deck).
