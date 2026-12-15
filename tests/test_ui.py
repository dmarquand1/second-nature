"""Browser tests for the screens (zoom, questions ready ahead, edit page, stats page, shortcuts).

These are optional: they run only if Playwright is installed and allowed to run
on your computer (see docs/11-testing.md):
    pip install -r requirements-ui.txt
    python -m playwright install chromium
Otherwise they are skipped and the rest of the tests still run. Some work
computers block Playwright's helper program (node.exe); they are skipped then too.
"""
import os
import socket
import threading
import time

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

import uvicorn  # noqa: E402

from app import images, jobs  # noqa: E402
from app.main import app  # noqa: E402

# A tiny valid PNG, so photos actually render in the browser.
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d4944415478da63f8cf"
    "c0f01f0005000201a5f0d1d60000000049454e44ae426082")


@pytest.fixture()
def server(fake, monkeypatch):
    class R:
        status_code = 200
        content = PNG
    monkeypatch.setattr(images._http, "get", lambda url: R())
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    t = threading.Thread(target=srv.run, daemon=True)
    t.start()
    for _ in range(100):
        if srv.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    srv.should_exit = True
    t.join(5)


@pytest.fixture()
def page(server):
    try:
        pw = sync_api.sync_playwright().start()
    except Exception as exc:   # e.g. "An Application Control policy has blocked this file"
        pytest.skip(f"Playwright can't run on this computer: {str(exc).splitlines()[0][:200]}")
    with _stop_when_done(pw) as p:
        try:
            # INAT_QUIZ_CHROMIUM lets you point at a Chrome/Chromium you already have.
            exe = os.environ.get("INAT_QUIZ_CHROMIUM")
            browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        except Exception as exc:   # browser not downloaded
            pytest.skip(f"Chromium for Playwright not installed: {exc}")
        pg = browser.new_page(viewport={"width": 1280, "height": 900})
        # Most tests play as a returning player: no starter deck and no tours in the way.
        # (fresh_player() below starts as a first-time player instead.)
        pg.add_init_script("""if (!localStorage.getItem('sn.testInit')) {
            for (const k of ['sn.tutorialSeen', 'sn.deckTourSeen', 'sn.starterMade', 'sn.testInit']) localStorage.setItem(k, '1');
        }""")
        # The starter deck uses species the fake iNaturalist knows.
        pg.add_init_script("""window.SN_STARTER_SPECIES = ["Turdus merula", "Song Thrush", "Redwing", "European Robin",
                                                             "Common Nightingale"];""")
        pg.route("**/*", lambda r: r.abort() if ("cdnjs" in r.request.url or "openstreetmap" in r.request.url)
                 else r.continue_())
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: d.accept())
        pg.base = server
        yield pg
        browser.close()
        assert not errors, errors


class _stop_when_done:
    def __init__(self, pw):
        self.pw = pw

    def __enter__(self):
        return self.pw

    def __exit__(self, *exc):
        self.pw.stop()


def fresh_player(page, path="/#/"):
    """Open the app as someone who has never been here before."""
    page.goto(page.base + "/static/style.css")           # same site, but the app isn't running
    page.evaluate("localStorage.clear(); localStorage.setItem('sn.testInit', '1')")
    page.goto(page.base + path)


def no_meet_cards(page):
    """On the New deck page: turn off "meet each new species" (for tests where every answer counts)."""
    page.click("#more-options summary")
    page.uncheck("input[name=introduce_new]")


def _make_deck(page, names="Turdus merula\nSong Thrush\nRedwing\nNotabird"):
    page.goto(page.base + "/#/new")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", names)
    no_meet_cards(page)
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    jobs.wait_idle(10)
    page.reload()
    page.wait_for_selector(".job.ok")


def test_build_progress_and_not_found_report(page):
    _make_deck(page)
    assert "3 species added" in page.inner_text(".job.ok")
    assert "1 not found" in page.inner_text(".job.ok")
    page.fill("#filter", "song")
    page.wait_for_function("document.querySelectorAll('.card.sp').length === 1")


def quiz_ready(page, sel=".choice:not([disabled])", timeout=20000):
    """Wait for the question; if a "meet a new species" card comes first, carry on past it."""
    page.wait_for_selector(f"{sel}, #intro-go", timeout=timeout)
    for _ in range(2):                  # two steps: the species, then "often confused with"
        if page.locator("#intro-go").count():
            page.keyboard.press("Enter")
    page.wait_for_selector(sel, timeout=timeout)


def test_quiz_prepares_questions_ahead_and_zoom(page):
    _make_deck(page)
    page.goto(page.base + "/#/quiz/1")
    quiz_ready(page)
    page.wait_for_timeout(500)          # questions ahead get prepared in the background
    page.keyboard.press("1")
    page.wait_for_selector(".ratings")
    t0 = time.monotonic()
    page.keyboard.press("Enter")
    page.wait_for_selector(".choice:not([disabled]), #intro-go")
    assert time.monotonic() - t0 < 1.0   # next question (or its "meet" card) was ready
    quiz_ready(page)

    page.keyboard.press("z")
    page.wait_for_selector(".viewer:not(.hidden)")
    page.mouse.move(640, 400)
    page.mouse.wheel(0, -400)
    page.wait_for_timeout(200)
    assert page.inner_text(".viewer-zoom") != "100%"
    page.keyboard.press("1")            # keys go to the viewer, not the quiz behind it
    assert page.locator(".ratings").count() == 0
    page.keyboard.press("Escape")
    assert page.locator(".viewer.hidden").count() == 1


