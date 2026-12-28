# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///
"""Test how route_issue.py reads a roster, and routes a suggestion or an opt-out.

    uv run scripts/test_route_issue.py

The ecosystems, sources, and issues are made up, so a change to ecosystems.toml breaks no
test. gh and download are replaced, so nothing reaches GitHub or the site.

Exit codes: 0 every test passed, 1 a test failed.
"""

import json
import unittest
from unittest import mock

import route_issue
from ecosystems import Ecosystem

LIVE = Ecosystem("alpha", "Alpha", "example/alpha", "none", "", "live", "")
SOON = Ecosystem("beta", "Beta", "example/beta", "none", "", "soon", "")

HEADER = "| id | Kind | Source | Focus | Since |\n| --- | --- | --- | --- | --- |\n"
PERSON = "| `ann-example` | person | [Ann Example: Ann's blog](https://ann.example/) | x | 2020 |\n"
PUBLICATION = "| `soon-weekly` | publication | [Soon: Weekly](https://soon.example/blog), once Later | x | 2020 |\n"
GONE = "| `gone-soon` | person | [Gone Soon](https://gone-soon.example/) | x | — |\n"
SOON_ROSTER = (
    f"# Awesome humans\n\n## Citable: quotable\n\n{HEADER}{PERSON}{PUBLICATION}\n"
    f"## Watch list: dormant\n\n{HEADER}\n## Opted out\n\n{HEADER}{GONE}\n## Source notes\n"
)
LIVE_ROSTER = [
    {"id": "ann-example", "name": "Ann Example", "url": "https://ann.example/", "standing": "watch-list"},
    {"id": "gone-live", "name": "Gone Live", "url": "https://gone-live.example/", "standing": "opted-out"},
    {"id": "live-daily", "name": "Live Daily", "url": "https://live.example/", "standing": "citable"},
]


class ParseRoster(unittest.TestCase):
    def test_reads_each_standing(self) -> None:
        # A person's name is the start of the link text, and a publication's is all of it.
        self.assertEqual(
            [(s["id"], s["name"], s["url"], s["standing"]) for s in route_issue.parse_roster(SOON_ROSTER)],
            [
                ("ann-example", "Ann Example", "https://ann.example/", "citable"),
                ("soon-weekly", "Soon: Weekly", "https://soon.example/blog", "citable"),
                ("gone-soon", "Gone Soon", "https://gone-soon.example/", "opted-out"),
            ],
        )

    def test_a_section_can_have_no_table(self) -> None:
        text = SOON_ROSTER.replace(HEADER + GONE, "No source has opted out.\n")
        self.assertEqual(len(route_issue.parse_roster(text)), 2)

    def test_rejects_a_changed_shape(self) -> None:
        changes = {
            "missing section": ("## Watch list", "## Other"),
            "id not as code": ("`soon-weekly`", "soon-weekly"),
            "no opening pipe": ("| `soon-weekly`", "`soon-weekly`"),
            "unknown kind": ("publication", "site"),
            "no link": ("[Soon: Weekly](https://soon.example/blog)", "Soon Weekly"),
            "no header": ("| id | Kind | Source | Focus | Since |\n", ""),
        }
        for name, (old, new) in changes.items():
            with self.subTest(name):
                self.assertIn(old, SOON_ROSTER)
                with self.assertRaises(ValueError):
                    route_issue.parse_roster(SOON_ROSTER.replace(old, new, 1))


