// Runs in <head>, inlined by main.html, so the accent is set before the first frame, and
// the header bar never shows brand first.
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

  // Coming from a page under another top-level tab, the stylesheet dissolves this page's
  // colour into the header bar, under the labels, from the last page's colour, which may
  // be the same one. A move inside a tab's pages changes nothing. pagereveal comes before
  // the first frame, on a load and on a return from the back/forward cache. A browser
  // without it, or without the Navigation API, changes the colour at once.
  // window.ahTabOf, which main.html writes from the navigation, groups the segments that
  // share a tab.
  const tabOf = (url) => {
    const segment = segmentOf(url) ?? "";
    const page = segment === "index.html" ? "" : segment;
    return window.ahTabOf?.[page] ?? page;
  };
  const dissolves = [
    "ah-dissolve",
    "ah-dissolve--close",
    "ah-dissolve--ripple",
  ];
  const settle = ({ animationName, currentTarget }) => {
    if (animationName === "ah-dissolve" || animationName === "ah-ripple") {
      currentTarget.classList.remove(...dissolves);
    }
  };
  addEventListener("pagereveal", () => {
    const header = document.querySelector(".md-header");
    const activation = window.navigation?.activation;
    // from is null on a first visit, and on a navigation from another site.
    const from = activation?.from?.url;
    if (!header || !from || activation.navigationType === "reload") {
      return;
    }
    header.classList.remove(...dissolves);
    if (tabOf(from) === tabOf(location.href)) {
      return;
    }

    const colour = () => getComputedStyle(header).backgroundColor;
    // A bar's colour, and whether it's brand's, which stands apart from any
    // ecosystem's without help.
    const brand = () => {
      root.removeAttribute("data-ecosystem");
      return colour();
    };
    const plain = brand();
    accent(segmentOf(from));
    const before = colour();
    accent(segmentOf(location.href));
    const after = colour();
    header.style.setProperty("--ah-from-bg", before);
    header.addEventListener("animationend", settle);
    header.classList.add("ah-dissolve");
    if (before === after) {
      header.classList.add("ah-dissolve--ripple");
    } else if (before !== plain && after !== plain) {
      header.classList.add("ah-dissolve--close");
    }
  });
}