def test_edit_page_add_and_remove(page):
    _make_deck(page)
    page.goto(page.base + "/#/deck/1/edit")
    page.fill("#taxon-q", "Field")
    page.click("#taxon-results li")
    page.wait_for_function("document.querySelectorAll('.edit-row').length === 4")
    page.check(".edit-row input >> nth=0")
    page.click("#remove")
    page.wait_for_function("document.querySelectorAll('.edit-row').length === 3")
    page.fill("#e-name", "Renamed")
    page.click("#save")
    page.wait_for_timeout(300)
    page.goto(page.base + "/#/")
    page.wait_for_selector(".card.deck")
    assert "Renamed" in page.inner_text("#deck-list")


def test_stats_page_and_shortcuts_help(page):
    _make_deck(page)
    page.goto(page.base + "/#/quiz/1")
    quiz_ready(page)
    for _ in range(3):
        page.keyboard.press("2")
        page.wait_for_selector(".ratings")
        page.keyboard.press("Enter")
        quiz_ready(page, ".choice:not([disabled]), .done")
    page.goto(page.base + "/#/stats")
    page.wait_for_selector(".tiles")
    assert "3" in page.inner_text(".tile >> nth=0")
    assert page.locator(".chart").count() == 2
    page.keyboard.press("?")
    assert page.locator(".modal:not(.hidden)").count() == 1


def test_starter_deck_and_tour_local_app(page):
    """A first-time player gets the starter deck and the guided tour, worded for the local app."""
    fresh_player(page)
    page.wait_for_selector(".guide-bubble", state="visible", timeout=10000)
    assert "Welcome to Second Nature" in page.inner_text(".guide-bubble")
    page.wait_for_selector("text=Starter: big cats of the world")
    page.click(".guide-bubble [data-skip]")
    assert page.locator(".guide-bubble").count() == 0
    # "?" help has a button to see it again.
    page.keyboard.press("?")
    page.click("[data-tour]")
    page.wait_for_selector(".guide-bubble", state="visible")


# A stand-in for the Leaflet map library (the tests don't load it from the internet): it
# records the maps drawn and the tile addresses they use.
FAKE_LEAFLET = """window.L = (() => {
  window.fakeMaps = [];
  const layer = () => ({ addTo() { return this; } });
  return {
    map(el, opts) {
      const m = { el, opts, layers: [], removed: false,
        setView(c, z) { this.centre = c; this.zoom = z; return this; },
        fitBounds(b) { this.bounds = b; return this; },
        remove() { this.removed = true; }, invalidateSize() {},
        };
      fakeMaps.push(m);
      return m;
    },
    tileLayer(url, o) { const l = layer(); l.url = url; l.o = o;
      l.addTo = (m) => { m.layers.push(l); return l; }; return l; },
    circle: layer, circleMarker: layer,
  };
})();"""


def test_meet_card_range_map(page):
    """0.13.0: the meet card shows where the species has been seen (iNaturalist map tiles for
    that species, the whole world), drawn just after the card, and its tiles were fetched ahead."""
    grid = []
    page.route("**/api.inaturalist.org/v1/grid/**", lambda r: (grid.append(r.request.url), r.abort()))
    page.add_init_script(FAKE_LEAFLET)
    page.goto(page.base + "/#/new")
    page.fill("input[name=name]", "Thrushes")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    jobs.wait_idle(10)
    page.goto(page.base + "/#/quiz/1")
    page.wait_for_selector(".choice:not([disabled])")
    page.wait_for_timeout(300)
    assert grid, "the range map's tiles should be fetched while you answer"
    page.keyboard.press("1")                        # a new species: guess first, then meet it
    page.wait_for_selector("#reveal")
    if page.locator(".ratings").count():
        page.keyboard.press("Enter")
    else:
        page.click("#reveal .btn.primary")
    page.wait_for_selector("#intro-go")
    page.wait_for_selector("#range-map")
    page.wait_for_function("fakeMaps.some((m) => m.el.id === 'range-map')")
    rng = page.evaluate("""(() => { const m = fakeMaps.filter((m) => m.el.id === 'range-map').at(-1);
        return { urls: m.layers.map((l) => l.url), bounds: m.bounds }; })()""")
    tid = page.evaluate("document.querySelector('.intro-links a[href*=\"/taxa/\"]').href").rstrip("/").split("/")[-1]
    assert any(f"/v1/grid/{{z}}/{{x}}/{{y}}.png?taxon_id={tid}&" in u for u in rng["urls"]), rng
    assert any("tile.openstreetmap.org" in u for u in rng["urls"])
    assert any(f"taxon_id={tid}&" in u for u in grid)       # the same species' tiles, fetched ahead
    assert rng["bounds"] == [[-60, -180], [75, 180]]          # the whole world
    # Leaving the card removes the map.
    for _ in range(2):
        if page.locator("#intro-go").count():
            page.keyboard.press("Enter")
    page.wait_for_selector("#range-map", state="detached")
    assert page.evaluate("fakeMaps.filter((m) => m.el.id === 'range-map').every((m) => m.removed)")
