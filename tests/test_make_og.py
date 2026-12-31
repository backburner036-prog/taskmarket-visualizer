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


if __name__ == "__main__":
    unittest.main()
