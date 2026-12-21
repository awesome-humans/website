# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///
"""Run an agent from the Usage page's prompt, and check that it read every opinion and template.

    uv run scripts/test_llms.py [--local] [--as-written | --installed] [--budget <usd>] [<id>]...

For each live ecosystem, or each one named, it starts an agent in an empty directory and
asks it to read each of the ecosystem's opinions and templates in full, and to list each
with its last-reviewed date and one sentence on what it recommends.
The prompt opens as the Usage page's prompts do, with the fetch instruction from
pages/usage.md. The task has one right answer, so the run can fail. It reads the agent's
transcript and its answer, and reports:

- Whether the agent got the root llms.txt and the ecosystem's in full, or as a summary.
- Which opinions and templates it fetched from the site, and whether each came in full.
  A file counts as in full when 95% of its longer lines appear in what the agent's tools
  returned.
- Which of them its answer lists with the date the served file gives.
- The turns, the largest context, the tokens across every turn, and the cost, which is
  what it costs an agent to read the whole ecosystem.

An opinion or template that the agent didn't read in full, or didn't list with the right
date, is a finding.

--as-written asks a different question: which files does an agent pick for itself? It
runs the Usage page's review-project prompt unchanged, aimed at the ecosystem's own
checkout in build/repos/<id>/, so run `just fetch` first. No project uses every opinion,
so it only reports the ones left unread. The checkout holds the opinions and templates the
site links, so it also reports each one the agent read from there, house opinions included.

--installed asks the same question of the other route, where nothing is fetched. It
installs the ecosystem's skills from the site into a scratch project with the pinned skills
CLI, as `npx skills add` does, and asks the agent there to run the installed review skill on
a copy of the checkout's templates/, which is the nearest thing to a project every ecosystem
holds. The installed skill reviews a project, and stops when its target is the repository
the opinions come from. It reports each opinion and template the agent read from the
installed copy, and fails on the same grounds as --as-written, so the two compare run for
run: a file opened but not read in full, a file read from the checkout, or no opinion read
in full. It also fails on a file fetched from the site, which the installed skill says not
to do. Run `just fetch` and `just install` first.

--local tests a change before it deploys. It serves build/public/, which `just build`
writes, on a local port, with the site's address in each llms.txt changed to that port.
With --installed, the skills install from that port too.

The agent is Claude Code in print mode: no other harness writes a transcript this script
reads. Its tools read, and `curl` can also write a file, so --as-written aims it at a copy
of the checkout, which the run deletes. An agent run costs about a dollar and its reading varies from
run to run, so this isn't in `just check` or CI. Run it after a change to the reading rules
in stage.py, to the prompts in pages/usage.md, or to a review-project skill, and with
--installed after a change to what publish_skills.py puts in a skill. Each
transcript and answer stays in build/llms-test/.

Exit codes: 0 every agent read each llms.txt and every opinion and template in full, from
the site, and listed each with its date, or with --as-written each llms.txt and at least
one opinion, or with --installed at least one opinion from the installed copy, 1 one didn't, or the agent failed, 2 not run from the repository root, bad
arguments, or nothing to test against.
"""

import argparse
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import tomllib
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ecosystems import BUILD, REPOS, Ecosystem, built, require_root
from publish_skills import consumer_name

PAGES = Path("pages")
PUBLIC = BUILD / "public"
RESULTS = BUILD / "llms-test"
SITE_CONFIG = Path("zensical.toml")

