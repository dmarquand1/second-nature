"""Tests for the website version (v0.4), which runs entirely in the browser.

1. test_browser_unit_tests opens web/tests.html (the JavaScript tests, with a
   pretend iNaturalist) and checks they all pass. You can also open that page
   yourself: http://127.0.0.1:8000/play/tests.html while the app is running.
2. test_website_end_to_end clicks through the real website screens, with the
   browser's requests to iNaturalist answered by the same fake as the Python tests.

Like test_ui.py these need Playwright, and skip if it isn't installed or your
computer blocks it.
"""
import json
import re
from urllib.parse import parse_qs, urlparse

import pytest

pytest.importorskip("playwright.sync_api")

from tests.conftest import FakeClient  # noqa: E402
from tests.test_ui import PNG, fresh_player, no_meet_cards, page, quiz_ready, server  # noqa: E402,F401  (fixtures)


def test_browser_unit_tests(page):
    page.goto(page.base + "/play/tests.html")
    page.wait_for_function("window.testResults && window.testResults.done", timeout=60000)
    res = page.evaluate("window.testResults")
    assert res["failed"] == 0, res["failures"]
    assert res["passed"] >= 20


_FAKE = FakeClient()


def _fake_inat(route):
    """Answer the browser's iNaturalist requests from the Python FakeClient."""
    fake = _FAKE
    u = urlparse(route.request.url)
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    path = u.path.removeprefix("/v1")
    if path in ("/taxa/autocomplete", "/taxa"):
        body = {"results": fake.autocomplete_taxa(q.get("q", ""))}
    elif m := re.fullmatch(r"/taxa/([\d,]+)", path):
        body = {"results": fake.taxa_by_ids([int(i) for i in m[1].split(",")])}
    elif path == "/places/autocomplete":
        body = {"results": fake.autocomplete_places(q.get("q", ""))}
    elif path == "/observations/species_counts":
        res = fake.species_counts(taxon_id=q.get("taxon_id") or None, per_page=500)
        body = {"results": res, "total_results": len(res)}
    elif path == "/identifications/similar_species":
        body = {"results": fake.similar_species(int(q["taxon_id"]))}
    elif path == "/observations":
        ids = [int(i) for i in q["taxon_id"].split(",")]
        res = fake.observations_many(ids) if "," in q["taxon_id"] else fake.observations(ids[0])
        body = {"results": res, "total_results": len(res)}
    else:
        return route.fulfill(status=404, body="{}")
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body),
                  headers={"Access-Control-Allow-Origin": "*"})


def test_website_end_to_end(page):
    calls = []
    page.route("https://api.inaturalist.org/**", lambda r: (calls.append(r.request.url), _fake_inat(r)))
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing")
    no_meet_cards(page)
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.goto(page.base + "/play/#/quiz/1")
    quiz_ready(page, ".choice")
    img = page.get_attribute("#main-img", "src")
    assert img.startswith("https://inaturalist-open-data.s3.amazonaws.com/"), img
    assert all("photo_license=" in c for c in calls if "/observations?" in c)
    # Photographer and licence are shown with the photo, and the map credits OpenStreetMap.
    assert "CC BY" in page.inner_text("#photo-credit") and "tester" in page.inner_text("#photo-credit")
    page.keyboard.press("1")
    page.wait_for_selector(".ratings", timeout=10000)
    # Progress is kept in the browser: reload and it's still there.
    page.goto(page.base + "/play/#/stats")
    page.wait_for_selector("text=Progress")
    assert page.evaluate("IQ.store.all('reviews').length") == 1
    page.goto(page.base + "/play/#/settings")
    page.wait_for_selector("#backup")
    with page.expect_download() as dl:
        page.click("#backup")
    data = json.loads(open(dl.value.path()).read())
    assert data["app"] == "inat-quiz" and len(data["tables"]["reviews"]) == 1


