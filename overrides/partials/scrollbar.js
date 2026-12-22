// Runs after the page's content, inlined by main.html, before the first frame. Where the
// scrollbar takes width, a page too short to scroll is that much wider than one that
// scrolls, which would move the header bar's controls. This sets --ah-scroll-gap to the
// scrollbar's width on such a page, and to nothing on one that scrolls, and the
// stylesheet insets the bar by it. An overlay scrollbar measures 0.
// A block, so these names stay out of the global scope.
{
  const root = document.documentElement;

  const measure = () => {
    const probe = document.createElement("div");
    probe.style.cssText =
      "position:absolute;top:-200px;width:100px;height:100px;overflow:scroll";
    document.body.append(probe);
    const width = probe.offsetWidth - probe.clientWidth;
    probe.remove();
    return width;
  };
  let scrollbar = measure();

  const update = () => {
    const scrolls = window.innerWidth > root.clientWidth;
    root.style.setProperty("--ah-scroll-gap", `${scrolls ? 0 : scrollbar}px`);
  };
  update();

  // The body's height follows the content, such as an opened details block, and the
  // root's follows the window. The inset changes neither, so it can't set this off
  // again.
  const sizes = new ResizeObserver(update);
  sizes.observe(root);
  sizes.observe(document.body);
  // Zooming changes the scrollbar's width in CSS pixels.
  addEventListener("resize", () => {
    scrollbar = measure();
    update();
  });
  // A return from the back/forward cache, to a window that may have changed since.
  addEventListener("pageshow", update);
}
