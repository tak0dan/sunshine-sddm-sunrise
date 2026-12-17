/*
    SPDX-FileCopyrightText: 2016 David Edmundson <davidedmundson@kde.org>
    SPDX-FileCopyrightText: 2026 SunshineOS

    SPDX-License-Identifier: LGPL-2.0-or-later

    SPDX-FileCopyrightText: 2014 David Edmundson <davidedmundson@kde.org>

    Derived from Login.qml and Main.qml of the Breeze SDDM theme (plasma-desktop) and, for the user delegate, from
    UserList.qml of org.kde.breeze.components (plasma-workspace).
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

import org.kde.breeze.components
import org.kde.plasma.components as PlasmaComponents3
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kirigami as Kirigami

// User selection, credentials and the power actions. Used twice: as the first page, and (otherUser) as the typed-name page.
SessionManagementScreen {
    id: form

    property bool otherUser: false
    property bool showUsernamePrompt: !showUserList
    property string lastUserName
    property bool uiVisible: false
    property bool keyboardShown: false
    property bool busy: false

    readonly property Item mainPasswordBox: passwordBox
    // Lowest point that has to stay above the on-screen keyboard.
    property int visibleBoundary: mapFromItem(loginButton, 0, 0).y
    onHeightChanged: visibleBoundary = mapFromItem(loginButton, 0, 0).y + loginButton.height + Kirigami.Units.smallSpacing

    signal loginRequest(string username, string password)
    signal otherUserRequested()
    signal userListRequested()

    userList.opacity: busy ? 0.75 : 1
    // The shared list's delegate, plus break points: a long unbroken name would otherwise run over its neighbours.
    userList.delegate: UserDelegate {
        required property int index
        required property string icon
        required property var model
        readonly property string fullName: model.realName || model.name

        width: ListView.view.userItemWidth
        height: ListView.view.userItemHeight
        name: ListView.view.count > 1 ? fullName.replace(/(\S{10})(?=\S)/g, "$1\u200B") : fullName
        userName: model.name
        avatarPath: icon || ""
        iconSource: "user-identity"
        needsPassword: model.needsPassword ?? true
        fontSize: ListView.view.fontSize
        constrainText: ListView.view.count > 1
        isCurrent: ListView.isCurrentItem
        Accessible.name: fullName
        onClicked: {
            const view = ListView.view
            view.currentIndex = index
            view.userSelected()
        }
    }
    actionItemsVisible: !keyboardShown

    onShowUsernamePromptChanged: {
        if (!showUsernamePrompt) {
            lastUserName = ""
        }
    }

    // Also emitted by Escape, so it must not log in.
    onUserSelected: {
        passwordBox.clear()
        focusFirstControl()
    }

    // Controls are not visible yet while the page is being activated.
    StackView.onActivating: Qt.callLater(focusFirstControl)

    function focusFirstControl() {
        const next = userNameInput.visible ? userNameInput : (passwordBox.visible ? passwordBox : loginButton)
        // TabFocusReason, so that the login button gets the visual highlight.
        next.forceActiveFocus(Qt.TabFocusReason)
    }

    function startLogin() {
        const username = showUsernamePrompt ? userNameInput.text : userList.selectedUser
        // Moving focus off the text field works around https://bugreports.qt.io/browse/QTBUG-55460
        loginButton.forceActiveFocus()
        loginRequest(username, passwordBox.text)
    }

    function rejectLogin() {
        // Focus first: gaining focus can drop an earlier selection.
        passwordBox.forceActiveFocus()
        passwordBox.selectAll()
    }

    PlasmaComponents3.TextField {
        id: userNameInput
        Layout.fillWidth: true
        font.pointSize: form.fontSize + 1
        color: config.textColor
        placeholderTextColor: config.mutedColor
        // design-math space[-2] = 8; set explicitly because these backgrounds carry no Plasma margins.
        topPadding: 8
        bottomPadding: 8
        leftPadding: 8
        rightPadding: 8
        background: FieldBackground { control: userNameInput }
        text: form.lastUserName
        visible: form.showUsernamePrompt
        focus: form.showUsernamePrompt && !form.lastUserName
        placeholderText: i18ndc("plasma-desktop-sddm-theme", "@info:placeholder in textfield", "Username")
        onAccepted: {
            if (form.uiVisible) {
                passwordBox.forceActiveFocus()
            }
        }
    }

    RowLayout {
        Layout.fillWidth: true

        PlasmaExtras.PasswordField {
            id: passwordBox
            Layout.fillWidth: true
            font.pointSize: form.fontSize + 1
            color: config.textColor
            placeholderTextColor: config.mutedColor
            selectionColor: config.accentColor
            selectedTextColor: config.onAccentColor
            // design-math space[-2] = 8; set explicitly because these backgrounds carry no Plasma margins.
            topPadding: 8
            bottomPadding: 8
            leftPadding: 8
            rightPadding: 8
            background: FieldBackground { control: passwordBox }
            placeholderText: i18ndc("plasma-desktop-sddm-theme", "@info:placeholder in textfield", "Password")
            focus: !form.showUsernamePrompt || form.lastUserName
            visible: form.showUsernamePrompt || (form.userList.currentItem?.needsPassword ?? true)
            // SDDM does not load the icon set the reveal action needs.
            rightActions: []

            onAccepted: {
                if (form.uiVisible) {
                    form.startLogin()
                }
            }

            Keys.onEscapePressed: form.StackView.view.currentItem.forceActiveFocus()

            // Left/Right in an empty field switch users; Keys.onLeftPressed would never reach the field.
            Keys.onPressed: event => {
                if (event.key === Qt.Key_Left && !text) {
                    form.userList.decrementCurrentIndex()
                    event.accepted = true
                }
                if (event.key === Qt.Key_Right && !text) {
                    form.userList.incrementCurrentIndex()
                    event.accepted = true
                }
            }
        }

        PlasmaComponents3.Button {
            id: loginButton
            Accessible.name: i18ndc("plasma-desktop-sddm-theme", "@action:button Accessible name", "Log in")
            Layout.preferredHeight: passwordBox.implicitHeight
            Layout.preferredWidth: text.length === 0 ? loginButton.Layout.preferredHeight : -1
            text: passwordBox.visible ? "" : i18nc("@action:button", "Log In")
            topPadding: 8
            bottomPadding: 8
            leftPadding: 8
            rightPadding: 8
            background: FieldBackground {
                control: loginButton
                fill: config.accentColor
                border.color: loginButton.activeFocus ? config.textColor : config.accentColor
            }
            contentItem: Item {
                implicitWidth: Math.max(label.visible ? label.implicitWidth : 0, arrow.visible ? arrow.width : 0)
                implicitHeight: arrow.height
                Kirigami.Icon {
                    id: arrow
                    anchors.centerIn: parent
                    width: Kirigami.Units.iconSizes.small
                    height: width
                    visible: !label.visible
                    source: form.LayoutMirroring.enabled ? "go-previous" : "go-next"
                    isMask: true
                    color: config.onAccentColor
                }
                PlasmaComponents3.Label {
                    id: label
                    anchors.centerIn: parent
                    visible: loginButton.text.length > 0
                    text: loginButton.text
                    color: config.onAccentColor
                }
            }
            onClicked: form.startLogin()
            Keys.onEnterPressed: clicked()
            Keys.onReturnPressed: clicked()
        }
    }

    actionItems: [
        ActionButton {
            icon.name: "system-hibernate"
            text: i18ndc("plasma-desktop-sddm-theme", "Suspend to disk", "Hibernate")
            onClicked: sddm.hibernate()
            enabled: sddm.canHibernate
            visible: !form.otherUser && sddm.canHibernate   // not offered at all where it cannot work (research/300 B10)
        },
        ActionButton {
            icon.name: "system-suspend"
            text: i18ndc("plasma-desktop-sddm-theme", "@action:button Suspend to RAM", "Sleep")
            onClicked: sddm.suspend()
            enabled: sddm.canSuspend
        },
        ActionButton {
            icon.name: "system-reboot"
            text: i18ndc("plasma-desktop-sddm-theme", "@action:button", "Restart")
            onClicked: sddm.reboot()
            enabled: sddm.canReboot
        },
        ActionButton {
            icon.name: "system-shutdown"
            text: i18ndc("plasma-desktop-sddm-theme", "@action:button", "Shut Down")
            onClicked: sddm.powerOff()
            enabled: sddm.canPowerOff
        },
        ActionButton {
            icon.name: "system-user-prompt"
            text: i18ndc("plasma-desktop-sddm-theme", "@action:button For switching to a username and password prompt", "Other…")
            onClicked: form.otherUserRequested()
            visible: !form.otherUser && !form.showUsernamePrompt
        },
        ActionButton {
            icon.name: "system-user-list"
            text: i18ndc("plasma-desktop-sddm-theme", "@action:button", "List Users")
            onClicked: form.userListRequested()
            visible: form.otherUser
        }
    ]
}
