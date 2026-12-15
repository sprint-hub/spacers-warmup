(function () {
  "use strict";

  const root = document.documentElement;
  const toggle = document.querySelector("[data-theme-toggle]");
  const label = document.querySelector("[data-theme-label]");

  if (!toggle || !label) {
    return;
  }

  function isDark() {
    return root.dataset.theme === "dark";
  }

  function updateLabel() {
    const dark = isDark();
    label.textContent = dark ? "Light mode" : "Dark mode";
    toggle.setAttribute("aria-label", dark ? "Use light mode" : "Use dark mode");
  }

  toggle.addEventListener("click", function () {
    const dark = !isDark();
    root.dataset.theme = dark ? "dark" : "light";
    localStorage.setItem("theme", dark ? "dark" : "light");
    updateLabel();
  });

  updateLabel();
})();
