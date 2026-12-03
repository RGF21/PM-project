/* Grade Management System – small helpers that CSS cannot do alone.
   Kept in this file because the Content-Security-Policy only allows
   scripts from the same site (no inline JavaScript). */
(function () {
  "use strict";

  function prefersReducedMotion() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function dismissFlash(flash) {
    if (!flash || !flash.parentNode) return;
    if (prefersReducedMotion()) {
      flash.remove();
      return;
    }
    flash.classList.add("is-hiding");
    var done = false;
    function remove() {
      if (done) return;
      done = true;
      if (flash.parentNode) flash.remove();
    }
    flash.addEventListener("animationend", remove);
    window.setTimeout(remove, 300);
  }

  document.addEventListener("click", function (event) {
    var button = event.target.closest(".flash-close");
    if (!button) return;
    dismissFlash(button.closest(".flash"));
  });
})();
