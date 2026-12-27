"""Run offline against generated HTML. Requires Playwright for Python and Chrome."""
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://project-dcba.com"
LANGS = {"ja": "", "en": "en/", "zh-Hant": "zh-hant/"}
WIDTHS = (320, 390, 768, 1280)
PRODUCTS = json.loads((ROOT / "data/public-products.json").read_text("utf-8"))
PAGES = ["index.html", "playmats.html", "shopping.html", "about.html"] + [
    f"playmat-{p['slug']}.html" for p in PRODUCTS
]


def serve(route):
    url = urlsplit(route.request.url)
    if url.netloc != "project-dcba.com":
        route.abort()
        return
    file = (ROOT / url.path.lstrip("/")).resolve()
    if file.is_dir():
        file = file / "index.html"
    assert file.is_relative_to(ROOT) and file.is_file(), file
    route.fulfill(path=file)


def check_packing(page, lang, name):
    listing = name == "playmats.html"
    selector = {"playmats.html": ".grid article details.quick-buy", "shopping.html": "#domestic"}.get(name, ".purchase")
    sections = page.locator(selector).all()
    assert len(sections) == (len(PRODUCTS) if listing else 1)
    for section in sections:
        if listing:
            section.locator(":scope > summary").click()
        panel = section.locator("details.packing")
        link = panel.locator('a[data-track="booth_shipping_option"]')
        assert not link.is_visible()
        assert re.search({"ja": "折", "en": "fold", "zh-Hant": "[折摺]"}[lang], section.inner_text(), re.I)
        panel.locator(":scope > summary").click()
        assert link.is_visible()
        text = panel.inner_text()
        assert all(value in text for value in ("100", "740", "3,840")), (lang, name, text)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (lang, name)
        panel.locator(":scope > summary").click()
        if listing:
            section.locator(":scope > summary").click()


