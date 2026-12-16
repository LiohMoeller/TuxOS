"""Check that the wallpaper and original icon integrate without touching the installer backend."""
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
WALLPAPER = "file:///usr/share/tuxos/wallpaper/tuxos-space.svg"

class DesktopBranding(TestCase):
    def test_vector_wallpaper_geometry(self):
        root = ET.parse(ROOT / "branding/wallpaper/tuxos-space.svg").getroot()
        self.assertEqual(root.get("viewBox"), "0 0 3840 2400")
        self.assertEqual(root.get("preserveAspectRatio"), "xMidYMid meet")
        self.assertEqual((root.get("width"), root.get("height")), ("3840", "2400"))

    def test_same_wallpaper_in_all_plasma_defaults(self):
        text = (ROOT / "config/desktop").read_text()
        self.assertEqual(text.count(WALLPAPER), 3)
        self.assertIn("branding/wallpaper/tuxos-space.svg", (ROOT / "scripts/configure").read_text())

    def test_original_monitor_icon_at_every_size(self):
        build = (ROOT / "scripts/configure").read_text()
        self.assertIn("branding/icons/${size}x${size}/tuxos.png", build)
        self.assertIn("Icon=tuxos", (ROOT / "installer/install.desktop").read_text())
        for size in (16,22,24,32,48,64,96,128,256,512,1024):
            self.assertTrue((ROOT / f"branding/icons/{size}x{size}/tuxos.png").is_file())
