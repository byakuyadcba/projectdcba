"""Build the public catalog with Python 3.10+ and the standard library."""
import argparse
import json
import posixpath
import struct
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://project-dcba.com/"
BRAND = "Project-D.C.B.A"
LANGS = {"ja": ("", "日本語", "ja_JP"), "en": ("en/", "English", "en_US"),
         "zh-Hant": ("zh-hant/", "繁體中文", "zh_TW")}
SOCIAL = {"X": "https://x.com/project_DCBA", "pixiv": "https://www.pixiv.net/users/7646633",
          "Instagram": "https://www.instagram.com/project_dcba"}

# Reviewed public identifiers. Keep independent of the business inventory.
APPROVED = {
    "TH75PM": ("reimu", "9439670", "2100000185115", 500),
    "TH76PM": ("marisa", "9439894", "2100000185122", 500),
    "TH56PM": ("sakuya", "7812334", "2100000173761", 500),
    "TH54PM": ("allchara", "7303390", "2100000169993", 500),
    "TH55PM": ("koishi", "7812241", "2100000173754", 500),
    "TH32PM": ("koumakan", "5786490", "2100000158645", 550),
    "TH30PM": ("kaikidan", "5786502", "2100000158652", 600),
    "TH53PM": ("sanae", "7303179", "2100000169986", 500),
}
FEATURED = ["TH56PM", "TH54PM", "TH55PM", "TH53PM", "TH32PM"]
# Already published artwork only. These previews don't imply availability.
PREVIEWS = {"suika": "TH42PM", "hifuu": "TH29PM", "youmu-yuyuko": "TH24PM"}
# BOOTH domestic example in JPY, checked 2026-12-18. The option is a separate item.
MAT_EXAMPLE, ROLL_OPTION, TAKKYUBIN_60 = 3000, 100, 740
BOOTH_LOCALES = {"ja": "ja", "en": "en", "zh-Hant": "zh-tw"}
ARROW = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>'
OUT = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 19 19 5M6 5h13v13"/></svg>'
ZOOM = '<svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M7 10h6m-3-3v6"/></svg>'


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key: {key}")
        result[key] = value
    return result


def load(name):
    return json.loads((ROOT / "data" / (name + ".json")).read_text("utf-8"), object_pairs_hook=unique)


def translated(obj, reference, location):
    if isinstance(reference, dict):
        if not isinstance(obj, dict) or obj.keys() != reference.keys():
            raise ValueError(f"Missing or extra translations: {location}")
        return {k: translated(obj[k], v, location + "/" + k) for k, v in reference.items()}
    if not isinstance(obj, str) or not obj.strip():
        raise ValueError(f"Missing translation: {location}")
    return escape(obj)


def read_data():
    items = load("public-products")
    products = unique([(p["sku"], p) for p in items])
    if products.keys() != APPROVED.keys():
        raise ValueError("Public SKU list does not match approval")
    strings = {lang: load("i18n/" + lang) for lang in LANGS}
    if strings["ja"]["products"].keys() != products.keys():
        raise ValueError("Japanese translation list does not match public SKU list")
    if strings["ja"]["previews"].keys() != PREVIEWS.keys():
        raise ValueError("Preview titles must match the selected designs")
    for sku in PREVIEWS.values():
        for suffix in ("_mini.jpg", ".png"):
            if not (ROOT / "images/items" / (sku + suffix)).stat().st_size:
                raise ValueError(f"Empty preview for {sku}")
    for sku, p in products.items():
        if (p["slug"], p["booth"], p["akbh"], p["width"]) != APPROVED[sku] or p["height"] != 300:
            raise ValueError(f"Incorrect listing or size for {sku}")
        if not p["artist"].strip() or p["material"] != "polyester_rubber":
            raise ValueError(f"Incomplete credits or materials for {sku}")
        if sku == "TH54PM" and p.get("collab") != "Production.NS":
            raise ValueError("Missing collaboration credit")
        p["image"] = f"images/items/{sku}.png"
        p["thumb"] = f"images/items/{sku}_mini.jpg"
        with (ROOT / p["image"]).open("rb") as png:
            p["w"], p["h"] = struct.unpack(">II", png.read(24)[16:])
        if (ROOT / p["thumb"]).stat().st_size == 0:
            raise ValueError(f"Empty thumbnail for {sku}")
    return products, {k: translated(v, strings["ja"], k) for k, v in strings.items()}


