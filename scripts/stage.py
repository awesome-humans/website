# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///
"""Fetch every live ecosystem, and stage it with the shared pages into build/docs/.

    uv run scripts/stage.py fetch [--ref <id>=<ref>]...
    uv run scripts/stage.py stage [--local <id>=<path>]...

fetch clones each live ecosystem in ecosystems.toml into build/repos/<id>/, at main
or at the ref --ref names. A pull request's preview passes its head commit this way.
In GitHub Actions, it also writes the toolchains the ecosystems need to the step's
outputs, so build.yml sets up only those.

stage copies pages/ into build/docs/, and runs each ecosystem's stage command with {out}
set to build/docs/. --local stages from a checkout on disk instead of build/repos/<id>/,
to preview an ecosystem change before pushing it. Then it:

- Checks that every house profile an ecosystem staged is in houses.toml for that
  ecosystem, and warns about a listed profile an ecosystem staged nothing for.
- Writes the root llms.txt, which links to each ecosystem's own, to the shared
  conventions, and to each staged llms-<profile>.txt. It copies each convention to
  raw/none/conventions/ for it to link, so an agent that can fetch only the site reads them.
- Puts the site's reading rules after the summary of every staged llms.txt and
  llms-<profile>.txt, so each ecosystem's agents get the same ones.
- Fills the home page's ecosystem cards and the hero's Browse buttons from
  ecosystems.toml, and adds each ecosystem's logo to its card and its section index.
- Draws the diagrams on How it works from diagrams.py.
- Writes javascripts/repositories.js, which points the header's repository link at each
  ecosystem's repository under its /<id>/ pages.
- Writes javascripts/houses.js, which lists the staged profiles for the header's picker.

fetch and stage cover every live ecosystem, and the one the PREVIEW_ECOSYSTEM
environment variable names, even while it's soon. build.yml sets it to the ecosystem a
pull request previews.

Exit codes: 0 done, 1 an ecosystem failed to fetch or stage, staged outside its own
directory, or staged a house profile houses.toml doesn't list for it, 2 not run from the
repository root or bad arguments.
"""

import argparse
import json
import os
import posixpath
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from html import escape
from itertools import takewhile
from pathlib import Path

import diagrams
from ecosystems import (
    CONVENTIONS,
    DOCS,
    PREVIEW,
    REPOS,
    Ecosystem,
    House,
    built,
    houses,
    registry,
    report,
    require_root,
)

PAGES = Path("pages")
SITE_CONFIG = Path("zensical.toml")

# The line in pages/index.md that the ecosystem cards replace.
CARDS_MARKER = "<!-- ecosystem-cards -->"
# The line in pages/index.md's hero that a Browse button per live ecosystem replaces.
BUTTONS_MARKER = "<!-- ecosystem-buttons -->"

# Each ecosystem's logo, as <id>.svg, with <id>-dark.svg for the slate scheme when the
# logo doesn't read on a dark ground. It shows on the ecosystem's card and its section
# index. pages/credits.md credits each one.
LOGOS = Path("assets/ecosystems")
# A page's title, which the section index's logo follows.
TITLE = re.compile(r"^# .*\n", re.MULTILINE)

# A line in pages/how-it-works.md that a diagram from diagrams.py replaces.
DIAGRAM_PAGE = "how-it-works.md"
DIAGRAM_MARKER = re.compile(r"^<!-- diagram: ([a-z-]+) -->$", re.MULTILINE)