def check_pages(page):
    sitemap = [n.text for n in ET.parse(ROOT / "sitemap.xml").iterfind(".//{*}loc")]
    page_count = len(LANGS) * len(PAGES)
    assert len(set(sitemap)) == len(sitemap) == page_count + 1
    assert HOST + "/event-playmats.html" in sitemap
    for lang, prefix in LANGS.items():
        credits = {f"playmat-{p['slug']}.html": p["artist"] + ("様" if lang == "ja" else "") for p in PRODUCTS}
        for name in PAGES:
            path = HOST + "/" + prefix + name
            page.goto(path)
            expected = {code: HOST + "/" + folder + (name if name != "index.html" else "")
                        for code, folder in LANGS.items()}
            assert expected[lang] in sitemap
            assert page.locator("html").get_attribute("lang") == lang
            assert page.locator("link[rel=canonical]").get_attribute("href") == expected[lang]
            assert page.eval_on_selector_all("link[hreflang]",
                "els => Object.fromEntries(els.map(e => [e.hreflang, e.href]))") == expected
            assert page.locator("h1").count() == 1
            brand = page.locator("header .brand")
            assert brand.evaluate("a=>a.href") == HOST + "/" + prefix + "index.html"
            assert brand.locator("img").evaluate(
                "img=>img.src.endsWith('/images/dcba-logo.svg') && img.naturalWidth > 0 && img.alt === 'Project-D.C.B.A'")
            # Include hidden slides, accessible labels and link previews. SKUs belong
            # in image paths and analytics attributes, never in customer-facing copy.
            copy = page.evaluate("""() => [
                document.title, document.body.textContent,
                ...Array.from(document.querySelectorAll('[alt],[aria-label],[title]'),
                  el => [el.alt, el.getAttribute('aria-label'), el.title].join(' ')),
                ...Array.from(document.querySelectorAll(
                  'meta[name="description"],meta[property^="og:"]:not([property="og:image"])'
                ), el => el.content)
            ].join(' ')""")
            assert not any(p["sku"] in copy for p in PRODUCTS), (lang, name)
            assert not re.search(r"TH\d+PM|商品編號|商品番号|全作品を見る|\{count\}", copy), (lang, name)
            if not name.startswith("playmat-"):
                assert page.locator("body").get_attribute("data-product") == "none"
            if name in ("index.html", "playmats.html"):
                assert page.locator('main a[href$="event-playmats.html"]').count() == 1
            assert page.locator('#main-nav > *').count() == 3
            assert page.locator('header a[href="about.html"]').count() == (0 if name == "about.html" else 1)
            assert page.locator('footer a').count() == (0 if name == 'about.html' else 3)
            assert page.locator('.langs a').count() == 2
            if name == "index.html":
                for slide in page.locator(".show figure").all():
                    href = slide.locator("a").get_attribute("href")
                    assert credits[href] in slide.locator(".credit").inner_text()
                online = "domestic" if lang == "ja" else "overseas"
                assert page.eval_on_selector_all(".home-info .actions a", "els=>els.map(e=>e.href)") == [
                    HOST + "/event-playmats.html", HOST + "/" + prefix + "shopping.html#" + online]
                dates = page.eval_on_selector_all(".news time", "els=>els.map(e=>e.dateTime)")
                assert dates == sorted(dates, reverse=True) and "2026-12-18" in dates
            if name == "about.html":
                assert page.locator(".timeline dt").count() == 6
                assert page.locator("#retailers, .choices").count() == 0
                assert page.eval_on_selector_all(".channels a", "els=>els.map(e=>e.href.split('?')[0])") == [
                    "https://x.com/project_DCBA", "https://www.pixiv.net/users/7646633",
                    "https://www.instagram.com/project_dcba", "https://p-dcba.booth.pm/items"]
                assert page.locator(".channels a small").count() == 4
            if name == "shopping.html":
                expected_partners = {
                    "akbh": f"https://shop.akbh.jp/{prefix}collections/vendors?filter.v.availability=1&q=Project-D.C.B.A",
                    "akibao": "https://www.akibaoo.com/GoodsList.jsp?category_id=&keyword=Project-D.C.B.A",
                    "grep": "https://www.grep-tsuhan.net/?gid=3045437&mode=grp",
                    "melonbooks": "https://www.melonbooks.co.jp/circle/index.php?circle_id=24737",
                }
                assert page.eval_on_selector_all("#retailers a",
                    "els=>Object.fromEntries(els.map(e=>[e.dataset.shop,e.href]))") == expected_partners
                order = ["domestic", "events", "overseas"] if lang == "ja" else ["overseas", "domestic", "events"]
                assert page.eval_on_selector_all(".choices a", "els=>els.map(e=>e.hash.slice(1))") == order
                assert page.eval_on_selector_all(".route", "els=>els.map(e=>e.id)") == order
                assert page.locator('#events a[href$="event-playmats.html"]').count() == 1
                assert page.locator('#domestic a[data-shop="booth"]').count() == 1
                assert page.locator('#overseas a[data-shop]').count() == 2
                assert page.locator('#overseas a[data-shop="akbh"]').get_attribute("href") == expected_partners["akbh"]
                assert page.locator('#overseas a[href*="/items/5452065"]').count() == 0
            for code, dest in LANGS.items():
                if code != lang:
                    assert page.locator(f'a[data-lang="{code}"]').evaluate("a=>a.href") == HOST + "/" + dest + name
            for href in page.eval_on_selector_all("a,script[src],img[src],link[rel=stylesheet]",
                                                  "els=>els.map(e=>e.href || e.src)"):
                url = urlsplit(href)
                if url.netloc == "project-dcba.com":
                    target = ROOT / url.path.lstrip("/")
                    assert target.is_file() and not url.query, href
                    if url.fragment:
                        assert f'id="{url.fragment}"' in target.read_text("utf-8"), href
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 850})
                assert page.evaluate("document.documentElement.scrollWidth") <= width, (name, lang, width)
                page.wait_for_function("() => document.querySelector('.menu-toggle').hidden === (innerWidth > 820)")
                assert page.locator('#main-nav').is_visible() == (width > 820)
                for link in page.locator(".channels a, .foot a").all():
                    box = link.bounding_box()
                    assert min(box["width"], box["height"]) >= 44
                assert page.locator('header').bounding_box()["height"] < 92, (name, lang, width)
                if width == 320 and (name.startswith("playmat") or name == "shopping.html"):
                    check_packing(page, lang, name)
                    if name == "shopping.html":
                        page.locator('#overseas a[href="#booth-rolled"]').click()
                        page.locator("#domestic .packing .cost").wait_for(state="visible")
            if name == "playmats.html":
                assert page.locator("article").count() == len(PRODUCTS)
                assert str(len(PRODUCTS)) in page.locator(".collection p").inner_text()
                assert page.locator(".quick-buy a:visible").count() == 0
                for p in PRODUCTS:
                    card = page.locator(".grid article#" + p["slug"])
                    href = f"playmat-{p['slug']}.html"
                    assert card.locator("h2 a").get_attribute("href") == href
                    assert card.locator("img").get_attribute("src").endswith(f'/{p["sku"]}_mini.jpg')
                    assert card.locator(".zoom").get_attribute("href").endswith(f'/{p["sku"]}.png')
                    assert credits[href] in card.locator(".credit").inner_text()
                    assert card.locator(".meta").inner_text() == f'{p["width"]} × 300 mm'
                more = page.locator(".grid ~ .more-designs")
                assert more.locator("a[data-zoom]").count() == 3
                for sku in ("TH42PM", "TH29PM", "TH24PM"):
                    assert more.locator(f'a[data-zoom][href$="/{sku}.png"] img[src$="/{sku}_mini.jpg"]').count() == 1
                booth = more.locator('a[data-shop="booth"][data-product="none"]')
                assert booth.evaluate("a=>a.href.split('?')[0]") == "https://p-dcba.booth.pm/items"
            if name.startswith("playmat-"):
                p = next(row for row in PRODUCTS if name == f"playmat-{row['slug']}.html")
                assert page.locator("body").get_attribute("data-product") == p["sku"]
                assert page.locator(".detail img").get_attribute("src").endswith(p["sku"] + ".png")
                for key in ("artist", "collab"):
                    if key in p:
                        credit = p[key] + ("様" if lang == "ja" else "")
                        assert credit in page.locator(".detail dd").all_inner_texts()
                assert f'{p["width"]} × 300 mm' in page.locator("dl").inner_text()
                assert page.locator(".purchase .shops small").count() == 2
                related = [href for href, artist in credits.items() if artist == credits[name] and href != name]
                assert page.locator(".related").count() == int(bool(related))
                if related:
                    assert credits[name] in page.locator(".detail ~ .related h2").inner_text()
                    assert page.eval_on_selector_all(".related a",
                        "els=>els.map(a=>a.getAttribute('href')).sort()") == sorted(related[:2])
            if name.startswith("playmat"):
                order = ["booth", "akbh"] if lang == "ja" else ["akbh", "booth"]
                assert page.eval_on_selector_all(".shops a", "els=>els.map(e=>e.dataset.shop)") == (
                    order * (len(PRODUCTS) if name == "playmats.html" else 1))
            if lang == "ja":
                for shop in ("AKIBA-HOBBY", "あきばお～こく", "グレップ", "メロンブックス"):
                    assert shop not in copy.replace(shop + "様", ""), (name, shop)
                assert "様様" not in copy and "らぴぃすさん" not in copy
            # Exercise shop and shipping links without navigating to an external site.
            results = page.evaluate("""() => {
              window.addEventListener('click', e => e.preventDefault());
              return [...document.querySelectorAll('[data-shop], [data-track="booth_shipping_option"]')].map(link => {
                const before = dataLayer.length;
                link.click();
                return [link.dataset, link.href, dataLayer.slice(before).map(a=>[a[1],a[2]])];
              })
            }""")
            assert len([x for x in results if "shop" in x[0] and x[0]["product"] != "none"]) == (
                2 * len(PRODUCTS) if name == "playmats.html" else 2 if name.startswith("playmat-") else 0)
            for data, href, events in results:
                if data["track"] == "booth_shipping_option":
                    locale = "zh-tw" if lang == "zh-Hant" else lang
                    assert "shop" not in data and href == f"https://booth.pm/{locale}/items/5452065"
                    assert [e[0] for e in events] == ["outbound_click"]
                    continue
                key, sku = data["shop"], data["product"]
                booth = key == "booth"
                assert ("utm_campaign=hp_booth" in href) == booth
                assert [e[0] for e in events] == ["outbound_click", "shop_click"] + (["booth_click"] if booth else [])
                assert events[1][1] == dict(shop_id=key, product_code=sku, page_lang=lang,
                                            link_position=data["trackPosition"])
                if sku != "none":
                    row = next(x for x in PRODUCTS if x["sku"] == sku)
                    booth_base = {"ja": "p-dcba.booth.pm/", "en": "booth.pm/en/",
                                  "zh-Hant": "booth.pm/zh-tw/"}[lang]
                    shop_path = booth_base + "items/" if booth else "shop.akbh.jp/" + prefix + "products/"
                    assert href.split("?")[0] == "https://" + shop_path + row[key], href
                    if not booth:
                        assert "?" not in href, href
                    if name.startswith("playmat-"):
                        assert sku == p["sku"] and data["trackPosition"] == "product_detail"
            assert page.evaluate("dataLayer.filter(x=>x[0]==='config').length") == 1
    print(f"OK: sitemap, {page_count} pages, {page_count * len(WIDTHS)} viewports, "
          "guide routes, partners, product links and shop events")


