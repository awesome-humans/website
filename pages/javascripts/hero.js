// Draws the home hero's dot grid a little towards the pointer. Sets --ah-grid-x and
// --ah-grid-y on .ah-hero, the offset of the grid's fade from the hero's centre, at a
// sixth of the pointer's distance from that centre and no more than MAX_X or MAX_Y.
// stylesheets/awesome-humans.css eases each change, so the fade trails the pointer.
// A device with no hovering pointer, such as a phone, and a reader who asks for reduced
// motion keep the fade centred.
const hero = document.querySelector(".ah-hero");
const tracking = matchMedia(
  "(hover: hover) and (prefers-reduced-motion: no-preference)",
);
const FOLLOW = 1 / 6;
const MAX_X = 120;
const MAX_Y = 40;

function clamp(value, max) {
  return Math.max(-max, Math.min(max, value));
}

function place(x, y) {
  hero.style.setProperty("--ah-grid-x", `${Math.round(x)}px`);
  hero.style.setProperty("--ah-grid-y", `${Math.round(y)}px`);
}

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
        const box = hero.getBoundingClientRect();
        place(
          clamp((pointerX - (box.left + box.width / 2)) * FOLLOW, MAX_X),
          clamp((pointerY - (box.top + box.height / 2)) * FOLLOW, MAX_Y),
        );
      });
    },
    { passive: true },
  );

  // Back to the centre when the pointer leaves the window, or tracking stops.
  document.documentElement.addEventListener("mouseleave", () => place(0, 0));
  tracking.addEventListener("change", () => place(0, 0));
}