class Route(unittest.TestCase):
    def setUp(self) -> None:
        self.writes: list[tuple[str, ...]] = []
        for name, replacement in {
            "registry": lambda: [LIVE, SOON],
            "download": self.download,
            "gh": self.gh,
            "print": lambda *_: None,
        }.items():
            patch = mock.patch.object(route_issue, name, replacement, create=name == "print")
            patch.start()
            self.addCleanup(patch.stop)

    def download(self, url: str) -> bytes:
        return {
            "https://awesome-humans.net/alpha/sources.json": json.dumps({"sources": LIVE_ROSTER}).encode(),
            "https://raw.githubusercontent.com/example/beta/main/AWESOME-HUMANS.md": SOON_ROSTER.encode(),
        }[url]

    def gh(self, *args: str, dry_run: bool = False, writes: bool = False) -> str:
        if writes:
            self.writes.append(args)
            return "https://github.com/example/new/issues/1"
        return "[[]]" if args[0] == "api" else ""

    def commands(self) -> list[str]:
        return [" ".join(args[:2]) for args in self.writes]

    def comment(self) -> str:
        """The body of the one comment the route wrote."""
        [body] = [args[args.index("--body") + 1] for args in self.writes if args[:2] == ("issue", "comment")]
        return body

    def suggest(self, ecosystem: str, name: str, url: str) -> None:
        self.writes.clear()
        samples = "\n".join(f"https://posts.example/{number}" for number in range(3))
        form = {"Ecosystem": ecosystem, "Name": name, "Main URL": url, "Three sample posts": samples}
        body = "\n\n".join(f"### {label}\n\n{value}" for label, value in form.items())
        self.assertEqual(route_issue.suggest(7, {"body": body}, dry_run=False), 0)

    def opt_out(self, *sources: str) -> None:
        self.writes.clear()
        body = "### Sources\n\n" + "\n".join(sources)
        self.assertEqual(route_issue.opt_out(7, {"body": body}, dry_run=False), 0)

    def test_a_new_source_moves_to_a_live_ecosystem(self) -> None:
        # soon-weekly is citable on the soon roster only, so it's new to the live one.
        self.suggest("Alpha", "Soon: Weekly", "https://soon.example/blog")
        self.assertEqual(self.writes[0], ("issue", "transfer", "7", "example/alpha"))

    def test_a_new_source_waits_for_a_soon_ecosystem(self) -> None:
        self.suggest("Beta", "Live Daily", "https://live.example/")
        self.assertEqual(self.commands(), ["issue comment"])
        self.assertIn("Beta isn't live yet", self.comment())

    def test_a_listed_source_closes_as_a_duplicate(self) -> None:
        for ecosystem, name, url, page in [
            ("Alpha", "Other name", "http://www.live.example", "awesome-humans.net/alpha/awesome-humans/citable/"),
            ("Beta", "ann example", "https://other.example/", "github.com/example/beta/blob/main/AWESOME-HUMANS.md"),
        ]:
            with self.subTest(ecosystem):
                self.suggest(ecosystem, name, url)
                self.assertEqual(self.commands(), ["issue comment", "issue close", "issue edit"])
                self.assertIn(f"already on the {ecosystem} roster", self.comment())
                self.assertIn(page, self.comment())

    def test_an_opt_out_on_another_roster_turns_a_source_away(self) -> None:
        for ecosystem, name, listed in [("Beta", "Gone Live", "Alpha"), ("Alpha", "Gone Soon", "Beta")]:
            with self.subTest(listed):
                self.suggest(ecosystem, name, "https://other.example/")
                self.assertEqual(self.commands(), ["issue comment", "issue close", "issue edit"])
                self.assertIn(f"already on the {listed} roster", self.comment())
                self.assertIn("asked not to be cited", self.comment())

    def test_an_opt_out_opens_an_issue_only_in_a_live_ecosystem(self) -> None:
        for source, live, soon in [
            ("live-daily", True, False),
            ("soon-weekly", False, True),
            ("Ann Example", True, True),
            ("nobody", False, False),
        ]:
            with self.subTest(source):
                self.opt_out(source)
                created = [args[3] for args in self.writes if args[:2] == ("issue", "create")]
                self.assertEqual(created, ["example/alpha"] if live else [])
                self.assertEqual("- Alpha: opened" in self.comment(), live)
                self.assertEqual("- Beta: [its roster]" in self.comment(), soon)
                self.assertEqual("Not on any ecosystem's roster" in self.comment(), not live and not soon)

    def test_an_opted_out_source_needs_nothing(self) -> None:
        self.opt_out("gone-live", "gone-soon")
        self.assertEqual(self.commands(), ["issue comment"])
        self.assertIn("Already opted out", self.comment())
        self.assertNotIn("Not on any", self.comment())

    def test_an_unreadable_roster_stops_an_opt_out_before_it_writes(self) -> None:
        # The live roster reads, and only the soon one after it fails.
        def download(url: str) -> bytes:
            if "/beta/" in url:
                raise OSError
            return self.download(url)

        with mock.patch.object(route_issue, "download", download), self.assertRaises(route_issue.RouteError):
            self.opt_out("live-daily")
        self.assertEqual(self.writes, [])


if __name__ == "__main__":
    unittest.main()
