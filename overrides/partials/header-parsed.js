// Runs right after the header, inlined by main.html. Marks the home link as the current
// page on the home page, so stylesheets/awesome-humans.css underlines it as it does the
// active tab, from the first frame.
{
  const [segment] = location.pathname.split("/").filter(Boolean);
  if (!segment || segment === "index.html") {
    document
      .querySelector(".md-header a.md-logo")
      ?.setAttribute("aria-current", "page");
  }
}