def check_mobile_menu(page):
    page.set_viewport_size({"width": 320, "height": 750})
    page.goto(HOST + "/")
    menu = page.locator(".menu-toggle")
    languages = page.locator(".langs summary")
    menu.click()
    assert page.locator("#main-nav").is_visible()
    page.keyboard.press("Escape")
    assert menu.evaluate("e => e === document.activeElement && e.ariaExpanded === 'false'")
    menu.click()
    languages.click()
    assert not page.locator("#main-nav").is_visible()
    assert page.locator(".langs a:visible").count() == 2
    page.keyboard.press("Escape")
    assert languages.evaluate("e => e === document.activeElement")
    menu.click()
    page.locator('#main-nav a[href="shopping.html"]').click()
    page.wait_for_url("**/shopping.html")
    languages.click()
    page.locator('[data-lang="zh-Hant"]').click()
    page.wait_for_url("**/zh-hant/shopping.html")
    menu.click()
    page.locator("h1").click()
    assert not page.locator("#main-nav").is_visible()
    page.goto(HOST + "/playmats.html")
    preview = page.locator(".more-designs a[data-zoom]").first
    preview.click()
    page.wait_for_function("document.querySelector('dialog img').naturalWidth > 0")
    assert page.locator("dialog:visible img").evaluate("img=>img.src") == preview.evaluate("a=>a.href")
    page.keyboard.press("Escape")
    page.goto(HOST + "/en/playmat-sakuya.html")
    page.locator(".art").click()
    page.wait_for_function("document.querySelector('dialog img').naturalWidth > 0")
    viewport = page.locator("dialog .viewport")
    page.locator(".magnify").click()
    assert viewport.evaluate("e => e.scrollWidth > e.clientWidth * 1.5 && e.scrollLeft > 0")
    page.locator(".magnify").click()
    assert viewport.evaluate("e => e.scrollWidth === e.clientWidth")
    page.locator("dialog img").click(position={"x": 30, "y": 70})
    assert viewport.evaluate("e => e.scrollWidth > e.clientWidth && e.scrollLeft === 0")
    page.locator("dialog .close").click()
    assert page.locator(".art").evaluate("e => e === document.activeElement")
    page.locator(".art").click()
    assert viewport.evaluate("e => e.scrollWidth === e.clientWidth")
    page.keyboard.press("Escape")
    page.set_viewport_size({"width": 1280, "height": 850})
    page.locator("#main-nav").wait_for(state="visible")
    print("OK: responsive menu, focus, language dropdown, navigation and mobile artwork zoom")


