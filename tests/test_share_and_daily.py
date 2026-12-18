"""Share a deck as a link, and the daily challenge (0.10.0), on the website version.

The JavaScript tests in web/tests.html check the details (the word filter, packing species
into a link, everyone getting the same daily set); these click through the real screens.
Like test_web.py they need Playwright and skip if it can't run.

Set SN_SCREENSHOTS=some/folder to save pictures of each screen (laptop and phone sizes).
"""
import os

import pytest

pytest.importorskip("playwright.sync_api")

from tests.test_ui import PNG, page, server  # noqa: E402,F401  (fixtures)
from tests.test_web import _fake_inat  # noqa: E402

SHOTS = os.environ.get("SN_SCREENSHOTS")
LAPTOP, PHONE = {"width": 1280, "height": 720}, {"width": 390, "height": 844}


def _shot(page, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        page.screenshot(path=os.path.join(SHOTS, f"{name}.png"))


def _fits(page):
    """Nothing to scroll: the page is no taller than the window."""
    return page.evaluate("document.documentElement.scrollHeight <= window.innerHeight + 2")


def _answers_in_view(page):
    """Phones: the photo and all the answers fit the screen (the map sits below them, as in the quiz)."""
    return page.evaluate("""() => {
        const nav = document.querySelector('.topbar nav').getBoundingClientRect();
        const bottom = Math.max(...[...document.querySelectorAll('.choice')].map((b) => b.getBoundingClientRect().bottom));
        return bottom <= Math.min(window.innerHeight, nav.top > 0 ? nav.top : window.innerHeight) + 1;
    }""")


def _offline_inat(page):
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.route("https://img.test/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.route("https://tile.openstreetmap.org/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))


def _thrush_deck(page, name="Thrushes"):
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", name)
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing\nFieldfare")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_function("IQ.store.all('cards').length === 4", timeout=15000)


def test_share_a_deck_link_and_add_it(page):
    _offline_inat(page)
    _thrush_deck(page, "My thrushes")
    page.goto(page.base + "/play/#/deck/1")
    page.click("#share-btn")
    url = page.input_value("#share-url")
    assert "#/shared?" in url and "n=My+thrushes" in url
    page.set_viewport_size(LAPTOP)
    _shot(page, "share-laptop")
    # Someone else opens it: a new browser profile, so wipe this one first.
    page.evaluate("IQ.store.wipe()")
    page.goto(page.base + "/play/#/" + url.split("#/", 1)[1])
    page.wait_for_selector("#shared-add")
    assert "My thrushes" in page.inner_text(".shared-card") and "4 species" in page.inner_text(".shared-card")
    page.wait_for_selector(".shared-preview figure")
    _shot(page, "shared-open-laptop")
    assert _fits(page)
    page.set_viewport_size(PHONE)
    _shot(page, "shared-open-phone")
    assert _fits(page)
    page.click("#shared-add")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_function("IQ.store.all('cards').length === 4", timeout=15000)
    deck = page.evaluate("IQ.store.all('decks')[0]")
    assert deck["name"] == "My thrushes" and deck["source_params"]["shared"]
    # Opening the same link again says you have it already.
    page.goto(page.base + "/play/#/" + url.split("#/", 1)[1])
    page.wait_for_selector("text=You already have it")


def test_a_rude_deck_name_never_reaches_anyone(page):
    _offline_inat(page)
    _thrush_deck(page, "f.u.c.k birds")
    page.goto(page.base + "/play/#/deck/1")
    page.click("#share-btn")
    assert "n=Shared+deck" in page.input_value("#share-url")
    assert "didn't pass the word filter" in page.inner_text(".share-box")
    # A link typed by hand gets checked when it's opened, too.
    page.goto(page.base + "/play/#/shared?v=1&n=sh1t%20d3ck&s=1.1.2")
    page.wait_for_selector(".shared-card h1")
    assert page.inner_text(".shared-card h1") == "Shared deck"
    page.goto(page.base + "/play/#/shared?v=1&n=hello&s=nonsense!")
    page.wait_for_selector("text=This deck link doesn't work")


def _daily_with_fake_theme(page):
    page.evaluate("""() => {
        Daily.themesForTests = [{ id: "thrushes", name: "Thrushes of the world", icon: "🐦", taxon: "Turdidae", limit: 30 }];
        Daily.resolveForTests = async () => ({ taxon: { id: 12705 }, place: null });
        localStorage.removeItem(Daily.KEY); localStorage.removeItem(Daily.RESULTS);
    }""")


def test_daily_challenge_play_and_share(page):
    _offline_inat(page)
    page.goto(page.base + "/play/#/stats")
    page.wait_for_selector("text=Progress")
    _daily_with_fake_theme(page)
    page.set_viewport_size(LAPTOP)
    page.evaluate("location.hash = '#/daily'")
    page.wait_for_selector("#daily-go")
    assert "Thrushes of the world" in page.inner_text(".daily-start")
    _shot(page, "daily-start-laptop")
    page.click("#daily-go")
    n, total = 0, 1
    while n < total:
        page.wait_for_selector(".choice:not([disabled])", timeout=20000)
        total = page.evaluate("Daily.total(JSON.parse(localStorage.getItem(Daily.KEY)))")
        if n == 0:
            assert _fits(page)
            _shot(page, "daily-question-laptop")
        if n == 2:
            page.reload()                      # carries on where it was
            page.wait_for_selector(".choice:not([disabled])", timeout=20000)
            assert "3 of" in page.inner_text("#score")
            page.set_viewport_size(PHONE)
            page.wait_for_timeout(400)         # the layout settles after the resize
            _shot(page, "daily-question-phone")
            assert _answers_in_view(page)
        page.keyboard.press("1" if n % 2 else "2")
        page.wait_for_selector("#daily-next")
        if n == 0:
            _shot(page, "daily-answer-laptop")
            assert _fits(page)
        if n == 2:
            _shot(page, "daily-answer-phone")
        page.keyboard.press("Enter")
        n += 1
    page.wait_for_selector(".daily-result")
    text = page.inner_text(".daily-result")
    assert "out of" in text
    _shot(page, "daily-result-phone")
    assert _fits(page)
    page.set_viewport_size(LAPTOP)
    _shot(page, "daily-result-laptop")
    share = page.evaluate("Daily.shareText(JSON.parse(localStorage.getItem(Daily.KEY)))")
    assert share.startswith("Second Nature daily #") and "Thrushes of the world" in share and "#/daily" in share
    # Nothing touched the decks or the spaced repetition.
    assert page.evaluate("IQ.store.all('reviews').length") == 0
    # One go a day: coming back shows the result, and the Decks page says so.
    page.goto(page.base + "/play/#/daily")
    page.wait_for_selector(".daily-result")
    page.goto(page.base + "/play/#/")
    page.wait_for_selector(".daily-teaser")
    assert "Your result" in page.inner_text(".daily-teaser")


def test_daily_challenge_in_the_local_app(page):
    """The local app has no iNaturalist client in the browser: the challenge asks iNaturalist directly."""
    _offline_inat(page)
    page.goto(page.base + "/#/stats")
    page.wait_for_selector("text=Progress")
    _daily_with_fake_theme(page)
    page.evaluate("location.hash = '#/daily'")
    page.click("#daily-go")
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)
    page.keyboard.press("1")
    page.wait_for_selector("#daily-next")


def test_share_a_deck_from_the_local_app_points_at_the_website(page):
    _offline_inat(page)
    page.goto(page.base + "/#/new")
    page.fill("input[name=name]", "Local thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_selector("text=species added", timeout=15000)
    page.click("#share-btn")
    assert page.input_value("#share-url").startswith("https://dmarquand1.github.io/second-nature/#/shared?")


def test_daily_challenge_with_a_worldwide_theme(page):
    """0.10.2: a theme from static/daily-themes.json is a worldwide group, given by its iNaturalist id."""
    _offline_inat(page)
    page.goto(page.base + "/play/#/stats")
    page.wait_for_selector("text=Progress")
    page.evaluate("""() => {
        Daily.worldForTests = Array.from({ length: 8 }, () => ({ id: "t12705", taxon_id: 12705, name: "Thrushes of the world", icon: "🐦" }));
        Daily.todayForTests = "2026-12-06";            // challenge #2
        localStorage.removeItem(Daily.KEY);
    }""")
    page.evaluate("location.hash = '#/daily'")
    page.wait_for_selector("#daily-go")
    text = page.inner_text(".daily-start")
    assert "#2" in text and "Thrushes of the world" in text and "all over the world" in text
    page.click("#daily-go")
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)


def test_daily_challenge_with_a_country_theme(page):
    """0.10.4: a broad group in one country ("Birds of Sri Lanka"): species and photos from that place only."""
    seen = []
    page.on("request", lambda r: seen.append(r.url) if "species_counts" in r.url else None)
    _offline_inat(page)
    page.goto(page.base + "/play/#/stats")
    page.wait_for_selector("text=Progress")
    page.evaluate("""() => {
        Daily.worldForTests = Array.from({ length: 8 }, () => ({ id: "p7t12705", taxon_id: 12705, place_id: 6857,
            place: "Sri Lanka", name: "Thrushes of Sri Lanka", icon: "🐦", level: "medium" }));
        Daily.todayForTests = "2026-12-06";
        localStorage.removeItem(Daily.KEY);
    }""")
    page.evaluate("location.hash = '#/daily'")
    page.wait_for_selector("#daily-go")
    text = page.inner_text(".daily-start")
    assert "Thrushes of Sri Lanka" in text and "all seen in Sri Lanka" in text and "all over the world" not in text
    page.click("#daily-go")
    page.wait_for_selector(".choice:not([disabled])", timeout=20000)
    assert any("place_id=6857" in u and "introduced=false" in u for u in seen)


def test_past_challenges(page):
    """0.14.0: every day since #1 in a list; a past one plays like today's, marked late, outside the streak."""
    _offline_inat(page)
    page.goto(page.base + "/play/#/stats")
    page.wait_for_selector("text=Progress")
    page.evaluate("""() => {
        Daily.worldForTests = Array.from({ length: 8 }, (_, i) => ({ id: "t" + i, taxon_id: 12705, name: "Thrushes " + (i + 1), icon: "🐦", level: "easy" }));
        Daily.todayForTests = "2026-12-08";            // challenge #4
        [Daily.KEY, Daily.RESULTS, Daily.PAST].forEach((k) => localStorage.removeItem(k));
    }""")
    page.set_viewport_size(LAPTOP)
    page.evaluate("location.hash = '#/daily/past'")
    page.wait_for_selector(".daily-day")
    assert page.locator(".daily-day").count() == 4
    assert "Today" in page.locator(".daily-day").first.inner_text()
    _shot(page, "daily-past-laptop")
    page.locator(".daily-day").nth(2).click()      # challenge #2
    page.wait_for_url("**/#/daily/2")
    page.wait_for_selector("#daily-go")
    text = page.inner_text(".daily-start")
    assert "#2" in text and "streak" in text
    page.click("#daily-go")
    n, total = 0, 1
    while n < total:
        page.wait_for_selector(".choice:not([disabled])", timeout=20000)
        total = page.evaluate("Daily.total(JSON.parse(localStorage.getItem(Daily.PAST))['2026-12-06'])")
        page.keyboard.press("1")
        page.wait_for_selector("#daily-next")
        page.keyboard.press("Enter")
        n += 1
    page.wait_for_selector(".daily-result")
    assert "Played late" in page.inner_text(".daily-result")
    assert page.evaluate("Daily.streak()") == 0
    assert page.evaluate("Daily.shareText(JSON.parse(localStorage.getItem(Daily.PAST))['2026-12-06'])").endswith("#/daily/2")
    assert page.evaluate("localStorage.getItem(Daily.KEY) === null"), "today's challenge untouched"
    page.click("text=Past challenges")
    page.wait_for_selector(".daily-day.played")
    assert "/" in page.locator(".daily-day.played").inner_text()
    page.set_viewport_size(PHONE)
    page.wait_for_timeout(300)
    _shot(page, "daily-past-phone")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "no sideways scrolling on a phone"
    # Opening it again shows the result (one go), and a day that hasn't come yet says so.
    page.evaluate("location.hash = '#/daily/2'")
    page.wait_for_selector(".daily-result")
    page.evaluate("location.hash = '#/daily/9'")
    page.wait_for_selector("text=No challenge #9 yet")