def wrong_key(page):
    """The key (1-6) of a wrong answer to the question on screen (website). Since 0.9.9 a
    right first answer to a new species counts as normal, so tests that want the
    "That was a new species" path pick a wrong one on purpose."""
    return str(page.evaluate("""() => {
        const shown = [...document.querySelectorAll('.choice')].map((b) => +b.dataset.id);
        const q = IQ.store.all('questions').filter((q) => !q.answered)
            .find((q) => JSON.stringify([...q.choices].sort()) === JSON.stringify([...shown].sort()));
        const right = IQ.store.get('cards', q.card_id).taxon_id;
        return shown.findIndex((id) => id !== right) + 1;
    }"""))


def right_key(page):
    """The key (1-6) of the right answer to the question on screen (website)."""
    return str(page.evaluate("""() => {
        const shown = [...document.querySelectorAll('.choice')].map((b) => +b.dataset.id);
        const q = IQ.store.all('questions').filter((q) => !q.answered)
            .find((q) => JSON.stringify([...q.choices].sort()) === JSON.stringify([...shown].sort()));
        return shown.indexOf(IQ.store.get('cards', q.card_id).taxon_id) + 1;
    }"""))


def _bubble(page, text):
    page.wait_for_function(f"document.querySelector('.guide-bubble') && "
                           f"document.querySelector('.guide-bubble').innerText.includes({text!r})", timeout=15000)


def test_starter_deck_and_guided_tour(page):
    """A first-time player gets an easy starter deck, and the tour walks them through a first question."""
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    fresh_player(page, "/play/#/")
    _bubble(page, "Welcome to Second Nature")
    assert "Starter: big cats of the world" in page.inner_text("#deck-list")
    assert page.evaluate("IQ.store.all('decks')[0].answer_source") == "deck"      # easy: answers from the deck only
    # The first question is prepared in the background before the player taps anything.
    page.wait_for_function("IQ.store.all('questions').length >= 1", timeout=20000)
    first = page.evaluate("IQ.store.all('questions')[0].id")
    page.click(".deck .btn.primary")                         # the tour waits for the player to do it
    # 0.9.5: a new species is guessed first, then met.
    page.wait_for_selector(".choice", timeout=20000)
    assert page.locator(".intro-card").count() == 0
    _bubble(page, "A real wildlife photo")
    page.click(".guide-bubble [data-next]")
    _bubble(page, "What is it?")
    page.wait_for_selector(".choice:not([disabled])")
    page.keyboard.press(wrong_key(page))                     # a wrong first answer
    page.wait_for_function(f"IQ.store.get('questions', {first}).answered", timeout=10000)   # it was that question
    _bubble(page, "That was a new species")                   # a wrong first answer doesn't count
    assert page.locator(".ratings").count() == 0
    page.click("#warmup-next")                                # "Meet the ..."
    _bubble(page, "Meet the species")
    assert page.locator(".intro-card").count() == 1
    page.click("#intro-go")                                  # then "often confused with"
    page.wait_for_selector(".intro-card.step-2")
    page.click("#intro-go")
    page.wait_for_selector(".choice", timeout=20000)
    _bubble(page, "It remembers for you")
    page.click(".guide-bubble [data-next]")
    _bubble(page, "Your progress stays with you")
    page.click(".guide-bubble [data-next]")
    _bubble(page, "Make your own decks")
    page.click(".guide-bubble [data-next]")                  # "Let's go"
    assert page.locator(".guide-bubble").count() == 0
    assert page.evaluate("localStorage.getItem('sn.tutorialSeen')") == "1"
    page.goto(page.base + "/play/#/")                         # not again, and no second starter deck
    page.wait_for_selector(".deck")
    page.wait_for_timeout(400)
    assert page.locator(".guide-bubble").count() == 0
    assert page.evaluate("IQ.store.all('decks').length") == 1


def test_tour_can_be_skipped_and_survives_a_reload(page):
    page.route("https://api.inaturalist.org/**", _fake_inat)
    fresh_player(page, "/play/#/")
    _bubble(page, "Welcome")
    page.reload()                                             # carries on where it was
    _bubble(page, "Welcome")
    page.click(".guide-bubble [data-skip]")
    assert page.locator(".guide-bubble").count() == 0
    page.reload()
    page.wait_for_selector(".deck")
    page.wait_for_timeout(400)
    assert page.locator(".guide-bubble").count() == 0        # skipped for good, starter deck kept
    page.goto(page.base + "/play/#/settings")
    page.click("#tour")                                       # ...but can be replayed
    _bubble(page, "Welcome")