def check_actions(page):
    page.goto(HOST + "/playmats.html#hifuu")
    assert page.locator("#hifuu").evaluate("e=>e.parentElement.id") == "sakuya"
    page.locator("#sakuya .zoom").focus()
    page.keyboard.press("Enter")
    assert page.locator("dialog").is_visible()
    assert page.evaluate("dataLayer.filter(x=>x[1]==='modal_open').length") == 1
    page.keyboard.press("Escape")
    assert page.locator("#sakuya .zoom").evaluate("e=>e===document.activeElement")
    quick_buy = page.locator("#sakuya .quick-buy > summary")
    quick_buy.click()
    assert page.locator("#sakuya .shops a:visible").count() == 2
    assert page.locator(".quick-buy a:visible").count() == 2
    quick_buy.click()
    # The stretched title link covers the thumbnail except for the zoom control.
    box = page.locator("#sakuya img").bounding_box()
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.wait_for_url("**/playmat-sakuya.html")
    page.locator(".langs summary").click()
    page.evaluate("window.addEventListener('click', e=>e.preventDefault(), {once:true})")
    page.locator('[data-lang=en]').click()
    assert page.evaluate("dataLayer.filter(x=>x[0]==='event').map(x=>[x[1],x[2]])") == [
        ["language_switch", dict(page_lang="ja", target_lang="en", product_code="TH56PM")]]
    page.locator('[data-lang=en]').click()
    page.wait_for_url("**/en/playmat-sakuya.html")
    page.locator(".back").click()
    page.wait_for_url("**/en/playmats.html#sakuya")
    page.go_back()
    assert page.url.endswith("/en/playmat-sakuya.html")
    page.goto(HOST + "/")
    page.locator(".controls button").last.click()
    assert page.locator("figure:visible a").get_attribute("href") == "playmat-allchara.html"
    page.locator(".controls button").first.click()
    assert page.locator("figure:visible a").get_attribute("href") == "playmat-sakuya.html"
    page.locator('main a[href="event-playmats.html"]').click()
    page.wait_for_url("**/event-playmats.html")
    assert page.locator("[data-pick]").count() == 15
    titles = json.loads((ROOT / 'data/i18n/ja.json').read_text('utf-8'))["products"]
    for card in page.locator(".open-card").all():
        sku = card.get_attribute("data-code")
        if sku in titles:
            assert card.locator(".name").inner_text() == titles[sku]["name"]
    assert not re.search(r"TH\d+PM", page.locator("body").inner_text())
    page.locator("[data-pick]").first.click()
    assert page.locator("[data-pick]").first.get_attribute("aria-pressed") == "true"
    page.locator("#show-selection").click()
    assert page.locator("[data-pick]:visible").count() == 1
    page.locator("#all-tab").click()
    # A missing image should identify the design by name, then allow a retry.
    first = page.locator("[data-pick]").first.get_attribute("data-pick")
    page.route(f"**/images/items/{first}.png", lambda route: route.abort(), times=1)
    page.locator("#export-catalog").click()
    page.wait_for_function("document.querySelector('#export-status').textContent.includes('読み込めません')")
    error = page.locator("#export-status").inner_text()
    assert first not in error and page.locator(".open-card .name").first.inner_text() in error
    page.locator("#export-catalog").click()
    page.wait_for_function("document.querySelector('#export-preview').naturalWidth > 0", timeout=30000)
    assert "noindex" in (ROOT / "yukkuri-yacht.html").read_text("utf-8")
    print("OK: legacy anchor, keyboard, language switching, history, slides, event selection and PNG")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(reduced_motion="reduce", service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/*", serve)
        page.set_default_timeout(5000)
        check_pages(page)
        check_mobile_menu(page)
        check_actions(page)
        assert not errors, errors
        browser.close()
