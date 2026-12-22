// Lights the hero's dot grid around a hovering pointer. Adds a layer of brand dots to
// .ah-hero, and sets --ah-light-x and --ah-light-y on it, the pointer's place in that
// layer, which stylesheets/awesome-humans.css masks and eases. A device with no hovering
// pointer, and a reader who asks for reduced motion, see only the grid at rest.
// A block, so these names stay out of the global scope, which the theme's own scripts
// share.
{
  const hero = document.querySelector(".ah-hero");
  if (hero) {
    const tracking = matchMedia(
      "(hover: hover) and (prefers-reduced-motion: no-preference)",
    );
    const light = document.createElement("div");
    light.className = "ah-hero__light";
    light.setAttribute("aria-hidden", "true");
    hero.append(light);

    let frame = 0;
    let pointer;
    addEventListener(
      "pointermove",
      (event) => {
        pointer = event;
        if (frame) {
          return;
        }
        frame = requestAnimationFrame(() => {
          frame = 0;
          // The layer spans the window, so only the pointer's height can leave it.
          // Leaving the window is the stylesheet's to notice.
          const box = light.getBoundingClientRect();
          const over =
            tracking.matches &&
            pointer.pointerType !== "touch" &&
            pointer.clientY >= box.top &&
            pointer.clientY <= box.bottom;
          light.classList.toggle("ah-hero__light--on", over);
          if (over) {
            light.style.setProperty(
              "--ah-light-x",
              `${Math.round(pointer.clientX - box.left)}px`,
            );
            light.style.setProperty(
              "--ah-light-y",
              `${Math.round(pointer.clientY - box.top)}px`,
            );
          }
        });
      },
      { passive: true },
    );
  }
}