def test_tapping_new_deck_in_the_welcome_tour_starts_the_new_deck_tour(page):
    page.route("https://api.inaturalist.org/**", _fake_inat)
    fresh_player(page, "/play/#/")
    _bubble(page, "Welcome")
    n = page.evaluate("Tutorial.TOURS.intro.steps.length")
    page.evaluate(f"localStorage.setItem('sn.tourStep', '{n - 1}')")   # jump to the last step
    page.reload()
    _bubble(page, "Make your own decks")
    page.click(".topbar nav a[href='#/new']")                 # tap the highlighted New deck
    _bubble(page, "give it a name")                           # the New deck tour takes over
    assert page.evaluate("localStorage.getItem('sn.tutorialSeen')") == "1"


def test_tour_bubble_stays_out_of_the_way_on_a_phone(page):
    page.set_viewport_size({"width": 390, "height": 844})
    page.route("https://api.inaturalist.org/**", _fake_inat)
    fresh_player(page, "/play/#/")
    _bubble(page, "Welcome")
    page.wait_for_timeout(600)                                # let the scroll settle
    b = page.locator(".guide-bubble").bounding_box()
    t = page.locator(".deck .btn.primary").bounding_box()
    nav = page.locator(".topbar nav").bounding_box()
    assert b["y"] + b["height"] <= t["y"] or b["y"] >= t["y"] + t["height"], "bubble doesn't cover the button"
    assert b["y"] >= 0 and b["y"] + b["height"] <= nav["y"] + 1, "bubble on screen, above the menu"


def test_interrupted_deck_build_carries_on(page):
    """A phone closed the tab while the deck was being built: next time, it carries on."""
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.goto(page.base + "/play/#/")
    page.wait_for_selector("#app")
    page.evaluate("""async () => {
      const S = IQ.store;
      await api.get('/api/decks');                                   // start the website's backend
      const d = await S.insert('decks', { name: 'Thrushes', source_type: 'list', source_params: {}, num_choices: 4,
                                          new_per_day: 20, created_at: IQ.util.now() });
      const t = { id: 12716, name: 'Turdus merula', rank: 'species' };
      await IQ.taxa.upsert(t);
      await S.insert('cards', { deck_id: d.id, taxon_id: 12716, added_at: IQ.util.now(), ...IQ.fsrs.newCard() });
      await S.insert('jobs', { kind: 'build', deck_id: d.id, status: 'running', resume_from: 1,
        params: { source_type: 'list', species: ['Turdus merula', 'Song Thrush', 'Redwing'] },
        done: 1, total: 3, created_at: IQ.util.now() });
    }""")
    page.reload()                                             # like opening the site again
    page.wait_for_selector(".deck")
    page.wait_for_function("IQ.store.where('cards', () => true).length === 3", timeout=15000)
    jobs = page.evaluate("IQ.store.all('jobs').filter(j => j.kind === 'build').map(j => [j.status, j.params.species.length])")
    assert jobs[-1] == ["done", 2]                            # only the names it hadn't got to


def test_intervals_inflated_by_practice_are_put_right(page):
    """Before 0.5.4, answering one species Easy again and again (tiny deck, practice) pushed it
    years away. Opening the site again re-runs its answers with the new rule."""
    page.goto(page.base + "/play/#/")
    page.wait_for_selector("#app")
    days = page.evaluate("""async () => {
      const S = IQ.store, F = IQ.fsrs, f = F.make();
      await api.get('/api/decks');
      const d = await S.insert('decks', { name: 'Lions', source_type: 'list', source_params: {}, num_choices: 4,
                                          new_per_day: 20, created_at: IQ.util.now() });
      let st = F.newCard(), t = IQ.util.now() - 3600;
      const c = await S.insert('cards', { deck_id: d.id, taxon_id: 41964, added_at: t, ...st });
      for (let i = 0; i < 6; i++, t += 120) {               // the old way: every Easy counted
        await S.insert('reviews', { deck_id: d.id, card_id: c.id, question_id: 1000 + i, correct: 1, rating: 4,
                                    reviewed_at: t, card_before: { state: st.state } });
        st = f.review(st, 4, t);
      }
      await S.update('cards', c.id, st);
      localStorage.removeItem('sn.replayed054');
      return (st.due - IQ.util.now()) / 86400;
    }""")
    assert days > 1000
    page.reload()
    page.wait_for_selector("#app")
    page.wait_for_function("IQ.ready && IQ.store.all('cards').length === 1")
    page.evaluate("IQ.ready")
    after = page.evaluate("(IQ.store.all('cards')[0].due - IQ.util.now()) / 86400")
    assert after < 20                                         # back to what one Easy gives