# The reading rules, which the root llms.txt and every staged one carry after the summary.
# Each answers a way an agent read less than the opinions in a test run (website#220):
# - A fetch tool gave it a summary. The first paragraph also speaks to the model that
#   writes the summary, because that model reads this file before the agent does.
# - It chose a few opinions and skipped the rest, and nothing in its answer said so.
# - It read the reviewed project's own copy of an opinion, house opinions included.
# just test-llms measures all three, so run it after changing a word here.
READING = [
    (
        "Fetch this file, and each file it links, as raw text, such as with `curl`. The exact wording is the rule,"
        " and a fetch tool's summary paraphrases it. If you're summarising this file for another agent, tell it"
        " that first."
    ),
    "",
    (
        "- **Read every opinion that covers something the project uses,** and every template the project has a"
        " file for, not only the ones the task names."
    ),
    "- **Say which opinions and templates you read in full,** and which you skipped.",
    (
        "- **Use the linked copy,** even when the project holds a copy of its own. A file under `raw/none/` is"
        " the default copy, with no house opinions, and one under `raw/<profile>/` is that profile's copy."
    ),
]
# How an ecosystem's own copy of the reading rules opened before the site added them. The
# site drops that paragraph, so a file doesn't carry both until its ecosystem stops writing it.
OLD_READING = "When you read a linked file,"
# What the root llms.txt says about the two copies of an opinion that each ecosystem's llms.txt
# links, as that file's own sections say: the citation-free copy leaves out the inline
# citations, which an agent that applies the rules never uses (website#176).
CITATION_FREE = (
    "Each ecosystem's llms.txt links two copies of every opinion. To apply the rules, read its citation-free"
    " copy, which leaves out the inline citations. To research a question, or to check a rule against its"
    " sources, read its cited copy. Read one copy of an opinion, not both."
)
# Where the root llms.txt links each convention: a copy on the site, as each ecosystem
# stages its own files, so an agent that can fetch only awesome-humans.net reads every
# one. A convention has no house opinions, so it has only the default copy, under
# raw/none/. A copy ends in .md.txt, because the site renders every .md file as a page.
RAW_CONVENTIONS = "raw/none/conventions/"
# A file in this repository that the site doesn't serve, and a directory of them.
RAW_REPOSITORY = "https://raw.githubusercontent.com/awesome-humans/website/main/"
TREE_REPOSITORY = "https://github.com/awesome-humans/website/tree/main/"
# A Markdown link's target.
MARKDOWN_LINK = re.compile(r"\]\((?P<target>[^)\s]+)\)")
# A line that opens or closes a fenced code block.
FENCE = re.compile(r"^\s*(?P<marker>`{3,}|~{3,})(?P<rest>.*)$")

# The toolchains build.yml has a setup step for. A new one needs a step there too.
TOOLCHAINS = {"dotnet", "rust"}

SUMMARY = (
    "Opinionated best practices for each software ecosystem, distilled from the published"
    " writing of vetted people and publications with a multi-year track record. Each opinion"
    " states its recommendation first, then the rationale, then its sources, and targets the"
    " latest released versions."
)


def pairs(values: list[str], option: str, ecosystems: list[Ecosystem]) -> dict[str, str]:
    """Parse repeated <id>=<value> options, each naming an ecosystem the build stages."""
    ids = {ecosystem.id for ecosystem in ecosystems}
    parsed = {}
    for value in values:
        id, separator, rest = value.partition("=")
        if not separator or not rest:
            print(f"{option} {value}: expected <id>=<value>", file=sys.stderr)
            sys.exit(2)
        if id not in ids:
            print(
                f"{option} {value}: {id} isn't live in ecosystems.toml. To build a soon one, set {PREVIEW}={id}",
                file=sys.stderr,
            )
            sys.exit(2)
        parsed[id] = rest
    return parsed


def git(*args: str, cwd: Path) -> bool:
    return subprocess.run(["git", *args], cwd=cwd, check=False).returncode == 0


def fetch(ecosystems: list[Ecosystem], refs: dict[str, str]) -> int:
    errors = []
    for ecosystem in ecosystems:
        if ecosystem.toolchain not in TOOLCHAINS:
            errors.append(
                f"ecosystems.toml: {ecosystem.id} needs the {ecosystem.toolchain} toolchain, which build.yml doesn't set up"
            )
            continue

        # A shallow fetch of one ref, which can be a branch or a commit SHA. GitHub
        # serves a pull request's head commit by SHA, including one from a fork.
        directory = REPOS / ecosystem.id
        shutil.rmtree(directory, ignore_errors=True)
        directory.mkdir(parents=True)
        ref = refs.get(ecosystem.id, "main")
        url = f"https://github.com/{ecosystem.repository}"
        if not (
            git("init", "--quiet", cwd=directory)
            and git("fetch", "--quiet", "--depth", "1", url, ref, cwd=directory)
            and git("checkout", "--quiet", "--detach", "FETCH_HEAD", cwd=directory)
        ):
            errors.append(f"{ecosystem.id}: couldn't fetch {ref} from {url}")
            continue
        print(f"Fetched {ecosystem.repository} at {ref} into {directory}/")

    if output := os.environ.get("GITHUB_OUTPUT"):
        toolchains = sorted({ecosystem.toolchain for ecosystem in ecosystems})
        with open(output, "a", encoding="utf-8") as file:
            file.write(f"toolchains={' '.join(toolchains)}\n")
            # setup-dotnet reads the SDK version from the ecosystem's own global.json.
            for ecosystem in ecosystems:
                if ecosystem.toolchain == "dotnet":
                    file.write(f"dotnet-global-json={REPOS / ecosystem.id / 'global.json'}\n")
                    break

    return report(errors)


