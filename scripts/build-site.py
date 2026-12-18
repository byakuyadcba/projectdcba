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

# Reviewed public identifiers, 2026-12-18. Keep independent of the business inventory.
APPROVED = {
    "TH56PM": ("sakuya", "7812334", "2100000173761", 500),
    "TH54PM": ("allchara", "7303390", "2100000169993", 500),
    "TH55PM": ("koishi", "7812241", "2100000173754", 500),
    "TH32PM": ("koumakan", "5786490", "2100000158645", 550),
    "TH30PM": ("kaikidan", "5786502", "2100000158652", 600),
    "TH53PM": ("sanae", "7303179", "2100000169986", 500),
}
FEATURED = ["TH56PM", "TH54PM", "TH55PM", "TH53PM", "TH32PM"]
ARROW = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>'
OUT = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 19 19 5M6 5h13v13"/></svg>'
ZOOM = '<svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M7 10h6m-3-3v6"/></svg>'
MARK = '<svg class="mark" aria-hidden="true" viewBox="0 0 40 40">' + "".join(
    f'<path transform="rotate({a} 20 20)" d="M20 18Q9 9 20 1Q31 9 20 18Z"/>'
    for a in range(0, 360, 60)) + '<circle cx="20" cy="20" r="2"/></svg>'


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


def shop(lang, key, track, position, p=None, style=""):
    """BOOTH calls Traditional Chinese zh-tw, AKIBA-HOBBY calls it zh-hant."""
    if key == "booth":
        label = "BOOTH"
        href = "https://p-dcba.booth.pm/items"
        if p:
            if lang != "ja":
                locale = "zh-tw" if lang == "zh-Hant" else "en"
                href = f"https://booth.pm/{locale}/items"
            href += "/" + p["booth"]
    else:
        label = "AKIBA-HOBBY"
        href = "https://shop.akbh.jp/" + LANGS[lang][0]
        href += "products/" + p["akbh"] if p else "collections/vendors?q=" + BRAND
    sku = p["sku"] if p else "none"
    return (f'<a class="{style}" href="{href}" data-shop="{key}" data-product="{sku}" '
            f'data-track="{track}" data-track-position="{position}">{label}{OUT}</a>')


def shops(lang, p, position):
    prefix = "playmats_card" if position == "product_card" else "playmat_detail"
    return '<div class="shops">' + "".join(
        shop(lang, key, f'{prefix}_{key}_{p["slug"]}', position, p, "button " + key)
        for key in ("booth", "akbh")) + "</div>"


class Site:
    def __init__(self, lang, products, strings):
        self.lang = lang
        self.root = "../" if lang != "ja" else ""
        self.t = strings[lang]
        self.ja = strings["ja"]
        self.products = products
        self.words = self.t["products"]

    def image(self, p, small=False, lazy=False):
        alt = self.words[p["sku"]]["alt"]
        src = p["thumb"] if small else p["image"]
        loading = ' loading="lazy"' if lazy else ""
        dims = "" if small else f' width="{p["w"]}" height="{p["h"]}"'
        return f'<img src="{self.root}{src}" alt="{alt}"{dims}{loading}>'

    def art(self, p, small=False, lazy=False):
        return f'''<a class="art" data-zoom="{p['slug']}" data-product="{p['sku']}" href="{self.root}{p['image']}">
          {self.image(p, small, lazy)}<span>{ZOOM}{self.t["zoom"]}</span></a>'''

    def layout(self, file, title, description, body, product=None):
        t, lang, root = self.t, self.lang, self.root
        pic = product or self.products[FEATURED[0]]
        sku = product["sku"] if product else "none"
        meta = ""
        switch = ""
        for code, (folder, label, _) in LANGS.items():
            meta += f'  <link rel="alternate" hreflang="{code}" href="{url(code, file)}">\n'
            if code == lang:
                switch += f'<span aria-current="page">{label}</span>'
            else:
                path = posixpath.relpath(folder + file, LANGS[lang][0] or ".")
                switch += f'<a lang="{code}" hreflang="{code}" data-lang="{code}" href="{path}">{label}</a>'
        links = ""
        for target, key in [("index.html", "home"), ("playmats.html", "catalog"), ("shopping.html", "guide")]:
            current = ' aria-current="page"' if target == file else ""
            links += f'<a href="{target}"{current}>{t[key]}</a>'
        if lang == "ja":
            links += '<a href="about.html">サークル紹介</a>'
        social = " ".join(f'<a href="{href}" rel="me" data-track="nav_{name.lower()}">{name}{OUT}</a>'
                          for name, href in SOCIAL.items())
        prefix = "playmats_" if file == "playmats.html" else product["slug"] + "_" if product else ""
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
    <a class="brand" href="index.html">{MARK}{BRAND}</a>
    <nav aria-label="{t['nav']}">{links}{shop(lang, 'booth', prefix+'nav_booth', 'navigation')}</nav>
    <nav class="langs" aria-label="Language">{switch}</nav>
  </div></header>
  <main id="main" class="wrap">
{body}
  </main>
  <footer><div class="wrap">
    <div class="foot"><a class="brand" href="index.html">{MARK}{BRAND}</a>
      <div>{social}</div>
    </div>
    <div class="foot"><small>© {BRAND}</small>
      <div><a href="{root}about.html">{t['about']}</a><a href="{root}event-playmats.html">{t['event']}</a><a href="shopping.html">{t['guide']}</a></div>
    </div>
  </div></footer>
  <dialog aria-label="{t['zoom']}"><button type="button" aria-label="{t['close']}">×</button><img alt=""></dialog>
