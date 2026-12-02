# sunshine-sddm-sunrise

The SunshineOS login screen: a standalone SDDM theme (`sunshine-sunrise`) derived from KDE Plasma's Breeze theme
(plasma-desktop 6.8.3). It keeps Breeze's user selection, password field, session and keyboard layout choosers, on-screen
keyboard, power actions and accessibility behaviour, and loads nothing from the Breeze theme directory; it uses the shared
`org.kde.breeze.components`, Plasma and Kirigami QML modules.

Differences from Breeze: SunshineOS colours and wallpaper, own text field and button backgrounds, a logo in the footer, an own
default avatar, a solid colour behind a missing wallpaper, a stale remembered session falls back to the first one, long unbroken names wrap, the typed-name page shows its avatar and
hint, and the
password is selected again after a failed login once the shake animation has finished.

## Configure

`theme.conf` (override in `theme.conf.user`): `background`, `type`, `color`, `textColor`, `accentColor`, `onAccentColor`,
`mutedColor`, `borderColor`, `showClock`, `showlogo`, `logo`, `needsFullUserModel`.

## Test

    python -I tests/test_theme.py                 # static checks
    python -I tests/behaviour.py                  # behaviour, fake SDDM objects, offscreen (PySide6)
    python -I tests/greeter.py OUTDIR [case ...]  # real greeter screenshots in a bubblewrap sandbox with Xvfb

`LOGO` and `WALLPAPER` name the images used for the screenshots. `screenshots/` holds one run: `behaviour-*` come from
the offscreen harness (white backdrop and square avatars are its software renderer), the others from the real greeter in
test mode, where the power buttons are disabled because no daemon answers. 4K is only covered by the offscreen harness.

## Known limits

More than seven users (SDDM's `DisableAvatarsThreshold`) give a user name prompt instead of the list, as in Breeze.
Menus follow the greeter account's Plasma colour scheme (light when unset).

## Licence

The package is distributed under GPL-3.0-or-later (`LICENSE`). Files derived from Breeze keep their copyright lines and
SPDX identifiers (LGPL-2.0-or-later; `QtKeyboardPanel.qml` GPL-2.0-or-later); both permit distribution under GPL-3.0-or-later.
`LoginForm.qml` derives from Breeze's `Login.qml`, which has no header upstream: it is treated as LGPL-2.0-or-later, the
licence of plasma-desktop, and credited to the theme's author, David Edmundson.
