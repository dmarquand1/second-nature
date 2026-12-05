# 10 Stats

Open **Stats** in the top bar. Pick **All decks** or one deck in the top-right
(each deck page also has a **Stats** button). Code: `app/stats.py`, `static/views/stats.js`.

| Section | Meaning |
|---|---|
| Answers | Total answers given (and today). |
| Accuracy | Share of answers that were right (and today). |
| Study streak | Days in a row you've studied, up to today (or yesterday if you haven't studied yet today). A day starts at 4 am. |
| Known species | Species in review (young + mature), out of all species. |
| Progress bar | **New** (never seen), **Learning** (in the 1/5/10-minute steps), **Young** (in review, remembered for under 3 weeks), **Mature** (3+ weeks). |
| Answers per day | Last 30 days. Hover a bar for accuracy. "Show as table" for exact numbers. |
| Coming up | How many species are due each day for the next 2 weeks. Today includes anything overdue. |
| Species you struggle with | Species answered at least twice with at least one mistake, worst accuracy first. "Forgotten" counts lapses (known, then forgotten). |
| Species you mix up | "It was X, you picked Y", most frequent first. These pairs are also fed back into the quiz: Y becomes more likely to appear as a wrong answer when X is shown, and vice versa. |
| Your strongest species | Highest FSRS stability: days until your recall is expected to drop to 90%. |
| Decks | Per-deck summary (All decks view only). |

## How you did today (0.11.0)

When you finish a deck's reviews for the day, the **All done for now** card sums up the day in that
deck (a day starts at 4 am). Code: `today_summary` in `app/stats.py` and `today` in
`static/local/stats.js` (same rules), shown by `summaryHtml` in `static/views/quiz.js`.

| Part | Meaning |
|---|---|
| Today | Answers and right answers today. Practice answers count too. |
| New today | Species you met today (meet card or first answer). |
| Easy | Species answered today, right every time and never slow (no Hard or Again rating). Fastest first. |
| Hard | Species you got wrong today, or were slow on (rated Hard, e.g. over 15 seconds). Most wrong first. |
| You keep mixing up... | Two species mixed up at least `CONFUSED_PAIR_MIN` (2) times in this deck, either way round, on any day. Mixed up today first, then most often. Links to both on iNaturalist; a field guide or species description is the best way to learn the differences. |

`SUMMARY_LIST_MAX` (5) names a list on a laptop (2 on a phone), then "+N more". `SUMMARY_PAIRS_MAX` (2) pairs
on a laptop, 1 on a phone. The first guess at a brand-new species isn't counted (it isn't a review).
