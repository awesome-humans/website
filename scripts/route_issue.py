# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///
"""Route an intake issue from the Suggest a source or Opt out form.

    uv run scripts/route_issue.py suggest <number> [--dry-run]
    uv run scripts/route_issue.py opt-out <number> [--dry-run]

intake.yml runs it with GH_TOKEN set to the app's token. It reads the issue with gh,
and each live ecosystem's roster from its published sources.json. An ecosystem that's
soon publishes none, so its roster comes from AWESOME-HUMANS.md in its repository.

suggest checks a new or edited suggestion, and stops at the first of these that applies:

- A source already on the chosen ecosystem's roster, or opted out of any roster,
  gets a comment with its standing, and the issue closes.
- A Main URL or sample post that isn't a URL, or fewer than three samples, gets a
  comment that says what to fix.
- An ecosystem that isn't live yet keeps the suggestion here, with a comment.

Otherwise the issue moves to the ecosystem's repository, labelled vet-source. The script
keeps one comment per issue, and updates it on each edit.

opt-out runs when the maintainer labels an opt-out verified. It opens an issue in each live
ecosystem whose roster lists one of the sources, unless one is already open there. The
app's token doesn't reach the repository of an ecosystem that's soon, so it opens none there.
It comments on the opt-out with what it opened, each soon ecosystem that lists a source, for
the maintainer to act on, and what it couldn't match.

--dry-run prints what it would do instead of doing it. The issue text is untrusted, so
it only ever reaches gh as an argument or a file, never through a shell.

Exit codes: 0 routed, or nothing to do, 1 the issue names an ecosystem that
ecosystems.toml doesn't have, or gh or a roster failed, 2 not run from the repository
root or bad arguments.
"""

import argparse
import json
import re
import subprocess
import sys
import urllib.request
from urllib.parse import urlsplit

from ecosystems import Ecosystem, registry, require_root

REPOSITORY = "awesome-humans/website"
SITE = "https://awesome-humans.net"

# The roster page that lists each standing, as each ecosystem stages it.
STANDINGS = {
    "citable": ("Citable", "citable/"),
    "watch-list": ("Watch list", "watch-list/"),
    "opted-out": ("Opted out", "#opted-out"),
}

# Marks the one comment suggest keeps up to date, so an edit doesn't add another.
MARKER = "<!-- route-issue -->"

# An issue form renders each field as a level-3 heading, then its value. An empty
# optional field reads "_No response_".
FIELD = re.compile(r"^### (.+?)\n+(.*?)(?=^### |\Z)", re.MULTILINE | re.DOTALL)
NO_RESPONSE = "_No response_"
URL = re.compile(r"^https?://[^\s/]+\.[^\s]+$")

# AWESOME-HUMANS.md, as each ecosystem's build-site reads it to write sources.json. The
# heading of each standing's table opens with the standing's title in STANDINGS. A row opens
# with the id as code, then the kind, then the source, whose first link gives its name and
# URL. A person's name is the start of the link text.
ROSTER_ROW = re.compile(r"\| *`(?P<id>[a-z0-9-]+)` *\| *(?P<kind>person|publication) *\|(?P<source>[^|]*)\|")
ROSTER_LINK = re.compile(r"\[(?P<text>[^\]]+)\]\((?P<url>https?://[^)\s]+)\)")
# A table's header, and the line between it and the rows.
HEADER = re.compile(r"\|? *id *\|")
SEPARATOR = re.compile(r"\|?( *:?-+:? *\|)+( *:?-+:? *)?")
PERSON = re.compile(r": | \(|'s ")


class RouteError(Exception):
    pass


def fields(body: str) -> dict[str, str]:
    """The form's fields, by label, with empty ones as empty strings."""
    found = {label.strip(): value.strip() for label, value in FIELD.findall(body)}
    return {label: "" if value == NO_RESPONSE else value for label, value in found.items()}


