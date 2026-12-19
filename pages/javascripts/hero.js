// Draws the home hero's dot grid a little towards the pointer. Sets --ah-grid-x and
// --ah-grid-y on .ah-hero, the offset of the grid's fade from the hero's centre, at a
// sixth of the pointer's distance from that centre and no more than MAX_X or MAX_Y.
// stylesheets/awesome-humans.css eases each change, so the fade trails the pointer.
// A device with no hovering pointer, such as a phone, and a reader who asks for reduced
// motion keep the fade centred.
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

  const place = (x, y) => {
    hero.style.setProperty("--ah-grid-x", `${Math.round(x)}px`);
    hero.style.setProperty("--ah-grid-y", `${Math.round(y)}px`);
  };

  if (hero) {
    let frame = 0;
    let pointerX = 0;
    let pointerY = 0;

    addEventListener(
      "pointermove",
      (event) => {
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
          place(
            clamp((pointerX - (box.left + box.width / 2)) * FOLLOW, MAX_X),
            clamp((pointerY - (box.top + box.height / 2)) * FOLLOW, MAX_Y),
          );
        });
      },
      { passive: true },
    );

    // Back to the centre when the pointer leaves the window, or tracking stops. Cancel
    // a queued frame first, or it would move the fade off centre again after the reset.
    const reset = () => {
      cancelAnimationFrame(frame);
      frame = 0;
      place(0, 0);
    };
    document.documentElement.addEventListener("mouseleave", reset);
    tracking.addEventListener("change", reset);
  }
}