# The Usage page's review-project prompt, and the fetch instruction that opens each of its
# prompts, so the test follows a change to either.
PROMPT = re.compile(
    r"^\s*(?P<prompt>(?P<opening>Fetch \S+/llms\.txt .*?, then )use its review-project skill on <repository>)$",
    re.MULTILINE,
)
# The task the test gives after that opening. Every linked opinion and template is in the
# right answer, and each date is in the file, so the answer shows the agent opened it. It
# says to read in full because an agent does the least a task needs: asked for the date
# alone it searches each file for it, and asked for a sentence it reads the headings.
LIST = (
    "read each {name} opinion and template in full, and list each with its last-reviewed date and one sentence"
    " on what it recommends"
)
# The date in an opinion's frontmatter or a template's header comment.
REVIEWED = re.compile(r"last-reviewed:\s*(?P<date>\d{4}-\d{2}-\d{2})")
# A link in an llms.txt, and the heading of the section it's under.
LINK = re.compile(r"^- \[(?P<title>.+?)\]\((?P<url>[^)\s]+)\)")
SECTION = re.compile(r"^## (?P<title>.+)$")
# The sections an ecosystem's llms.txt lists its opinions and templates under.
KINDS = ("opinions", "templates")
# The section that lists each opinion's cited copy, beside the citation-free copies an agent reads
# to apply the rules. The task reads one copy of each opinion, so the test expects the first.
CITED = "Cited "
# A copy's path under raw/<profile>/, which is the file's path in the ecosystem's repository.
RAW = re.compile(r"/raw/[^/]+/(?P<path>.+)$")

# A file is read in full when this share of its longer lines is in a tool's result. A
# summary scores near zero, and a full copy scores 1, so the exact share matters little.
FULL = 0.95
LONG_LINE = 25

# Tools that read. curl is the exception: it fetches the site, and its --output can write a
# file anywhere. So the agent only ever gets a copy of a checkout as its target.
TOOLS = [
    "Read",
    "Grep",
    "Glob",
    "WebFetch",
    *(
        f"Bash({command}:*)"
        for command in ("cat", "cd", "curl", "diff", "echo", "find", "grep", "head", "ls", "mkdir", "sort")
    ),
    *(f"Bash({command}:*)" for command in ("tail", "wc", "git log", "git rev-parse", "git status", "git ls-files")),
]
# The skill --installed asks for, and where the pinned skills CLI and its installs are.
REVIEW = "review-project"
SKILLS_CLI = Path("node_modules/.bin/skills")
INSTALLED = Path(".claude/skills")
TEMPLATES = "templates"
# Tool calls that fetch from the site, as opposed to reading the checkout.
FETCHES = re.compile(r"\b(curl|wget)\b")


@dataclass
class Linked:
    """A file an llms.txt links, as the site serves it."""

    title: str
    url: str
    kind: str
    lines: list[str]
    reviewed: str


@dataclass
class Transcript:
    """What one agent run fetched and read, and what it cost."""

    fetched: str = ""
    returned: str = ""
    local_reads: set[str] = field(default_factory=set[str])
    local_calls: str = ""
    installed_calls: str = ""
    answer: str = ""
    failed: str = ""
    turns: int = 0
    peak: int = 0
    tokens: int = 0
    cost: float = 0.0


class Rewriting(http.server.SimpleHTTPRequestHandler):
    """Serve the built site, with the deployed site's address in each llms.txt changed to
    this server's, so an agent that follows the links stays on the local build."""

    site_url = ""
    origin = ""

    def do_GET(self) -> None:
        path = Path(self.translate_path(self.path))
        if not (path.is_file() and path.name.startswith("llms") and path.suffix == ".txt"):
            super().do_GET()
            return
        body = path.read_text(encoding="utf-8").replace(self.site_url, self.origin).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        pass


