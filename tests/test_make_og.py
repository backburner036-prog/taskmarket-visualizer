"""Tests for scripts/make_og.py font-cache handling.

Run: python3 -m unittest discover -s tests -v
No network access is required. Pillow is stubbed so CI (which does not
install it) can still import the module.
"""
import os
import stat
import sys
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

# Stub Pillow before importing make_og: only the font-dir logic is tested.
_pil = types.ModuleType("PIL")
for _name in ("Image", "ImageDraw", "ImageFont"):
    setattr(_pil, _name, types.ModuleType(f"PIL.{_name}"))
sys.modules.setdefault("PIL", _pil)
for _name in ("Image", "ImageDraw", "ImageFont"):
    sys.modules.setdefault(f"PIL.{_name}", getattr(_pil, _name))

import make_og  # noqa: E402


class TestFontDir(unittest.TestCase):
    def test_font_dir_is_private_and_not_a_fixed_public_path(self):
        path = make_og.font_dir()
        self.assertTrue(os.path.isdir(path))
        # Not the old predictable path in a publicly writable directory.
        self.assertNotEqual(os.path.basename(path), "tm-fonts")
        # mkdtemp creates the directory owner-only (0700).
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o700)

    def test_font_dir_is_stable_within_a_process(self):
        first = make_og.font_dir()
        second = make_og.font_dir()
        self.assertEqual(first, second)

    def test_font_falls_back_when_file_is_missing(self):
        # With the Pillow stub, provide the two entry points font() uses.
        image_font = make_og.ImageFont
        if not hasattr(image_font, "truetype"):
            def _missing(path, size):
                raise OSError(path)
            image_font.truetype = _missing
            image_font.load_default = lambda: "default-font"
        self.assertIsNotNone(make_og.font("NoSuchFont.ttf", 12))

    def test_font_loads_truetype_when_present(self):
        loaded = []

        def fake_truetype(path, size):
            loaded.append((path, size))
            return f"loaded:{os.path.basename(path)}:{size}"

        with mock.patch.object(make_og.ImageFont, "truetype", fake_truetype,
                               create=True):
            result = make_og.font("InstrumentSerif-Regular.ttf", 54)
        self.assertEqual(result, "loaded:InstrumentSerif-Regular.ttf:54")
        self.assertEqual(len(loaded), 1)
        self.assertTrue(loaded[0][0].startswith(make_og.font_dir()))

    def test_ensure_fonts_downloads_into_the_private_dir(self):
        def fake_retrieve(url, filename):
            with open(filename, "wb") as fh:
                fh.write(b"font-bytes")
            return filename, None

        with mock.patch("urllib.request.urlretrieve",
                        side_effect=fake_retrieve):
            make_og.ensure_fonts()
        for name in ("InstrumentSerif-Regular.ttf",
                     "InstrumentSerif-Italic.ttf",
                     "InterTight-Variable.ttf",
                     "DepartureMono-Regular.otf"):
            self.assertTrue(
                os.path.exists(os.path.join(make_og.font_dir(), name)),
                name)

    def test_ensure_fonts_skips_already_cached_files(self):
        calls = []

        def fake_retrieve(url, filename):
            calls.append(url)
            with open(filename, "wb") as fh:
                fh.write(b"font-bytes")
            return filename, None

        with mock.patch("urllib.request.urlretrieve",
                        side_effect=fake_retrieve):
            make_og.ensure_fonts()
            first_count = len(calls)
            make_og.ensure_fonts()
        self.assertEqual(len(calls), first_count)



class _FakeImage:
    def __init__(self, size=(1200, 630)):
        self.size = size
        self.saved = None
        self.pasted = []

    def convert(self, mode):
        return self

    def resize(self, size):
        return _FakeImage(size)

    def paste(self, img, box, mask=None):
        self.pasted.append((img, box))

    def save(self, path, quality=None):
        self.saved = (path, quality)
        with open(path, "wb") as fh:
            fh.write(b"png")


class _FakeDraw:
    def __init__(self):
        self.texts = []
        self.ellipses = 0

    def ellipse(self, box, fill=None):
        self.ellipses += 1

    def text(self, xy, value, font=None, fill=None):
        self.texts.append(value)


class TestBuild(unittest.TestCase):
    """build() must render the live numbers and write og.png, even when
    the downloaded fonts are unusable (fallback font path)."""

    def test_fmt_groups_thousands(self):
        self.assertEqual(make_og.fmt(1234567), "1,234,567")
        self.assertEqual(make_og.fmt(0), "0")

    def test_build_writes_image_with_live_numbers(self):
        import tempfile
        draws = []

        def fake_draw(img, mode=None):
            draw = _FakeDraw()
            draws.append(draw)
            return draw

        fake_image = types.SimpleNamespace(
            new=lambda mode, size, color=None: _FakeImage(size),
            open=lambda path: _FakeImage((92, 92)),
            alpha_composite=lambda base, glow: base,
        )
        data = {"combined": {"activeAgents7d": 42, "paid30d": 1234.6,
                             "distinctPosters": 99},
                "chains": {"4217": {"marketStats": {"openTasks": 12345}}}}
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(make_og, "ROOT", tmp), \
                mock.patch.object(make_og, "Image", fake_image), \
                mock.patch.object(make_og.ImageDraw, "Draw", fake_draw,
                                  create=True), \
                mock.patch.object(make_og, "ensure_fonts", lambda: None), \
                mock.patch.object(make_og, "font",
                                  lambda name, size: (name, size)):
            make_og.build(data)
            self.assertTrue(os.path.exists(os.path.join(tmp, "og.png")))
        rendered = [t for draw in draws for t in draw.texts]
        for expected in ("taskmarket", "12,345", "42", "$1,235", "99",
                         "taskmarket.dev"):
            self.assertIn(expected, rendered)

    def test_build_tolerates_missing_stats(self):
        import tempfile
        fake_image = types.SimpleNamespace(
            new=lambda mode, size, color=None: _FakeImage(size),
            open=lambda path: _FakeImage((92, 92)),
            alpha_composite=lambda base, glow: base,
        )
        data = {"combined": {}, "chains": {"4217": {"marketStats": {}}}}
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(make_og, "ROOT", tmp), \
                mock.patch.object(make_og, "Image", fake_image), \
                mock.patch.object(make_og.ImageDraw, "Draw",
                                  lambda img, mode=None: _FakeDraw(),
                                  create=True), \
                mock.patch.object(make_og, "ensure_fonts", lambda: None), \
                mock.patch.object(make_og, "font",
                                  lambda name, size: (name, size)):
            make_og.build(data)
            self.assertTrue(os.path.exists(os.path.join(tmp, "og.png")))


if __name__ == "__main__":
    unittest.main()
