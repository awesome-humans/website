// Runs in <head>, inlined by main.html, so the accent is set before the first frame: a
// view transition captures that frame, and the bar must not show brand first.
// A block, so these names stay out of the global scope.
{
  const root = document.documentElement;
  const segmentOf = (url) =>
    new URL(url).pathname.split("/").filter(Boolean)[0];

  // stylesheets/awesome-humans.css gives the page the accent of its first path segment,
  // such as dotnet in /dotnet/opinions/csharp/. A segment with no accent there, such as
  // how-it-works, keeps brand. A preview serves the site at its root too.
  const accent = (segment) => {
    if (segment) {
      root.dataset.ecosystem = segment;
    } else {
      delete root.dataset.ecosystem;
    }
  };
  accent(segmentOf(location.href));

  // On a navigation between pages of the site, the new header bar spreads out over the
  // old one from where the reader is. A browser without cross-document view transitions
  // never passes one.
  addEventListener("pagereveal", ({ viewTransition }) => {
    if (!viewTransition) {
      return;
    }
    const header = document.querySelector(".md-header");
    const from = window.navigation?.activation?.from?.url;
    if (!header || !from) {
      viewTransition.skipTransition();
      return;
    }

    // Skip it when the old page's bar had this page's colour.
    const colour = () => getComputedStyle(header).backgroundColor;
    const after = colour();
    accent(segmentOf(from));
    const before = colour();
    accent(segmentOf(location.href));
    if (before === after) {
      viewTransition.skipTransition();
      return;
    }

    // The captured bar can't be hit while it spreads, so a click on it lands on the
    // page below. Catch that click, end the spread, and pass it to the bar. A modified
    // click only ends the spread, since click() would drop its modifier.
    const pass = (event) => {
      const { clientX: x, clientY: y, detail, target } = event;
      // A click from the keyboard has no detail, and reaches its target anyway.
      if (
        !detail ||
        header.contains(target) ||
        y >= header.getBoundingClientRect().bottom
      ) {
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      const modified =
        event.ctrlKey || event.metaKey || event.shiftKey || event.altKey;
      viewTransition.skipTransition();
      if (!modified) {
        viewTransition.finished.then(() =>
          document.elementFromPoint(x, y)?.closest("a, button, label")?.click(),
        );
      }
    };
    addEventListener("click", pass, true);
    viewTransition.finished.finally(() =>
      removeEventListener("click", pass, true),
    );

    // The current tab. On the home page its tab is hidden, so the home link. Below the
    // tabs' width neither shows, so the button that opens the drawer.
    const origin = [
      ".md-tabs__item--active .md-tabs__link",
      "a.md-logo",
      'label[for="__drawer"]',
    ]
      .map((selector) => header.querySelector(selector))
      .find((element) => element?.getClientRects().length);
    if (!origin) {
      return;
    }
    const box = origin.getBoundingClientRect();
    let x = box.left + box.width / 2;
    // A tab scrolled out of the row spreads from the row's near end.
    const list = origin.closest(".md-tabs__list")?.getBoundingClientRect();
    if (list) {
      x = Math.min(Math.max(x, list.left), list.right);
    }
    const y = box.top + box.height / 2;
    // Just far enough for the circle to reach the bar's far corner and its shadow, so the
    // spread is seen for the whole of its duration.
    const bar = header.getBoundingClientRect();
    const reach = Math.hypot(
      Math.max(x - bar.left, bar.right - x),
      bar.bottom - y + 16,
    );
    for (const [name, length] of [
      ["--ah-from-x", x],
      ["--ah-from-y", y],
      ["--ah-reach", reach],
    ]) {
      root.style.setProperty(name, `${Math.ceil(length)}px`);
    }
  });
}