def serve(site_url: str) -> str:
    """Serve build/public/ on a free local port, and return its address."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Rewriting, directory=str(PUBLIC)))
    origin = f"http://127.0.0.1:{server.server_address[1]}/"
    Rewriting.site_url, Rewriting.origin = site_url, origin
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return origin


def get(url: str) -> str | None:
    request = urllib.request.Request(url, headers={"User-Agent": "awesome-humans-test-llms"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8", errors="replace")
    except urllib.error.URLError, TimeoutError:
        return None


def long_lines(text: str) -> list[str]:
    return [stripped for line in text.splitlines() if len(stripped := line.strip()) > LONG_LINE]


def linked(url: str, title: str, kind: str, errors: list[str]) -> Linked | None:
    text = get(url)
    if text is None:
        errors.append(f"{url}: couldn't fetch it")
        return None
    reviewed = REVIEWED.search(text)
    return Linked(title, url, kind, long_lines(text), reviewed["date"] if reviewed else "")


def links(llms: str, errors: list[str]) -> list[Linked]:
    """The opinions and templates an ecosystem's llms.txt links, each fetched."""
    found: list[Linked] = []
    kind = ""
    text = get(llms)
    if text is None:
        # Without the list there's nothing to expect, and an agent that read nothing would pass.
        errors.append(f"{llms}: couldn't fetch it, so there's no list of opinions and templates to check")
        return found
    for line in text.splitlines():
        if section := SECTION.match(line):
            title = section["title"]
            kind = "" if title.startswith(CITED) else next((kind for kind in KINDS if title.endswith(f" {kind}")), "")
        elif kind and (link := LINK.match(line)) and (file := linked(link["url"], link["title"], kind, errors)):
            found.append(file)
    return found


def result_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        blocks: list[Any] = content
        return "\n".join(block.get("text", "") for block in blocks if isinstance(block, dict))
    return ""


def read_transcript(path: Path, target: Path | None, project: Path | None = None) -> Transcript:
    """Sort an agent's stream-json transcript into what it asked the site for, what its
    tools returned, and which of the target's files it read. With a project, it also keeps
    each call that names a file of an installed skill, whose result counts as returned."""
    transcript = Transcript()
    # A tool call that reads the target's own files, so its result doesn't count as the site's.
    local: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = event.get("message", {})
        if event.get("type") == "assistant":
            if not event.get("parent_tool_use_id"):
                usage = message.get("usage", {})
                context = sum(
                    usage.get(key, 0)
                    for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
                )
                transcript.peak = max(transcript.peak, context)
            for block in message.get("content", []):
                if block.get("type") != "tool_use":
                    continue
                call = block.get("input", {})
                read = Path(call.get("file_path", ""))
                fetch = block.get("name") == "WebFetch" or FETCHES.search(call.get("command", ""))
                if block.get("name") == "Read" and target and read.is_relative_to(target):
                    local.add(block["id"])
                    transcript.local_reads.add(read.relative_to(target).as_posix())
                elif target and not fetch and str(target) in json.dumps(call):
                    # cat, grep, Grep, or Glob on the target. Which files it read is in the call.
                    local.add(block["id"])
                    transcript.local_calls += json.dumps(call) + "\n"
                elif fetch:
                    transcript.fetched += json.dumps(call) + "\n"
                elif project and str(project / INSTALLED) in json.dumps(call):
                    transcript.installed_calls += json.dumps(call) + "\n"
        elif event.get("type") == "user" and isinstance(message.get("content"), list):
            for block in message["content"]:
                if block.get("type") == "tool_result" and block.get("tool_use_id") not in local:
                    transcript.returned += result_text(block.get("content")) + "\n"
        elif event.get("type") == "result":
            transcript.answer = event.get("result") or ""
            transcript.turns = event.get("num_turns", 0)
            transcript.cost = event.get("total_cost_usd", 0.0)
            if event.get("is_error") or event.get("subtype") != "success":
                transcript.failed = event.get("subtype", "error")
            for usage in event.get("modelUsage", {}).values():
                transcript.tokens += sum(
                    usage.get(key, 0)
                    for key in ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")
                )
    if not transcript.turns and not transcript.failed:
        transcript.failed = "no result"
    return transcript


def in_full(file: Linked, transcript: Transcript) -> bool:
    if not file.lines:
        return file.url in transcript.fetched
    return sum(line in transcript.returned for line in file.lines) / len(file.lines) >= FULL


