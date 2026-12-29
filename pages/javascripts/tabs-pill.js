// Moves the header bar's pill to the link under the pointer or with keyboard focus, and
// back to the current page's tab. Until it first moves, the stylesheet,
// stylesheets/awesome-humans.css, draws it on the current tab itself. From then on, it
// draws it on .md-tabs__list and glides it, and this sets its place, --ah-pill-x and
// --ah-pill-w, and the list's data-ah-pill: "still" to put it somewhere at once, "on"
// while it shows, and "off" while it's on no tab. The home link is outside the list, which
// scrolls and clips its pill, so that link has a pill of its own, with a data-ah-pill of
// "on" or "off". Only one of the two shows at a time, and each fades in place.
// The listeners are on the document, so they'd outlive tabs that the theme replaces.
// A block, so these names stay out of the global scope.
{
  const HOME = ".md-header .md-logo";
  const LINKS = `${HOME}, .md-tabs__link`;

  // The link under the pointer, the link with keyboard focus, and the tab with the pill.
  // The pointer's comes from events, because :hover can still match a link during a drag,
  // or after the pointer has left the window.
  let pointed = null;
  let focused = null;
  let current = null;

  const linkOf = (target) =>
    target instanceof Element ? target.closest(LINKS) : null;

  // Measured against the list, because offsetLeft counts from the nearest positioned
  // ancestor, and the theme positions the active tab's own item.
  const place = (list, tab) => {
    const { left, width } = tab.getBoundingClientRect();
    const x = left - list.getBoundingClientRect().left + list.scrollLeft;
    list.style.setProperty("--ah-pill-x", `${x}px`);
    list.style.setProperty("--ah-pill-w", `${width}px`);
  };

  // The current page's tab, where the pill rests. The home page's is hidden, because the
  // home link stands in, and the pill never rests on that.
  const restOf = (list) => {
    const tab = list.querySelector(".md-tabs__item--active .md-tabs__link");
    return tab?.offsetWidth ? tab : null;
  };

  // Puts the list's pill somewhere with no glide, in a state that has none.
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

  // Moves the pill to a link, or with none, back to the current page's tab.
  const show = (link) => {
    const list = document.querySelector(".md-tabs__list");
    const home = document.querySelector(HOME);
    // With nowhere to go and nothing moved yet, the stylesheet's pill is right.
    if (!list || !home || !(link || list.dataset.ahPill)) {
      return;
    }
    resized.disconnect();
    const rest = restOf(list);
    // Takes over from the pill the stylesheet draws on the current tab.
    if (!list.dataset.ahPill) {
      current = rest;
      if (rest) {
        settle(list, rest, "still");
      }
    }
    home.dataset.ahPill = link === home ? "on" : "off";
    const tab = link === home ? null : (link ?? rest);
    if (!tab) {
      list.dataset.ahPill = "off";
    } else if (tab !== current) {
      // From another tab, the pill glides. One that has faded out fades in on the tab.
      if (getComputedStyle(list, "::before").opacity === "0") {
        settle(list, tab, "off");
      }
      list.dataset.ahPill = "on";
      place(list, tab);
    }
    current = tab;
    if (tab) {
      resized.observe(tab);
    }
  };

  // The latest of the two takes the pill, and the other gets it back when that one ends.
  const point = (link) => {
    if (link !== pointed) {
      pointed = link;
      show(pointed ?? focused);
    }
  };
  const focus = (link) => {
    if (link !== focused) {
      focused = link;
      show(focused ?? pointed);
    }
  };

  document.addEventListener("pointerover", (event) => {
    if (event.pointerType !== "touch") {
      point(linkOf(event.target));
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
    const link = linkOf(event.target);
    focus(link?.matches(":focus-visible") ? link : null);
  });
  // From one link to the next, focusin moves the pill.
  document.addEventListener("focusout", (event) => {
    if (!linkOf(event.relatedTarget)) {
      focus(null);
    }
  });

  // Or a return from the back/forward cache would show the pill where it was.
  addEventListener("pagehide", () => {
    pointed = null;
    focused = null;
    show(null);
  });

  // The pointer can rest on a link before this runs, as after a click on one.
  point(document.querySelector(`:is(${LINKS}):hover`));
}
