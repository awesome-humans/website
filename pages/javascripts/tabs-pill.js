// Glides the header bar's one pill to the link under the pointer or with keyboard focus,
// the home link included, and back to the current page's tab. Until it first moves, the
// stylesheet, stylesheets/awesome-humans.css, draws it on the current tab itself. From
// then on, the pill is an element this adds to the header. The header's data-ah-pill is
// "on" while the pill shows, and "off" once it fades out with no tab to go back to, as on
// the home page. "rest" gives the pill back to the stylesheet, for the current tab alone.
// The stylesheet eases each change this makes to the pill's place, so a new target
// mid-glide turns it from where it is.
// A block, so these names stay out of the global scope.
{
  const header = document.querySelector(".md-header");
  const home = header?.querySelector(".md-logo");
  const list = header?.querySelector(".md-tabs__list");

  if (home && list) {
    const links = [home, ...list.querySelectorAll(".md-tabs__link")];
    const pill = document.createElement("span");
    pill.className = "ah-header__pill";
    pill.setAttribute("aria-hidden", "true");
    header.append(pill);

    // The link under the pointer, the link with keyboard focus, and the latest of the two.
    // The pointer's comes from events, because :hover can still match a link during a
    // drag, or after the pointer has left the window.
    let pointed = null;
    let focused = null;
    let wanted = null;

    const linkOf = (target) =>
      links.find((link) => target instanceof Node && link.contains(target)) ??
      null;

    // The home page's tab is hidden, because the home link stands in, and the pill never
    // rests on that.
    const visible = (link) => (link?.offsetWidth ? link : null);
    const rest = () =>
      visible(list.querySelector(".md-tabs__item--active .md-tabs__link"));

    // Puts the pill round a link. A tab can be scrolled out of the list's view, in part or
    // whole, and the clip hides that part of the pill. One that's all out has its pill at
    // the list's edge, clipped to nothing. The clip eases with the place, so on the way
    // to or from the home link the pill is whole, and never cut at the list's edge. Where
    // nothing's hidden, the clip runs SLACK pixels wide of the pill, or it would shave the
    // outline of one that sits between two pixels.
    const SLACK = -1;
    const place = (link) => {
      const bar = header.getBoundingClientRect();
      const view = list.getBoundingClientRect();
      const { left, width } = link.getBoundingClientRect();
      let x = left;
      let before = SLACK;
      let after = SLACK;
      if (link !== home) {
        x = Math.max(view.left - width, Math.min(view.right, left));
        before = view.left > x ? view.left - x : SLACK;
        after = x + width > view.right ? x + width - view.right : SLACK;
      }
      pill.style.left = `${x - bar.left}px`;
      pill.style.width = `${width}px`;
      pill.style.clipPath = `inset(${SLACK}px ${after}px ${SLACK}px ${before}px)`;
    };

    // Puts the pill round a link with no glide, and leaves a fade to finish. Reading its
    // style applies the place before the glide is back.
    const settle = (link) => {
      pill.style.transitionProperty = "opacity";
      place(link);
      void getComputedStyle(pill).left;
      pill.style.transitionProperty = "";
    };

    const gliding = () =>
      pill
        .getAnimations()
        .some(({ transitionProperty }) => transitionProperty !== "opacity");

    // Gives the pill back to the stylesheet, which draws it on the current tab at once, and
    // on no other link.
    const reset = () => {
      header.dataset.ahPill = "rest";
    };
    const resting = () => !["on", "off"].includes(header.dataset.ahPill);

    // Moves the pill to the wanted link, or with none, to the current page's tab. At once,
    // it takes over from the stylesheet there, and doesn't glide from the current tab.
    const show = (atOnce = false) => {
      // The theme hides the tabs and the home link on a narrow window.
      if (!list.offsetWidth) {
        reset();
        return;
      }
      const from = rest();
      const to = visible(wanted) ?? from;
      if (resting()) {
        if (to === from) {
          reset();
          return;
        }
        // Takes over from the stylesheet, on the current tab if there's one.
        const start = atOnce ? to : from;
        header.dataset.ahPill = start ? "on" : "off";
        settle(start ?? to);
      } else if (to && getComputedStyle(pill).opacity === "0") {
        // Faded out, it comes back on the link, and not from where it was.
        settle(to);
      }
      header.dataset.ahPill = to ? "on" : "off";
      if (to) {
        place(to);
      }
    };

    // Keeps the pill on its link when the tabs scroll, or when the window, a font, or the
    // text size changes the links' boxes. It follows at once, or glides on to the new
    // place when it's already gliding.
    const follow = () => {
      if (resting() || !list.offsetWidth) {
        show();
        return;
      }
      const to = visible(wanted) ?? rest();
      if (to && !gliding()) {
        settle(to);
      }
      show();
    };
    list.addEventListener("scroll", follow, { passive: true });
    const resized = new ResizeObserver(follow);
    [header, list, ...links].forEach((element) => {
      resized.observe(element);
    });

    // The latest of the two takes the pill, and the other gets it back when that one ends.
    const point = (link) => {
      if (link !== pointed) {
        pointed = link;
        wanted = pointed ?? focused;
        show();
      }
    };
    const focus = (link) => {
      if (link !== focused) {
        focused = link;
        wanted = focused ?? pointed;
        show();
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
    // From one link to the next, focusin moves the pill. A link that's still the active
    // element has only lost focus with the window, or for a moment on a return to the page.
    document.addEventListener("focusout", (event) => {
      if (
        !linkOf(event.relatedTarget) &&
        event.target !== document.activeElement
      ) {
        focus(null);
      }
    });

    // Puts the pill on its link at once, with no glide or fade left to run. Reading its
    // style while it isn't drawn ends them.
    const retake = () => {
      wanted = pointed ?? focused;
      reset();
      void getComputedStyle(pill).display;
      show(true);
    };

    // The back/forward cache keeps the page as it is here. A link can still have keyboard
    // focus on a return, so it keeps the pill. The pointer is somewhere else by then, and
    // its next event says where.
    addEventListener("pagehide", () => {
      pointed = null;
      retake();
    });
    addEventListener("pageshow", (event) => {
      if (event.persisted && focused && focused !== document.activeElement) {
        focused = null;
        retake();
      }
    });

    // The pointer or keyboard focus can be on a link before this runs, as after a click on
    // one, and the stylesheet has drawn that link's pill.
    pointed = links.find((link) => link.matches(":hover")) ?? null;
    focused = links.find((link) => link.matches(":focus-visible")) ?? null;
    retake();
  }
}