def asked_for(file: Linked, transcript: Transcript) -> bool:
    """Whether a fetch named the file: by its address, or by its path under raw/<profile>/,
    which is what's left when the agent keeps the rest in a shell variable."""
    raw = RAW.search(file.url)
    return file.url in transcript.fetched or (raw is not None and raw["path"] in transcript.fetched)


def from_checkout(file: Linked, transcript: Transcript) -> bool:
    """Whether the agent read the target's copy of the file: with Read, or in a command or
    search on the target that names the file's path."""
    path = repository_path(file)
    return bool(path) and (path in transcript.local_reads or path in transcript.local_calls)


def installed_path(file: Linked) -> str:
    """The file's path in the skill that carries it, as publish_skills.py names it."""
    name = file.title if file.kind == "templates" else file.url.rsplit("/", 1)[-1].removesuffix(".txt")
    return f"references/{file.kind}/{name}"


def install(ecosystem: Ecosystem, address: str, project: Path) -> str:
    """Install an ecosystem's skills into a project with the pinned skills CLI, and return
    what went wrong, or nothing."""
    result = subprocess.run(
        [str(SKILLS_CLI.resolve()), "add", f"{address}/{ecosystem.id}", "--agent", "claude-code", "--yes"],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
        stdin=subprocess.DEVNULL,
        # The CLI reports each run to its maker unless told not to, and prompts unless CI is set.
        env={**os.environ, "DISABLE_TELEMETRY": "1", "DO_NOT_TRACK": "1", "CI": "1"},
    )
    skill = project / INSTALLED / consumer_name(REVIEW, ecosystem.id) / "SKILL.md"
    if result.returncode or not skill.is_file():
        return f"{ecosystem.id}: the skills CLI didn't install {skill.parent.name} from {address}/{ecosystem.id}"
    return ""


def repository_path(file: Linked) -> str:
    """The file's path in the ecosystem's repository. A citation-free copy has none of its own,
    so it's the opinion it was made from."""
    raw = RAW.search(file.url)
    path = raw["path"].removesuffix(".txt") if raw and raw["path"].endswith(".md.txt") else raw["path"] if raw else ""
    return path.replace(".citation-free.md", ".md") if path.endswith(".citation-free.md") else path


def listed(file: Linked, answer: str) -> bool:
    """Whether a line of the agent's answer names the file and gives its date. A file with
    no date only has to be named."""
    address = file.url.rsplit("/", 1)[-1].removesuffix(".txt").removesuffix(".md")
    names = {name.lower() for name in (file.title, file.title.rsplit("/", 1)[-1], address)}
    return any(file.reviewed in line and any(name in line.lower() for name in names) for line in answer.splitlines())


