// Moves one pill behind the header bar's tabs, to the tab under the pointer or with
// keyboard focus. stylesheets/awesome-humans.css draws the pill on .md-tabs__list, fades
// it in and out, and glides it. This sets the pill's place, --ah-pill-x and --ah-pill-w,
// and the list's data-ah-pill: "on" while the pill shows, and "off" once it has left.
// Without the attribute, the stylesheet gives each hovered tab a pill of its own.
// The listeners are on the document, so they'd outlive tabs that the theme replaces.
// A block, so these names stay out of the global scope.
{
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

  const hide = () => {
    resized.disconnect();
    current?.closest(".md-tabs__list")?.setAttribute("data-ah-pill", "off");
    current = null;
  };

  const show = (tab) => {
    if (tab === current) {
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
    resized.disconnect();
    resized.observe(tab);
  };

  // On leaving one tab for no other, the pill goes back to the tab that still has the
  // pointer or the keyboard's focus, if either does.
  const leave = (next) => {
    if (!current || next) {
      return;
    }
    const kept = document.querySelector(
      ".md-tabs__link:hover, .md-tabs__link:focus-visible",
    );
    if (kept) {
      show(kept);
    } else {
      hide();
    }
  };

  document.addEventListener("pointerover", (event) => {
    if (event.pointerType === "touch") {
      return;
    }
    const tab = tabOf(event.target);
    if (tab) {
      show(tab);
    }
  });
  document.addEventListener("pointerout", (event) => {
    if (tabOf(event.target)) {
      leave(tabOf(event.relatedTarget));
    }
  });
  document.addEventListener("focusin", (event) => {
    const tab = tabOf(event.target);
    if (tab?.matches(":focus-visible")) {
      show(tab);
    }
  });
  document.addEventListener("focusout", (event) => {
    if (tabOf(event.target)) {
      leave(tabOf(event.relatedTarget));
    }
  });
  // Or a return from the back/forward cache would show the pill where it was.
  addEventListener("pagehide", hide);

  // The pointer can rest on a tab before this runs, as after a click on one.
  const start = document.querySelector(".md-tabs__link:hover");
  if (start) {
    show(start);
  }
}
