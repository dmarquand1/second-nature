"""Builds the "Tell them apart" pages, web/compare/*.html, from tools/compare_pairs.py,
and the sitemap (web/sitemap.xml) that lists them. Run after changing compare_pairs.py:

    python -m tools.build_compare

The pages are plain HTML (no JavaScript), so search engines can read them. Each one ends with
"Practise this pair": a shared-deck link (see static/views/share.js) that adds a small deck of
the pair and its lookalikes to the player's decks. See docs/14-getting-found.md.
"""
from html import escape
from pathlib import Path
from urllib.parse import urlencode

from tools.compare_pairs import PAIRS, SPECIES

SITE = "https://dmarquand1.github.io/second-nature/"
WEB = Path(__file__).resolve().parent.parent / "web"
OUT = WEB / "compare"
LICENCES = {
    "cc0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "cc-by": "https://creativecommons.org/licenses/by/4.0/",
    "cc-by-sa": "https://creativecommons.org/licenses/by-sa/4.0/",
    "cc-by-nc": "https://creativecommons.org/licenses/by-nc/4.0/",
}


def pack_ids(ids):
    """Same as DeckLink.packIds in static/views/share.js: sorted, gaps in base 36, dot-separated."""
    out, prev = [], 0
    for n in sorted(set(ids)):
        d, s = n - prev, ""
        while True:
            d, r = divmod(d, 36)
            s = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + s
            if not d:
                break
        out.append(s)
        prev = n
    return ".".join(out)


def deck_link(name, ids):
    """A shared-deck link, relative to a page in compare/. Every species is new on day one, and
    the wrong answers come only from the deck, so each question is about this group of lookalikes."""
    q = {"v": "1", "n": name, "s": pack_ids(ids), "c": "4", "d": str(len(ids)), "o": "common",
         "a": "deck", "ph": "any", "hd": "1", "in": "1"}
    return "../#/shared?" + urlencode(q)


def title_of(p):
    return f"{SPECIES[p['a']][0]} vs {SPECIES[p['b']][0]}"


def head(title, description, path):
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#74ac00">
  <link rel="icon" href="../static/icon.svg" type="image/svg+xml">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <link rel="canonical" href="{SITE}{path}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="Second Nature">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{SITE}{path}">
  <meta property="og:image" content="{SITE}static/share.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="stylesheet" href="../static/style.css">
  <!-- Made by tools/build_compare.py from tools/compare_pairs.py: change those, not this file. -->
</head>
<body>
  <header class="topbar">
    <a href="../" class="brand">Second Nature</a>
    <nav><a href="./">Tell them apart</a><a href="../">Play</a></nav>
  </header>
