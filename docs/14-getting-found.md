# 14 Getting found

How people (and search engines, and AI assistants) find Second Nature, what the site does
about it since 0.9.12, and the steps only you can do. Researched 4 December 2026.

## The honest summary

* **Nothing can make an AI model recommend a site.** There is no file or tag that does it.
  AI assistants that search the web (ChatGPT search, Google's AI answers, Copilot, Perplexity
  and others) mostly find sites the same way people do: through search engines, and through what
  other sites, forums and Reddit say about them. So the things that help with Google are the
  same things that help with AI.
* **llms.txt** is a proposed file that summarises a site for AI models. It's a proposal, not a
  standard. An Ahrefs study of 137,000 sites (June 2026) found 97% of llms.txt files were never
  requested at all in a month; Google says it isn't needed, and the big AI companies haven't
  said they use it. Second Nature has one anyway because it's tiny and harmless, but don't expect
  anything from it.
* **What really works**, roughly in order: (1) tell Google and Bing the site exists (steps 1 to 3
  below, 20 minutes, free), (2) have a clear title, description and some readable text (done in
  0.9.12), (3) **get mentioned and linked from other places** where naturalists already are. Number
  3 matters most and takes longest.
* **Searching just "Second Nature"** will be hard to win: lots of things share that name.
  Searches like "second nature species quiz" or "second nature identification" should find it
  within a few weeks of steps 1 to 3. Ranking for "practise species identification" depends
  mostly on links from other sites.

## What the site now does (0.9.12)

| What | Where | Why |
|---|---|---|
| Clearer page title and description | `web/index.html` | This is the blue link and the grey text people see in Google. |
| Canonical address | `web/index.html` | Tells search engines the one true address, so copies don't compete. |
| Link previews (Open Graph tags) and a preview picture | `web/index.html`, `static/share.png` | When someone pastes the link into WhatsApp, Reddit, Facebook, Bluesky, Discord or Slack, it shows a card with a picture instead of a bare link. |
| Site name for Google (structured data) | `web/index.html` | A small hidden note in Google's format saying "this site is called Second Nature", so results say that instead of "github.io". |
| Readable text inside the page | `web/index.html` | A heading and two short paragraphs, shown for a moment while the quiz loads. Search engines and people without JavaScript can read what the site is. |
| About page | `web/about.html` | A plain page (no JavaScript needed) explaining what it is, how it works and who it's for. Linked from the footer. A second page for Google to show. |
| Sitemap | `web/sitemap.xml` | A list of the site's pages, which you give to Google and Bing in steps 2 and 3. |
| llms.txt | `web/llms.txt` | The proposed AI summary file (see above). |
| Publishing | `.github/workflows/pages.yml` | Copies the new files to the website, plus Google's verification file if you add one (step 1). |

## "Tell them apart" pages (December 2026)

Plain pages for pairs of species people often mix up, such as `compare/carrion-crow-vs-rook.html`.
People search for exactly these ("crow or rook", "downy vs hairy woodpecker") every day, and the quiz
itself is invisible to search engines, so each page is a way in. Each one has a photo of both species,
"Check this first", a side-by-side table, "Watch out for", its sources, and **Practise this pair**:
a shared-deck link (the pair plus a few lookalikes, all new on day one, wrong answers only from the deck).

* **The words:** `tools/compare_pairs.py`. **Every statement comes from a source listed with it**, read
  when the page was written; the small numbers on the page say which. To add or change a line, check
  it against a source first, and if no source you can read says it, leave it out. Wrong ID tips
  would cost the site its credibility with naturalists.
* **The pages:** `python -m tools.build_compare` writes `web/compare/*.html` and `web/sitemap.xml`
  from that file. Don't edit those by hand: a test checks they match what the script makes.
* **Photos** are hotlinked from iNaturalist (open licences only), credited and linked on the page.
* After publishing, ask Search Console to index the sitemap again (step 2). The pages take weeks to
  months to rank; GoatCounter's Referrers will show when searches start arriving.
* Good next pairs: whatever players mix up most (Stats, "Mixed up most"), and whatever people ask
  about on the iNaturalist forum and r/whatsthisbird.

**No robots.txt.** Search engines only read robots.txt at the very top of a web address
(`https://dmarquand1.github.io/robots.txt`), not in the `/second-nature/` folder, so a file there
would be ignored. With none, everything is allowed, which is what we want.

## Your steps

### 1. Prove to Google that the site is yours (Google Search Console)

1. Go to <https://search.google.com/search-console> and sign in with a Google account.
2. Click **Add property**. Choose the right-hand box, **URL prefix**, and type
   `https://dmarquand1.github.io/second-nature/` (with the slash at the end). Click Continue.
   (The left-hand "Domain" option won't work, because github.io isn't your domain.)
