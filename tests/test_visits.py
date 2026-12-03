"""Anonymous visit counts on the website (0.9.6, GoatCounter).

Off until a GoatCounter code is filled in (static/local/visits.js), and never on your own
computer (localhost), so these tests check the pieces and that nothing is sent here.
"""
from tests.test_web import _fake_inat, PNG  # noqa
from tests.test_ui import page, server, fresh_player  # noqa: F401


def test_visit_counts_send_only_the_screen(page):
    sent = []
    page.route("https://*.goatcounter.com/**", lambda r: (sent.append(r.request.url), r.fulfill(status=200))[1])
    page.route("https://api.inaturalist.org/**", _fake_inat)
    page.goto(page.base + "/play/#/settings")
    page.wait_for_selector("#privacy")
    v = page.evaluate("""() => ({
        enabled: IQ.visits.enabled(),
        names: ['', '#/', '#/quiz/12', '#/deck/3/edit', '#/new', '#/stats/4'].map(IQ.visits.screenName),
        url: IQ.visits.countUrl('mysite', '/quiz', 'https://social.example/post/1'),
        own: IQ.visits.countUrl('mysite', '/new', location.origin + '/play/#/deck/2'),
    })""")
    assert v["enabled"] is False                          # no code filled in, and this is localhost
    assert v["names"] == ["/", "/", "/quiz", "/deck/edit", "/new", "/stats"]   # no deck numbers
    assert v["url"].startswith("https://mysite.goatcounter.com/count?p=%2Fquiz&s=")
    assert "&r=https%3A%2F%2Fsocial.example" in v["url"]
    size = v["url"].split("&s=")[1].split("&")[0].split("%2C")          # width,height,pixel ratio (0.9.8)
    assert len(size) == 3 and int(size[0]) > 0 and int(size[1]) > 0 and float(size[2]) > 0
    assert "&r=" not in v["own"]                          # moving around this site isn't a referrer
    assert "GoatCounter" not in page.inner_text("#privacy")   # only listed when it's switched on
    page.goto(page.base + "/play/#/new")
    page.wait_for_timeout(300)
    assert sent == []
