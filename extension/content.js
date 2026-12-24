// The font does the masking; the script only allows toggling per site.
(function () {
  const KEY = "redact-sc-off:" + location.host;
  if (localStorage.getItem(KEY) === "1") {
    document.documentElement.style.setProperty("--redact-font", "initial");
  }
})();
