/*
    SPDX-FileCopyrightText: 2026 SunshineOS

    SPDX-License-Identifier: GPL-3.0-or-later
*/

import QtQuick

// Surface of the text fields and the login button. Plasma's own SVG backgrounds follow the greeter account's colour
// scheme, which is normally unset (white), so the theme draws these itself. Radius and widths: design-math tokens(base 16),
// radius[-2] = 8, grid/2 = 2.
Rectangle {
    required property Item control
    property color fill: config.color

    implicitWidth: 8
    implicitHeight: 32
    radius: 8
    color: fill
    border.width: control.activeFocus ? 2 : 1
    border.color: control.activeFocus ? config.accentColor : config.borderColor
}
