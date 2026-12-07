"""Checks on README.md, which PyPI renders as the package's project page."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
REPO_PREFIX = re.compile(
    r"https://github\.com/scottvr/phart/(?:blob|tree)/main/([^)#?\s\"']+)"
)

_MARKDOWN_TARGET = re.compile(r"\]\(\s*<?([^)\s>]+)")
_REFERENCE_TARGET = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+)", re.MULTILINE)
_HTML_TARGET = re.compile(r"""(?:src|href)\s*=\s*["']([^"']+)["']""")


def readme_targets():
    for pattern in (_MARKDOWN_TARGET, _REFERENCE_TARGET, _HTML_TARGET):
        yield from pattern.findall(README)


class TestReadmeLinks(unittest.TestCase):
    def test_links_and_images_are_absolute(self):
        """PyPI resolves relative links against pypi.org, where they 404.

        Link to https://github.com/scottvr/phart/blob/main/<file> (or
        tree/main/<dir>) instead. In-page anchors (#section) are fine.
        """
        for target in readme_targets():
            with self.subTest(target=target):
                self.assertTrue(
                    target.startswith(("https://", "http://", "mailto:", "#")),
                    f"relative link in README.md: {target}",
                )

    def test_links_into_this_repo_point_at_existing_files(self):
        """Catches renames, e.g. PYPI-RELEASE-NOTES.md losing its prefix."""
        for path in REPO_PREFIX.findall(README):
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).exists(), f"no such file: {path}")


if __name__ == "__main__":
    unittest.main()