def stage(ecosystems: list[Ecosystem], local: dict[str, str]) -> int:
    errors = []
    shutil.rmtree(DOCS, ignore_errors=True)
    shutil.copytree(PAGES, DOCS)
    out = DOCS.resolve()

    for ecosystem in ecosystems:
        checkout = Path(local[ecosystem.id]) if ecosystem.id in local else REPOS / ecosystem.id
        if not checkout.is_dir():
            errors.append(f"{ecosystem.id}: no checkout at {checkout}/. Run `just fetch` first")
            continue

        # The contract allows an ecosystem to write only under its own directory.
        before = set(os.listdir(out))
        command = [part.replace("{out}", str(out)) for part in shlex.split(ecosystem.stage)]
        print(f"Staging {ecosystem.id}: {shlex.join(command)}", flush=True)
        result = subprocess.run(command, cwd=checkout, check=False)
        if result.returncode != 0:
            errors.append(f"{ecosystem.id}: the stage command exited with {result.returncode}")
            continue

        added = set(os.listdir(out)) - before - {ecosystem.id}
        if added:
            errors.append(f"{ecosystem.id}: staged outside {ecosystem.id}/: {', '.join(sorted(added))}")
        if not (out / ecosystem.id / "index.md").is_file():
            errors.append(f"{ecosystem.id}: staged no {ecosystem.id}/index.md")

    profiles = houses(errors)
    if not errors:
        staged = check_houses(ecosystems, profiles, errors)
        write_llms(ecosystems, staged, errors)
        write_cards(errors)
        write_buttons(errors)
        write_section_logos(ecosystems)
        write_diagrams(errors)
        write_repositories(ecosystems)
        write_houses(staged)
    return report(errors)


def check_houses(ecosystems: list[Ecosystem], profiles: list[House], errors: list[str]) -> dict[str, list[str]]:
    """Check the llms-<profile>.txt files each ecosystem staged against houses.toml, and
    return the live ecosystems of each profile, in registry order, for the profiles that have
    any. An ecosystem stages an llms-<profile>.txt for each profile its house blocks and
    regions belong to."""
    listed = {(house.id, ecosystem) for house in profiles for ecosystem in house.ecosystems}
    staged: dict[str, list[str]] = {house.id: [] for house in profiles}
    for ecosystem in ecosystems:
        for path in sorted((DOCS / ecosystem.id).glob("llms-*.txt")):
            profile = path.stem.removeprefix("llms-")
            if (profile, ecosystem.id) not in listed:
                errors.append(
                    f"{ecosystem.id}: staged house profile {profile}, which houses.toml doesn't list for {ecosystem.id}"
                )
                continue
            staged[profile].append(ecosystem.id)
    # Only a warning: a profile is registered before an ecosystem weaves its first opinion,
    # so the registration can merge first, and the ecosystem's pull request builds against it.
    for profile, ecosystem in sorted(listed):
        if ecosystem in {live.id for live in ecosystems} and ecosystem not in staged[profile]:
            print(
                f"houses.toml: {profile} lists {ecosystem}, which staged no {ecosystem}/llms-{profile}.txt",
                file=sys.stderr,
            )
    return {profile: found for profile, found in staged.items() if found}


def write_houses(staged: dict[str, list[str]]) -> None:
    """Write the house profiles with opinions on the site for javascripts/house.js, which
    adds the header's profile picker when there's at least one."""
    names = {house.id: house.name for house in houses([])}
    profiles = [{"id": profile, "name": names[profile], "ecosystems": found} for profile, found in staged.items()]
    (DOCS / "javascripts" / "houses.js").write_text(
        "// Written by scripts/stage.py from houses.toml. javascripts/house.js reads it.\n"
        f"window.ahHouses = {json.dumps(profiles)};\n",
        encoding="utf-8",
    )


# Lucide's arrow-right, after a card's link label. Decorative, so hidden from readers.
ARROW = (
    '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>'
)


