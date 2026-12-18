# 07 Spaced repetition (FSRS)

The app uses **FSRS** (Free Spaced Repetition Scheduler), the algorithm
built into Anki. Code: `app/fsrs.py` (the maths) and `app/scheduler.py`
(the queue). Each species in a deck is one card.

## What FSRS tracks per card

| Value | Meaning |
|---|---|
| **Stability** | Days until your chance of remembering drops to 90%. Grows every time you get it right. |
| **Difficulty** | 1 (easy for you) to 10 (hard for you). Goes up on Again, down on Easy. |
| **Retrievability** | Your chance of remembering right now. Falls the longer since the last review. |

A card comes back when its retrievability is about to fall below the
target retention (90% by default), so the interval grows as you learn it.

## Ratings

After each answer you rate it. The app **suggests** a rating; press
`Enter` to accept it or `1`-`4` to choose.

| Rating | Key | When | Suggested if |
|---|---|---|---|
| **Again** | 1 | Got it wrong, or guessed | the answer was wrong (forced) |
| **Hard** | 2 | Right, but it was a struggle | right but took over 15 s |
| **Good** | 3 | Right after normal thinking | right in 4-15 s |
| **Easy** | 4 | Knew it instantly | right in under 4 s |

Tip: if you got it right by luck, choose **Again** or **Hard** so FSRS
doesn't think you know it.

**Typed answers** (deck setting, 0.12.0): only the first guess counts. Right first time is
suggested as **Good** whatever the time (typing takes longer than a click); a wrong first guess
or giving up is **Again**, even if a later guess gets it. See [09 Decks](09-decks.md).

Each button shows when you'd see the species next with that rating,
e.g. *Again 1 min · Hard 5 min · Good 3 days · Easy 16 days* for a new card.

## The card's life

```
 NEW ──Again/Hard──▶ LEARNING (back in 1 / 5 min) ──Good/Easy──▶ REVIEW (days → months)
  │                                                                │   ▲
  └────────Good/Easy───────────────────────────────────────────────┘   │
                                                       Again           │ Good/Easy
                                              REVIEW ──────▶ RELEARNING (10 min)
```

## The daily queue

1. **Due cards** (reviews and learning steps), most overdue first, mixed with
2. **New species**, up to the deck's *new species per day* (default 20,
   change it under **Settings** on the deck page). A "day" starts at 4 am.
   No new species while 3 are met but not yet learned (`MAX_NEW_IN_PROGRESS`): those
   come first, even a few minutes early, so you're tested soon after meeting them.
3. Learning cards due within the next 20 minutes.
4. Then **All done for now**, with **how you did today** in this deck (0.11.0): answers and
   right answers, new species met, **easy** species (right every time, not slow) and **hard**
   ones (wrong, or slow: rated Hard), and any pair you've mixed up at least twice, ever
   (`CONFUSED_PAIR_MIN`), with a tip to read up on telling them apart. See [10 Stats](10-stats.md).
   You can **Keep practising**. A right answer to a
   species that isn't due yet is just practice and doesn't change when it comes
   back. (Before 0.5.4 it counted as a review, and FSRS multiplies the interval
   for each review on the same day, so a few Easys in a row on a tiny deck could
   push a species years away.) A wrong answer still counts, so it comes back soon.
   Practice goes **round the whole deck**: every species you've studied takes its turn,
   the one asked longest ago first, and a species still being learned only jumps in when
   it's really due. (Before 0.10.1 practice took the few species due soonest, which were the
   3 still being learned, so it showed the same 3 over and over.)

A new species with a **meet** card ([09 Decks](09-decks.md#meeting-new-species)) gets a
warm-up question straight after it that doesn't count; its first real review is when it
comes back about 3 minutes later, like a learning step.

While a deck is still finding its species, studying waits until it has at least
4 (`MIN_SPECIES_TO_STUDY`), so you don't see the same one over and over.

The same species never appears twice in a row when there's another option.

## Your wrong pick comes back too

When you mix two species up (you pick X, but it was Y), Y is rated Again as usual. If X is
also in the deck and already learned, X comes back within 10 minutes (`PICK_BACK_SECONDS`)
as well (0.9.10). Only its due time moves: its score (stability and difficulty) is left
alone, so FSRS judges it on a real answer when it comes back. Get it right and its score
goes up as normal; get it wrong and it drops as normal. A mix-up doesn't tell us whether
you don't know X or don't know Y, so this checks rather than guesses. Species still being
learned are coming back soon anyway, and species you haven't met are left alone. The result
says "Your pick (…) comes back soon too".

## Tuned to you (0.15.0, website)

FSRS has 19 numbers ("weights") that describe how memory works: how long a species sticks
after a first answer, how much a right answer strengthens it, how much a wrong one sets it
back. The standard weights fit people on average. Once a player has enough answers, the
website finds the weights that fit **them** (`static/local/tune.js`), so species come back
sooner for someone who forgets fast and later for someone who doesn't.

* **When:** at least 400 answers (`TUNE_MIN_ANSWERS`), 100 of them a day or more after the
  one before for that species (`TUNE_MIN_SPACED`). With **Tune automatically** on (the default),
  it tunes in the background a few seconds after the page opens: the first time there are enough
  answers, then again every 14 days (`TUNE_EVERY_DAYS`) once there are a fifth more. **Settings →
  Spaced repetition tuned to you** shows the status and has **Tune now** and **Use the standard settings**.
* **How:** replay every species' answers with a set of weights and, at each answer that came a
  day or more after the one before, compare the predicted chance of a right answer (retrievability)
  with what really happened (log loss). The weights are nudged downhill 200 times (Adam, with
  slopes found by trying each weight a little up and down), kept inside FSRS-5's limits (the same
  as the official optimiser, fsrs-rs), with Again < Hard < Good < Easy for first answers, and pulled
  towards the standard weights when there's little data. They're kept only if they fit better
  than the standard ones. About half a second for 500 answers, 4 s for 5,000, in the background.
* **Every answer counts** in the replay, including practice answers that don't move a species'
  due date (see above): a right answer still shows you remembered. (The replay is a lean copy of
  `review()` in `fsrs.js`, for speed; a test checks they agree to the last digit.)
* **Nothing is rescheduled** when the weights change: they apply from each species' next answer.
* Saved in this browser (`iq.fsrsTuned`), not in backups: after restoring a backup or deleting
  everything it's forgotten and tunes again from the answers there are. The local app uses the
  standard weights.
* Tested with pretend learners whose memory is stronger or weaker than average
  (`web/tests/tests.js`): the tuned weights predict how often they're right more closely than
  the standard ones, about as well as their true weights.

## Settings

| Setting | Where | Default |
|---|---|---|
| New species per day | Deck page > Edit, or **More options** when creating a deck | 20 |
| Target retention | `DESIRED_RETENTION` in `app/config.py` (or env var `INAT_QUIZ_RETENTION`) | 0.9 |
| Day starts at | `DAY_STARTS_AT_HOUR` in `app/config.py` | 4 (am) |

Higher target retention means more reviews and fewer forgotten species.

## Upgrading from 0.1

Your decks and past answers are kept. Cards answered with the 0.1
placeholder scheduler had no FSRS state, so they start as new cards.
