"""Accessibility regression tests for index.html, styles.css, and app.js."""

import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
CSS = (ROOT / "styles.css").read_text(encoding="utf-8")
JS = (ROOT / "app.js").read_text(encoding="utf-8")


def _rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = _rel_luminance(c1), _rel_luminance(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def _css_vars(css: str) -> dict[str, str]:
    m = re.search(r":root\s*\{([^}]+)\}", css)
    if not m:
        return {}
    return dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{6})", m.group(1)))


class _TagCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag.lower(), dict(attrs)))


def _parse_tags(html: str) -> list[tuple[str, dict[str, str | None]]]:
    parser = _TagCollector()
    parser.feed(html)
    return parser.tags


class TestLabelsAndSemantics(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tags = _parse_tags(HTML)

    def test_html_lang_and_main_landmark(self) -> None:
        html_tags = [a for t, a in self.tags if t == "html"]
        self.assertEqual(len(html_tags), 1)
        self.assertEqual(html_tags[0].get("lang"), "en")
        mains = [a for t, a in self.tags if t == "main"]
        self.assertEqual(len(mains), 1)
        self.assertEqual(mains[0].get("id"), "top")
        self.assertEqual(mains[0].get("tabindex"), "-1")

    def test_nav_and_toggle_groups_are_labeled(self) -> None:
        navs = [a for t, a in self.tags if t == "nav"]
        self.assertTrue(navs)
        for nav in navs:
            self.assertTrue(nav.get("aria-label"), "nav missing aria-label")
        for seg_id in ("range-seg", "metric-seg"):
            divs = [a for t, a in self.tags if t == "div" and a.get("id") == seg_id]
            self.assertEqual(len(divs), 1)
            self.assertEqual(divs[0].get("role"), "group")
            self.assertTrue(divs[0].get("aria-label"))

    def test_buttons_type_and_toggle_aria_pressed(self) -> None:
        buttons = [a for t, a in self.tags if t == "button"]
        self.assertTrue(buttons)
        for btn in buttons:
            self.assertEqual(btn.get("type"), "button")
            if any(k in btn for k in ("data-chain", "data-range", "data-metric")):
                self.assertIn(btn.get("aria-pressed"), ("true", "false"))

    def test_inputs_selects_and_canvases_have_accessible_names(self) -> None:
        for tag, attrs in self.tags:
            if tag in ("input", "select", "textarea"):
                self.assertTrue(
                    attrs.get("aria-label") or attrs.get("aria-labelledby"),
                    f"{tag}#{attrs.get('id')} missing accessible label",
                )
            elif tag == "canvas":
                self.assertEqual(attrs.get("role"), "img")
                self.assertTrue(attrs.get("aria-label"))
            elif tag == "img":
                self.assertIsNotNone(attrs.get("alt"))

    def test_permalinks_have_unique_aria_labels(self) -> None:
        permalinks = [
            a
            for t, a in self.tags
            if t == "a" and "permalink" in (a.get("class") or "").split()
        ]
        self.assertTrue(permalinks)
        labels = [a.get("aria-label") for a in permalinks]
        self.assertTrue(all(labels), "every permalink needs an aria-label")
        self.assertEqual(
            len(labels), len(set(labels)), "permalink labels must be distinct"
        )

    def test_table_has_caption_and_column_headers(self) -> None:
        captions = [a for t, a in self.tags if t == "caption"]
        self.assertTrue(captions)
        ths = [a for t, a in self.tags if t == "th"]
        self.assertTrue(ths)
        for th in ths:
            self.assertEqual(th.get("scope"), "col")


class TestContrast(unittest.TestCase):
    def test_palette_meets_wcag_aa(self) -> None:
        v = _css_vars(CSS)
        self.assertGreaterEqual(_contrast_ratio(v["--cream"], v["--ground"]), 4.5)
        self.assertGreaterEqual(_contrast_ratio(v["--cream"], v["--panel"]), 4.5)
        self.assertGreaterEqual(_contrast_ratio(v["--muted"], v["--ground"]), 4.5)
        self.assertGreaterEqual(_contrast_ratio(v["--muted"], v["--panel"]), 4.5)
        self.assertGreaterEqual(_contrast_ratio(v["--salmon"], v["--panel"]), 4.5)
        # Active toggle button uses --ground text on --magenta fill
        self.assertGreaterEqual(_contrast_ratio(v["--ground"], v["--magenta"]), 4.5)
        active_rule = (
            ".chain-toggle button.on,.seg button.on{"
            "background:var(--magenta);"
            "border-color:var(--magenta);"
            "color:var(--ground)}"
        )
        self.assertIn(active_rule, CSS)
        # Interactive control border meets WCAG 1.4.11 3:1 non-text contrast
        self.assertGreaterEqual(
            _contrast_ratio(v["--control-border"], v["--panel"]), 3.0
        )
        self.assertGreaterEqual(
            _contrast_ratio(v["--control-border"], v["--ground"]), 3.0
        )


class TestKeyboardAndZoom(unittest.TestCase):
    def test_skip_link_and_focus_visible_styles(self) -> None:
        self.assertIn('class="skip-link" href="#top"', HTML)
        self.assertIn(":focus-visible{", CSS)
        self.assertIn(".skip-link:focus,.skip-link:focus-visible{", CSS)
        self.assertIn("prefers-reduced-motion:reduce", CSS)

    def test_viewport_allows_zoom_and_nav_stays_visible(self) -> None:
        self.assertNotRegex(
            HTML, r"user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0)?\b"
        )
        self.assertNotRegex(CSS, r"\.nav\s*\{\s*display\s*:\s*none")

    def test_js_updates_aria_pressed_and_error_alert(self) -> None:
        self.assertIn('setAttribute("aria-pressed"', JS)
        self.assertIn('role="alert"', JS)
        self.assertIn('datetime="${esc(i.timestamp)}"', JS)


if __name__ == "__main__":
    unittest.main()