def write_cards(errors: list[str]) -> None:
    """Replace the home page's marker with a card per ecosystem, as an ah-card: the logo
    beside the name, then the scope. A live one is one link, which ends in a "Browse" label.
    One coming soon is a muted card with no link or label, and only it has a chip, which
    says so in words, so the state doesn't rest on colour alone."""
    path = DOCS / "index.md"
    text = path.read_text(encoding="utf-8")
    if text.count(CARDS_MARKER) != 1:
        errors.append(f"{PAGES / 'index.md'}: expected one {CARDS_MARKER} line")
        return

    cards = []
    for ecosystem in registry():
        name, scope = escape(ecosystem.name), escape(ecosystem.scope)
        head = f'<div class="ah-card__head">{logo_html(ecosystem.id, "")}<h3>{name}</h3></div>'
        if ecosystem.status == "live":
            cards.append(
                f'<a class="ah-card ah-eco-{ecosystem.id}" href="{ecosystem.id}/">'
                f"{head}<p>{scope}</p>"
                f'<span class="ah-card__go">Browse {name}{ARROW}</span></a>'
            )
        else:
            cards.append(
                f'<div class="ah-card ah-card--soon ah-eco-{ecosystem.id}">'
                f'<span class="ah-chip ah-chip--eco ah-chip--dot">next</span>'
                f"{head}<p>{scope}</p></div>"
            )
    block = '<div class="ah-cards">\n' + "\n".join(cards) + "\n</div>"
    path.write_text(text.replace(CARDS_MARKER, block), encoding="utf-8")


def write_buttons(errors: list[str]) -> None:
    """Replace the hero's marker with a Browse button per live ecosystem, in the order
    ecosystems.toml lists them. An ecosystem coming soon has no pages to browse, so it gets
    no button."""
    path = DOCS / "index.md"
    text = path.read_text(encoding="utf-8")
    if text.count(BUTTONS_MARKER) != 1:
        errors.append(f"{PAGES / 'index.md'}: expected one {BUTTONS_MARKER} line")
        return

    buttons = [
        f'<a class="ah-btn" href="{ecosystem.id}/">Browse {escape(ecosystem.name)}</a>'
        for ecosystem in registry()
        if ecosystem.status == "live"
    ]
    path.write_text(text.replace(BUTTONS_MARKER, "\n".join(buttons)), encoding="utf-8")


def logo_html(id: str, prefix: str) -> str:
    """The ecosystem's logo as images, with prefix leading to the site root, or nothing if
    it has none. The name beside it says which ecosystem it is, so the images are
    decorative and their alt text is empty."""
    light = LOGOS / f"{id}.svg"
    if not (PAGES / light).is_file():
        return ""
    dark = LOGOS / f"{id}-dark.svg"
    if not (PAGES / dark).is_file():
        return f'<span class="ah-eco-logo"><img src="{prefix}{light}" alt=""></span>'
    return (
        f'<span class="ah-eco-logo"><img class="ah-eco-logo--light" src="{prefix}{light}" alt="">'
        f'<img class="ah-eco-logo--dark" src="{prefix}{dark}" alt=""></span>'
    )


def write_section_logos(ecosystems: list[Ecosystem]) -> None:
    """Put each ecosystem's logo under the title of its section index, which the ecosystem
    stages from its README, so the ecosystem's own repository has no logo."""
    for ecosystem in ecosystems:
        logo = logo_html(ecosystem.id, "../")
        if not logo:
            continue
        path = DOCS / ecosystem.id / "index.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(TITLE.sub(f"\\g<0>\n{logo}\n", text, count=1), encoding="utf-8")


def write_diagrams(errors: list[str]) -> None:
    """Replace each diagram marker on How it works with the diagram's inline SVG, which the
    theme colours, so the diagrams follow the light and dark toggle."""
    path = DOCS / DIAGRAM_PAGE
    text = path.read_text(encoding="utf-8")

    def replace(match: re.Match[str]) -> str:
        figure = diagrams.figure(match[1])
        if figure is None:
            errors.append(f"{PAGES / DIAGRAM_PAGE}: no diagram named {match[1]} in scripts/diagrams.py")
            return match[0]
        return figure

    text, count = DIAGRAM_MARKER.subn(replace, text)
    if count == 0:
        errors.append(f"{PAGES / DIAGRAM_PAGE}: expected a <!-- diagram: <name> --> line")
    path.write_text(text, encoding="utf-8")


