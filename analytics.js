(() => {
  const live = location.origin === "https://project-dcba.com";
  const page_lang = document.documentElement.lang;
  const pageProduct = document.body.dataset.product || "none";

  // Older pages already initialize gtag. Only load it once on production.
  if (live && !window.gtag) {
    const id = "G-6TH5Z74SLX";
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag("js", new Date());
    window.gtag("config", id, {
      page_location: location.origin + location.pathname,
      page_referrer: document.referrer.split(/[?#]/)[0],
    });
    const script = document.createElement("script");
    script.async = true;
    script.src = "https://www.googletagmanager.com/gtag/js?id=" + id;
    document.head.append(script);
  }

  window.trackEvent = (name, params = {}) => {
    if (live && typeof window.gtag === "function") window.gtag("event", name, params);
  };

  function shopId(link) {
    const { protocol, hostname, pathname, dataset } = link;
    if (protocol !== "https:") return null;
    const legacy = dataset.track?.startsWith("event_catalog_booth_");
    const query = new URL(link.href).searchParams;
    if (dataset.shop === "melonbooks" && hostname === "www.melonbooks.co.jp" &&
        pathname === "/circle/index.php" && query.get("circle_id") === "24737") return "melonbooks";
    if (dataset.shop === "akibao" && hostname === "www.akibaoo.com" &&
        pathname === "/GoodsList.jsp" && query.get("keyword") === "Project-D.C.B.A") return "akibao";
    if (dataset.shop === "grep" && hostname === "www.grep-tsuhan.net" &&
        pathname === "/" && query.get("mode") === "grp" && query.get("gid") === "3045437") return "grep";
    if ((dataset.shop === "booth" || legacy) &&
        ((hostname === "p-dcba.booth.pm" && /^\/items(\/\d+)?\/?$/.test(pathname)) ||
         (hostname === "booth.pm" && /^\/(ja|en|zh-tw)\/items\/\d+\/?$/.test(pathname)))) {
      return "booth";
    }
    if (dataset.shop === "akbh" && hostname === "shop.akbh.jp" &&
        /^\/(en\/|zh-hant\/)?(collections\/vendors(\/products\/\d+)?|products\/\d+)\/?$/.test(pathname)) {
      return "akbh";
    }
    return null;
  }

  function decorate(link) {
    const shop = shopId(link);
    if (shop === "booth") {
      const url = new URL(link.href);
      url.searchParams.set("utm_source", "project-dcba.com");
      url.searchParams.set("utm_medium", "referral");
      url.searchParams.set("utm_campaign", "hp_booth");
      url.searchParams.set("utm_content", link.dataset.track);
      link.href = url.href;
    }
    return shop;
  }

  document.querySelectorAll("a[data-track]").forEach(decorate);
  function onClick(event) {
    if (event.type === "auxclick" && event.button !== 1) return;
    const link = event.target.closest("a[data-track], a[data-lang]");
    if (!link || event.defaultPrevented) return;
    if (link.dataset.lang) {
      window.trackEvent("language_switch", {
        page_lang, target_lang: link.dataset.lang, product_code: pageProduct,
      });
      return;
    }
    if (!/^https?:$/.test(link.protocol) || link.origin === location.origin) return;
    const shop = decorate(link);
    window.trackEvent("outbound_click", {
      event_category: "engagement", event_label: link.dataset.track,
      destination: link.origin + link.pathname,
    });
    if (!shop) return;
    const link_position = link.dataset.trackPosition || "unspecified";
    if (link.dataset.shop) {
      window.trackEvent("shop_click", {
        shop_id: shop, product_code: link.dataset.product || "none", page_lang, link_position,
      });
    }
    if (shop === "booth") {
      window.trackEvent("booth_click", {
        link_id: link.dataset.track, link_position,
        source_page_path: location.pathname, destination_path: link.pathname,
      });
    }
  }
  document.addEventListener("click", onClick);
  document.addEventListener("auxclick", onClick);
})();
