# awesome-humans.net

This repository is the source of [awesome-humans.net](https://awesome-humans.net), an agentic take on awesome lists. It publishes the opinions, templates, skills, and source rosters of every awesome-humans ecosystem.

Each ecosystem's content lives in its own repository. This repository owns everything specific to publishing it: the [Zensical](https://zensical.org) configuration, the theme, the home and shared pages, the "Want in or out?" intake, and the Cloudflare deployment.

## Ecosystems

[`ecosystems.toml`](ecosystems.toml) lists every ecosystem the site knows. [New ecosystems](pages/conventions/new-ecosystems.md) describes the stages an ecosystem goes through, from an empty repository to an established set of opinions. To add one to the site:

1. Add its entry to [`ecosystems.toml`](ecosystems.toml), which also gives it a card on the home page.
2. If it needs a toolchain the site doesn't set up yet, add a setup step to [`build.yml`](.github/workflows/build.yml), and the toolchain to `TOOLCHAINS` in [`scripts/stage.py`](scripts/stage.py).
3. Add its accent to [`pages/stylesheets/awesome-humans.css`](pages/stylesheets/awesome-humans.css) as an `--ah-<id>` token, with a light and a dark value, and map it to `--ah-eco` as the other ecosystems do. [DESIGN.md](DESIGN.md) says where an accent appears.
4. Add it to the Ecosystem dropdown of [`suggest-source.yml`](.github/ISSUE_TEMPLATE/suggest-source.yml).
5. Once it's live, add its repository to the app token in [`intake.yml`](.github/workflows/intake.yml).
6. Once the site has deployed with it live, and the app token reaches its repository, edit each open [`suggest-source` issue](https://github.com/awesome-humans/website/issues?q=is%3Aissue%20state%3Aopen%20label%3Asuggest-source) that names it, such as by adding a word to the description. Nothing moves the suggestions that waited here, and an edit makes intake route the issue again.
7. If the site shows its logo, add it to [`pages/assets/ecosystems/`](pages/assets/ecosystems) as `<id>.svg`, with `<id>-dark.svg` when it doesn't read on a dark ground, and credit it in [`pages/credits.md`](pages/credits.md).

| Ecosystem  | Repository                                                                | Status |
| ---------- | ------------------------------------------------------------------------- | ------ |
| .NET       | [awesome-humans/dotnet](https://github.com/awesome-humans/dotnet)         | Live   |
| Rust       | [awesome-humans/rust](https://github.com/awesome-humans/rust)             | Live   |
| Kubernetes | [awesome-humans/kubernetes](https://github.com/awesome-humans/kubernetes) | Soon   |

## Staging contract

The site never runs an ecosystem's tooling directly. It runs the ecosystem's `stage` command from [`ecosystems.toml`](ecosystems.toml) in a checkout of its repository, with `{out}` set to the staging directory. The command writes everything under `{out}/<id>/`, and the site builds from there. The ecosystem decides how to produce the files, in its own language.

| Path in `{out}/<id>/` | Contents                                                                                                                                                                                                                                                                                              |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `index.md`            | The ecosystem's overview page, which the site serves at `/<id>/`                                                                                                                                                                                                                                      |
| Other `*.md` pages    | Any layout under `<id>/`. A link between them is relative, and a link to the shared pages climbs out with `../`                                                                                                                                                                                       |
| `assets/`             | Images and diagrams the pages use. Nothing outside `<id>/`                                                                                                                                                                                                                                            |
| `nav.json`            | The section's navigation, valid against [`schemas/nav.schema.json`](schemas/nav.schema.json). The site places it under the ecosystem's name                                                                                                                                                           |
| `sources.json`        | The roster, exported from `AWESOME-HUMANS.md` and valid against [`schemas/sources.schema.json`](schemas/sources.schema.json). The site checks every ecosystem's export against the others, and issue intake reads the published copy of a live ecosystem's                                            |
| `llms.txt`            | A complete [llms.txt](https://llmstxt.org) for the ecosystem, served at `/<id>/llms.txt`, with no house opinions in the files it links. The site's root `llms.txt` links to each one                                                                                                                  |
| `llms-<profile>.txt`  | One for each house profile the ecosystem holds opinions for, linking files with only that profile's house opinions. The site checks each profile against [`houses.toml`](houses.toml)                                                                                                                 |
| `raw/`                | Optional. Copies of files that differ by house profile, for the `llms` files to link, such as `raw/none/` and `raw/<profile>/`. Name a Markdown copy `*.md.txt`, because the site renders every `.md` file as a page. Put an opinion's citation-free copy beside it, as `<name>.citation-free.md.txt` |

An ecosystem that's still `soon` has no published `sources.json`, so issue intake reads `AWESOME-HUMANS.md` from its repository's `main` instead. Intake fails when that file doesn't have this shape:

- **Headings:** three sections, whose headings open with `## Citable`, `## Watch list`, and `## Opted out`. A section with no sources can leave out its table.
- **Rows:** the table's first column is headed `id`. The first three cells of each row are the source's ID as inline code, its kind (`person` or `publication`), and a link to it. The link text gives the source's name. For a person, the name is only the part before a colon, an opening bracket, or a possessive, such as Jane Smith in `Jane Smith: Blog`.

The site puts its reading rules after the summary of each staged `llms.txt` and `llms-<profile>.txt`, so every ecosystem's agents get the same rules. They say to fetch each file as raw text, read every opinion the project uses, say what was read, and use the linked copy. They're `READING` in [`scripts/stage.py`](scripts/stage.py). Don't stage a copy of them. To change one, change it there, and run `just test-llms` to see what agents then read.

The `stage` command exits 0 when it staged everything, 1 when it found problems in the content, and 2 when it wasn't run from the repository root. On anything but 0, the site build stops.

The site rejects a staged directory when:

- The command wrote outside `{out}/<id>/`, or staged no `index.md` or `llms.txt`.
- Its `llms.txt` has no summary blockquote before its first section.
- Its `nav.json` or `sources.json` is missing, or doesn't match its schema.
- Its `nav.json` names a page that doesn't exist.
- Its `sources.json` holds a duplicate or out-of-order `id`.
- An `llms-<profile>.txt` names a profile that `houses.toml` doesn't list for the ecosystem. A profile listed for an ecosystem that stages nothing for it only gets a warning, so a profile can be registered before its first opinion lands.

A source that appears in more than one ecosystem must use the same `id` and `kind` in each.

### House opinions

A house opinion belongs to a house profile in [`houses.toml`](houses.toml), and the site shows it only to a reader who chooses that profile in the header. Stage it in a page as a block, which opens with `/// house | <profile>` and closes with `///`, each on its own line:

```markdown
/// house | simon-mckenna

**House:** Treat warnings as errors on every machine, not only in CI. …

///
```

The site titles the block with the profile's name, and leaves it out of search. Any other element that belongs to a profile, such as its chip in the metadata strip, has `data-house="<profile>"` instead. For readers, see [House profiles](pages/house-profiles.md).

### Alerts

A [GitHub alert](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#alerts) in a page, staged or shared, renders as a callout on the site as it does on GitHub:

```markdown
> [!NOTE]
> The Rust ecosystem is currently being bootstrapped.
```

The site reads the five types GitHub does: `NOTE`, `TIP`, `IMPORTANT`, `WARNING`, and `CAUTION`. The marker goes alone on the blockquote's first line. Stage an alert as written, not as a `!!!` admonition, which GitHub shows as text.

### Opinion metadata

Each opinion page opens with a metadata strip, directly under its `h1`. Write it as one paragraph marked `{ .ah-meta }`, with a `.ah-meta__item` span for each of the opinion's targets, its last-reviewed date, and its sources:

```markdown
<span class="ah-meta__item"><span class="ah-label">Targets</span> `net10.0` `csharp-14`</span><span class="ah-meta__item"><span class="ah-label">Last reviewed</span> 2026-08-18 <span class="ah-chip ah-chip--fresh ah-chip--dot">fresh</span></span><span class="ah-meta__item"><span class="ah-label">Sources</span> [andrew-lock](../awesome-humans/citable.md#andrew-lock-citable){ .ah-chip } [ms-learn](../awesome-humans/citable.md#ms-learn-citable){ .ah-chip }</span>
{ .ah-meta }
```

- **Separate values with a space.** Two code spans with no space between them merge into one.
- **Link each source to its roster entry,** with a relative link the build can check. Give a house profile's chip `data-house="<profile>"`, as in `{ .ah-chip data-house="simon-mckenna" }`.
- **Mark the review date `fresh` or `stale`** against the ecosystem's own review tolerance, with `ah-chip--fresh` or `ah-chip--stale`. The weekly build restages every ecosystem, so the chip changes within a week of the date passing.

## Skills index

A consumer skill is one a project runs on its own code: `follow-opinions`, `research-topic`, and `review-project`. The site publishes each ecosystem's consumer skills for [`npx skills`](https://github.com/vercel-labs/skills), so a project installs them once and its agent reads the opinions from disk:

```sh
npx skills add https://awesome-humans.net                     # every ecosystem
npx skills add https://awesome-humans.net/dotnet              # one ecosystem
npx skills add https://awesome-humans.net/simon-mckenna        # every ecosystem, with a house profile
npx skills add https://awesome-humans.net/dotnet/simon-mckenna # one ecosystem, with a house profile
```

The address needs `https://`. Without it, the skills CLI reads a GitHub repository.

`just skills` runs [`scripts/publish_skills.py`](scripts/publish_skills.py) after the site build, because Zensical drops every path that starts with a dot. It reads what `just stage` left in `build/docs/`, and writes into `build/public/`:

- **An archive for each skill an ecosystem lists** in the `skills` key of [`ecosystems.toml`](ecosystems.toml), from the staged `raw/none/skills/<skill>/SKILL.md.txt`. An ecosystem stages nothing more for it.
- **One copy of the opinions and templates for each ecosystem.** The archive of the first skill listed also holds every opinion and template the ecosystem's `llms.txt` links, and the roster and house opinions record from its Optional section, under `references/`. That includes both copies of each opinion: the cited `<name>.md`, which `research-topic` reads, and `<name>.citation-free.md` beside it, which `follow-opinions` and `review-project` read. Each other skill reads that copy from `../<first skill>/references/`, because skills install side by side. If the first skill isn't installed, or holds another profile's copy, the other skill stops and gives the command that installs it.
- **An archive for each house profile** the ecosystem staged an `llms-<profile>.txt` for, with that profile's copies.
- **An index at `.well-known/agent-skills/index.json`** under `/`, `/<id>/`, `/<profile>/`, and `/<id>/<profile>/`. A profile's root index gives the default copy for an ecosystem that holds none of its opinions. A profile's address is its id alone, so the build fails when a page or an ecosystem has the same one.
- **A page at each profile's address,** which sends a reader who opens the address in a browser to the site with the profile chosen. The skills CLI reads only the index under it.

The site changes three things in a published skill:

- **Its name:** `<verb>-<id>-<rest>`, such as `review-dotnet-project`. A project installs every ecosystem's skills side by side, and two skills named `review-project` would overwrite each other.
- **Its links:** A link to an opinion or a template points at the copy in the archive.
- **One added section,** before the skill's first, which says where the opinions and templates are, which copy of an opinion each skill reads, to read each one from its first line to its last, and how to update them. In a copy with no house opinions, it also says to tell the user when the project names a house profile. It's `BUNDLE` in the script, and it repeats two of the reading rules from `READING` in `scripts/stage.py`, so change them together.

The site artifact includes hidden files, so that the indexes deploy. `just skills` fails on any other path in `build/public/` that starts with a dot, so nothing else hidden deploys with them.

`just test-skills` runs the skills CLI, pinned in `package.json`, with `--list` against each index in `build/public/`, and fails when one doesn't list its skills.

An archive's bytes depend only on its files, so a project's `npx skills check` reports an update only when a skill, an opinion, or a template changed.

To publish another skill, add it to the ecosystem's `skills` key, and check that it reads correctly outside its repository: it can't rely on a checkout's other files, such as `agents/` or `research/`.

## Local setup

You need [just](https://just.systems/) to run the commands, [uv](https://docs.astral.sh/uv/) for the site and its scripts, and Node.js for the checks. Run `just` to list every recipe.

```sh
just install # the Node and Python tools, at the versions package-lock.json and uv.lock pin
just format  # format every file
just check   # what CI checks on a pull request: formatting, linting, types, spelling, and the intake tests
```

To build the site, you also need each live ecosystem's toolchain: the .NET SDK for `dotnet`, and rustup for `rust`. To preview `kubernetes` while it's `soon`, you need Go.

## Skill drift

Each ecosystem keeps its own copy of the skills and the agent instructions, and these are mostly the same text in every copy:

- **Skills:** `harvest-sources`, `research-topic`, `resolve-research`, `stage-research`, `vet-source`, and `weave-house-opinion`.
- **Agent instructions:** `REVIEW.md`, and `maintaining.md`, `orchestration.md`, and `pull-requests.md` under `agents/`.

A change to that text belongs in every copy. `just skills-drift` runs [`scripts/skills_drift.py`](scripts/skills_drift.py), which fails when one copy changes and the others don't:

- **It compares each ecosystem's copy with the first live ecosystem's,** line by line, from the checkouts `just fetch-all` left in `build/repos/`. It writes each ecosystem's id, name, and repository as placeholders first, so a line that differs only by those isn't a difference.
- **[`skills-drift/<id>/<file>.diff`](skills-drift/) records the lines that differ,** such as an ecosystem's own example. The check fails when the lines that differ aren't the ones recorded. A file holds no line numbers, so the same change to both copies moves nothing.
- **The files it checks are the ones with a record there.** To add one, run `just skills-drift --update <file>`, with a skill's name, such as `vet-source`, or a Markdown file's path, such as `agents/maintaining.md`.
- **It covers an ecosystem that's still `soon`,** once `skills-drift/<id>/` holds a record, so its copies don't drift before it goes live.

When it fails, make the same change to the other ecosystem's copy. If the difference belongs to one ecosystem, run `just skills-drift --update`, read the change to the recorded file, and commit it. To check a change before you push it, pass your checkouts:

```sh
just skills-drift --local dotnet=../../dotnet/main --local rust=../../rust/main --local kubernetes=../../kubernetes/main
```

The `Skills drift` workflow runs it on a pull request here, after a push to an ecosystem's `main`, and weekly. It's separate from the `Site` workflow, so a copy that drifts doesn't stop the site deploying. A pull request in an ecosystem doesn't run it, because the first of a pair of pull requests would always fail.

## Build the site

The `Site` workflow runs the same recipes through [`build.yml`](.github/workflows/build.yml), so a local build matches CI:

```sh
just fetch # clone each live ecosystem into build/repos/, at main
just build # stage, check and merge each nav.json and sources.json, and build the site
```

`just build` runs `stage`, `nav`, `sources`, `build-site`, and `skills`, which you can also run one at a time. The site lands in `build/public/`. To preview it, run `just serve` instead of `just build`. `just serve` doesn't serve the [skills index](#skills-index): to test that, serve `build/public/` after `just build`.

Zensical caches each rendered page in `build/.cache/`, keyed by its content. After you change `src/`, run `just clean-cache` before you build.

To preview a change to an ecosystem before you push it, pass your checkout to `build` or `serve`, and it stages from there instead of `build/repos/`:

```sh
just serve dotnet=../../dotnet/main
```

An ecosystem that's still `soon` builds only when the `PREVIEW_ECOSYSTEM` environment variable names it, as `build.yml` sets it for that ecosystem's pull requests:

```sh
PREVIEW_ECOSYSTEM=<id> just serve <id>=../../<id>/main
```

### How the site updates

| Trigger                                    | What runs                                                                                                             |
| ------------------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| A push to `main` here                      | `site.yml` builds and deploys to awesome-humans.net                                                                   |
| A push to an ecosystem's `main`            | Its `site-dispatch.yml` calls `dispatch.yml`, which sends `ecosystem-updated` to `site.yml`, which builds and deploys |
| Weekly, Mondays 06:00 UTC, or a manual run | `site.yml` builds and deploys, catching anything missed                                                               |
| A pull request here                        | `site.yml` builds and deploys a preview, `pr-website-<number>`                                                        |
| A pull request in an ecosystem             | Its `site-preview.yml` calls `build.yml` and `deploy.yml` with its head commit, for a preview `pr-<id>-<number>`      |

Every build takes every live ecosystem at `main`, except the one a preview names. A preview also builds its ecosystem while it's `soon`, so its pull requests get the strict build before production shows it.

## Repository layout

```text
├── .github/ISSUE_TEMPLATE/ ← the Suggest a source and Opt out issue forms
├── .github/workflows/      ← build.yml, deploy.yml, dispatch.yml, and harvest-reminder.yml, which ecosystems call, site.yml, skills-drift.yml, intake.yml, markdown.yml, attribution.yml, and claude.yml
├── AGENTS.md               ← how agents work in this repository
├── DESIGN.md               ← the design rules for the site, and the tokens they use
├── REVIEW.md               ← how agents review a pull request here
├── agents/                 ← on-demand agent instructions that AGENTS.md indexes
├── ecosystems.toml         ← the ecosystem registry
├── houses.toml             ← the house profile registry
├── justfile                ← every local and CI entry point: run `just` to list them
├── overrides/              ← the theme's template overrides
├── pages/                  ← the shared pages, the theme, and the brand assets
├── pyproject.toml          ← the site's Python dependencies, and its package of Markdown extensions
├── schemas/                ← the staging contract's JSON schemas
├── scripts/                ← stage, draw the How it works diagrams, merge the navigation, collate the sources, and route intake issues
├── skills-drift/           ← the recorded differences between the ecosystems' copies of a skill or an agent instruction file
├── src/                    ← the site's Markdown extensions, which zensical.toml loads
├── wrangler.jsonc          ← the Cloudflare Worker that serves the site
└── zensical.toml           ← the site configuration
```

## Licence

[Apache License 2.0](LICENSE), as in the ecosystems.
