// overrides/partials/head.js sets data-ecosystem from the first path segment before the
// first frame.
const [segment] = location.pathname.split("/").filter(Boolean);

// Points the header's repository link at the ecosystem's own repository under /<id>/,
// from repositories.js, which stage.py writes. Every other page keeps zensical.toml's
// repo_url, the website repository. The theme renders the link twice, in the header
// and in the navigation drawer that narrow screens show, so this updates both.
// overrides/partials/source.html marks them with data-ah-source.
const repository = window.ahRepositories?.[segment];
if (repository) {
  for (const source of document.querySelectorAll("[data-ah-source]")) {
    source.href = `https://github.com/${repository}`;
    source.querySelector(".md-source__repository").textContent = repository;
  }
}
