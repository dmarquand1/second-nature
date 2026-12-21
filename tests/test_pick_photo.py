"""Pick the photo (0.17.0): the question names a species and you pick its photo.

The other photos are of the lookalikes multiple choice would offer, one each, from real
observations (never the species' own iNaturalist photo, which would stand out). Answering
works exactly like multiple choice: right, wrong, mix-ups and spaced repetition.
"""
from fastapi.testclient import TestClient

from app import config, quiz
from app.db import get_conn
from app.main import app
from tests.conftest import make_deck

THRUSHES = ("Turdus merula", "Song Thrush", "Redwing", "Fieldfare", "Mistle Thrush")


def _photo_deck(**kw):
    d = make_deck(species=THRUSHES, answer_mode="photos", **kw)
    with get_conn() as conn:
        conn.execute("UPDATE decks SET introduce_new = 0 WHERE id = ?", (d["id"],))
    return d


def _answer_of(qid):
    with get_conn() as conn:
        return conn.execute("SELECT c.taxon_id FROM questions q JOIN cards c ON c.id = q.card_id WHERE q.id = ?",
                            (qid,)).fetchone()[0]


def test_question_names_the_species_and_offers_one_photo_each(fake):
    d = _photo_deck()
    assert d["answer_mode"] == "photos"
    q = quiz.next_question(d["id"])
    right = _answer_of(q["question_id"])
    assert q["answer_mode"] == "photos"
    with get_conn() as conn:
        name = conn.execute("SELECT name FROM taxa WHERE id = ?", (right,)).fetchone()[0]
    assert q["ask"]["name"] == name
    ids = [c["id"] for c in q["choices"]]
    assert len(ids) == d["num_choices"] == 4 and len(set(ids)) == 4 and right in ids
    # Every photo is from an observation of its own species (the fake gives species N
    # observations N*1000..N*1000+5), and the right one is the question's own photo.
    for c in q["choices"]:
        assert c["photo"]["observation_id"] // 1000 == c["id"]
        assert c["photo"]["attribution"] and c["photo"]["license_name"]
        assert "img.test" not in c["photo"]["url"]          # not the species' default photo
    mine = next(c for c in q["choices"] if c["id"] == right)
    assert mine["photo"]["url"] == q["photos"][0]["url"]
    # Dead organisms are left out of the lookalikes' photos too (observation 0 of each is dead).
    assert all(c["photo"]["observation_id"] % 1000 != 0 for c in q["choices"])


def test_answers_count_like_multiple_choice(fake):
    d = _photo_deck()
    q = quiz.next_question(d["id"])
    right = _answer_of(q["question_id"])
    wrong = next(c["id"] for c in q["choices"] if c["id"] != right)
    r = quiz.answer_question(q["question_id"], wrong, response_ms=3000)
    assert not r["correct"] and r["rating"] == 1 and r["chosen"]["id"] == wrong
    q = quiz.next_question(d["id"], practice=True)
    r = quiz.answer_question(q["question_id"], _answer_of(q["question_id"]), response_ms=6000)
    assert r["correct"] and r["rating"] == 3


def test_lookalikes_without_photos_are_skipped(fake):
    d = _photo_deck()
    fake.no_photos.add(6)          # the robin has no usable photos
    for _ in range(5):
        q = quiz.next_question(d["id"], practice=True)
        assert 6 not in [c["id"] for c in q["choices"]]
        assert all(c["photo"] for c in q["choices"])
        quiz.answer_question(q["question_id"], q["choices"][0]["id"])


def test_setting_via_the_api_and_back(fake):
    d = make_deck(species=THRUSHES)
    with TestClient(app) as c:
        assert c.patch(f"/api/decks/{d['id']}", json={"answer_mode": "photos"}).json()["answer_mode"] == "photos"
        q = c.get(f"/api/decks/{d['id']}/next?practice=true").json()
        assert q["answer_mode"] == "photos" and q["ask"] and all(ch["photo"]["observation_id"] for ch in q["choices"])
        r = c.post(f"/api/questions/{q['question_id']}/answer",
                   json={"taxon_id": q["choices"][0]["id"], "response_ms": 5000}).json()
        assert "correct" in r
        assert c.patch(f"/api/decks/{d['id']}", json={"answer_mode": "choices"}).json()["answer_mode"] == "choices"
        q = c.get(f"/api/decks/{d['id']}/next?practice=true").json()
        assert q["answer_mode"] == "choices" and q["ask"] is None
    assert "photos" in config.ANSWER_MODES