"""


def figure(key):
    name, sci, _id, photo, credit, lic, obs = SPECIES[key]
    return f"""      <figure>
        <img src="{escape(photo)}" alt="{escape(name)} ({escape(sci)})" loading="lazy" width="500" height="375">
        <figcaption><b>{escape(name)}</b> <i>{escape(sci)}</i><br>
          <span class="small muted">Photo: <a href="https://www.inaturalist.org/observations/{obs}">{escape(credit)}</a>,
          <a href="{LICENCES[lic]}">licence</a></span></figcaption>
      </figure>"""


def page(p):
    a, b = SPECIES[p["a"]][0], SPECIES[p["b"]][0]
    keys = list(p["sources"])
    ref = lambda ks: "<sup>" + ",".join(f'<a href="#s{n}">{n}</a>' for n in sorted(keys.index(k) + 1 for k in ks)) + "</sup>"
    cell = lambda t: escape(t) if t else '<span class="muted">\u2013</span>'
    rows = "\n".join(
        f'        <tr><th scope="row">{escape(f)}{ref(ks)}</th><td data-label="{escape(a)}">{cell(ta)}</td>'
        f'<td data-label="{escape(b)}">{cell(tb)}</td></tr>'
        for f, ta, tb, ks in p["rows"])
    notes = "\n".join(f"      <li>{escape(t)}{ref(ks)}</li>" for t, ks in p["notes"])
    sources = "\n".join(f'      <li id="s{i}"><a href="{escape(u)}">{escape(n)}</a></li>'
                        for i, (n, u) in enumerate(p["sources"].values(), 1))
    deck_name, ids = p["deck"]
    title = f"{a} vs {b}: how to tell them apart"
    description = f"How to tell a {a} from a {b}: {p['quick']}"
    if len(description) > 160:
        description = description[:157].rsplit(" ", 1)[0] + "\u2026"
    more = "\n".join(f'      <li><a href="{q["slug"]}.html">{escape(title_of(q))}</a></li>'
                     for q in PAIRS if q is not p)
    return head(title, description, f"compare/{p['slug']}.html") + f"""  <main class="about-page compare-page">
    <p class="small muted"><a href="./">Tell them apart</a> \u00b7 {escape(p['region'])}</p>
    <h1>{escape(a)} vs {escape(b)}: how to tell them apart</h1>
    <p>{escape(p['intro'])}</p>
    <div class="compare-photos">
{figure(p['a'])}
{figure(p['b'])}
    </div>
    <div class="card compare-quick"><b>Check this first.</b> {escape(p['quick'])}</div>

    <h2>Side by side</h2>
    <table class="data compare-table">
      <thead><tr><th></th><th scope="col">{escape(a)}</th><th scope="col">{escape(b)}</th></tr></thead>
      <tbody>
{rows}
      </tbody>
    </table>

    <h2>Watch out for</h2>
    <ul>
{notes}
    </ul>

    <div class="card compare-practise">
      <h2>Practise this pair</h2>
      <p>Learn them for good on real iNaturalist photos: a small deck of the {escape(a)}, the {escape(b)} and
        their lookalikes, with spaced repetition so the ones you miss come back. Free, no sign-up.</p>
      <p><a class="btn primary big" href="{escape(deck_link(deck_name, ids))}">Practise this pair</a></p>
    </div>

    <h2>Sources</h2>
    <p class="small muted">Everything on this page comes from these guides. The small numbers show which.</p>
    <ol class="small">
{sources}
    </ol>

    <h2>More pairs</h2>
    <ul>
{more}
    </ul>
  </main>
  <script src="../static/local/visits.js"></script>
</body>
</html>
"""


def index():
    items = "\n".join(
        f'      <li><a href="{p["slug"]}.html">{escape(title_of(p))}</a> <span class="small muted">'
        f'\u00b7 {escape(p["region"])}</span></li>' for p in PAIRS)
    return head("Tell them apart: commonly confused species | Second Nature",
                "How to tell apart species people often mix up, from crows and rooks to monarchs and viceroys, "
                "with photos, side-by-side field marks and a deck to practise each pair.",
                "compare/") + f"""  <main class="about-page compare-page">
    <h1>Tell them apart</h1>
    <p>Species that people often mix up, side by side: what to check first, the differences, the exceptions,
      and a deck to practise each pair on real photos.</p>
    <ul>
{items}
    </ul>
    <p><a class="btn primary" href="../">Play Second Nature</a> <a class="btn" href="../about.html">About</a></p>
  </main>
  <script src="../static/local/visits.js"></script>
</body>
</html>
"""


def sitemap():
    urls = [SITE, SITE + "about.html", SITE + "compare/"] + [f"{SITE}compare/{p['slug']}.html" for p in PAIRS]
    locs = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- The pages search engines should know about. Submit this address in Google Search
     Console and Bing Webmaster Tools: https://dmarquand1.github.io/second-nature/sitemap.xml
     See docs/14-getting-found.md. Made by tools/build_compare.py: change that, not this file. -->
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{locs}
</urlset>
"""


def build():
    """Every file this makes, as {path: text}."""
    files = {OUT / f"{p['slug']}.html": page(p) for p in PAIRS}
    files[OUT / "index.html"] = index()
    files[WEB / "sitemap.xml"] = sitemap()
    return files


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for path, text in build().items():
        path.write_text(text, encoding="utf-8", newline="\n")
        print("wrote", path.relative_to(WEB.parent))
