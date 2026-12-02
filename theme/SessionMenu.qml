/*
    SPDX-FileCopyrightText: 2016 David Edmundson <davidedmundson@kde.org>
    SPDX-FileCopyrightText: 2022 Aleix Pol Gonzalez <aleixpol@kde.org>
    SPDX-FileCopyrightText: 2026 SunshineOS

    SPDX-License-Identifier: LGPL-2.0-or-later
*/

import QtQuick

import org.kde.plasma.components as PlasmaComponents
import org.kde.kirigami as Kirigami

// Desktop session chooser.
PlasmaComponents.ToolButton {
    id: button

    property int currentIndex: -1
    signal sessionChanged()

    text: i18ndc("plasma-desktop-sddm-theme", "@action:button opens sessions menu %1 is current", "Desktop Session: %1", entries.objectAt(currentIndex)?.text ?? "")
    visible: menu.count > 1

    // A remembered session that no longer exists must not be sent to SDDM.
    Component.onCompleted: currentIndex = sessionModel.lastIndex >= 0 && sessionModel.lastIndex < entries.count ? sessionModel.lastIndex : 0

    checkable: true
    checked: menu.opened
    onToggled: checked ? menu.popup(button, 0, 0) : menu.dismiss()

    PlasmaComponents.Menu {
        id: menu
        Kirigami.Theme.colorSet: Kirigami.Theme.Window
        Kirigami.Theme.inherit: false

        Instantiator {
            id: entries
            model: sessionModel
            onObjectAdded: (index, object) => menu.insertItem(index, object)
            onObjectRemoved: (index, object) => menu.removeItem(object)
            delegate: PlasmaComponents.MenuItem {
                text: model.name
                onTriggered: {
                    button.currentIndex = model.index
                    button.sessionChanged()
                }
            }
        }
    }
}
