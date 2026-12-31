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


if __name__ == "__main__":
    unittest.main()
