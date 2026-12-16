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