def test_meet_a_new_species_first(page):
    """0.9.5: a new species is guessed first (that guess doesn't count), then met: photos and
    description, then its lookalikes side by side."""
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing\nFieldfare")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.goto(page.base + "/play/#/quiz/1")
    # 0.9.5: guess first, then meet it. The question comes first, marked as a new species.
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)
    assert page.locator(".intro-card").count() == 0
    page.keyboard.press(wrong_key(page))                                  # wrong first time: no ratings
    page.wait_for_selector("#warmup-next", timeout=5000)
    reveal = page.inner_text(".reveal")
    assert page.locator(".ratings").count() == 0 and "That was a new species" in reveal and "doesn't count" in reveal
    assert "Meet the" in page.inner_text("#warmup-next")
    assert page.evaluate("IQ.store.all('reviews').length") == 0
    page.keyboard.press("Enter")                                          # "Meet the ..."
    page.wait_for_selector(".intro-card", timeout=5000)
    card = page.inner_text(".intro-card")
    # Two steps (0.9.1): first the species itself...
    assert "New species" in card and "is a bird" in card and "Often confused with" not in card
    assert page.locator(".intro-photos img").count() >= 1
    assert page.get_attribute(".intro-card a[href*='inaturalist.org/taxa/']", "target") == "_blank"
    page.keyboard.press("1")                                              # answer keys do nothing here
    assert page.locator(".ratings").count() == 0
    page.keyboard.press("Enter")                                          # "Next: often confused with"
    card = page.inner_text(".intro-card")                                 # ...then its lookalikes
    assert "Often confused with" in card and "is a bird" not in card
    assert page.locator(".lookalikes figure").count() >= 2                 # this one + at least one lookalike
    page.keyboard.press("Enter")                                          # "Got it, carry on"
    # The next species is being prepared behind the deck's warm-up (the test clicks through
    # in a second or two, far faster than anyone reads the meet card), so allow it time.
    page.wait_for_selector(".choice:not([disabled]), #intro-go", timeout=20000)


def test_right_first_time_counts(page):
    """0.9.9: a right first answer to a new species counts as normal (rated, in the stats),
    and then you meet the species."""
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing\nFieldfare")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.goto(page.base + "/play/#/quiz/1")
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)
    page.keyboard.press(right_key(page))
    page.wait_for_selector(".ratings", timeout=5000)
    reveal = page.inner_text(".reveal")
    assert "Correct!" in reveal and "New species!" in reveal and "doesn't count" not in reveal and "guess" not in reveal
    assert page.locator("#warmup-next").count() == 0
    assert page.evaluate("IQ.store.all('reviews').length") == 1           # it counts
    page.keyboard.press("Enter")                                          # keep the suggested rating
    page.wait_for_selector(".intro-card.step-1", timeout=5000)            # then meet it
    page.keyboard.press("Enter")
    page.wait_for_selector(".intro-card.step-2")
    page.keyboard.press("Enter")
    page.wait_for_selector(".choice:not([disabled]), #intro-go", timeout=20000)
    assert page.evaluate("IQ.store.all('reviews').length") == 1