def gh(*args: str, dry_run: bool = False, writes: bool = False) -> str:
    """Run gh, and return its output. With --dry-run, print a write instead of running it."""
    if dry_run and writes:
        print("would run: gh " + " ".join(args))
        return ""
    result = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RouteError(f"gh {args[0]} {args[1]} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def download(url: str) -> bytes:
    # The site's host refuses urllib's default user agent.
    request = urllib.request.Request(url, headers={"User-Agent": "awesome-humans-intake"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def roster(ecosystem: Ecosystem) -> list[dict]:
    """An ecosystem's sources: from the sources.json the site publishes for a live one, and
    from the roster in its repository for one that's soon."""
    if ecosystem.status == "live":
        url = f"{SITE}/{ecosystem.id}/sources.json"
    else:
        url = f"https://raw.githubusercontent.com/{ecosystem.repository}/main/AWESOME-HUMANS.md"
    try:
        content = download(url)
        if ecosystem.status == "live":
            return json.loads(content)["sources"]
        return parse_roster(content.decode("utf-8"))
    except (OSError, ValueError, KeyError) as error:
        raise RouteError(f"{url}: {error}") from error


def parse_roster(text: str) -> list[dict]:
    """The id, name, URL, and standing of each source in an AWESOME-HUMANS.md. A roster whose
    shape has changed is an error, so a listed source is never taken for a new one."""
    sections = re.split(r"^## ", text, flags=re.MULTILINE)
    sources = []
    for standing, (title, _) in STANDINGS.items():
        section = next((section for section in sections if section.startswith(title)), None)
        if section is None:
            raise ValueError(f"no '## {title}' section")
        for line in table_rows(section):
            row = ROSTER_ROW.match(line)
            link = ROSTER_LINK.search(row["source"]) if row else None
            if row is None or link is None:
                raise ValueError(f"a row under '## {title}' isn't an id, a kind, and a link: {line}")
            name = PERSON.split(link["text"])[0] if row["kind"].strip() == "person" else link["text"]
            sources.append({"id": row["id"], "name": name, "url": link["url"], "standing": standing})
    if not sources:
        raise ValueError("no source rows")
    return sources


def table_rows(section: str) -> list[str]:
    """The rows of a section's tables, without each header and separator. A table runs to the
    next blank line, as in GFM, so a row that lost its opening | is still one."""
    rows = []
    for block in re.split(r"\n[ \t]*\n", section):
        lines = [line.strip() for line in block.strip().splitlines()]
        separator = next((i for i, line in enumerate(lines) if SEPARATOR.fullmatch(line)), 0)
        if separator and HEADER.match(lines[separator - 1]):
            rows += [line for line in lines[: separator - 1] if line.startswith("|")] + lines[separator + 1 :]
        else:
            # Not a roster table, so a line that looks like a row can't be skipped as a header.
            rows += [line for line in lines if line.startswith("|")]
    return rows


def standing_url(ecosystem: Ecosystem, page: str) -> str:
    """Where a reader finds a standing's table: the site's page for a live ecosystem, and the
    roster in its repository for one that's soon, which has no pages yet."""
    if ecosystem.status == "live":
        return f"{SITE}/{ecosystem.id}/awesome-humans/{page}"
    return f"https://github.com/{ecosystem.repository}/blob/main/AWESOME-HUMANS.md"


def normalise(url: str) -> str:
    """A URL reduced to its host and path, so http, www, and a trailing slash don't matter."""
    parts = urlsplit(url.strip().lower())
    host = parts.netloc.removeprefix("www.")
    return host + parts.path.rstrip("/")


def comment(number: int | str, body: str, *, repository: str = REPOSITORY, dry_run: bool) -> None:
    gh("issue", "comment", str(number), "-R", repository, "--body", body, dry_run=dry_run, writes=True)


def upsert_comment(number: int, body: str, *, dry_run: bool) -> None:
    """Write the marked comment, replacing the previous one, so an edit doesn't add another."""
    body = f"{MARKER}\n{body}"
    comments = json.loads(gh("api", f"repos/{REPOSITORY}/issues/{number}/comments", "--paginate", "--slurp"))
    existing = [c for page in comments for c in page if c["body"].startswith(MARKER)]
    if existing:
        endpoint = f"repos/{REPOSITORY}/issues/comments/{existing[-1]['id']}"
        gh("api", "-X", "PATCH", endpoint, "-f", f"body={body}", dry_run=dry_run, writes=True)
    else:
        comment(number, body, dry_run=dry_run)


def suggest(number: int, issue: dict, dry_run: bool) -> int:
    form = fields(issue["body"])
    name = form.get("Ecosystem", "")
    ecosystem = next((e for e in registry() if e.name == name), None)
    if ecosystem is None:
        raise RouteError(f"#{number} names the ecosystem {name!r}, which ecosystems.toml doesn't have")

    # A source already on the roster needs nothing else from the form, so check that
    # first. An opt-out from one ecosystem covers them all, so any roster's opted-out entry
    # wins over the chosen roster's standing. That includes an ecosystem that's soon, because
    # its roster is vetted before it joins the site.
    main_url = form.get("Main URL", "")
    target = normalise(main_url)
    suggested_name = form.get("Name", "").casefold()
    found = [
        (listed, source)
        for listed in registry()
        for source in roster(listed)
        if normalise(source["url"]) == target or source["name"].casefold() == suggested_name
    ]
    found = [f for f in found if f[1]["standing"] == "opted-out"] + [f for f in found if f[0] == ecosystem]
    if found:
        listed, source = found[0]
        title, page = STANDINGS.get(source["standing"], ("Awesome humans", ""))
        if source["standing"] == "opted-out":
            next_step = (
                "They asked not to be cited, which covers every ecosystem, "
                "so the rosters keep them out unless they ask to opt back in."
            )
        else:
            next_step = (
                "If you think their standing should change, say so here, and the maintainer can reopen this issue."
            )
        upsert_comment(
            number,
            f"{source['name']} is already on the {listed.name} roster as `{source['id']}`, "
            f"in [{title}]({standing_url(listed, page)}). {next_step}",
            dry_run=dry_run,
        )
        close = ("issue", "close", str(number), "-R", REPOSITORY, "--reason", "not planned")
        gh(*close, dry_run=dry_run, writes=True)
        label = ("issue", "edit", str(number), "-R", REPOSITORY, "--add-label", "duplicate")
        gh(*label, dry_run=dry_run, writes=True)
        return 0

    problems = []
    if not URL.match(main_url):
        problems.append(f"**Main URL** isn't a URL: `{main_url}`")
    samples = [line.strip() for line in form.get("Three sample posts", "").splitlines() if line.strip()]
    not_urls = [line for line in samples if not URL.match(line)]
    if not_urls:
        problems.append("**Three sample posts** has lines that aren't URLs: " + ", ".join(f"`{s}`" for s in not_urls))
    elif len(samples) < 3:
        problems.append(f"**Three sample posts** has {len(samples)}, and needs three, one URL per line.")
    if problems:
        lines = "\n".join(f"- {problem}" for problem in problems)
        upsert_comment(
            number, f"This suggestion can't be routed yet:\n\n{lines}\n\nEdit the issue to fix it.", dry_run=dry_run
        )
        return 0

    if ecosystem.status != "live":
        upsert_comment(
            number,
            f"Thanks. {ecosystem.name} isn't live yet, so this suggestion stays here until it goes live.",
            dry_run=dry_run,
        )
        return 0

    moved = gh("issue", "transfer", str(number), ecosystem.repository, dry_run=dry_run, writes=True)
    if not dry_run:
        gh("issue", "edit", moved, "--add-label", "vet-source", dry_run=dry_run, writes=True)
        print(f"Moved #{number} to {moved}")
    return 0


def opt_out(number: int, issue: dict, dry_run: bool) -> int:
    form = fields(issue["body"])
    wanted = [line.strip(" -*`\t") for line in form.get("Sources", "").splitlines()]
    wanted = [entry for entry in wanted if entry]
    url = f"https://github.com/{REPOSITORY}/issues/{number}"

    # Read every roster before the first write, so one that fails can't leave an issue open
    # in an ecosystem with no comment here to say so.
    rosters = [(ecosystem, roster(ecosystem)) for ecosystem in registry()]
    matched: set[str] = set()
    already: set[str] = set()
    found = []
    for ecosystem, sources in rosters:
        ids = []
        for source in sources:
            keys = {source["id"], source["name"].casefold()}
            hits = [entry for entry in wanted if entry.casefold() in keys]
            if hits and source["standing"] == "opted-out":
                already.update(hits)
            elif hits:
                ids.append(source["id"])
                matched.update(hits)
        if not ids:
            continue
        listed = ", ".join(f"`{id}`" for id in ids)

        # The app's token reaches only the live ecosystems' repositories (intake.yml).
        if ecosystem.status != "live":
            found.append(
                f"- {ecosystem.name}: [its roster]({standing_url(ecosystem, '')}) lists {listed}, but it isn't live yet,"
                " so no issue is open there. The maintainer needs to opt the source out in that repository,"
                " within 30 days of the verification."
            )
            continue

        search = ("--state", "open", "--search", f'"{url}" in:body', "--json", "url", "--jq", ".[0].url // empty")
        existing = gh("issue", "list", "-R", ecosystem.repository, *search)
        if existing:
            found.append(f"- {ecosystem.name}: an issue is already open, {existing}")
            continue
        body = (
            f"{url} asks to stop citing {listed}, and the maintainer verified it.\n\n"
            "Within 30 days of the verification, in one pull request:\n\n"
            "- Move each source to the roster's `## Opted out` section, and log the date and this issue in the decision log.\n"
            "- Re-source each opinion or template that cites it with `research-topic`, "
            "or cut it back to what other citable sources support.\n"
        )
        # The body holds only roster ids and the issue's URL, never the requester's text.
        title = f"Opt out: {', '.join(ids)}"
        args = ("issue", "create", "-R", ecosystem.repository, "--title", title, "--body", body, "--label", "opt-out")
        created = gh(*args, dry_run=dry_run, writes=True)
        found.append(f"- {ecosystem.name}: opened {created or '(dry run)'}")

    done = [entry for entry in wanted if entry in already - matched]
    unmatched = [entry for entry in wanted if entry not in matched | already]
    parts = []
    if found:
        parts.append("These ecosystems list the sources:\n\n" + "\n".join(found))
    if done:
        parts.append("Already opted out, so there's nothing to change: " + ", ".join(f"`{e}`" for e in done))
    if unmatched:
        parts.append(
            "Not on any ecosystem's roster, so the maintainer needs to check: " + ", ".join(f"`{e}`" for e in unmatched)
        )
    comment(number, "\n\n".join(parts) or "The request names no sources.", dry_run=dry_run)
    return 0


def main() -> int:
    require_root()
    parser = argparse.ArgumentParser(description="Route an intake issue from the Suggest a source or Opt out form.")
    parser.add_argument("form", choices=["suggest", "opt-out"])
    parser.add_argument("number", type=int)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    try:
        issue = json.loads(gh("issue", "view", str(args.number), "-R", REPOSITORY, "--json", "body,state"))
        if issue["state"] != "OPEN":
            print(f"#{args.number} is closed, so there's nothing to route")
            return 0
        route = suggest if args.form == "suggest" else opt_out
        return route(args.number, issue, args.dry_run)
    except RouteError as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
