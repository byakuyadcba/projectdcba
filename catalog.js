(() => {
  const toggle = document.querySelector(".menu-toggle");
  const nav = document.getElementById("main-nav");
  const languages = document.querySelector(".langs");
  const narrow = window.matchMedia("(max-width: 820px)");
  function setMenu(open) {
    toggle.hidden = !narrow.matches;
    toggle.setAttribute("aria-expanded", String(open));
    nav.hidden = narrow.matches && !open;
    if (open) languages.open = false;
  }
  setMenu(false);
  narrow.addEventListener("change", () => setMenu(false));
  toggle.addEventListener("click", () => setMenu(nav.hidden));
  function dismiss(event) {
    if (!languages.contains(event.target)) languages.open = false;
    if (!toggle.contains(event.target) && !nav.contains(event.target)) setMenu(false);
  }
  document.addEventListener("click", dismiss);
  document.addEventListener("focusin", dismiss);
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape") return;
    if (languages.open) {
      languages.open = false;
      languages.querySelector("summary").focus();
    } else if (!toggle.hidden && !nav.hidden) {
      setMenu(false);
      toggle.focus();
    }
  });

  const slides = [...document.querySelectorAll(".show figure")];
  const controls = document.querySelector(".controls");
  if (controls && slides.length > 1) {
    let index = 0;
    controls.hidden = false;
    controls.querySelectorAll("button").forEach((button, i) => {
      button.addEventListener("click", () => {
        slides[index].hidden = true;
        index = (index + (i ? 1 : -1) + slides.length) % slides.length;
        slides[index].hidden = false;
        controls.querySelector("b").textContent = String(index + 1).padStart(2, "0");
      });
    });
  }

  const dialog = document.querySelector("dialog");
  if (!dialog?.showModal || !dialog.querySelector(".viewer-actions")) return;
  const picture = dialog.querySelector("img");
  const viewport = dialog.querySelector(".viewport");
  const close = dialog.querySelector(".close");
  const magnify = dialog.querySelector(".magnify");
  let opener;

  function setZoom(enlarged, x = 0.5, y = 0.5) {
    viewport.classList.toggle("enlarged", enlarged);
    magnify.textContent = enlarged ? magnify.dataset.fit : magnify.dataset.closer;
    viewport.scrollLeft = enlarged ? x * picture.clientWidth - viewport.clientWidth / 2 : 0;
    viewport.scrollTop = enlarged ? y * picture.clientHeight - viewport.clientHeight / 2 : 0;
  }

  magnify.addEventListener("click", () => {
    const enlarge = !viewport.classList.contains("enlarged");
    setZoom(enlarge);
    if (enlarge) viewport.focus({ preventScroll: true });
  });
  picture.addEventListener("click", event => {
    const bounds = picture.getBoundingClientRect();
    setZoom(!viewport.classList.contains("enlarged"),
            (event.clientX - bounds.left) / bounds.width,
            (event.clientY - bounds.top) / bounds.height);
  });
  document.querySelectorAll("[data-zoom]").forEach(link => {
    link.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      opener = link;
      picture.src = link.href;
      picture.alt = (link.querySelector("img") || link.parentElement.querySelector("img")).alt;
      setZoom(false);
      dialog.showModal();
      close.focus();
      window.trackEvent?.("modal_open", {
        event_label: "playmat_" + link.dataset.zoom,
        product_code: link.dataset.product,
        page_lang: document.documentElement.lang,
      });
    });
  });
  close.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("close", () => opener?.focus({ preventScroll: true }));
})();
