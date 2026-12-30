// Moves the home hero's scattered heads with a hovering pointer, in two ways that
// stylesheets/awesome-humans.css eases. Their fade drifts towards the pointer: this
// sets --ah-drift-x and --ah-drift-y on .ah-hero, the offset of the fade from the hero's
// centre, at a sixth of the pointer's distance from that centre and no more than MAX_X
// or MAX_Y. And the heads near the pointer light: this adds a layer of them, and sets
// --ah-light-x and --ah-light-y on it, the pointer's place in that layer. Only the fade
// and the light move, never a head, so the two layers stay in line. The light goes out
// where it is once the pointer is off the heads, whether the pointer moved or the page
// scrolled, and comes on again where the pointer returns. A device with no hovering
// pointer, and a reader who asks for reduced motion, see the heads at rest.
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
      set(hero, "--ah-drift-x", x);
      set(hero, "--ah-drift-y", y);
    };

    // The header bar covers the top of the heads once the page scrolls.
    const bar = document.querySelector(".md-header");
    const ON = "ah-hero__light--on";

    // Off, the light has no glide, so it stops where it is instead of catching up with
    // the pointer while it fades.
    const goOut = () => {
      if (light.classList.contains(ON)) {
        const now = getComputedStyle(light);
        const x = now.getPropertyValue("--ah-light-x");
        const y = now.getPropertyValue("--ah-light-y");
        light.classList.remove(ON);
        light.style.setProperty("--ah-light-x", x);
        light.style.setProperty("--ah-light-y", y);
      }
    };

    // The pointer's place in the window, or null once it has left.
    let pointer = null;
    let frame = 0;
    let moved = false;

    const shine = () => {
      const lit = light.getBoundingClientRect();
      // A pressed button keeps the pointer's events coming from outside the window.
      const over =
        pointer.x >= 0 &&
        pointer.x < innerWidth &&
        pointer.y >= 0 &&
        pointer.y < innerHeight &&
        pointer.y >=
          Math.max(lit.top, bar?.getBoundingClientRect().bottom ?? 0) &&
        pointer.y <= lit.bottom;
      if (!over) {
        goOut();
        return;
      }
      // A light that's still fading comes back on from where it is, and glides.
      const showing = getComputedStyle(light).opacity !== "0";
      if (showing) {
        light.classList.add(ON);
      }
      set(light, "--ah-light-x", pointer.x - lit.left);
      set(light, "--ah-light-y", pointer.y - lit.top);
      if (!showing) {
        // Reading the style puts a light that's out in its new place before it comes on.
        void getComputedStyle(light).getPropertyValue("--ah-light-x");
        light.classList.add(ON);
      }
    };

    const update = () => {
      frame = 0;
      // Tracking may have stopped, or the pointer left, since the frame was queued.
      if (!pointer || !tracking.matches) {
        return;
      }
      if (moved) {
        moved = false;
        const box = hero.getBoundingClientRect();
        drift(
          clamp((pointer.x - (box.left + box.width / 2)) * FOLLOW, MAX_X),
          clamp((pointer.y - (box.top + box.height / 2)) * FOLLOW, MAX_Y),
        );
      }
      shine();
    };
    const queue = () => {
      if (!frame && pointer && tracking.matches) {
        frame = requestAnimationFrame(update);
      }
    };

    addEventListener(
      "pointermove",
      (event) => {
        if (event.pointerType !== "touch") {
          pointer = { x: event.clientX, y: event.clientY };
          moved = true;
          queue();
        }
      },
      { passive: true },
    );
    // A scroll moves the heads under a still pointer, and sends no pointer event.
    addEventListener("scroll", queue, { passive: true });

    // The fade goes back to the centre, and the light goes out, when the pointer leaves
    // the window, a drag takes its events, or tracking stops.
    const reset = () => {
      pointer = null;
      drift(0, 0);
      goOut();
    };
    document.documentElement.addEventListener("mouseleave", reset);
    addEventListener("blur", reset);
    addEventListener("pagehide", reset);
    document.addEventListener("dragstart", reset);
    document.addEventListener("pointercancel", reset);
    tracking.addEventListener("change", reset);
  }
}