def test_new_deck_tour(page):
    """The first visit to New deck walks through the form; it can be skipped."""
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.goto(page.base + "/play/#/")
    page.evaluate("localStorage.removeItem('sn.deckTourSeen')")
    page.goto(page.base + "/play/#/new")
    _bubble(page, "Make your own deck")
    page.click(".guide-bubble [data-next]")
    _bubble(page, "Where do the species come from?")
    page.check("input[name=source_type][value=taxon]")
    page.click(".guide-bubble [data-next]")
    _bubble(page, "Pick a group")                             # follows what the player chose
    page.click(".guide-bubble [data-next]")
    _bubble(page, "Optional: focus on a place")
    page.click(".guide-bubble [data-next]")
    _bubble(page, "Fine-tune it")
    page.click(".guide-bubble [data-next]")
    _bubble(page, "Create it")
    page.click(".guide-bubble [data-next]")                   # "Got it"
    assert page.locator(".guide-bubble").count() == 0
    assert page.evaluate("localStorage.getItem('sn.deckTourSeen')") == "1"
    page.goto(page.base + "/play/#/")
    page.goto(page.base + "/play/#/new")
    page.wait_for_selector("#deck-form")
    page.wait_for_timeout(400)
    assert page.locator(".guide-bubble").count() == 0        # only the first time
    # Skipping (or leaving the page) ends it too.
    page.evaluate("localStorage.removeItem('sn.deckTourSeen')")
    page.reload()
    _bubble(page, "Make your own deck")
    page.click(".guide-bubble [data-skip]")
    assert page.evaluate("localStorage.getItem('sn.deckTourSeen')") == "1"


def test_phone_layout(page):
    """On a phone the answers come straight after the photo, and the menu is a bar at the bottom."""
    page.set_viewport_size({"width": 390, "height": 844})
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.goto(page.base + "/play/#/quiz/1")
    quiz_ready(page, ".choice")
    # Photo and all the answers on one screen (0.8.1); the map is below the answers (0.9.2: in
    # the photo's corner it was too small), so you scroll down to see it.
    choices = page.locator(".choices").bounding_box()
    assert choices["y"] + choices["height"] <= 844 - 56, "all four answers above the menu"
    assert "Oxford" in page.inner_text(".photo-meta"), "place written on the photo"
    m = page.locator(".side .choices + #map.map-below").bounding_box()
    assert m and m["y"] >= choices["y"] + choices["height"] and m["width"] >= 300 and m["height"] >= 200, "big map below the answers"
    # The result slides up from the bottom, in view, above the menu.
    page.locator(".choice").first.click()
    page.wait_for_selector("#reveal.sheet.open")
    page.wait_for_timeout(300)
    sheet = page.locator("#reveal.sheet").bounding_box()
    assert sheet["y"] >= 0 and sheet["y"] + sheet["height"] <= 844 - 50, "result fully in view"
    nav = page.locator(".topbar nav").bounding_box()
    assert nav["y"] + nav["height"] >= 844 - 2, "menu along the bottom"
    assert page.evaluate("document.documentElement.scrollWidth") <= 390, "nothing wider than the screen"


def test_welcome_tour_not_shown_to_players_with_decks(page):
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.evaluate("localStorage.clear(); localStorage.setItem('sn.testInit', '1')")   # never seen a tour
    page.goto(page.base + "/play/#/")
    page.wait_for_selector(".deck")
    page.wait_for_timeout(300)
    assert page.locator(".guide-bubble").count() == 0
    assert page.evaluate("IQ.store.all('decks').length") == 1          # no starter deck either


def test_whats_new_page(page):
    """Returning players see a dot on "What's new" until they've looked; new players don't."""
    page.goto(page.base + "/play/#/stats")
    page.wait_for_selector("#nav-updates")
    assert "has-news" in page.get_attribute("#nav-updates", "class")       # never looked: dot shown
    page.click("#nav-updates")
    page.wait_for_selector(".update")
    assert "New species order" in page.inner_text("#app")
    assert "has-news" not in (page.get_attribute("#nav-updates", "class") or "")
    page.reload()
    page.wait_for_selector("#nav-updates")
    assert "has-news" not in (page.get_attribute("#nav-updates", "class") or "")
    # A brand-new player who finishes or skips the tour isn't shown the dot.
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.evaluate("localStorage.clear(); localStorage.setItem('sn.testInit', '1')")
    page.goto(page.base + "/play/#/")
    page.wait_for_selector(".guide-bubble [data-skip]")
    page.click(".guide-bubble [data-skip]")
    assert "has-news" not in (page.get_attribute("#nav-updates", "class") or "")


