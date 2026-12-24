"use strict";
// Detect language only on the root landing page. Explicit URLs always win.
if (document.documentElement.dataset.autoLanguage === "true") {
  const supported = ["de","en","fr","it","es","nl","pt","ja"];
  const preferences = navigator.languages || [navigator.language];
  const match = preferences.map(value => value.toLowerCase().split("-")[0])
    .find(value => supported.includes(value)) || "en";
  location.replace(new URL(match + "/" + location.search + location.hash, location.href));
}
const menu = document.querySelector(".languages");
if (menu) {
  document.addEventListener("click", event => {
    if (!menu.contains(event.target)) menu.open = false;
  });
  menu.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
}

const tour = document.getElementById("tour");
if (tour?.showModal) {
  const video = tour.querySelector("video");
  for (const link of document.querySelectorAll('a[aria-controls="tour"]')) {
    link.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      tour.showModal();
      video.src = link.href;
      video.play().catch(() => { /* Native controls remain available. */ });
    });
  }
  tour.addEventListener("click", event => {
    if (event.target === tour) tour.close();
  });
  tour.addEventListener("close", () => {
    video.pause();
    video.removeAttribute("src");
    video.load();
  });
}

// Open genuine screenshots in the page, keeping their ordinary image links
// for browsers without dialogs/JS and for modifier-clicks.
const imageViewer = document.getElementById("image-viewer");
if (imageViewer?.showModal) {
  const body = imageViewer.querySelector(".image-viewer-body");
  let opener = null;
  for (const link of document.querySelectorAll('a[aria-controls="image-viewer"]')) {
    link.addEventListener("click", event => {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey ||
          event.metaKey || event.shiftKey || event.altKey) return;
      if (imageViewer.open) return;
      event.preventDefault();
      opener = link;
      const image = new Image();
      image.alt = link.dataset.imageAlt ?? link.querySelector("img").alt;
      image.src = link.href;
      body.replaceChildren(image);
      imageViewer.showModal();
    });
  }
  imageViewer.addEventListener("click", event => {
    if (event.target === imageViewer) imageViewer.close();
  });
  imageViewer.addEventListener("close", () => {
    body.replaceChildren();
    opener?.focus({preventScroll: true});
    opener = null;
  });
}
