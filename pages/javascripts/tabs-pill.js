// Moves the pill that marks the current page's tab in the header bar, to the tab under the
// pointer or with keyboard focus, and back. Until it first moves, the stylesheet,
// stylesheets/awesome-humans.css, draws it on the current tab itself. From then on, it
// draws it on .md-tabs__list and glides it, and this sets its place, --ah-pill-x and
// --ah-pill-w, and the list's data-ah-pill: "still" to put it somewhere at once, "on"
// while it shows, and "off" where it has no tab to go back to, as on the home page.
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

  // The current page's tab. The home page's is hidden, because the home link stands in.
  const homeOf = (list) => {
    const tab = list.querySelector(".md-tabs__item--active .md-tabs__link");
    return tab?.offsetWidth ? tab : null;
  };

  // Puts the pill somewhere with no glide, in a state that has none.
  const settle = (list, tab, state) => {
    list.dataset.ahPill = state;
    place(list, tab);
    void getComputedStyle(list, "::before").left;
  };

  // A font that loads, or a new text size, changes the tab under the pill.
  const resized = new ResizeObserver(() => {
    if (current?.isConnected) {
      place(current.closest(".md-tabs__list"), current);
    }
  });

  // Moves the pill to a tab, or with none, back to the current page's.
  const show = (wanted) => {
    const list = (wanted ?? current)?.closest(".md-tabs__list");
    if (!list) {
      return;
    }
    const home = homeOf(list);
    const tab = wanted ?? home;
    if (tab === current) {
      return;
    }
    resized.disconnect();
    if (!tab) {
      list.dataset.ahPill = "off";
      current = null;
      return;
    }
    if (!current?.isConnected) {
      // From the current page's tab, the pill glides. With none, it fades in on the tab.
      settle(list, home ?? tab, home ? "still" : "off");
      list.dataset.ahPill = "on";
    }
    place(list, tab);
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
