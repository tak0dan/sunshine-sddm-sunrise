/*
    SPDX-FileCopyrightText: 2016 Boudhayan Gupta <bgupta@kde.org>
    SPDX-FileCopyrightText: 2026 SunshineOS

    SPDX-License-Identifier: LGPL-2.0-or-later
*/

import QtQuick

// One screen's backdrop: the colour is always painted, so a missing or broken image never leaves a blank screen.
Rectangle {
    id: wallpaper

    property bool showImage: true
    property url image

    Image {
        anchors.fill: parent
        visible: wallpaper.showImage
        source: wallpaper.showImage ? wallpaper.image : ""
        sourceSize: Qt.size(wallpaper.width, wallpaper.height)
        fillMode: Image.PreserveAspectCrop
        smooth: true
    }
}
