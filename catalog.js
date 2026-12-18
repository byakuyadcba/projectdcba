(() => {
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
  if (!dialog?.showModal) return;
  const picture = dialog.querySelector("img");
  const close = dialog.querySelector("button");
  let opener;
  document.querySelectorAll("[data-zoom]").forEach(link => {
    link.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      opener = link;
      picture.src = link.href;
      picture.alt = link.querySelector("img").alt;
      dialog.showModal();
      close.focus();
      window.trackEvent?.("modal_open", {
        event_label: "playmat_" + link.dataset.zoom,
        product_code: link.dataset.product,
        page_lang: document.documentElement.lang,
      });
    });
  });
  dialog.addEventListener("click", event => {
    if (event.target !== picture) dialog.close();
  });
  dialog.addEventListener("close", () => opener?.focus({ preventScroll: true }));
})();