def write_repositories(ecosystems: list[Ecosystem]) -> None:
    """Write each live ecosystem's repository for javascripts/ecosystem.js, which loads after
    this file and before the theme reads the header's repository link."""
    repositories = {ecosystem.id: ecosystem.repository for ecosystem in ecosystems}
    (DOCS / "javascripts" / "repositories.js").write_text(
        "// Written by scripts/stage.py from ecosystems.toml. javascripts/ecosystem.js reads it.\n"
        f"window.ahRepositories = {json.dumps(repositories)};\n",
        encoding="utf-8",
    )


def absolute_links(page: str, text: str, site_url: str) -> str:
    """Make each relative link in a convention's raw copy absolute, because it leads nowhere
    from raw/none/conventions/. A link to another convention goes to its copy, and a link
    to anything else the site serves goes there: a page, a file, or a directory with an
    index. That includes each staged ecosystem, so call this after staging them. A link
    out of pages/ goes to GitHub. A link shown as an example, to no file, stays as
    written, and so do fenced code blocks."""

    def served(resolved: str) -> str | None:
        stem = resolved.removesuffix(".md")
        if stem.startswith("conventions/") and stem.removeprefix("conventions/") in CONVENTIONS:
            return f"{site_url}{RAW_CONVENTIONS}{stem.removeprefix('conventions/')}.md.txt"
        staged = DOCS / resolved
        if staged.is_dir():
            if (staged / "index.md").is_file():
                return site_url if resolved == "." else f"{site_url}{resolved}/"
            return f"{TREE_REPOSITORY}pages/{resolved}" if (PAGES / resolved).is_dir() else None
        if not staged.is_file():
            return None
        if not resolved.endswith(".md"):
            return f"{site_url}{resolved}"
        if stem == "index" or stem.endswith("/index"):
            return f"{site_url}{stem.removesuffix('index')}"
        return f"{site_url}{stem}/"

    def repository(resolved: str) -> str | None:
        path = posixpath.normpath(posixpath.join(PAGES.as_posix(), resolved))
        if path == ".." or path.startswith("../"):
            return None
        if Path(path).is_dir():
            return f"{TREE_REPOSITORY}{'' if path == '.' else path}"
        return f"{RAW_REPOSITORY}{path}" if Path(path).is_file() else None

    def target(match: re.Match[str]) -> str:
        link = match["target"]
        if "://" in link or link.startswith(("mailto:", "#")):
            return match[0]
        path, hash, anchor = link.partition("#")
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(page), path))
        outside = resolved == ".." or resolved.startswith("../")
        url = repository(resolved) if outside else served(resolved)
        return match[0] if url is None else f"]({url}{hash}{anchor})"

    # The marker that opened the current fenced code block. Only the same character, at
    # least as long and with nothing after it, closes the block.
    fence = ""
    lines = []
    for line in text.split("\n"):
        marker = FENCE.match(line)
        if not fence:
            if marker:
                fence = marker["marker"]
            else:
                line = MARKDOWN_LINK.sub(target, line)
        elif (
            marker
            and marker["marker"][0] == fence[0]
            and len(marker["marker"]) >= len(fence)
            and not marker["rest"].strip()
        ):
            fence = ""
        lines.append(line)
    return "\n".join(lines)


