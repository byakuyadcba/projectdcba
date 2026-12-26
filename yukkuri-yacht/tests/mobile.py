"""Run with Python Playwright and Chromium (playwright install chromium or set CHROME_BIN)."""

import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
KEY = "dcba.yukkuri-yacht.v1"


class StaticSite(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(browser, origin, width, height):
    context = browser.new_context(viewport={"width": width, "height": height},
                                  is_mobile=True, has_touch=True, locale="ja-JP")
    context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin + "/") else r.abort())
    page = context.new_page()
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    page.on("dialog", lambda dialog: dialog.accept())
    find = page.locator
    slots, points = find("#scores button"), find("#points")

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, page.url)

    def saved():
        return page.evaluate("key => JSON.parse(localStorage.getItem(key))", KEY)

    def record(slot, value):
        slots.nth(slot).tap()
        points.fill(str(value))
        fits()
        find("#commit").tap()

    page.goto(origin + "/yukkuri-yacht.html")
    fits()
    assert find(".cast img").evaluate_all("imgs => imgs.length === 5 && imgs.every(img => img.naturalWidth > 0)")
    find(".actions .primary").tap()
    expect(find("#setup")).to_be_visible()
    fits()
    find("#count input").last.tap()
    expect(find("#names input:enabled")).to_have_count(4)
    find("#names input").first.fill("霊夢")
    find("#start button[type=submit]").tap()
    expect(find("#board")).to_be_visible()
    assert saved()["players"][0]["name"] == "霊夢"
    tabs = find("#tabs button")
    assert tabs.evaluate_all("tabs => new Set(tabs.map(b => b.offsetTop)).size === 1")
    assert tabs.nth(3).inner_text().startswith("P4")
    slots.nth(5).tap()
    find('#choices [data-points="48"]').tap()
    expect(points).to_have_value("48")
    find("#commit").tap()
    expect(tabs.nth(1)).to_have_attribute("aria-pressed", "true")
    find("#undo").tap()
    assert saved()["active"] == 0 and saved()["players"][0]["scores"][5] is None
    find(".game-mast a").tap()
    expect(find("#play-label")).to_contain_text("続きから")
    find(".actions .primary").tap()
    expect(find("#board")).to_be_visible()

    # Legacy save: only P1 and P2 have open slots (sixes and yacht).
    players = [{"name": name, "scores": [0] * 12}
               for name in ["魔理沙", "早苗", "チルノ", "あ" * 30]]
    for player in players[:2]:
        player["scores"][5] = player["scores"][11] = None
    game = {"version": 1, "players": players, "active": 0, "last": None}
    page.evaluate("([key, game]) => localStorage.setItem(key, JSON.stringify(game))", [KEY, game])
    page.reload()
    expect(find("#tabs button")).to_have_count(4)
    fits()
    slots.nth(5).tap()
    expect(points).to_have_value("")
    find("#cancel").tap()
    record(5, 48)
    assert saved()["players"][0]["scores"][5] == 48 and saved()["active"] == 1
    slots.first.tap()
    expect(points).to_have_value("0")
    points.fill("10")
    find("#commit").tap()
    assert saved()["players"][1]["scores"][0] == 10 and saved()["active"] == 1
    find("#undo").tap()
    assert saved()["players"][1]["scores"][0] == 0 and saved()["active"] == 1
    before = saved()
    find("#new").tap()
    find("#back").tap()
    assert saved() == before

    page.wait_for_function("!!navigator.serviceWorker.controller")
    context.set_offline(True)
    page.reload()
    expect(find("#board")).to_be_visible()
    assert saved() == before
    find("#help").tap()
    expect(find("#reference tbody tr")).to_have_count(12)
    find("#close-help").tap()
    find("#helper").tap()
    keys, sixes = find("#keys button"), find('#options [data-slot="5"]')
    for die in [1, 6, 6, 6]:
        keys.nth(die - 1).tap()
    expect(sixes).not_to_be_visible()
    keys.nth(5).tap()
    fits()
    expect(keys.first).to_be_disabled()
    tabs.first.tap()
    expect(sixes).to_be_disabled()  # P1 already used sixes.
    expect(find("#rolled button")).to_have_count(5)
    tabs.nth(1).tap()
    expect(sixes).to_be_enabled()
    find("#rolled button").last.tap()
    expect(sixes).not_to_be_visible()
    keys.nth(5).tap()
    sixes.tap()
    expect(points).to_have_value("48")
    expect(find("#recipient")).to_contain_text("P2")
    find("#commit").tap()
    assert saved()["players"][1]["scores"][5] == 48 and saved()["active"] == 0
    record(11, 0)
    expect(find("#result")).to_be_hidden()
    record(11, 0)
    expect(find("#result")).to_contain_text("同時優勝")
    assert find("#result").inner_text().count("1位") == 2
    fits()
    find("#result button").tap()
    find("#count input").first.tap()
    find("#start button[type=submit]").tap()
    assert len(saved()["players"]) == 1 and saved()["players"][0]["scores"] == [None] * 12
    record(11, 100)
    slots.nth(11).tap()
    find("#erase").tap()
    assert saved()["players"][0]["scores"][11] is None
    find("#undo").tap()
    assert saved()["players"][0]["scores"][11] == 100
    assert not errors, errors
    context.close()
    print(f"{width} × {height} OK")


if __name__ == "__main__":
    handler = partial(StaticSite, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            chromium = pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
            for viewport in [(320, 568), (390, 844)]:
                check(chromium, f"http://127.0.0.1:{server.server_port}", *viewport)
            chromium.close()
        finally:
            server.shutdown()
