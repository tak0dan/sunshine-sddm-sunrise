/*
    SPDX-FileCopyrightText: 2016 David Edmundson <davidedmundson@kde.org>
    SPDX-FileCopyrightText: 2026 Kristen McWilliam <kristen@kde.org>
    SPDX-FileCopyrightText: 2026 SunshineOS

    SPDX-License-Identifier: LGPL-2.0-or-later

    SunshineOS "Sunrise" login screen, derived from the Breeze SDDM theme (plasma-desktop).
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import QtQuick.Window
import Qt5Compat.GraphicalEffects

import org.kde.breeze.components
import org.kde.plasma.components as PlasmaComponents3
import org.kde.plasma.private.keyboardindicator as KeyboardIndicator
import org.kde.kirigami as Kirigami

Item {
    id: root

    width: 1600
    height: 900

    Kirigami.Theme.colorSet: Kirigami.Theme.Complementary
    Kirigami.Theme.inherit: false
    Kirigami.Theme.backgroundColor: config.color
    Kirigami.Theme.textColor: config.textColor
    Kirigami.Theme.highlightColor: config.accentColor
    Kirigami.Theme.highlightedTextColor: config.onAccentColor
    Kirigami.Theme.focusColor: config.accentColor
    Kirigami.Theme.hoverColor: config.accentColor

    LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
    LayoutMirroring.childrenInherit: true

    // Software rendering draws outlines instead of shadows: https://bugs.kde.org/show_bug.cgi?id=398317
    readonly property bool softwareRendering: GraphicsInfo.api === GraphicsInfo.Software
    readonly property bool showClock: config.showClock === "true"

    property string notificationMessage
    property bool busy: false

    function statusText() {
        const parts = []
        if (capsLock.locked) {
            parts.push(i18ndc("plasma-desktop-sddm-theme", "@info:status", "Caps Lock is on"))
        }
        if (notificationMessage) {
            parts.push(notificationMessage)
        }
        return parts.join(" • ")
    }

    function login(username, password) {
        notificationMessage = ""
        busy = true
        sddm.login(username, password, sessionMenu.currentIndex)
    }

    onNotificationMessageChanged: {
        if (notificationMessage) {
            notificationReset.restart()
        }
    }

    Timer {
        id: notificationReset
        interval: 3000
        onTriggered: root.notificationMessage = ""
    }

    KeyboardIndicator.KeyState {
        id: capsLock
        key: Qt.Key_CapsLock
    }

    Item {
        id: backdrop
        anchors.fill: parent
        Repeater {
            model: screenModel
            Wallpaper {
                x: geometry.x; y: geometry.y; width: geometry.width; height: geometry.height
                color: config.color
                showImage: config.type === "image"
                image: config.background
            }
        }
    }

    RejectPasswordAnimation {
        id: rejectAnimation
        target: mainStack
        // The shake disables the stack, and a disabled field loses its selection: select once it is over.
        onFinished: mainStack.currentItem.rejectLogin()
    }

    // Everything fades out after a minute of inactivity and returns on any input.
    MouseArea {
        id: screen
        anchors.fill: parent

        property bool uiVisible: true
        readonly property bool blockFade: mainStack.depth > 1 || loginForm.mainPasswordBox.text.length > 0 || onScreenKeyboard.keyboardVisible || config.type !== "image"

        hoverEnabled: true
        drag.filterChildren: true
        onPressed: uiVisible = true
        onPositionChanged: uiVisible = true
        onUiVisibleChanged: {
            if (blockFade) {
                fadeTimer.stop()
            } else if (uiVisible) {
                fadeTimer.restart()
            }
        }
        onBlockFadeChanged: {
            if (blockFade) {
                fadeTimer.stop()
                uiVisible = true
            } else {
                fadeTimer.restart()
            }
        }

        Keys.onPressed: event => {
            uiVisible = true
            event.accepted = false
        }

        Timer {
            id: fadeTimer
            running: true
            interval: 60000
            onTriggered: {
                if (!screen.blockFade) {
                    loginForm.mainPasswordBox.showPassword = false
                    screen.uiVisible = false
                }
            }
        }

        WallpaperFader {
            anchors.fill: parent
            visible: config.type === "image"
            state: screen.uiVisible ? "on" : "off"
            source: backdrop
            mainStack: mainStack
            footer: footer
            clock: clock
        }

        DropShadow {
            id: clockShadow
            anchors.fill: clock
            source: clock
            visible: !root.softwareRendering && root.showClock
            radius: 7
            verticalOffset: 0.8
            samples: 15
            spread: 0.2
            color: Qt.rgba(0, 0, 0, 0.7)
            opacity: screen.uiVisible ? 0 : 1
            Behavior on opacity {
                OpacityAnimator {
                    duration: Kirigami.Units.veryLongDuration * 2
                    easing.type: Easing.InOutQuad
                }
            }
        }

        Clock {
            id: clock
            property Item shadow: clockShadow
            visible: y > 0 && root.showClock
            anchors.horizontalCenter: parent.horizontalCenter
            y: (loginForm.userList.y + mainStack.y) / 2 - height / 2
        }

        // The ids mainStack, footer and clock are required: WallpaperFader (shared Plasma component) resolves them by name.
        QQC2.StackView {
            id: mainStack
            anchors {
                left: parent.left
                right: parent.right
            }
            height: root.height + Kirigami.Units.gridUnit * 3
            visible: opacity > 0
            enabled: !root.busy
            // While faded out, hover must reach the MouseArea above so that it can bring the UI back.
            hoverEnabled: screen.uiVisible ? undefined : false
            focus: true

            // The greeter window is activated only after it is shown, which QML cannot observe.
            Timer {
                running: true
                interval: 200
                onTriggered: mainStack.forceActiveFocus()
            }

            initialItem: LoginForm {
                id: loginForm
                userListModel: userModel
                userListCurrentIndex: userModel.lastIndex >= 0 ? userModel.lastIndex : 0
                lastUserName: userModel.lastUser
                showUserList: {
                    if (!userListModel.hasOwnProperty("count") || !userListModel.hasOwnProperty("disableAvatarsThreshold")) {
                        return false
                    }
                    if (userListModel.count === 0) {
                        return false
                    }
                    if (userListModel.hasOwnProperty("containsAllUsers") && !userListModel.containsAllUsers) {
                        return false
                    }
                    return userListModel.count <= userListModel.disableAvatarsThreshold
                }
                notificationMessage: root.statusText()
                uiVisible: screen.uiVisible
                keyboardShown: onScreenKeyboard.keyboardVisible
                busy: root.busy
                onLoginRequest: (username, password) => root.login(username, password)
                onOtherUserRequested: mainStack.push(otherUserPage)
            }

            Behavior on opacity {
                OpacityAnimator {
                    duration: Kirigami.Units.longDuration
                }
            }

            readonly property real zoom: 1.5

            component Zoom: Transition {
                id: zoomTransition
                property real fromScale: 1
                property real toScale: 1
                property real fromOpacity: 0
                ScaleAnimator {
                    from: zoomTransition.fromScale
                    to: zoomTransition.toScale
                    duration: Kirigami.Units.veryLongDuration
                    easing.type: Easing.OutCubic
                }
                OpacityAnimator {
                    from: zoomTransition.fromOpacity
                    to: 1 - zoomTransition.fromOpacity
                    duration: Kirigami.Units.veryLongDuration
                    easing.type: Easing.OutCubic
                }
            }

            pushEnter: Zoom { fromScale: 1 / mainStack.zoom }
            pushExit: Zoom { toScale: mainStack.zoom; fromOpacity: 1 }
            popEnter: Zoom { fromScale: mainStack.zoom }
            popExit: Zoom { toScale: 1 / mainStack.zoom; fromOpacity: 1 }
        }

        Component {
            id: otherUserPage
            LoginForm {
                otherUser: true
                showUsernamePrompt: true
                fontSize: Kirigami.Theme.defaultFont.pointSize + 2
                notificationMessage: root.statusText()
                uiVisible: screen.uiVisible
                keyboardShown: onScreenKeyboard.keyboardVisible
                busy: root.busy
                // A ListModel rather than a list of objects, because of QTBUG-75900.
                userListModel: ListModel {
                    ListElement {
                        name: ""
                        icon: ""
                    }
                    Component.onCompleted: {
                        // ListElement cannot hold bindings.
                        setProperty(0, "name", i18ndc("plasma-desktop-sddm-theme", "@info:usagetip", "Type in Username and Password"))
                        setProperty(0, "icon", Qt.resolvedUrl("faces/.face.icon"))
                    }
                }
                onLoginRequest: (username, password) => root.login(username, password)
                onUserListRequested: mainStack.pop()
            }
        }

        OnScreenKeyboard {
            id: onScreenKeyboard
            z: 1
            screenRoot: root
            mainStack: mainStack
            mainBlock: loginForm
            passwordField: loginForm.mainPasswordBox
        }

        // Containment masks stretch the buttons to the screen edges (Fitts's law).
        RowLayout {
            id: footer
            anchors {
                bottom: parent.bottom
                left: parent.left
                right: parent.right
                margins: Kirigami.Units.smallSpacing
            }
            spacing: Kirigami.Units.smallSpacing
            enabled: !root.busy

            Behavior on opacity {
                OpacityAnimator {
                    duration: Kirigami.Units.longDuration
                }
            }

            PlasmaComponents3.ToolButton {
                id: keyboardToggle
                text: i18ndc("plasma-desktop-sddm-theme", "Button to show/hide virtual keyboard", "Virtual Keyboard")
                icon.name: onScreenKeyboard.keyboardVisible ? "input-keyboard-virtual-on" : "input-keyboard-virtual-off"
                onClicked: onScreenKeyboard.toggle()
                visible: onScreenKeyboard.available
                Layout.fillHeight: true
                containmentMask: Item {
                    parent: keyboardToggle
                    anchors.fill: parent
                    anchors.leftMargin: -footer.anchors.margins
                    anchors.bottomMargin: -footer.anchors.margins
                }
            }

            LayoutMenu {
                id: layoutMenu
                // Keeps on-screen keyboard strokes going to the password field.
                onLayoutChanged: loginForm.mainPasswordBox.forceActiveFocus()
                Layout.fillHeight: true
                containmentMask: Item {
                    parent: layoutMenu
                    anchors.fill: parent
                    anchors.leftMargin: keyboardToggle.visible ? 0 : -footer.anchors.margins
                    anchors.bottomMargin: -footer.anchors.margins
                }
            }

            SessionMenu {
                id: sessionMenu
                onSessionChanged: loginForm.mainPasswordBox.forceActiveFocus()
                Layout.fillHeight: true
                containmentMask: Item {
                    parent: sessionMenu
                    anchors.fill: parent
                    anchors.leftMargin: keyboardToggle.visible || layoutMenu.visible ? 0 : -footer.anchors.margins
                    anchors.bottomMargin: -footer.anchors.margins
                }
            }

            Item {
                Layout.fillWidth: true
            }

            Battery {}

            Image {
                visible: config.showlogo === "shown" && status === Image.Ready
                source: config.logo
                Layout.preferredHeight: Kirigami.Units.iconSizes.medium
                Layout.preferredWidth: implicitHeight > 0 ? Layout.preferredHeight * implicitWidth / implicitHeight : 0
                sourceSize.height: Kirigami.Units.iconSizes.medium * Screen.devicePixelRatio
                fillMode: Image.PreserveAspectFit
                Accessible.ignored: true
            }
        }
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false
            root.notificationMessage = i18ndc("plasma-desktop-sddm-theme", "@info:status", "Login Failed")
            rejectAnimation.start()
        }
        function onLoginSucceeded() {
            // SDDM kills the greeter at some point after this; nothing guarantees that a transition finishes.
            mainStack.opacity = 0
            footer.opacity = 0
        }
    }
}