def url(lang, file):
    return BASE + LANGS[lang][0] + ("" if file == "index.html" else file)


def detail(p):
    return "playmat-" + p["slug"] + ".html"


def size(p):
    return f'{p["width"]} × {p["height"]} mm'


RETAILERS = {
    "akbh": "https://shop.akbh.jp/{prefix}collections/vendors?filter.v.availability=1&q=Project-D.C.B.A",
    "akibao": "https://www.akibaoo.com/GoodsList.jsp?category_id=&keyword=Project-D.C.B.A",
    "grep": "https://www.grep-tsuhan.net/?gid=3045437&mode=grp",
    "melonbooks": "https://www.melonbooks.co.jp/circle/index.php?circle_id=24737",
}
ICONS = {
    "domestic": '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 9l2-6h14l2 6M3 9a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0M5 12v9h14v-9M10 21v-6h4v6M9 9l1-6m5 6-1-6"/></svg>',
    "events": '<svg aria-hidden="true" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 2v6M17 2v6M3 10h18m-14 5 3 3 6-6"/></svg>',
    "overseas": '<svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4.5" ry="10"/><path d="M2 12h20"/></svg>',
}


def retailer_url(lang, key):
    return RETAILERS[key].format(prefix=LANGS[lang][0])


def credited(lang, name):
    return name + ("様" if lang == "ja" else "")


def shop(lang, key, track, position, p=None, style="", hint="", label=""):
    """BOOTH calls Traditional Chinese zh-tw, AKIBA-HOBBY calls it zh-hant."""
    if key == "booth":
        label = label or "BOOTH"
        href = "https://p-dcba.booth.pm/items"
        if p:
            if lang != "ja":
                href = f"https://booth.pm/{BOOTH_LOCALES[lang]}/items"
            href += "/" + p["booth"]
    else:
        label = credited(lang, "AKIBA-HOBBY")
        href = "https://shop.akbh.jp/" + LANGS[lang][0]
        href = href + "products/" + p["akbh"] if p else retailer_url(lang, key)
    sku = p["sku"] if p else "none"
    if hint:
        label = f'<span>{label}<small>{hint}</small></span>'
    return (f'<a class="{style}" href="{escape(href)}" data-shop="{key}" data-product="{sku}" '
            f'data-track="{track}" data-track-position="{position}">{label}{OUT}</a>')