</body>
</html>
'''

    def home(self):
        t = self.t
        slides = ""
        for i, sku in enumerate(FEATURED):
            p = self.products[sku]
            slides += f'''<figure {'hidden' if i else ''}>
              <a href="{detail(p)}">{self.image(p, lazy=i>0)}
              <span class="caption"><b>{self.words[sku]['name']}{ARROW}</b><small>{sku}</small></span></a>
            </figure>\n'''
        news = ""
        if self.lang == "ja":
            news = '''<section class="news"><h2>お知らせ</h2>
            <p><time>2026-12-07</time>サークルのpixivへのリンクを追加しました。</p>
            <p><time>2026-10-09</time><span><a href="event-playmats.html" data-track="home_update_event_playmats">イベント用プレイマットお品書きページ</a>を公開しました。</span></p>
            <p><time>2026-03-18</time>トップページを再構成し、作品導線を整理しました。</p>
            <p><time>2026-02-20</time>プレイマット紹介ページを更新しました。</p></section>'''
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
    <section class="profile">
      <div><p class="kicker">About</p><h2>{t['aboutTitle']}</h2></div>
      <div><p>{t['profile']}</p>
      <div class="actions">
        <a class="textlink" href="{self.root}about.html" data-track="home_about_link">{t['about']}{ARROW}</a>
        {shop(self.lang, 'booth', 'home_showcase_booth', 'showcase', style='textlink')}
        {shop(self.lang, 'akbh', 'home_showcase_akbh', 'showcase', style='textlink')}
        <a href="{SOCIAL['X']}" class="textlink" data-track="home_about_x">X{OUT}</a>
        <a href="{SOCIAL['pixiv']}" class="textlink" data-track="home_about_pixiv" rel="me">pixiv{OUT}</a>
      </div></div>
    </section>
    {news}'''
        return self.layout("index.html", t["circle"] + " · " + t["catalog"], t["intro"], body)

    def listing(self):
        t = self.t
        cards, toc = "", ""
        for i, (sku, p) in enumerate(self.products.items()):
            name, slug = self.words[sku]["name"], p["slug"]
            toc += f'<a href="#{slug}">{name}</a>'
            alias = '<span id="hifuu"></span>' if slug == "sakuya" and self.lang == "ja" else ""
            cards += f'''      <article id="{slug}">{alias}
        {self.art(p, small=True, lazy=i>2)}
        <p class="meta"><span>{sku}</span>{size(p)}</p>
        <h2><a href="{detail(p)}">{name}{ARROW}</a></h2>
        {shops(self.lang, p, 'product_card')}
      </article>\n'''
        body = f'''    <div class="heading">
      <p class="kicker">{t['series']} / Collection</p>
      <h1>{t['listTitle']}</h1><p>{t['listIntro']}</p>
      <div class="actions"><a class="textlink" href="shopping.html">{t['guide']}{ARROW}</a>
      {shop(self.lang, 'booth', 'playmats_lead_booth', 'lead', style='textlink')}
      <a class="textlink" href="{self.root}event-playmats.html">{t['event']}{ARROW}</a></div>
    </div>
    <nav class="toc" aria-label="{t['catalog']}">{toc}</nav>
    <section class="grid" aria-label="{t['listTitle']}">
{cards}    </section>
    <p class="note">{t['buy']} · {t['shopNote']} {t['sold']}</p>'''
        return self.layout("playmats.html", t["listTitle"], t["listIntro"], body)

    def product(self, p):
        t, sku = self.t, p["sku"]
        word = self.words[sku]
        title = word["name"] + " " + t["product"]
        rows = [("artist", escape(p["artist"]))]
        if "collab" in p:
            rows.append(("collab", escape(p["collab"])))
        rows.extend([("size", size(p)), ("material", t[p["material"]])])
        if self.lang != "ja":
            jp = self.ja["products"][sku]["name"]
            rows.append(("original", f'<span lang="ja">{jp} プレイマット</span>'))
        specs = "".join(f'<div><dt>{t[k]}</dt><dd>{v}</dd></div>' for k, v in rows)
        body = f'''    <a class="back" href="playmats.html#{p['slug']}">{ARROW}{t['back']}</a>
    <article class="detail">
      <div>{self.art(p)}</div>
      <div>
        <p class="kicker">{t['series']} / {sku}</p>
        <h1>{word['name']} <small>{t['product']}</small></h1>
        <p>{word['description']}</p>
        <dl>{specs}</dl>
        <h2>{t['buy']}</h2>
        {shops(self.lang, p, 'product_detail')}
        <p class="note">{t['sold']} {t['shopNote']}</p>
      </div>
    </article>
    <section class="packing"><h2>{t['shipping']}</h2><p>{t['pack']}</p>
    <a class="textlink" href="shopping.html">{t['guideTitle']}{ARROW}</a></section>'''
        return self.layout(detail(p), title + " | " + t["series"], title + " · " + size(p) + " · " + word["description"], body, p)

    def guide(self):
        t = self.t
        methods = ""
        for i, (key, store) in enumerate([("direct", "akbh"), ("proxy", "booth")], 1):
            methods += f'''<section>
          <p class="kicker">0{i} / {"AKIBA-HOBBY" if i == 1 else "BOOTH × Buyee"}</p>
          <h2>{t[key]}</h2><p>{t[key+"Text"]}</p>
          {shop(self.lang, store, "guide_"+store, "shopping_guide", style="button primary")}
        </section>'''
        body = f'''    <div class="heading">
      <p class="kicker">{BRAND} / Shopping</p>
      <h1>{t['guideTitle']}</h1><p>{t['guideIntro']}</p>
      <a class="textlink" href="playmats.html">{t['browse']}{ARROW}</a>
    </div>
    <div class="methods">{methods}</div>
    <div class="notes">
      <section><h2>{t['shipping']}</h2><p>{t['pack']}</p></section>
      <section><h2>{t['fees']}</h2><p>{t['feeText']} {t['sold']}</p></section>
      <section><h2>{t['other']}</h2><div><p>{t['otherText']}</p>
        <a class="textlink" href="https://booth.pixiv.help/hc/ja/articles/231282348" data-track="guide_help">{t['help']} (日本語){OUT}</a></div></section>
      <section><h2>{t['inPerson']}</h2><div><p>{t['stores']}</p>
        <div class="actions"><a class="textlink" href="{SOCIAL['X']}" data-track="guide_x">X{OUT}</a>
        <a class="textlink" href="https://www.grep-tsuhan.net/" data-track="guide_grep">Grep{OUT}</a>
        <a class="textlink" href="{self.root}event-playmats.html">{t['event']}{ARROW}</a></div></div></section>
    </div>'''
        return self.layout("shopping.html", t["guideTitle"], t["guideIntro"], body)


def generate():
    products, strings = read_data()
    files = {}
    urls = [BASE + "about.html", BASE + "event-playmats.html"]
    for lang, (folder, _, _) in LANGS.items():
        site = Site(lang, products, strings)
        pages = {"index.html": site.home(), "playmats.html": site.listing(), "shopping.html": site.guide()}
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