def test_new_species_order_on_edit_page(page):
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.goto(page.base + "/play/#/new")
    page.evaluate("localStorage.setItem('sn.tutorialSeen', '1')")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush")
    # The extra settings are tucked away under "More options", closed at first.
    assert not page.is_visible("select[name=new_order]")
    assert "20 new a day · 4 choices" in page.inner_text("#more-options summary")
    page.click("#more-options summary")
    page.select_option("select[name=new_order]", "rare")
    assert "order: rare species first" in page.inner_text("#more-options summary").lower()
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    assert page.evaluate("IQ.store.get('decks', 1).new_order") == "rare"
    assert page.evaluate("IQ.store.get('decks', 1).num_choices") == 4         # the default
    page.goto(page.base + "/play/#/deck/1/edit")
    page.wait_for_selector("#e-order")
    assert page.input_value("#e-order") == "rare"
    page.select_option("#e-order", "grouped")
    page.click("#save")
    page.wait_for_function("IQ.store.get('decks', 1).new_order === 'grouped'")


def test_laptop_question_fits_one_screen(page):
    """0.8.1: on a small laptop screen the photo, place and all the answers fit without scrolling,
    and the result panel slides up from the bottom without hiding the answers."""
    page.set_viewport_size({"width": 1366, "height": 650})
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing")
    no_meet_cards(page)
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.goto(page.base + "/play/#/quiz/1")
    quiz_ready(page, ".choice")
    page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.scrollHeight - innerHeight") <= 2, "no scrolling"
    page.locator(".choice").first.click()
    page.wait_for_selector("#reveal.sheet.open")
    page.wait_for_timeout(300)
    sheet = page.locator("#reveal.sheet").bounding_box()
    last = page.locator(".choice").last.bounding_box()
    assert sheet["y"] + sheet["height"] <= 650 + 1, "result fully in view"
    assert last["y"] + last["height"] <= sheet["y"] + 1, "answers still visible above the result"


def test_meet_card_fits_one_screen(page):
    """0.8.1: the meet card fits on one screen; 0.9.1: in two steps (the species, then
    "Often confused with"), each on one screen with big photos."""
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing\nFieldfare")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    for w, h in ((1366, 650), (390, 844)):
        page.set_viewport_size({"width": w, "height": h})
        page.goto(page.base + "/play/#/quiz/1")
        page.reload()                                    # the same page again: start afresh
        page.wait_for_selector(".choice:not([disabled])", timeout=20000)
        page.keyboard.press(wrong_key(page))             # a new species: asked first (0.9.5), then met
        page.wait_for_selector("#warmup-next", timeout=5000)
        page.keyboard.press("Enter")
        page.wait_for_selector(".intro-card.step-1", timeout=20000)
        page.wait_for_timeout(300)
        assert page.evaluate("document.documentElement.scrollHeight - innerHeight") <= 2, f"no scrolling at {w}x{h}"
        for sel in (".intro-photos img", ".intro-summary", "#intro-go"):
            box = page.locator(sel).first.bounding_box()
            assert box and box["y"] + box["height"] <= h, f"{sel} in view at {w}x{h}"
        page.keyboard.press("Enter")
        page.wait_for_selector(".intro-card.step-2")
        page.wait_for_timeout(200)
        assert page.evaluate("document.documentElement.scrollHeight - innerHeight") <= 2, f"no scrolling at {w}x{h}"
        for sel in (".intro-right h3", ".lookalikes figure:last-child figcaption", "#intro-go"):
            box = page.locator(sel).first.bounding_box()
            assert box and box["y"] + box["height"] <= h, f"{sel} in view at {w}x{h}"
        img = page.locator(".lookalikes img").first.bounding_box()
        assert img["height"] >= 150, f"lookalike photos big enough at {w}x{h}: {img}"