class Site:
    def __init__(self, lang, products, strings):
        self.lang = lang
        self.root = "../" if lang != "ja" else ""
        self.t = strings[lang]
        self.ja = strings["ja"]
        self.products = products
        self.words = self.t["products"]

    def shops(self, p, position):
        prefix = "playmats_card" if position == "product_card" else "playmat_detail"
        # Prefer domestic sales in Japanese and direct shipping in overseas editions.
        order = ("booth", "akbh") if self.lang == "ja" else ("akbh", "booth")
        links = []
        for key in order:
            hint = self.t[key + "Hint"] if position == "product_detail" or self.lang != "ja" else ""
            track = f'{prefix}_{key}_{p["slug"]}'
            links.append(shop(self.lang, key, track, position, p, "button", hint))
        return '<div class="shops">' + "".join(links) + "</div>"

    def packing(self, guide=False):
        t = self.t
        # A fragment inside <details> opens the example directly from the overseas guide.
        target = ' id="booth-rolled"' if guide else ""
        href = f"https://booth.pm/{BOOTH_LOCALES[self.lang]}/items/5452065"
        rows = (("mat", MAT_EXAMPLE), ("option", ROLL_OPTION), ("shipping", TAKKYUBIN_60))
        costs = "".join(f'<tr><th scope="row">{t["cost"][key]}</th><td>{t["yen"].format(value)}</td></tr>'
                        for key, value in rows)
        total = t["yen"].format(sum(value for _, value in rows))
        # Count the option as an outbound link, not a click on the playmat.
        return f'''<p class="note">{t['pack']}</p>
        <details class="packing">
          <summary>{t['rollTitle']}</summary>
          <p{target}>{t['rollHow']}</p>
          <table class="cost" aria-label="{t['rollTitle']}">
            <tbody>{costs}</tbody>
            <tfoot><tr><th scope="row">{t["cost"]["total"]}</th><td>{total}</td></tr></tfoot>
          </table>
          <p>{t['rollNote']}</p>
          <a class="textlink" href="{href}" data-track="booth_shipping_option">{t['rollLink']}{OUT}</a>
        </details>'''

    def credit(self, p):
        artist = credited(self.lang, escape(p["artist"]))
        return f'<span class="credit">{self.t["credit"].format(artist=artist)}</span>'

    def related(self, p):
        others = [item for item in self.products.values()
                  if item["artist"] == p["artist"] and item["sku"] != p["sku"]]
        if not others:
            return ""
        heading = self.t["related"].format(artist=credited(self.lang, escape(p["artist"])))
        links = "".join(f'<a href="{detail(item)}">{self.image(item, small=True, lazy=True)}'
                        f'<span>{self.words[item["sku"]]["name"]}{ARROW}</span></a>' for item in others[:2])
        return f'''
    <section class="related">
      <h2>{heading}</h2>
      <div>{links}</div>
    </section>'''

    def more_designs(self):
        t = self.t
        previews = ""
        for slug, sku in PREVIEWS.items():
            src = f"{self.root}images/items/{sku}"
            name = t["previews"][slug]
            previews += f'''<a href="{src}.png" data-zoom="{slug}" data-product="{sku}" aria-label="{name} · {t['zoom']}">
            <img src="{src}_mini.jpg" loading="lazy" width="480" height="292" alt="{name}">
            <span>{name}{ZOOM}</span></a>'''
        return f'''<section class="more-designs">
      <div>
        <h2>{t['moreDesigns']}</h2>
        <p>{t['range']}</p>
      </div>
      <div class="previews">{previews}</div>
      {shop(self.lang, "booth", "playmats_more_goods", "more_goods", style="textlink", label=t["moreGoods"])}
    </section>'''

    def image(self, p, small=False, lazy=False):
        alt = self.words[p["sku"]]["alt"]
        src = p["thumb"] if small else p["image"]
        loading = ' loading="lazy"' if lazy else ""
        # Reserve the artwork's aspect ratio while the thumbnail loads.
        dims = f' width="{p["w"]}" height="{p["h"]}"'
        return f'<img src="{self.root}{src}" alt="{alt}"{dims}{loading}>'

    def art(self, p):
        return f'''<a class="art" data-zoom="{p['slug']}" data-product="{p['sku']}" href="{self.root}{p['image']}">
          {self.image(p)}<span>{ZOOM}<span class="zoom-label">{self.t["zoom"]}</span></span></a>'''

    def viewer(self):
        t = self.t
        return f'''
  <dialog aria-label="{t['zoom']}">
    <div class="viewer-actions">
      <button type="button" class="magnify" data-fit="{t['fit']}" data-closer="{t['closer']}">{t['closer']}</button>
      <button type="button" class="close" aria-label="{t['close']}">×</button>
    </div>
    <div class="viewport" tabindex="0"><img alt=""></div>
  </dialog>'''

    def layout(self, file, title, description, body, product=None, cover=None):
        t, lang, root = self.t, self.lang, self.root
        pic = product or cover or self.products[FEATURED[0]]
        sku = product["sku"] if product else "none"
        meta = ""
        switch = ""
        for code, (folder, label, _) in LANGS.items():
            meta += f'  <link rel="alternate" hreflang="{code}" href="{url(code, file)}">\n'
            if code != lang:
                path = posixpath.relpath(folder + file, LANGS[lang][0] or ".")
                switch += f'<a lang="{code}" hreflang="{code}" data-lang="{code}" href="{path}">{label}</a>'
        links = ""
        for target, key in [("playmats.html", "catalog"), ("shopping.html", "guide"), ("about.html", "about")]:
            if target == file:
                links += f'<span aria-current="page">{t[key]}</span>'
            else:
                href = target + "#" + product["slug"] if product and key == "catalog" else target
                links += f'<a href="{href}">{t[key]}</a>'
        social = ""
        if file != "about.html":
            links_out = " ".join(f'<a href="{href}" rel="me" data-track="nav_{name.lower()}">{name}{OUT}</a>'
                                 for name, href in SOCIAL.items())
            social = f'\n      <div>{links_out}</div>'
        aliases = ["Project-DCBA", "Project DCBA", "project-dcba", "project-D.C.B.A"]
        schema = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebSite", "@id": BASE + "#website", "url": BASE, "name": BRAND,
             "alternateName": aliases + ["project-dcba.com"], "publisher": {"@id": BASE + "#organization"}},
            {"@type": "Organization", "@id": BASE + "#organization", "name": BRAND,
             "description": t["intro"], "alternateName": aliases, "url": BASE, "sameAs": list(SOCIAL.values())}
        ]}
        return f'''<!doctype html>
<!-- Generated by scripts/build-site.py -->
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} | {BRAND}</title>
  <meta name="description" content="{description}">
  <link rel="canonical" href="{url(lang, file)}">
{meta}  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{BRAND}">
  <meta property="og:locale" content="{LANGS[lang][2]}">
  <meta property="og:url" content="{url(lang, file)}">
  <meta property="og:title" content="{title} | {BRAND}">
  <meta property="og:description" content="{description}">
  <meta property="og:image" content="{BASE}{pic['image']}">
  <meta property="og:image:alt" content="{self.words[pic['sku']]['alt']}">
  <meta name="twitter:card" content="summary_large_image">
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
  <link rel="stylesheet" href="{root}catalog.css">
  <script defer src="{root}analytics.js"></script>
  <script defer src="{root}catalog.js"></script>
</head>
<body data-product="{sku}">
  <a class="skip" href="#main">{t['skip']}</a>
  <header><div class="wrap bar">
    <a class="brand" href="index.html" aria-label="{BRAND} · {t['home']}">
      <img src="{root}images/dcba-logo.svg" width="168" height="68" alt="{BRAND}">
    </a>
    <button class="menu-toggle" type="button" aria-label="{t['nav']}" aria-controls="main-nav" aria-expanded="false" hidden>
      <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M2 5h20M2 12h20M2 19h20"/></svg>
    </button>
    <nav id="main-nav" aria-label="{t['nav']}">{links}</nav>
    <details class="langs">
      <summary aria-label="Language · {LANGS[lang][1]}">{ICONS['overseas']}<span>{LANGS[lang][1]}</span></summary>
      <nav aria-label="Language">{switch}</nav>
    </details>
  </div></header>
  <main id="main" class="wrap">
{body}
  </main>
  <footer><div class="wrap">
    <div class="foot"><small>© {BRAND}</small>{social}
    </div>
  </div></footer>{self.viewer() if product or file == 'playmats.html' else ''}
</body>
</html>
'''

    def home(self):
        t = self.t
        online = "domestic" if self.lang == "ja" else "overseas"
        news = "".join(f'<li><time datetime="{date}">{date.replace("-", ".")}</time><p>{message}</p></li>'
                       for date, message in sorted(t["newsItems"].items(), reverse=True))
        slides = ""
        for i, sku in enumerate(FEATURED):
            p = self.products[sku]
            slides += f'''<figure {'hidden' if i else ''}>
              <a href="{detail(p)}">{self.image(p, lazy=i>0)}
              <span class="caption"><b>{self.words[sku]['name']}{ARROW}</b>{self.credit(p)}</span></a>
            </figure>\n'''
        body = f'''    <section class="hero">
      <div class="intro">
        <p class="kicker">{t['circle']}</p>
        <h1>{BRAND}</h1>
        <p class="lead">{t['intro']}</p>
        <div class="actions"><a class="button primary" href="playmats.html" data-track="home_showcase_playmats">{t['browse']}{ARROW}</a>
          <a class="textlink" href="shopping.html">{t['guide']}{ARROW}</a></div>
      </div>
      <section class="show" aria-label="{t['feature']}">
        <div aria-live="polite">{slides}</div>
        <div class="controls" hidden>
          <button type="button" aria-label="{t['prev']}">{ARROW}</button>
          <span><b>01</b> / {len(FEATURED):02}</span>
          <button type="button" aria-label="{t['next']}">{ARROW}</button>
        </div>
      </section>
    </section>
    <div class="home-info">
      <section>
        <h2>{t['homeBuyTitle']}</h2>
        <p>{t['homeBuy']}</p>
        <div class="actions">
          <a class="textlink" href="{self.root}event-playmats.html" data-track="home_update_event_playmats">{t['event']}{ARROW}</a>
          <a class="textlink" href="shopping.html#{online}">{t['homeOnline']}{ARROW}</a>
        </div>
      </section>
      <section>
        <h2>{t['aboutTitle']}</h2>
        <p>{t['profile']}</p>
        <a class="textlink" href="about.html" data-track="home_about_link">{t['about']}{ARROW}</a>
      </section>
    </div>
    <section class="profile news">
      <h2>{t["news"]}</h2>
      <ul>{news}</ul>
    </section>'''
        return self.layout("index.html", t["circle"] + " · " + t["catalog"], t["intro"], body)

    def listing(self):
        t = self.t
        cards = ""
        for i, (sku, p) in enumerate(self.products.items()):
            name, slug = self.words[sku]["name"], p["slug"]
            alias = '<span id="hifuu"></span>' if slug == "sakuya" and self.lang == "ja" else ""
            cards += f'''      <article id="{slug}">{alias}
        <div class="work">
          {self.image(p, small=True, lazy=i>2)}
          <h2><a href="{detail(p)}">{name}{ARROW}</a></h2>
          {self.credit(p)}
          <a class="zoom" href="{self.root}{p['image']}" data-zoom="{slug}" data-product="{sku}"
             aria-label="{name} · {t['zoom']}">{ZOOM}</a>
        </div>
        <div class="card-meta">
          <p class="meta">{size(p)}</p>
          <details class="quick-buy">
            <summary aria-label="{name} · {t['buy']}">{t['shops']}</summary>
            {self.shops(p, 'product_card')}
            {self.packing()}
          </details>
        </div>
      </article>\n'''
        intro = t["listIntro"].format(count=len(self.products))
        body = f'''    <div class="heading collection">
      <h1>{t['listTitle']}</h1><p>{intro}</p>
      <a class="textlink" href="{self.root}event-playmats.html">{t['event']}{ARROW}</a>
    </div>
    <section class="grid" aria-label="{t['listTitle']}">
{cards}    </section>
    {self.more_designs()}'''
        return self.layout("playmats.html", t["listTitle"], intro, body)

    def product(self, p):
        t, sku = self.t, p["sku"]
        word = self.words[sku]
        title = word["name"] + " " + t["product"]
        rows = [("size", size(p)), ("artist", credited(self.lang, escape(p["artist"])))]
        if "collab" in p:
            rows.append(("collab", credited(self.lang, escape(p["collab"]))))
        rows.append(("material", t[p["material"]]))
        if self.lang != "ja":
            jp = self.ja["products"][sku]["name"]
            rows.append(("original", f'<span lang="ja">{jp} プレイマット</span>'))
        specs = "".join(f'<div><dt>{t[k]}</dt><dd>{v}</dd></div>' for k, v in rows)
        guide = "shopping.html" if self.lang == "ja" else "shopping.html#overseas"
        body = f'''    <a class="back" href="playmats.html#{p['slug']}">{ARROW}{t['back']}</a>
    <article class="detail">
      {self.art(p)}
      <div class="description">
        <p class="kicker">{t['series']} / {t['product']}</p>
        <h1>{word['name']}</h1>
        <p>{word['description']}</p>
      </div>
      <dl>{specs}</dl>
      <section class="purchase">
        <h2>{t['buy']}</h2>
        {self.shops(p, 'product_detail')}
        <p class="note">{t['shopNote']}</p>
        {self.packing()}
        <div class="actions">
          <a class="textlink" href="shopping.html#retailers">{t['otherShops']}{ARROW}</a>
          <a class="textlink" href="{guide}">{t['guide']}{ARROW}</a>
        </div>
      </section>
    </article>{self.related(p)}'''
        return self.layout(detail(p), title + " | " + t["series"], title + " · " + size(p) + " · " + word["description"], body, p)

    def partners(self):
        t = self.t
        entries = ""
        for key in RETAILERS:
            href = retailer_url(self.lang, key)
            sub = t[{"akbh": "inStock", "akibao": "searchResults"}.get(key, "works")]
            if key != "akbh" and self.lang != "ja":
                sub += " · 日本語"
            entries += f'''<li><a href="{escape(href)}" data-shop="{key}" data-product="none"
            data-track="guide_{key}" data-track-position="retailer_list">
            <span>{credited(self.lang, t[key])}<small>{sub}</small></span>{OUT}</a></li>'''
        return f'''<section class="directory" id="retailers">
          <h2>{t["partners"]}</h2>
          <ul>{entries}</ul><p class="note">{t["partnerNote"]}</p>
        </section>'''

    def about(self):
        t = self.t
        channels = "".join(
            f'<li><a href="{href}" rel="me" data-track="about_{name.lower()}">'
            f'<span>{name}<small>{t["channels"][name]}</small></span>{OUT}</a></li>'
            for name, href in SOCIAL.items())
        store = shop(self.lang, "booth", "about_booth", "about", hint=t["channels"]["BOOTH"])
        milestones = [(t["start"], "first"), (t["cards"], "sleeves"), ("2018", "artbook"),
                      ("2021", "ten"), ("2025", "mobile"), ("2026", "languages")]
        history = "".join(f"<div><dt>{year}</dt><dd>{t[key]}</dd></div>" for year, key in milestones)
        artwork = self.products["TH54PM"]
        body = f'''    <section class="story">
      <div><p class="kicker">{t['circle']}</p><h1>{t['aboutTitle']}</h1>
        <p>{t['aboutIntro']}</p>
        <p>{t['aboutTable']}</p>
        <p class="byline"><strong>{t['leader']}　<span lang="ja">白夜</span></strong> {t['origin']}</p>
      </div>
      <figure><a href="{detail(artwork)}">{self.image(artwork)}
        <span class="caption"><b>{self.words['TH54PM']['name']}{ARROW}</b></span></a>
      </figure>
    </section>
    <section class="directory channels">
      <h2>{t["follow"]}</h2>
      <ul>{channels}<li>{store}</li></ul>
    </section>
    <section class="profile timeline">
      <div><p class="kicker">History</p><h2>{t['history']}</h2></div>
      <dl>{history}</dl>
    </section>'''
        return self.layout("about.html", t["aboutTitle"], t["aboutIntro"], body, cover=artwork)

    def routes(self):
        if self.lang == "ja":
            return ("domestic", "events", "overseas")
        return ("overseas", "domestic", "events")

    def choices(self):
        links = "".join(f'<a href="#{key}">{ICONS[key]}<span>{self.t[key]}</span>{ARROW}</a>'
                        for key in self.routes())
        return f'<nav class="choices" aria-label="{self.t["guide"]}">{links}</nav>'

    def guide(self):
        t = self.t
        domestic = f'''<section class="route" id="domestic">
      <h2>{t['domestic']}</h2>
      <div class="direct-shop">
        <div><h3>{t['boothTitle']}</h3><p>{t['boothText']}</p>
        {self.packing(guide=True)}</div>
        {shop(self.lang, 'booth', 'guide_domestic_booth', 'domestic', style='button primary')}
      </div>
      {self.partners()}
    </section>'''
        events = f'''<section class="route events" id="events">
      <h2>{t['events']}</h2>
      <div><p>{t['eventText']}</p><p>{t['eventHint']}</p>
        <div class="actions">
          <a class="button primary" href="{self.root}event-playmats.html">{t['event']}{ARROW}</a>
          <a class="textlink" href="{SOCIAL['X']}" data-track="guide_x">{t['eventX']}{OUT}</a>
        </div>
      </div>
    </section>'''
        methods = ""
        for key, store, name in [("direct", "akbh", credited(self.lang, t["akbh"])), ("proxy", "booth", "BOOTH × Buyee")]:
            methods += f'''<section>
          <p class="kicker">{name}</p>
          <h3>{t[key]}</h3><p>{t[key+"Text"]}</p>
          {shop(self.lang, store, "guide_"+store, "shopping_guide", style="button primary")}
        </section>'''
        overseas = f'''<section class="route" id="overseas">
      <h2>{t['overseas']}</h2>
      <div class="methods">{methods}</div>
      <div class="notes">
        <section><h3>{t['shipping']}</h3><div><p>{t['pack']} {t['repack']}</p>
          <a class="textlink" href="#booth-rolled">{t['rollTitle']}{ARROW}</a></div></section>
        <section><h3>{t['fees']}</h3><p>{t['feeText']}</p></section>
        <section><h3>{t['other']}</h3><div><p>{t['otherText']}</p>
          <a class="textlink" href="https://booth.pixiv.help/hc/ja/articles/231282348" data-track="guide_help">{t['help']} (日本語){OUT}</a></div></section>
      </div>
    </section>'''
        sections = {"domestic": domestic, "events": events, "overseas": overseas}
        body = f'''    <div class="heading guide-heading">
      <h1>{t['guide']}</h1><p>{t['guideIntro']}</p>
      {self.choices()}
    </div>
    {"".join(sections[key] for key in self.routes())}
    <a class="textlink" href="playmats.html">{t['browse']}{ARROW}</a>'''
        return self.layout("shopping.html", t["guide"], t["guideIntro"], body)


def generate():
    products, strings = read_data()
    files = {}
    urls = [BASE + "event-playmats.html"]
    for lang, (folder, _, _) in LANGS.items():
        site = Site(lang, products, strings)
        pages = {"index.html": site.home(), "playmats.html": site.listing(), "shopping.html": site.guide(),
                 "about.html": site.about()}
        pages.update({detail(p): site.product(p) for p in products.values()})
        for file, html in pages.items():
            files[folder + file] = html
            urls.append(url(lang, file))
    files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                            + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Report stale pages without writing")
    args = parser.parse_args()
    outputs = generate()
    stale = []
    for filename, content in outputs.items():
        path = ROOT / filename
        if path.exists() and path.read_text("utf-8") == content:
            continue
        if args.check:
            stale.append(filename)
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        raise SystemExit("Stale output: " + ", ".join(stale))
    print(f"OK: {len(outputs) - 1} pages and sitemap")
