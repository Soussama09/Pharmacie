(() => {
  const surfaces = document.querySelectorAll(".fluid-glass");
  const supportsPointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (!supportsPointer || reducedMotion) return;

  surfaces.forEach((surface) => {
    let frame = 0;
    let pointerX = 0;
    let pointerY = 0;

    surface.addEventListener("pointermove", (event) => {
      pointerX = event.clientX;
      pointerY = event.clientY;
      if (frame) return;

      frame = window.requestAnimationFrame(() => {
        const bounds = surface.getBoundingClientRect();
        const x = Math.max(0, Math.min(1, (pointerX - bounds.left) / bounds.width));
        const y = Math.max(0, Math.min(1, (pointerY - bounds.top) / bounds.height));
        surface.style.setProperty("--glass-x", `${x * 100}%`);
        surface.style.setProperty("--glass-y", `${y * 100}%`);

        if (!surface.classList.contains("site-header")) {
          surface.style.setProperty("--glass-tilt-x", `${(0.5 - y) * 2.4}deg`);
          surface.style.setProperty("--glass-tilt-y", `${(x - 0.5) * 2.4}deg`);
        }
        frame = 0;
      });
    });

    surface.addEventListener("pointerleave", () => {
      if (frame) window.cancelAnimationFrame(frame);
      frame = 0;
      surface.style.removeProperty("--glass-x");
      surface.style.removeProperty("--glass-y");
      surface.style.removeProperty("--glass-tilt-x");
      surface.style.removeProperty("--glass-tilt-y");
    });
  });
})();
