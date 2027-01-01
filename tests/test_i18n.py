"""EN/ID i18n regression tests for index.html, i18n.js, app.js, and docs."""

import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
I18N_JS = (ROOT / "i18n.js").read_text(encoding="utf-8")
APP_JS = (ROOT / "app.js").read_text(encoding="utf-8")
README_EN = (ROOT / "README.md").read_text(encoding="utf-8")
README_ID = (ROOT / "README.id.md").read_text(encoding="utf-8")


def _extract_locale_dict(src: str, lang: str) -> dict[str, str]:
    m = re.search(rf"\b{lang}:\s*\{{(.*?)\n\s*\}}", src, re.S)
    if not m:
        raise AssertionError(f"Missing locale block '{lang}' in i18n.js")
    entries: dict[str, str] = {}
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        pair = re.match(r'^([A-Za-z0-9_]+)\s*:\s*"((?:\\.|[^"\\])*)"\s*,?$', line)
        if not pair:
            raise AssertionError(f"Unparseable i18n entry in {lang}: {line}")
        entries[pair.group(1)] = json.loads(f'"{pair.group(2)}"')
    return entries


class TestI18nDictionaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.en = _extract_locale_dict(I18N_JS, "en")
        cls.id = _extract_locale_dict(I18N_JS, "id")

    def test_en_and_id_have_identical_keys(self) -> None:
        self.assertGreaterEqual(len(self.en), 80)
        self.assertEqual(set(self.en.keys()), set(self.id.keys()))

    def test_no_empty_translations(self) -> None:
        for lang, d in (("en", self.en), ("id", self.id)):
            empty = [k for k, v in d.items() if not v.strip()]
            self.assertEqual(empty, [], f"Empty translations in {lang}: {empty}")

    def test_placeholders_match_between_en_and_id(self) -> None:
        for key in self.en:
            en_vars = set(re.findall(r"\{(\w+)\}", self.en[key]))
            id_vars = set(re.findall(r"\{(\w+)\}", self.id[key]))
            self.assertEqual(
                en_vars,
                id_vars,
                f"Placeholder mismatch for key '{key}': en={en_vars}, id={id_vars}",
            )

    def test_all_html_data_i18n_keys_exist(self) -> None:
        dom_keys = set(
            re.findall(
                r'data-i18n(?:-(?:html|aria|placeholder|alt))?="([A-Za-z0-9_]+)"',
                HTML,
            )
        )
        self.assertGreaterEqual(len(dom_keys), 40)
        missing = dom_keys - set(self.en.keys())
        self.assertEqual(missing, set(), f"HTML references missing keys: {missing}")

    def test_all_app_js_t_calls_exist(self) -> None:
        js_keys = set(re.findall(r'\bt\("([A-Za-z0-9_]+)"\s*[,)]', APP_JS))
        self.assertGreaterEqual(len(js_keys), 30)
        for i in range(7):
            js_keys.add(f"dayShort{i}")
            js_keys.add(f"dayFull{i}")
        missing = js_keys - set(self.en.keys())
        self.assertEqual(missing, set(), f"app.js references missing keys: {missing}")


class TestI18nMarkupAndRuntime(unittest.TestCase):
    def test_lang_toggle_controls_and_script_order(self) -> None:
        self.assertIn('id="lang-toggle"', HTML)
        self.assertIn('data-lang="en"', HTML)
        self.assertIn('data-lang="id"', HTML)
        i18n_pos = HTML.find('<script src="i18n.js" defer></script>')
        app_pos = HTML.find('<script src="app.js" defer></script>')
        self.assertGreater(i18n_pos, 0)
        self.assertGreater(app_pos, i18n_pos)

    def test_i18n_module_executes_in_node_when_available(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        script = (
            "const i18n = require('./i18n.js');"
            "if (i18n.setLang('id', false) !== 'id') process.exit(2);"
            "if (!i18n.t('heroHeadingHtml').includes('agen')) process.exit(3);"
            "if (i18n.dayName('Monday') !== 'Senin') process.exit(4);"
            "if (i18n.setLang('en', false) !== 'en') process.exit(5);"
            "if (i18n.dayName('Monday') !== 'Monday') process.exit(6);"
            "let replacedUrl = null;"
            "const store = {};"
            "global.window = {"
            "  localStorage: {"
            "    getItem: k => store[k] || null,"
            "    setItem: (k, v) => { store[k] = v; }"
            "  },"
            "  location: {"
            "    pathname: '/taskmarket-visualizer/',"
            "    search: '?lang=id&foo=1',"
            "    hash: '#feed'"
            "  },"
            "  history: {"
            "    replaceState: (_s, _t, u) => {"
            "      replacedUrl = u;"
            "      global.window.location.search = '?' + u.split('?')[1].split('#')[0];"
            "    }"
            "  }"
            "};"
            "i18n.setLang('en', true);"
            "const want = '/taskmarket-visualizer/?lang=en&foo=1#feed';"
            "if (replacedUrl !== want) process.exit(7);"
            "if (i18n.detectLang() !== 'en') process.exit(8);"
        )
        res = subprocess.run([node, "-e", script], cwd=ROOT, check=False)
        self.assertEqual(res.returncode, 0)


class TestBilingualDocs(unittest.TestCase):
    def test_readme_en_and_id_cross_link_and_keep_credits(self) -> None:
        self.assertIn("README.id.md", README_EN)
        self.assertIn("README.md", README_ID)
        for doc in (README_EN, README_ID):
            self.assertIn("AKAS", doc)
            self.assertIn("Sandcovery", doc)
            self.assertIn("leaflow.net", doc)


if __name__ == "__main__":
    unittest.main()
