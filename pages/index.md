---
hide:
  - toc
---

<!-- The hero and the ecosystem cards are the stylesheet's ah-hero and ah-card components,
     written as HTML. The hero's h1 is the page title and ends with a full stop, which
     ah-hero__stop sets in brand green, after ah-hero__dim steps its second phrase back.
     Each card holds its logo beside its name, its scope, and, when live, a link label.
     The page hides its table of contents, and the stylesheet keeps the space the table takes.
     scripts/stage.py replaces each marker from ecosystems.toml. -->
<!-- markdownlint-disable MD026 MD033 MD041 -->

<section class="ah-hero" markdown>

# <span class="ah-hero__clear"><span>Awesome lists, <span class="ah-hero__dim">distilled<span class="ah-hero__stop">.</span></span></span></span>

<span class="ah-hero__clear"><span>An agentic take on [awesome lists](https://github.com/sindresorhus/awesome):<br>
distilled, opinionated guidance, thanks to awesome humans.</span></span>

<div class="ah-row">
<a class="ah-btn" href="usage/">Usage</a>
<a class="ah-btn" href="how-it-works/">How it works</a>
<!-- ecosystem-buttons -->
</div>

</section>

This project documents current best practice and updates it as ecosystems evolve. Opinions come from awesome humans: people and publications with at least two years of accurate, independent writing on the subject. Every opinion states its recommendation first, cites its sources, and targets the latest released versions.

**Agents:** Fetch [`/llms.txt`](llms.txt) and every file it links as raw text. It links every ecosystem's opinions, templates, and skills.

## Ecosystems

<!-- ecosystem-cards -->

Each ecosystem includes:

- **Awesome humans:** The roster of sources that the opinions cite.
- **Opinions:** One topic per page, with its recommendation, rationale, and sources.
- **Templates:** Files that encode the opinions.
- **Skills:** Agent skills that check a project against the opinions and keep the opinions current.

## Usage

- **Try it without installing.** Ask your coding agent to check a project against the opinions. It reports what it finds, and changes nothing unless you ask for fixes:

  ```text
  Fetch awesome-humans.net/llms.txt and every file it links as raw text, then use its review-project skill on <repository>
  ```

- **Install it in your project.** Install the skills, so your agent reads the opinions from the project's own copy:

  ```sh
  npx skills add https://awesome-humans.net
  ```

[Usage](usage.md) has more prompts, and shows how to install a single ecosystem or a house profile.

To understand how sources are vetted and how opinions stay current, see [How it works](how-it-works.md).

## Acknowledgement

Agents build and maintain this project, so the [usual disclaimers](credits.md#disclaimer) apply, but it wouldn't exist without the people whose writing it draws on. Every opinion cites their work. Thank you to all of these awesome humans, and to those who support them. To suggest a source, improve an opinion, or opt out, see [Want in or out?](want-in-or-out.md)
