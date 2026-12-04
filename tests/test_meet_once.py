"""Each new species is met once (0.6.5): two questions prepared ahead at the same time
could both pick the same new species, so its meet card came up twice. And after meeting
MAX_NEW_IN_PROGRESS species you're quizzed on them before meeting more."""
from tests.test_web import _fake_inat, PNG, wrong_key  # noqa
from tests.test_ui import page, server, fresh_player  # noqa: F401


def test_each_species_is_met_once(page):
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.route("https://inaturalist-open-data.s3.amazonaws.com/**",
               lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    page.goto(page.base + "/play/#/new")
    page.check("input[name=source_type][value=list]")
    page.fill("input[name=name]", "Thrushes")
    page.fill("textarea[name=species]", "Turdus merula\nSong Thrush\nRedwing\nFieldfare\nMistle Thrush\nErithacus rubecula\nTurdus torquatus")
    page.click("button[type=submit]")
    page.wait_for_url("**/#/deck/*")
    page.wait_for_timeout(3000)
    page.goto(page.base + "/play/#/quiz/1")
    log = []
    for step in range(20):
        page.wait_for_selector(".intro-card, .choice:not([disabled]), .card.done", timeout=30000)
        if page.locator(".intro-card").count():
            if page.locator(".intro-card.step-1").count():     # two steps: count it once
                log.append("MEET " + page.inner_text(".intro-card h2"))
            page.keyboard.press("Enter")
            continue
        if page.locator(".card.done").count():
            log.append("DONE"); break
        page.keyboard.press(wrong_key(page))      # wrong, so met species aren't learned at once (0.9.9)
        page.wait_for_selector(".reveal")
        log.append("Q")
        page.keyboard.press("Enter")
    met = [x for x in log if x.startswith("MEET")]
    assert len(met) >= 3 and len(met) == len(set(met)), repr(log)
    # First guess then meet (0.9.5), three times; then quizzed on those before meeting a fourth
    # (every answer here is wrong, so the three met are never learned within 20 steps).
    assert [x[:4] for x in log[:7]] == ["Q", "MEET", "Q", "MEET", "Q", "MEET", "Q"], repr(log)
    assert log[7][:4] == "Q", repr(log)