def test_phone_never_scrolls_sideways(page):
    """0.9.0: on an iPhone the page could be wider than the screen (the photo's own width and
    long names, credits and places stretched it), so you had to scroll sideways to see the answers."""
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.route("https://img.test/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.check("input[name=source_type][value=list]")
    page.fill("input[name=name]", "Thrushes")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing\nFieldfare")
    page.click("#more-options summary")
    page.uncheck("input[name=introduce_new]")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(page.base + "/play/#/quiz/1")
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)
    # Safari counts a photo's full pixel width when sizing the page's column (Chrome doesn't):
    # make Chrome do the same, so this test catches what Dan saw on his iPhone.
    page.add_style_tag(content=".main-photo img { min-width: 600px; }")
    page.evaluate("""() => {
        document.getElementById('photo-credit').textContent =
            'Photo: (c) Somebody With A Long Name, some rights reserved (CC BY-NC-SA), uploaded by Somebody With A Long Name · CC BY-NC-SA · via iNaturalist';
        document.querySelector('.photo-meta').textContent = '📍 9CHR+8X, Coventry CV4 7ES, United Kingdom · 2 December 2026';
        document.querySelectorAll('.choice').forEach((b, i) => { if (i % 2) b.innerHTML =
            '<kbd>2</kbd> <span class="common">Black-throated Thrush</span> <i class="sci">Turdus atrogularis atrogularisssssssss</i>'; });
        window.dispatchEvent(new Event('resize'));
    }""")
    page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
    for sel in (".choice", ".main-photo", "#photo-credit"):
        for i in range(page.locator(sel).count()):
            box = page.locator(sel).nth(i).bounding_box()
            assert box["x"] >= 0 and box["x"] + box["width"] <= 390 + 1, f"{sel} {i} {box}"
    page.locator(".choice").first.click()
    page.wait_for_selector(".sheet.open", timeout=5000)
    page.wait_for_timeout(400)
    assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
    box = page.locator("#reveal").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 391
    # 0.15.0: every other page too (the Stats page's table of decks used to push it wider).
    page.keyboard.press("Enter")
    for h in ("#/", "#/stats", "#/deck/1", "#/deck/1/edit", "#/new", "#/gallery", "#/daily", "#/daily/past",
              "#/settings", "#/updates", "#/nowhere"):
        page.goto(page.base + "/play/" + h)
        page.wait_for_timeout(700)
        assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0, h


def test_small_wording_fixes(page):
    """0.15.0 polish: a page that doesn't exist offers a way back; Stats says "1 day studied" and
    "under 1 min" rather than "1 days" and "0 min"."""
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/nowhere")
    page.wait_for_selector("text=Page not found")
    page.click("text=Your decks")
    page.wait_for_url("**/#/")
    page.evaluate("""async () => {
        const d = await IQ.store.insert('decks', { name: 'D', source_type: 'list', source_params: {}, num_choices: 4,
                                                   new_per_day: 20, created_at: IQ.util.now() });
        const c = await IQ.store.insert('cards', { deck_id: d.id, taxon_id: 1, added_at: IQ.util.now(), ...IQ.fsrs.newCard() });
        await IQ.store.insert('reviews', { deck_id: d.id, card_id: c.id, question_id: 1, correct: 1, rating: 3,
                                           response_ms: 5000, reviewed_at: IQ.util.now(), card_before: { state: 0 } });
    }""")
    page.goto(page.base + "/play/#/stats")
    page.wait_for_selector(".tiles")
    tiles = page.inner_text(".tiles")
    assert "1 day studied" in tiles and "under 1 min" in tiles, tiles


