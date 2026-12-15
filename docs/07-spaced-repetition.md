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