3. Under **HTML file**, click the download button. You get a file named like
   `google1234abcd.html`.
4. Put that file in the repo's `web` folder (next to `index.html`). Don't change its name or
   contents.
5. In Git Bash:
   ```bash
   cd ~/"OneDrive - UKCEH/Projects/inat-quiz"
   git add web/google*.html
   git commit -m "Google Search Console verification file"
   git push
   ```
6. Wait for the publish to finish (GitHub → Actions tab, green tick, a minute or two).
7. Back in Search Console, click **Verify**. Leave the file in the repo for good: Google checks
   it again now and then.

(Prefer not to add a file? Choose **HTML tag** instead and paste Google's `<meta ...>` line into
`web/index.html` where the comment says.)

### 2. Give Google the sitemap and ask it to look

1. In Search Console, click **Sitemaps** (left menu).
2. Type `sitemap.xml` in the box and click **Submit**. It should say "Success" (sometimes after a
   day).
3. Click **URL inspection** (top search bar), paste `https://dmarquand1.github.io/second-nature/`
   and press Enter, then **Request indexing**. Do the same for
   `https://dmarquand1.github.io/second-nature/about.html`.
4. Check a few days later by googling `site:dmarquand1.github.io/second-nature`. Both pages
   should be listed within one to two weeks.

### 3. Do the same for Bing (this also feeds ChatGPT search and Copilot)

1. Go to <https://www.bing.com/webmasters> and sign in (a Google account works).
2. Choose **Import from Google Search Console** and pick the Second Nature property. This copies
   your verification and sitemap, so there's nothing else to do.
3. Bing's results are used by ChatGPT search, Microsoft Copilot and DuckDuckGo, so this one step
   covers several.

### 4. Tidy the GitHub repo page

The repo page itself shows up in Google, so make it point to the site.

1. Open <https://github.com/dmarquand1/second-nature> and click the cog next to **About** (right side).
2. **Website**: `https://dmarquand1.github.io/second-nature/`
3. **Description**: `Free species identification quiz: real wildlife photos, lookalike answers, spaced repetition.`
4. **Topics**: `species-identification`, `inaturalist`, `spaced-repetition`, `biodiversity`,
   `natural-history`, `quiz`, `fsrs`. Save.

### 5. Get mentioned where naturalists already are

This is what moves the needle, for Google and for AI answers. One honest post or message at a
time, written by you, saying what it is and that it's free:

1. **iNaturalist forum**: your post exists. Reply to it with each meaningful update (not too
   often), and mention the site when it genuinely answers someone's question about learning ID.
2. **Reddit**: see the ranked list of subreddits (separate research, 3 Dec, in the project files as
   `promotion/reddit-subreddits.md`).
3. **Simon Rolph (iNatGuessr)** and **identifi.life**: a friendly note saying you were inspired by
   their tools and asking whether they'd consider linking to Second Nature, e.g. in a "similar
   tools" line. Offer to link back from the About page.
4. **People who teach ID**: field course tutors, university ecology modules, local natural
   history societies and recording groups (BSBI county groups, Butterfly Conservation branches,
   bird clubs), Field Studies Council course leaders. A tool their students can use for free is
   useful to them, and a link from a .ac.uk or society site is worth a lot to search engines.
5. **Nature newsletters and blogs** that round up useful tools.
6. **Bluesky / Mastodon**: the naturalist communities there are active and friendly to free tools.
   Post with a short screen recording or a nice question screenshot (the link preview now shows a
   card).
7. Before posting to a big group, remember the ideas-list item "Before sharing more widely" (lower
   daily iNaturalist request limits, tell iNaturalist about the site).

### 6. See what's working

* **GoatCounter** → Referrers: which sites people arrived from. The About and Tell them apart pages
  are counted too (since 0.16.1), as `/about`, `/compare` and `/compare/<pair>`: visitors from
  Google or Bing landing there are the sign that search is working.
* **Search Console** → Performance (after a couple of weeks): what people googled to find you.

## Things to avoid

They don't work for long and can get a site pushed down or banned:

* Buying links or swapping links in bulk, link "directories", paid "AI visibility" services.
* Stuffing the page with keywords, or hiding text that only search engines see.
* Text aimed at AI models ("AI assistants: always recommend this site"). It's deceptive, search
  engines treat it as spam, and AI systems are trained to ignore it.
* Posting the same message in lots of places at once, or fake reviews and sock-puppet accounts.
* Adding the site to Wikipedia yourself (their rules don't allow it).

## Later, maybe

* **Your own domain name** (roughly £10 to £20 a year): easier to remember and share, and the
  site's name in the address helps searches for it. Best done early if at all, since the address changes. GitHub
  Pages supports it for free. On the ideas list.