def test_warm_up_fetches_the_lookalikes_photos(fake):
    d = _photo_deck()
    from app import warmup
    warmup.start(d["id"])
    from app import jobs
    assert jobs.wait_idle(10)
    with get_conn() as conn:
        have = {r[0] for r in conn.execute("SELECT DISTINCT taxon_id FROM observations")}
    # The deck's species and lookalikes from outside it (the robin and nightingale).
    assert {1, 2, 3, 4, 5} <= have and have & {6, 7}


# ---- in the browser (skipped without Playwright) ------------------------------------
from tests.test_ui import page, server  # noqa: E402,F401  (fixtures)
from tests.test_share_and_daily import _offline_inat  # noqa: E402

SHOTS = None   # set to a folder to save screenshots while checking the layout by hand
SIZES = {"laptop": (1280, 720), "big": (1920, 950), "phone": (390, 760), "small-phone": (360, 640)}


def _shot(page, name):
    if SHOTS:
        page.wait_for_timeout(400)
        page.screenshot(path=f"{SHOTS}/{name}.png")


def _fits(page):
    """No scrolling: the page is no taller or wider than the screen, every photo is in view
    (above the result panel, once it's open)."""
    return page.evaluate("""() => {
      const de = document.documentElement, H = innerHeight;
      if (de.scrollHeight > H + 1 || de.scrollWidth > innerWidth + 1) return 'scrolls ' + de.scrollHeight + 'x' + de.scrollWidth;
      const sheet = document.querySelector('#reveal.sheet.open');
      const nav = document.querySelector('.tabbar, .bottom-nav');
      let limit = sheet ? sheet.getBoundingClientRect().top : H;
      if (nav && getComputedStyle(nav).display !== 'none') limit = Math.min(limit, nav.getBoundingClientRect().top);
      for (const t of document.querySelectorAll('.pp-tile')) {
        const r = t.getBoundingClientRect();
        if (r.bottom > limit + 1 || r.height < 50) return 'tile ' + Math.round(r.top) + '-' + Math.round(r.bottom) + ' limit ' + Math.round(limit);
      }
      return 'ok';
    }""")


def _play_photos(page, size="laptop"):
    """Pick a photo: the right one is marked, and every photo is named."""
    w, h = SIZES[size]
    page.set_viewport_size({"width": w, "height": h})
    page.wait_for_selector(".pp-tile img", timeout=20000)
    page.wait_for_timeout(200)
    assert "Which photo is" in page.inner_text(".pp-ask")
    assert _fits(page) == "ok"
    _shot(page, f"{size}-1-question")
    tiles = page.query_selector_all(".pp-tile")
    assert len(tiles) == 4
    tiles[0].click()
    page.wait_for_selector("#reveal.sheet.open .reveal")
    page.wait_for_timeout(300)
    assert page.query_selector(".pp-tile.right")
    assert all(page.inner_text(f".pp-tile[data-i='{i}'] .pp-name").strip() for i in range(4))
    assert _fits(page) == "ok"
    _shot(page, f"{size}-2-answer")
    page.keyboard.press("Enter")
    page.wait_for_function("document.querySelector('.pp-tile') && !document.querySelector('#reveal .reveal')")


def test_local_app_pick_the_photo(page):
    _photo_deck()
    page.goto(page.base + "/#/quiz/1")
    _play_photos(page)


def test_website_pick_the_photo_setting_and_sizes(page):
    _offline_inat(page)
    page.goto(page.base + "/play/#/new")
    page.fill("input[name=name]", "Thrush photos")
    page.check("input[name=source_type][value=list]")
    page.fill("textarea[name=species]", "\n".join(THRUSHES))
    page.click("#more-options summary")
    page.uncheck("input[name=introduce_new]")
    page.select_option("select[name=answer_mode]", "photos")
    assert "pick the photo" in page.inner_text("#options-summary")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_function("IQ.store.all('cards').length === 5", timeout=15000)
    assert page.evaluate("IQ.store.all('decks')[0].answer_mode") == "photos"
    page.goto(page.base + "/play/#/quiz/1")
    for size in SIZES:
        _play_photos(page, size)
    assert page.evaluate("IQ.store.all('reviews').length") == len(SIZES)
    # The share link keeps the setting.
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(page.base + "/play/#/deck/1")
    page.click("#share-btn")
    assert "pp=1" in page.input_value("#share-url")
    # Back to multiple choice on the edit page.
    page.goto(page.base + "/play/#/deck/1/edit")
    assert page.input_value("#e-mode") == "photos"
    page.select_option("#e-mode", "choices")
    page.click("#save")
    page.wait_for_function("IQ.store.all('decks')[0].answer_mode === 'choices'")