def test_loading_bar_while_the_photo_downloads(page):
    """0.9.3: while a question is prepared, a bar shows real steps (finding a photo, then
    downloading it) and the question appears only once its photo is there."""
    page.route("https://api.inaturalist.org/**", _fake_inat)
    held = []
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**", lambda r: held.append(r))   # a slow photo
    page.route("https://img.test/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.check("input[name=source_type][value=list]")
    page.fill("input[name=name]", "Thrushes")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing")
    page.click("#more-options summary")
    page.uncheck("input[name=introduce_new]")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.goto(page.base + "/play/#/quiz/1")
    page.wait_for_selector(".loading-box", state="visible", timeout=20000)
    page.wait_for_function("document.querySelector('.loading-text')?.textContent.includes('Downloading the photo')",
                           timeout=20000)
    page.wait_for_timeout(800)
    width = page.evaluate("parseFloat(document.querySelector('.lbar span').style.width)")
    assert 60 < width < 95, width                        # moving, but not claiming to be done
    assert page.locator(".choice").count() == 0          # no question with a black box for a photo
    for r in held:
        r.fulfill(status=200, content_type="image/png", body=PNG)
    page.unroute("https://inaturalist-open-data.s3.amazonaws.com/**")
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.wait_for_selector(".choice:not([disabled])", timeout=5000)
    assert page.locator(".loading-box").count() == 0


def test_spaced_repetition_tuned_to_you(page):
    """0.15.0: with enough answers, FSRS's weights are tuned to the player, by itself when the
    page opens or with Tune now on Settings; kept after a reload; undone with one button."""
    page.goto(page.base + "/play/#/settings")
    page.wait_for_selector("#tune-status")
    assert "Using the standard settings" in page.inner_text("#tune-status")
    assert page.is_disabled("#tune-now")
    # A pretend history: 150 species over 8 months, by someone who forgets faster than average.
    page.evaluate("""async () => {
        const F = IQ.fsrs, app = F.make(F.DEFAULT_W), truth = F.make(F.DEFAULT_W.map((v, i) => (i < 4 ? v * 0.3 : v)));
        let x = 7; const dice = () => { x = (Math.imul(x, 1664525) + 1013904223) >>> 0; return x / 4294967296; };
        const reviews = [], t0 = IQ.util.now() - 240 * 86400;
        for (let c = 1; c <= 150; c++) {
            let st = F.newCard(), tr = F.newCard(), t = t0 + c * 3600;
            while (t < t0 + 240 * 86400) {
                const p = tr.stability == null ? 0.7 : truth.retrievability((t - tr.last_review) / 86400, tr.stability);
                const rating = dice() < p ? 3 : 1;
                reviews.push({ id: reviews.length + 1, deck_id: 1, card_id: c, question_id: reviews.length + 1, rating,
                               correct: rating > 1 ? 1 : 0, reviewed_at: t, card_before: { state: st.state } });
                st = IQ.scheduler.scheduleWith(app, st, rating, t); tr = truth.review(tr, rating, t); t = st.due;
            }
        }
        await IQ.store.putMany("reviews", reviews);
    }""")
    # Opening the site again tunes by itself, in the background.
    page.reload()
    page.wait_for_function("IQ.tune && IQ.tune.saved()", timeout=30000)
    assert page.evaluate("JSON.stringify(IQ.scheduler.fsrs.w) === JSON.stringify(IQ.tune.saved().w)")
    assert page.evaluate("JSON.stringify(IQ.scheduler.fsrs.w) !== JSON.stringify(IQ.fsrs.DEFAULT_W)")
    page.goto(page.base + "/play/#/stats")
    page.goto(page.base + "/play/#/settings")
    page.wait_for_selector("#tune-status")
    status = page.inner_text("#tune-status")
    assert "Tuned to you" in status and "better than the standard settings" in status, status
    # Undo it, then tune again by hand.
    page.click("#tune-reset")
    page.wait_for_selector("#tune-status:has-text('enough')")
    assert page.evaluate("JSON.stringify(IQ.scheduler.fsrs.w) === JSON.stringify(IQ.fsrs.DEFAULT_W)")
    assert not page.is_checked("#tune-auto")
    page.click("#tune-now")
    page.wait_for_selector("#tune-status:has-text('Tuned to you')", timeout=30000)
    page.reload()
    page.wait_for_function("IQ.tune && IQ.tune.saved() && JSON.stringify(IQ.scheduler.fsrs.w) === JSON.stringify(IQ.tune.saved().w)")
