# Second Nature

*Learn to identify species until it's second nature.*

**Play it free in your browser: <https://dmarquand1.github.io/second-nature/>** (no sign-up)

Second Nature is a species identification quiz. It shows you real, research-grade wildlife
photos from [iNaturalist](https://www.inaturalist.org), with a map of where each was taken and
the date, and asks you to pick the species from a shortlist of **genuine lookalikes**. Spaced
repetition (FSRS, the method Anki uses) brings each species back just before you'd forget it,
so a few minutes a day goes a long way.

Inspired by [iNatGuessr](https://simonrolph.github.io/iNatGuessr/) and
[identifi.life](https://identifi.life/). Free and non-commercial. Not made or endorsed by iNaturalist.

## What it does

**Learning**

- **Decks for anything, anywhere**: pick a group (birds, a moth family, orchids, fungi...) and a
  place, combine several groups, take the common species of a place, or paste a species list.
  Up to 5,000 species per deck.
- **Ready-made gallery**: about 30 decks, from garden birds of Britain to safari mammals of Kenya.
- **A starter deck and a short guided tour** for first-time players.
- **Guess first, then meet**: a new species comes up as a normal question; then a "meet" card shows
  several photos, a short description, its IUCN Red List status and the species it's most often
  confused with, side by side.
- **Hard, fair wrong answers**: species people really confuse on iNaturalist, close relatives,
  related species seen nearby, and the ones *you* have mixed up before.
- **After a mix-up**, the right answer and your pick are shown side by side, and your wrong pick
  comes back soon to check you still know it.
- **Pick the photo** (a deck setting): you're given a name and pick its photo from photos of its
  lookalikes.
- **Type your answer** (a harder deck setting): type the name instead of choosing, and a wrong guess
  shows what you got right (the family, the genus...) before your next go.
- **Spaced repetition (FSRS)** with Again / Hard / Good / Easy, a daily limit of new species, and a
  choice of order for new species (common first, rare first, genus by genus...).
- **Stats**: answers per day, streak, progress, the species you struggle with and the pairs you mix up.

**Playing with others** (0.10.0)

- **Daily challenge**: the same 10 photos for everyone each day, from a new worldwide group of lookalikes
  daily (small cats, swallowtails...). Copy your
  score Wordle-style (🟩🟩🟥…) and compare with friends.
- **Share a deck as a link**: the whole deck travels inside the link; one tap adds it to the other
  person's decks. Deck names go through a strong word filter.

**Comfortable to use**

- Each screen fits on one screen, on laptops and phones, with a phone tab bar and keyboard
  shortcuts on computers (press `?`).
- Photo zoom, photographer and licence under every photo, map credit, honest loading bar.
- Can be added to a phone's home screen like an app.

**Private and polite**

- No accounts, no cookies, no adverts. Progress stays in your own browser (back it up from
  Settings). The website only counts visits anonymously.
- Every player's browser talks to iNaturalist directly, at most one request a second, with
  answers cached and a daily limit, following the
  [iNaturalist API recommended practices](https://www.inaturalist.org/pages/api+recommended+practices).
- The website only shows openly licensed photos (Creative Commons or public domain).

## Two versions, one set of screens

| | Website | Local app |
|---|---|---|
| Where it runs | entirely in your browser, hosted free on GitHub Pages | on your own computer (Python) |
| Progress kept in | the browser (IndexedDB) | a SQLite database in `data/` |
| Extras | | offline photo cache, interactive API docs |
| Start it | open the link above | `python run.py` |

Both use the same screens (`static/`). The website's "backend" is a JavaScript translation of the
Python one (`static/local/`). See [docs/12-website.md](docs/12-website.md).

## Run it on your own computer

Full step-by-step guide (Windows, VS Code, Git Bash): [docs/01-getting-started.md](docs/01-getting-started.md).
In short, in Git Bash inside the project folder:

```bash
py -m venv .venv                 # create the virtual environment (first time only)
source .venv/Scripts/activate    # activate it (every new terminal)
pip install -r requirements.txt  # install packages (first time, and when requirements change)
python run.py                    # start the app; your browser opens http://127.0.0.1:8000
```

Press `Ctrl+C` in the terminal to stop it. While it runs, the website version is at
<http://127.0.0.1:8000/play/>.

### Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests use a pretend iNaturalist, so they run offline. Browser tests need Playwright
(`requirements-ui.txt`) and skip themselves if it can't run. See [docs/11-testing.md](docs/11-testing.md).

## Project layout

```
├── app/                  local app's backend (Python, FastAPI + SQLite)
│   ├── main.py           web addresses (API routes), serves the screens
│   ├── config.py         settings (rate limit, cache times, quiz defaults)
│   ├── db.py             database tables and upgrades
│   ├── inat_client.py    iNaturalist client (cache + rate limit)
│   ├── decks.py          building and editing decks
│   ├── distractors.py    choosing hard wrong answers
│   ├── quiz.py           questions, answers, meet cards
│   ├── scheduler.py      which species next, applying ratings
│   ├── fsrs.py           spaced repetition maths
│   ├── jobs.py, warmup.py  background work (finding species, getting photos ready)
│   ├── taxa.py, images.py, stats.py, mixups.py
├── static/               the screens (plain HTML/CSS/JavaScript, no build step)
│   ├── index.html        local app page
│   ├── app.js            page router
│   ├── api.js            shared helpers
│   ├── views/            one file per screen (decks, gallery, new deck, deck, quiz, daily, shared deck, stats, settings)
│   ├── daily.js          daily challenge: the same set for everyone, from the date
│   ├── wordfilter.js     word filter for shared deck names
│   ├── gallery.json      ready-made decks
│   ├── daily-themes.json daily challenge themes (made by tools/find_daily_themes.py)
│   ├── starter.js, tutorial.js, updates.js, viewer.js, shortcuts.js
│   └── local/            the website's "backend" in JavaScript (runs in the browser)
├── tools/                find_daily_themes.py: finds the daily challenge's themes on iNaturalist
├── web/                  the website: index.html, about.html, sitemap, llms.txt, browser tests
├── .github/workflows/    pages.yml publishes the website on GitHub Pages
├── tests/                pytest tests
├── docs/                 step-by-step guides
├── run.py                one-command start
└── requirements*.txt     Python packages
```

## Documentation

| Guide | What's in it |
|---|---|
| [01 Getting started](docs/01-getting-started.md) | Install Python, run the app, run the tests |
| [02 GitHub setup](docs/02-github-setup.md) | Create the GitHub repo and first push |
| [03 Git workflow](docs/03-git-workflow.md) | Everyday stage / commit / push |
| [04 Architecture](docs/04-architecture.md) | How the pieces fit together, API endpoints |
| [05 Data model](docs/05-data-model.md) | Database tables |
| [06 Distractors](docs/06-distractors.md) | How the wrong answers are chosen |
| [07 Spaced repetition](docs/07-spaced-repetition.md) | How FSRS schedules reviews, and the ratings |
| [08 Speed and offline photos](docs/08-speed-and-offline.md) | Questions ready ahead, warm-up, photo cache |
| [09 Decks](docs/09-decks.md) | Big decks, file upload, the edit page |
| [10 Stats](docs/10-stats.md) | What the Stats page shows |
| [11 Testing](docs/11-testing.md) | Running the tests, including the browser tests |
| [12 The website version](docs/12-website.md) | How it works, trying it locally, publishing on GitHub Pages |
| [13 Putting it online responsibly](docs/13-compliance.md) | iNaturalist terms, photo licences, map and privacy rules |
| [14 Getting found](docs/14-getting-found.md) | Search engines, link previews, getting linked |
| [15 Sharing decks and the daily challenge](docs/15-sharing-and-daily.md) | Deck links, the word filter, how the daily set is picked |
| [Ideas](docs/ideas.md) | What's next |
| [Requested changes](docs/requested-changes.md) | Every change asked for, and when it shipped |
| [Changelog](CHANGELOG.md) | What changed in each version |

## Credits

Photos and data come from iNaturalist and its observers: each photo's photographer and licence
are shown with it. Conservation status comes from the IUCN Red List. Maps © OpenStreetMap
contributors.
