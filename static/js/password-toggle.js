(function () {
  "use strict";

  const toggles = document.querySelectorAll("[data-password-toggle]");

  toggles.forEach(function (button) {
    const input = button.closest(".password-wrap").querySelector("input");
    if (!input) {
      return;
    }

    button.addEventListener("click", function () {
      const reveal = input.type === "password";
      input.type = reveal ? "text" : "password";
      button.setAttribute("aria-pressed", String(reveal));
      button.setAttribute(
        "aria-label",
        reveal ? "Hide password" : "Show password"
      );
      input.focus({ preventScroll: true });
    });
  });
})();
