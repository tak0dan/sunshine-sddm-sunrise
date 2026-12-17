#!/usr/bin/env python3
"""Static checks of the theme (standard library only)."""
import configparser, pathlib, re, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
THEME = ROOT / "theme"


def conf(name):
    c = configparser.ConfigParser(interpolation=None)
    c.optionxform = str
    c.read(THEME / name)
    return c


def contrast(a, b):
    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class Theme(unittest.TestCase):
    def test_metadata(self):
        m = conf("metadata.desktop")["SddmGreeterTheme"]
        self.assertEqual((m["Theme-Id"], m["QtVersion"], m["MainScript"], m["ConfigFile"]),
                         ("sunshine-sunrise", "6", "Main.qml", "theme.conf"))

    def test_standalone(self):
        for f in THEME.rglob("*"):
            self.assertFalse(f.is_symlink(), f)
            if f.suffix == ".qml":
                self.assertNotIn("themes/breeze", f.read_text(), f)
        for name in re.findall(r'resolvedUrl\("([^"]+)"\)', "".join(f.read_text() for f in THEME.glob("*.qml"))):
            self.assertTrue((THEME / name).is_file(), name)

    def test_every_file_keeps_a_licence_notice(self):
        for f in THEME.glob("*.qml"):
            head = f.read_text()[:800]
            self.assertIn("SPDX-License-Identifier:", head, f)
            self.assertIn("SPDX-FileCopyrightText:", head, f)
        self.assertIn("David Edmundson", (THEME / "Main.qml").read_text())
        self.assertIn("Martin Gräßlin", (THEME / "QtKeyboardPanel.qml").read_text())

    def test_every_config_key_used_exists(self):
        keys = set(conf("theme.conf")["General"])
        used = set(re.findall(r"\bconfig\.(\w+)", "".join(f.read_text() for f in THEME.glob("*.qml"))))
        self.assertLessEqual(used, keys)

    def test_contrast(self):
        c = conf("theme.conf")["General"]
        for fg, bg, least in (("textColor", "color", 7), ("mutedColor", "color", 4.5), ("borderColor", "color", 3),
                              ("accentColor", "color", 3), ("onAccentColor", "accentColor", 4.5)):
            self.assertGreaterEqual(contrast(c[fg], c[bg]), least - 0.05, (fg, bg))


if __name__ == "__main__":
    unittest.main()


class HibernateHidden(unittest.TestCase):
    def test_the_hibernate_button_is_hidden_when_the_system_cannot_hibernate(self):
        import pathlib, re
        qml = (pathlib.Path(__file__).resolve().parent.parent / "theme/LoginForm.qml").read_text()
        block = qml[qml.index('icon.name: "system-hibernate"'):qml.index('icon.name: "system-suspend"')]
        self.assertRegex(block, r"visible: .*sddm\.canHibernate")
