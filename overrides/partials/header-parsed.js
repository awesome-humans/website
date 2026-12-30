// Runs right after the header, inlined by main.html. Drops the home link's tooltip,
// which only repeats the site's name beside it, and marks the link as the current page on
// the home page, for assistive technology.
{
  const home = document.querySelector(".md-header a.md-logo");
  home?.removeAttribute("title");
  const [segment] = location.pathname.split("/").filter(Boolean);
  if (!segment || segment === "index.html") {
    home?.setAttribute("aria-current", "page");
  }
}
