// Moves the home hero's grid of heads with a hovering pointer, in two ways that
// stylesheets/awesome-humans.css eases. The grid's fade drifts towards the pointer: this
// sets --ah-grid-x and --ah-grid-y on .ah-hero, the offset of the fade from the hero's
// centre, at a sixth of the pointer's distance from that centre and no more than MAX_X
// or MAX_Y. And some of the heads near the pointer light: this adds a layer of them, and sets
// --ah-light-x and --ah-light-y on it, the pointer's place in that layer. Only the fade
// and the light move, never a head, so the two layers stay in line. A device with no
// hovering pointer, and a reader who asks for reduced motion, see the grid at rest.
// A block, so these names stay out of the global scope, which the theme's own scripts
// share. The helpers are arrow functions, because a function declaration in a block
// still reaches the global scope in a classic script.
{
  const hero = document.querySelector(".ah-hero");
  const tracking = matchMedia(
    "(hover: hover) and (prefers-reduced-motion: no-preference)",
  );
  const FOLLOW = 1 / 6;
  const MAX_X = 120;
  const MAX_Y = 40;

  const clamp = (value, max) => Math.max(-max, Math.min(max, value));

  if (hero) {
    const light = document.createElement("div");
    light.className = "ah-hero__light";
    light.setAttribute("aria-hidden", "true");
    hero.append(light);

    const set = (element, name, value) => {
      element.style.setProperty(name, `${Math.round(value)}px`);
    };
    const drift = (x, y) => {
      set(hero, "--ah-grid-x", x);
      set(hero, "--ah-grid-y", y);
    };

    let frame = 0;
    let pointerX = 0;
    let pointerY = 0;

    addEventListener(
      "pointermove",
      (event) => {
        if (event.pointerType === "touch") {
          return;
        }
        pointerX = event.clientX;
        pointerY = event.clientY;
        if (frame || !tracking.matches) {
          return;
        }
        frame = requestAnimationFrame(() => {
          frame = 0;
          // Tracking may have stopped since the frame was queued.
          if (!tracking.matches) {
            return;
          }
          const box = hero.getBoundingClientRect();
          drift(
            clamp((pointerX - (box.left + box.width / 2)) * FOLLOW, MAX_X),
            clamp((pointerY - (box.top + box.height / 2)) * FOLLOW, MAX_Y),
          );
          // The layer spans the window, so only the pointer's height can leave it.
          const lit = light.getBoundingClientRect();
          const over = pointerY >= lit.top && pointerY <= lit.bottom;
          light.classList.toggle("ah-hero__light--on", over);
          if (over) {
            set(light, "--ah-light-x", pointerX - lit.left);
            set(light, "--ah-light-y", pointerY - lit.top);
          }
        });
      },
      { passive: true },
    );

    // The fade goes back to the centre, and the light goes out, when the pointer leaves
    // the window or tracking stops. Cancel a queued frame first, or it would undo this.
    const reset = () => {
      cancelAnimationFrame(frame);
      frame = 0;
      drift(0, 0);
      light.classList.remove("ah-hero__light--on");
    };
    document.documentElement.addEventListener("mouseleave", reset);
    tracking.addEventListener("change", reset);
  }
}
