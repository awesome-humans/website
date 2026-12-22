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

  // Coming from a page whose header bar had another colour, the bar starts in that
  // colour, and the stylesheet dissolves this page's colour over it, under the labels.
  // pagereveal comes before the first frame, on a load and on a return from the
  // back/forward cache. A browser without it, or without the Navigation API, changes
  // the colour at once.
  const settle = ({ animationName, currentTarget }) => {
    if (animationName === "ah-dissolve") {
      currentTarget.classList.remove("ah-dissolve");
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

    const colour = () => getComputedStyle(header).backgroundColor;
    header.classList.remove("ah-dissolve");
    const after = colour();
    accent(segmentOf(from));
    const before = colour();
    accent(segmentOf(location.href));
    if (before !== after) {
      header.style.setProperty("--ah-from-bg", before);
      header.addEventListener("animationend", settle);
      header.classList.add("ah-dissolve");
    }
  });
}
