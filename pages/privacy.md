# Privacy

Awesome Humans has no accounts, no advertising, and no server code of its own. The site is static files on Cloudflare, which also counts visits with its Web Analytics. The skills send nothing to Awesome Humans, but the tools that install and run them have their own terms.

Written on 2026-12-26 from the live site, the site's code at `d0b3b13`, and the ecosystems' at `5ff2e99` for .NET and `d46339b` for Rust. Kubernetes was added on 2026-12-29, from its code at `963b327`.

## When you read the site

- **Cloudflare serves every page,** so it handles your IP address and each request under its own [privacy policy](https://www.cloudflare.com/privacypolicy/).
- **Cloudflare Web Analytics runs in your browser.** Cloudflare adds the script, from `static.cloudflareinsights.com`, to each page it sends a browser. It did so for every page checked from the United States, and it can leave the script out for visitors in Europe. The script reports the page, the site that linked you, your country, your browser, operating system, and type of device, and how fast the page loaded. The maintainer can see those figures. Cloudflare says that it [uses no cookies or local storage for them, and doesn't fingerprint visitors](https://www.cloudflare.com/web-analytics/). A content blocker that blocks the script stops it.
- **Your browser might report a failed connection to Cloudflare.** Each response asks it to, for the next seven days. Cloudflare says that it [discards the IP address after processing a report](https://developers.cloudflare.com/network-error-logging/).
- **The site sets no cookies.** Your browser's local storage keeps the light or dark setting from your first visit, and the [house profile](house-profiles.md) if you choose one. The site's own scripts never send either, and both stay until you clear them. An address that names a profile, such as `?house=simon-mckenna`, reaches Cloudflare with the request.
- **Search runs in your browser.** The page downloads the index, and what you type isn't sent anywhere. The fonts come from the site too.

## When your agent uses the skills

- **Your agent's provider receives what the agent reads,** including your project's code. The skills write their reports in your conversation, and nothing in them sends a report to Awesome Humans.
- **Without an install, your agent fetches files from the site,** so Cloudflare sees which opinions it asks for. The skills send it to `raw.githubusercontent.com` for some files, which GitHub serves.
- **`research-topic` reads the web,** so a search provider can see your question, and each site can see the visit. `review-project` can run `cargo audit` and `cargo deny check` on a Rust project, which download the RustSec advisory database.
- **On a Kubernetes project, `follow-opinions` and `review-project` read the web too.** Without asking, they can read `kubernetes.io` for its API deprecation guide and its releases, and the documentation of a project whose custom resources you use. `follow-opinions` can also read your provider's documentation. Each site can see the visit. Both skills download a chart's dependencies or a remote base only if you agree, and so does `follow-opinions` for the node image of a test cluster.
- **`npx skills` reports to its maker.** Vercel's CLI sends `skills.sh` an event when you add, update, or remove skills. In versions 1.11.0 and 1.12.2, the event for an install holds:
  - The address you installed from, and the skills' names.
  - The agents you installed them for, and whether the install was global.
  - The CLI's version, and whether an agent or CI ran it.

  It doesn't hold your project's name or path. To turn the events off, set `DISABLE_TELEMETRY=1` first:

  ```sh
  DISABLE_TELEMETRY=1 npx skills add https://awesome-humans.net
  ```

## What the site publishes about people

Each ecosystem's roster, for [.NET](dotnet/awesome-humans/index.md), [Rust](rust/awesome-humans/index.md), and [Kubernetes](kubernetes/awesome-humans/index.md), names the people whose published writing it cites or has considered. It comes from public pages, and has no portraits or contact details.

- **An entry holds** a name, a link, the subjects they write about, and the year they started. Its notes assess the writing, and can record a gap in publishing, an employer, or a product they have an interest in.
- **The decision log holds** each decision to admit, watch-list, demote, or remove a source, with the reason.
- **Copies are in** each ecosystem's public repository and its git history. The entries are also in its `sources.json`, and the whole roster is in the installed skills.

To stop being cited, [opt out](want-in-or-out.md#opt-out), in public or by email. Your notes go, but your name, link, subjects, and starting year stay in the roster's Opted out section, so nobody suggests you again. The decision log and git history stay too, and a copy that someone has already installed changes only when they update it.

To correct what a roster says about you, open an [issue](https://github.com/awesome-humans/website/issues/new) or email <contact@awesome-humans.net>.

## When you contribute

- **Issues and pull requests are public on GitHub,** under your account. A source suggestion publishes the name you enter, and moves to the ecosystem's repository. A merged pull request stays in git history, with the name and email address on its commit.
- **Agents read them.** Greptile reviews a pull request when it opens, and CodeRabbit reviews one when someone asks it to. Claude Code reads an issue or a pull request when the maintainer, a member, or a collaborator mentions `@claude`, which sends the text to Anthropic.
- **An email to <contact@awesome-humans.net> reaches the maintainer.** If you opt out by email, the public issue names your roster ID, and never your address.