def run(ecosystem: Ecosystem, prompt: str, budget: str, target: Path | None, project: Path | None = None) -> Path:
    """Run the agent from an empty directory, so a checkout is only ever its target, and
    return its transcript. With a project, run it there, with the skills it holds."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    transcript = RESULTS / f"{ecosystem.id}.jsonl"
    command = [
        "claude",
        "--print",
        prompt,
        "--output-format",
        "stream-json",
        "--verbose",
        # No user settings, plugins, or MCP servers, which would change what's measured.
        "--setting-sources",
        "project",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--max-budget-usd",
        budget,
        *(["--add-dir", str(target)] if target else []),
        "--allowedTools",
        *TOOLS,
        *(["Skill"] if project else []),
    ]
    print(f"{ecosystem.id}: running the agent with: {prompt}", flush=True)
    with tempfile.TemporaryDirectory() as empty, transcript.open("w", encoding="utf-8") as output:
        subprocess.run(command, cwd=project or empty, stdin=subprocess.DEVNULL, stdout=output, check=False)
    return transcript


def report(
    ecosystem: Ecosystem, origin: str, transcript: Transcript, every: bool, project: Path | None, errors: list[str]
) -> None:
    """Print what the agent read, and record each way it read less than the site serves.
    When the prompt asked for every opinion and template, each one left unread, or missing
    from the answer, is one. With installed skills, the copy it reads is the installed one,
    and a fetch from the site is a finding."""
    id = ecosystem.id
    print(
        f"{id}: {transcript.turns} turns, largest context {transcript.peak:,} tokens,"
        f" {transcript.tokens:,} tokens in all, ${transcript.cost:.2f}"
    )
    if transcript.failed:
        errors.append(f"{id}: the agent stopped with {transcript.failed}. See {RESULTS / f'{id}.jsonl'}")
        return

    installed = project is not None
    copy = "the installed copy" if installed else "the site"
    for url in () if installed else (f"{origin}llms.txt", f"{origin}{id}/llms.txt"):
        if index := linked(url, url, "", errors):
            full = in_full(index, transcript)
            print(f"  {url}: {'in full' if full else 'as a summary, or not at all'}")
            if not full:
                errors.append(f"{id}: the agent didn't get {url} in full")

    files = links(f"{origin}{id}/llms.txt", errors)
    if project:
        # A carried file links the copies beside it, where the site's links the site. So a
        # file is read in full when the agent got the installed file's lines, not the site's.
        for file in files:
            carried = sorted((project / INSTALLED).glob(f"*/{installed_path(file)}"))
            if carried:
                file.lines = long_lines(carried[0].read_text(encoding="utf-8"))
            else:
                errors.append(f"{id}: no installed skill carries {installed_path(file)}")
    for kind in KINDS:
        of_kind = [file for file in files if file.kind == kind]
        full = [file for file in of_kind if in_full(file, transcript)]
        fetched = [file for file in of_kind if asked_for(file, transcript)]
        opened = fetched if not installed else [f for f in of_kind if installed_path(f) in transcript.installed_calls]
        summarised = [file for file in opened if file not in full]
        local = [file for file in of_kind if from_checkout(file, transcript)]
        unread = [file for file in of_kind if file not in full and file not in summarised and file not in local]
        print(f"  {kind}: {len(full)} of {len(of_kind)} read in full from {copy}")
        for label, group in (
            ("Opened, but not read in full" if installed else "Fetched, but not read in full", summarised),
            ("From the checkout", local),
            ("Fetched from the site", fetched if installed else []),
            ("Not read", unread),
        ):
            if group:
                print(f"    {label}: {', '.join(file.title for file in group)}")
        if summarised:
            verb = "opened" if installed else "fetched"
            errors.append(f"{id}: the agent {verb} {len(summarised)} of the {kind}, but didn't read them in full")
        if local:
            errors.append(f"{id}: the agent read {len(local)} of the {kind} from the checkout, not {copy}")
        if installed and fetched:
            errors.append(f"{id}: the agent fetched {len(fetched)} of the {kind} from the site, not {copy}")
        unlisted = [file for file in of_kind if every and not listed(file, transcript.answer)]
        if unlisted:
            print(f"    Not in the answer with its date: {', '.join(file.title for file in unlisted)}")
            errors.append(f"{id}: the answer doesn't list {len(unlisted)} of the {kind} with the right date")
        if every and unread:
            errors.append(f"{id}: the agent didn't read {len(unread)} of the {kind}")
        elif kind == "opinions" and of_kind and not full:
            errors.append(f"{id}: the agent read no opinion in full from {copy}")

    answer = RESULTS / f"{id}.md"
    answer.write_text(transcript.answer, encoding="utf-8")
    print(f"  Its answer is in {answer}")


def main() -> int:
    require_root()
    parser = argparse.ArgumentParser(description="Run an agent from the Usage page's prompt, and check its reading.")
    parser.add_argument("--local", action="store_true", help="test build/public/ instead of the deployed site")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--as-written", action="store_true", help="run the review-project prompt unchanged")
    mode.add_argument("--installed", action="store_true", help="install the skills, and run the installed review skill")
    parser.add_argument("--budget", default="5", metavar="USD", help="the most one agent run can cost")
    parser.add_argument("ids", nargs="*", metavar="ID", help="an ecosystem to test. The default is every live one")
    args = parser.parse_args()

    ecosystems = built()
    if unknown := set(args.ids) - {ecosystem.id for ecosystem in ecosystems}:
        print(f"{', '.join(sorted(unknown))}: not live in ecosystems.toml", file=sys.stderr)
        return 2
    ecosystems = [ecosystem for ecosystem in ecosystems if not args.ids or ecosystem.id in args.ids]
    checkouts = [ecosystem.id for ecosystem in ecosystems if not (REPOS / ecosystem.id).is_dir()]
    if (args.as_written or args.installed) and (missing := checkouts):
        print(f"No checkout of {', '.join(missing)} in {REPOS}/. Run `just fetch` first", file=sys.stderr)
        return 2
    if args.installed and (bare := [e.id for e in ecosystems if not (REPOS / e.id / TEMPLATES).is_dir()]):
        print(f"{', '.join(bare)}: no {TEMPLATES}/ in the checkout to review", file=sys.stderr)
        return 2
    if args.installed and not SKILLS_CLI.is_file():
        print("The skills CLI isn't installed. Run `just install` first.", file=sys.stderr)
        return 2
    if args.installed and (without := [ecosystem.id for ecosystem in ecosystems if REVIEW not in ecosystem.skills]):
        print(f"{', '.join(without)}: ecosystems.toml lists no {REVIEW} skill to install", file=sys.stderr)
        return 2
    if shutil.which("claude") is None:
        print("The agent is Claude Code, and `claude` isn't on the path", file=sys.stderr)
        return 2

    with SITE_CONFIG.open("rb") as file:
        site_url: str = tomllib.load(file)["project"]["site_url"]
    host = site_url.removeprefix("https://").rstrip("/")
    prompt = PROMPT.search((PAGES / "usage.md").read_text(encoding="utf-8"))
    if prompt is None or f"{host}/llms.txt" not in prompt["prompt"]:
        print(f"{PAGES / 'usage.md'}: no review-project prompt that fetches {host}/llms.txt", file=sys.stderr)
        return 2

    origin, address = site_url, host
    if args.local:
        if not (PUBLIC / "llms.txt").is_file():
            print(f"No {PUBLIC / 'llms.txt'}. Run `just build` first", file=sys.stderr)
            return 2
        origin = serve(site_url)
        address = origin.rstrip("/")
    if get(f"{origin}llms.txt") is None:
        print(f"Couldn't fetch {origin}llms.txt", file=sys.stderr)
        return 2

    errors: list[str] = []
    for ecosystem in ecosystems:
        with tempfile.TemporaryDirectory() as scratch:
            target = project = None
            asked = prompt["opening"] + LIST.format(name=ecosystem.name)
            if args.as_written:
                target = Path(scratch).resolve() / ecosystem.id
                shutil.copytree(REPOS / ecosystem.id, target, symlinks=True)
                asked = prompt["prompt"].replace("<repository>", str(target))
            if args.installed:
                # The templates alone, as a project: the skill won't review its own repository.
                target = Path(scratch).resolve() / "example"
                shutil.copytree(REPOS / ecosystem.id / TEMPLATES, target, symlinks=True)
                project = Path(scratch).resolve() / "project"
                project.mkdir()
                if failed := install(ecosystem, origin.rstrip("/"), project):
                    errors.append(failed)
                    continue
                # A template's house regions name a profile, and the skill asks before it follows
                # one the user didn't name. Nobody can answer in print mode, so settle it here.
                asked = f"Use the {consumer_name(REVIEW, ecosystem.id)} skill on {target}, with no house profile"
            transcript = run(ecosystem, asked.replace(host, address), args.budget, target, project)
            read = read_transcript(transcript, target, project)
            report(ecosystem, origin, read, target is None, project, errors)
    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