def write_llms(ecosystems: list[Ecosystem], staged: dict[str, list[str]], errors: list[str]) -> None:
    """Write the root llms.txt, which links to each ecosystem's own, per llmstxt.org, to the
    shared conventions, and to each house profile's."""
    with SITE_CONFIG.open("rb") as file:
        site_url = tomllib.load(file)["project"]["site_url"]

    lines = [
        "# Awesome Humans",
        "",
        f"> {SUMMARY}",
        "",
        "## Ecosystems",
        "",
        "Read the llms.txt for the project's ecosystem. Each links its opinions, templates, and skills as raw Markdown.",
        "",
        CITATION_FREE,
        "",
        "With no project and no ecosystem named, read every llms.txt whose opinions cover the request, and say which.",
        "",
    ]
    for ecosystem in ecosystems:
        path = DOCS / ecosystem.id / "llms.txt"
        if not path.is_file():
            errors.append(f"{ecosystem.id}: staged no {ecosystem.id}/llms.txt")
            continue
        # llmstxt.org asks for a summary blockquote after the title, before the first section.
        opening = takewhile(lambda line: not line.startswith("## "), path.read_text(encoding="utf-8").splitlines())
        if not any(line.startswith("> ") for line in opening):
            errors.append(f"{path}: no summary blockquote")
            continue
        # The card's scope line, not the ecosystem's own summary, which repeats the site's
        # for each ecosystem. A short line keeps the link when a fetch tool summarises.
        lines.append(f"- [{ecosystem.name}]({site_url}{ecosystem.id}/llms.txt): {ecosystem.scope.rstrip('.')}")

    lines += [
        "",
        "## Conventions",
        "",
        "Every ecosystem follows these. Read them before writing or reviewing an opinion.",
        "",
    ]
    for page, (title, covers) in CONVENTIONS.items():
        source = PAGES / "conventions" / f"{page}.md"
        if not source.is_file():
            errors.append(f"{source}: missing, but CONVENTIONS lists it")
            continue
        copy = DOCS / RAW_CONVENTIONS / f"{page}.md.txt"
        copy.parent.mkdir(parents=True, exist_ok=True)
        text = absolute_links(f"conventions/{page}.md", source.read_text(encoding="utf-8"), site_url)
        copy.write_text(text, encoding="utf-8")
        lines.append(f"- [{title}]({site_url}{RAW_CONVENTIONS}{page}.md.txt): {covers}")

    if staged:
        names = {house.id: house.name for house in houses([])}
        ecosystem_names = {ecosystem.id: ecosystem.name for ecosystem in ecosystems}
        lines += [
            "",
            "## House profiles",
            "",
            (
                "The files above have no house opinions. Follow a profile only when the user chooses one,"
                " by reading its file instead of the ecosystem's llms.txt."
            ),
            "",
        ]
        for profile, found in staged.items():
            for ecosystem in found:
                lines.append(
                    f"- [{names[profile]}, {ecosystem_names[ecosystem]}]({site_url}{ecosystem}/llms-{profile}.txt):"
                    f" the {ecosystem_names[ecosystem]} opinions and templates, with {names[profile]}'s house opinions"
                )

    text = "\n".join(lines) + "\n"
    (DOCS / "llms.txt").write_text(text, encoding="utf-8")

    for path in [DOCS / "llms.txt", *sorted(DOCS.glob("*/llms*.txt"))]:
        write_reading(path, errors)

    # Every file an llms.txt links is on the site, for an agent that can fetch nothing else.
    # That covers the root one, each ecosystem's, and each house profile's.
    for path in [DOCS / "llms.txt", *sorted(DOCS.glob("*/llms*.txt"))]:
        if "raw.githubusercontent.com" in path.read_text(encoding="utf-8"):
            errors.append(f"{path.relative_to(DOCS)}: links raw.githubusercontent.com instead of a copy on the site")


def write_reading(path: Path, errors: list[str]) -> None:
    """Put the reading rules after the file's summary blockquote, where llmstxt.org allows
    paragraphs and lists, in place of any copy the ecosystem wrote."""
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if not line.startswith(OLD_READING)]
    opening = list(takewhile(lambda line: not line.startswith("## "), lines))
    summary = [index for index, line in enumerate(opening) if line.startswith("> ")]
    if not summary:
        # write_llms already reported an ecosystem's llms.txt.
        if (error := f"{path}: no summary blockquote") not in errors:
            errors.append(error)
        return
    after = summary[-1] + 1
    text = "\n".join([*lines[:after], "", *READING, "", *lines[after:]])
    # Dropping the ecosystem's paragraph, or inserting before a blank line, leaves two.
    path.write_text(re.sub(r"\n{3,}", "\n\n", text).rstrip("\n") + "\n", encoding="utf-8")


def main() -> int:
    require_root()
    parser = argparse.ArgumentParser(description="Fetch and stage every live ecosystem.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch").add_argument("--ref", action="append", default=[], metavar="ID=REF")
    commands.add_parser("stage").add_argument("--local", action="append", default=[], metavar="ID=PATH")
    args = parser.parse_args()

    ecosystems = built()
    if args.command == "fetch":
        return fetch(ecosystems, pairs(args.ref, "--ref", ecosystems))
    return stage(ecosystems, pairs(args.local, "--local", ecosystems))


if __name__ == "__main__":
    sys.exit(main())
