// Moves one pill behind the header bar's tabs, to the tab under the pointer or with
// keyboard focus. stylesheets/awesome-humans.css draws the pill on .md-tabs__list, fades
// it in and out, and glides it. This sets the pill's place, --ah-pill-x and --ah-pill-w,
// and the list's data-ah-pill: "on" while the pill shows, and "off" once it has left.
// Without the attribute, the stylesheet gives each hovered tab a pill of its own.
// The listeners are on the document, so they'd outlive tabs that the theme replaces.
// A block, so these names stay out of the global scope.
{
  // The tab under the pointer, the tab with keyboard focus, and the tab with the pill.
  // The pointer's comes from events, because :hover can still match a tab during a drag,
  // or after the pointer has left the window.
  let pointed = null;
  let focused = null;
  let current = null;

  const tabOf = (target) =>
    target instanceof Element ? target.closest(".md-tabs__link") : null;

  // Measured against the list, because offsetLeft counts from the nearest positioned
  // ancestor, and the theme positions the active tab's own item.
  const place = (list, tab) => {
    const { left, width } = tab.getBoundingClientRect();
    const x = left - list.getBoundingClientRect().left + list.scrollLeft;
    list.style.setProperty("--ah-pill-x", `${x}px`);
    list.style.setProperty("--ah-pill-w", `${width}px`);
  };

  // A font that loads, or a new text size, changes the tab under the pill.
  const resized = new ResizeObserver(() => {
    if (current?.isConnected) {
      place(current.closest(".md-tabs__list"), current);
    }
  });

  const show = (tab) => {
    if (tab === current) {
      return;
    }
    resized.disconnect();
    if (!tab) {
      current.closest(".md-tabs__list")?.setAttribute("data-ah-pill", "off");
      current = null;
      return;
    }
    const list = tab.closest(".md-tabs__list");
    if (!current?.isConnected) {
      // Off, the pill has no glide, so it lands on the first tab before it fades in.
      list.dataset.ahPill = "off";
      place(list, tab);
      void getComputedStyle(list, "::before").left;
      list.dataset.ahPill = "on";
    } else {
      place(list, tab);
    }
    current = tab;
    resized.observe(tab);
  };

  // The latest of the two takes the pill, and the other gets it back when that one ends.
  const point = (tab) => {
    if (tab !== pointed) {
      pointed = tab;
      show(pointed ?? focused);
    }
  };
  const focus = (tab) => {
    if (tab !== focused) {
      focused = tab;
      show(focused ?? pointed);
    }
  };

  document.addEventListener("pointerover", (event) => {
    if (event.pointerType !== "touch") {
      point(tabOf(event.target));
    }
  });
  // Out of the window, there's no next element for pointerover to report.
  document.addEventListener("pointerout", (event) => {
    if (!event.relatedTarget) {
      point(null);
    }
  });
  // A dragged link takes the pointer's events with it.
  document.addEventListener("pointercancel", () => point(null));
  document.addEventListener("dragstart", () => point(null));

  document.addEventListener("focusin", (event) => {
    const tab = tabOf(event.target);
    focus(tab?.matches(":focus-visible") ? tab : null);
  });
  // From one tab to the next, focusin glides the pill.
  document.addEventListener("focusout", (event) => {
    if (!tabOf(event.relatedTarget)) {
      focus(null);
    }
  });

  // Or a return from the back/forward cache would show the pill where it was.
  addEventListener("pagehide", () => {
    pointed = null;
    focused = null;
    show(null);
  });

  // The pointer can rest on a tab before this runs, as after a click on one.
  point(document.querySelector(".md-tabs__link:hover"));
}
