// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as QQC
import QtQuick.Layouts
import QtQuick.Dialogs
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    id: root
    implicitWidth: 760
    implicitHeight: 560
    property int selected: 0
    readonly property bool currentAdmin: kcm.users.some(function(u) { return u.own && u.administrator })
    readonly property var account: kcm.users.length && selected < kcm.users.length ? kcm.users[selected] : null
    function tr(message) { return i18nd("kcm_tuxos_users", message) }
    function errorText(code) {
        switch (code) {
        case "mixedStorage": return tr("This storage configuration is not safe for adding another account. Please keep your existing data and contact support.")
        case "space": return tr("There is not enough storage to safely create another encrypted account.")
        case "quality": return tr("Choose a stronger password.")
        case "password": return tr("The current password is incorrect.")
        case "denied": return tr("Authorization was denied.")
        case "active": return tr("Sign out of this account before removing it.")
        case "image": return tr("Choose a supported image.")
        case "avatarSync": return tr("Picture saved, but the login screen could not be updated.")
        case "invalid": return tr("Check the entered information.")
        case "connection": return tr("The user management service is unavailable.")
        default: return tr("The operation could not be completed.")
        }
    }
    component PasswordInput: RowLayout {
        id: control
        property alias text: field.text
        property alias placeholderText: field.placeholderText
        property bool revealed: false
        function clear() { field.clear(); revealed = false }
        QQC.TextField {
            id: field
            Layout.fillWidth: true
            echoMode: control.revealed ? TextInput.Normal : TextInput.Password
            inputMethodHints: Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
            onActiveFocusChanged: if (!activeFocus && !eye.activeFocus) control.revealed = false
        }
        QQC.ToolButton {
            id: eye
            icon.name: control.revealed ? "password-show-off" : "password-show-on"
            Accessible.name: control.revealed ? root.tr("Hide password") : root.tr("Show password")
            QQC.ToolTip.visible: hovered
            QQC.ToolTip.text: Accessible.name
            onActiveFocusChanged: if (!activeFocus && !field.activeFocus) control.revealed = false
            onClicked: control.revealed = !control.revealed
        }
    }
    component UserAvatar: Item {
        property url source
        implicitWidth: Kirigami.Units.gridUnit * 4
        implicitHeight: implicitWidth
        Kirigami.Icon {
            anchors.fill: parent
            source: "user-identity"
            visible: picture.status !== Image.Ready
        }
        Image {
            id: picture
            anchors.fill: parent
            source: parent.source
            fillMode: Image.PreserveAspectFit
            sourceSize.width: 128
            sourceSize.height: 128
        }
    }
    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: kcm.error !== ""
            type: Kirigami.MessageType.Error
            text: root.errorText(kcm.error)
        }
        RowLayout {
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            QQC.Button {
                text: root.tr("Add user")
                icon.name: "list-add"
                enabled: !kcm.busy
                onClicked: createDialog.open()
            }
            QQC.ToolButton {
                icon.name: "view-refresh"
                Accessible.name: root.tr("Refresh")
                enabled: !kcm.busy
                onClicked: kcm.refresh()
            }
        }
        QQC.BusyIndicator { running: kcm.busy; visible: running; Layout.alignment: Qt.AlignHCenter }
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Kirigami.Units.largeSpacing
            QQC.ScrollView {
                Layout.preferredWidth: Math.min(230, root.width * 0.38)
                Layout.fillHeight: true
                ListView {
                    id: accountList
                    Accessible.name: root.tr("Users")
                    model: kcm.users
                    currentIndex: root.selected
                    clip: true
                    delegate: QQC.ItemDelegate {
                        required property int index
                        required property var modelData
                        width: accountList.width
                        highlighted: index === root.selected
                        onClicked: root.selected = index
                        contentItem: RowLayout {
                            UserAvatar { source: modelData.avatar; Layout.preferredWidth: 42; Layout.preferredHeight: 42 }
                            ColumnLayout {
                                Layout.fillWidth: true
                                QQC.Label { text: modelData.realName || modelData.name; Layout.fillWidth: true; elide: Text.ElideRight }
                                QQC.Label { text: modelData.name; Layout.fillWidth: true; opacity: 0.7; elide: Text.ElideRight }
                            }
                        }
                    }
                }
            }
            Kirigami.Separator { Layout.fillHeight: true }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: !!root.account
                GridLayout {
                    id: accountDetails
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    columns: 2
                    columnSpacing: Kirigami.Units.largeSpacing
                    rowSpacing: Kirigami.Units.smallSpacing
                    readonly property real actionWidth: Math.max(pictureButton.implicitWidth,
                                                                 passwordButton.implicitWidth,
                                                                 removeButton.implicitWidth)

                    UserAvatar {
                        source: root.account ? root.account.avatar : ""
                        Layout.rowSpan: 2
                        Layout.alignment: Qt.AlignLeft | Qt.AlignTop
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: Kirigami.Units.smallSpacing
                        Kirigami.Heading {
                            level: 2
                            Layout.fillWidth: true
                            text: root.account ? root.account.realName || root.account.name : ""
                            wrapMode: Text.Wrap
                            textFormat: Text.PlainText
                        }
                        QQC.Label {
                            Layout.fillWidth: true
                            text: root.account ? root.account.name : ""
                            opacity: 0.75
                            elide: Text.ElideRight
                        }
                    }
                    QQC.Button {
                        id: pictureButton
                        Layout.preferredWidth: accountDetails.actionWidth
                        Layout.alignment: Qt.AlignLeft
                        text: root.tr("Change picture")
                        icon.name: "document-edit"
                        enabled: !kcm.busy && !!root.account && root.account.own
                        onClicked: pictureDialog.open()
                    }
                    Kirigami.Separator {
                        Layout.columnSpan: 2
                        Layout.fillWidth: true
                        Layout.topMargin: Kirigami.Units.smallSpacing
                        Layout.bottomMargin: Kirigami.Units.smallSpacing
                    }
                    QQC.Label {
                        text: root.tr("Account type")
                        Layout.alignment: Qt.AlignLeft | Qt.AlignVCenter
                    }
                    QQC.Label {
                        text: root.account && root.account.administrator ? root.tr("Administrator") : root.tr("Standard user")
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                    }
                    QQC.Label {
                        text: root.tr("Password")
                        Layout.alignment: Qt.AlignLeft | Qt.AlignVCenter
                    }
                    QQC.Button {
                        id: passwordButton
                        Layout.preferredWidth: accountDetails.actionWidth
                        Layout.alignment: Qt.AlignLeft
                        text: root.tr("Change password")
                        icon.name: "dialog-password"
                        enabled: !kcm.busy && !!root.account
                        onClicked: { passwordDialog.targetName=root.account.name; passwordDialog.open() }
                    }
                    Item {}
                    QQC.Button {
                        id: removeButton
                        Layout.preferredWidth: accountDetails.actionWidth
                        Layout.alignment: Qt.AlignLeft
                        text: root.tr("Remove user")
                        icon.name: "edit-delete"
                        enabled: !kcm.busy && !!root.account && root.currentAdmin && !root.account.own && root.account.inactive
                        onClicked: { deleteDialog.targetName=root.account.name; deleteDialog.open() }
                    }
                }
                Item { Layout.fillHeight: true }
            }
        }
    }
    QQC.Dialog {
        id: createDialog
        title: root.tr("Add user")
        modal: true
        width: Math.min(root.width - 24, 480)
        anchors.centerIn: parent
        standardButtons: QQC.Dialog.Ok | QQC.Dialog.Cancel
        onOpened: { realName.clear(); username.clear(); newPassword.clear(); repeatPassword.clear(); type.currentIndex=0 }
        onClosed: { newPassword.clear(); repeatPassword.clear() }
        onAccepted: kcm.add(username.text,realName.text,newPassword.text,type.currentIndex===1)
        Component.onCompleted: standardButton(QQC.Dialog.Ok).enabled = Qt.binding(function() {
            return kcm.storageMode !== "blocked" && /^[a-z][a-z0-9_-]{0,30}$/.test(username.text) && realName.text.trim() !== "" &&
                    newPassword.text.length >= 8 && newPassword.text === repeatPassword.text
        })
        contentItem: Kirigami.FormLayout {
            QQC.TextField { id: realName; Layout.fillWidth: true; Kirigami.FormData.label: root.tr("Full name"); maximumLength: 80 }
            QQC.TextField { id: username; Layout.fillWidth: true; Kirigami.FormData.label: root.tr("Username"); maximumLength: 31 }
            QQC.ComboBox { id: type; Layout.fillWidth: true; Kirigami.FormData.label: root.tr("Account type"); model: [root.tr("Standard user"),root.tr("Administrator")] }
            PasswordInput { id: newPassword; Layout.fillWidth: true; Kirigami.FormData.label: root.tr("Password") }
            PasswordInput { id: repeatPassword; Layout.fillWidth: true; Kirigami.FormData.label: root.tr("Repeat password") }
            QQC.Label { Layout.fillWidth: true; wrapMode: Text.Wrap; text: root.tr("New home folders are encrypted with LUKS2.") }
            QQC.Label {
                Layout.fillWidth: true
                visible: kcm.storageMode !== "dynamic"
                wrapMode: Text.Wrap
                text: kcm.storageMode === "legacy"
                    ? root.tr("To protect older encrypted homes, this new account will have a fixed storage size.")
                    : root.tr("This storage configuration is not safe for adding another account. Please keep your existing data and contact support.")
            }
        }
    }
    QQC.Dialog {
        id: passwordDialog
        property string targetName
        title: root.tr("Change password")
        modal: true
        width: Math.min(root.width - 24, 480)
        anchors.centerIn: parent
        standardButtons: QQC.Dialog.Ok | QQC.Dialog.Cancel
        onOpened: { oldPassword.clear(); changedPassword.clear(); confirmation.clear() }
        onClosed: { oldPassword.clear(); changedPassword.clear(); confirmation.clear() }
        onAccepted: kcm.password(targetName,oldPassword.text,changedPassword.text)
        Component.onCompleted: standardButton(QQC.Dialog.Ok).enabled = Qt.binding(function() {
            return oldPassword.text.length > 0 && changedPassword.text.length >= 8 && changedPassword.text === confirmation.text
        })
        contentItem: Kirigami.FormLayout {
            PasswordInput { id: oldPassword; Kirigami.FormData.label: root.tr("Current password") }
            PasswordInput { id: changedPassword; Kirigami.FormData.label: root.tr("New password") }
            PasswordInput { id: confirmation; Kirigami.FormData.label: root.tr("Repeat password") }
        }
    }
    QQC.Dialog {
        id: deleteDialog
        property string targetName
        title: root.tr("Remove user")
        modal: true
        anchors.centerIn: parent
        width: Math.min(root.width - 24, 460)
        standardButtons: QQC.Dialog.Yes | QQC.Dialog.Cancel
        onAccepted: kcm.erase(targetName)
        contentItem: QQC.Label {
            text: root.tr("Permanently delete this user and all personal data?") + "\n\n" + deleteDialog.targetName
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
        }
    }
    FileDialog {
        id: fileDialog
        nameFilters: [root.tr("Images") + " (*.png *.jpg *.jpeg *.webp)"]
        onAccepted: pictureDialog.choice = selectedFile
    }
    QQC.Dialog {
        id: pictureDialog
        property url choice
        property string targetName
        title: root.tr("Change picture")
        modal: true
        width: Math.min(root.width - 24, 500)
        anchors.centerIn: parent
        standardButtons: QQC.Dialog.Ok | QQC.Dialog.Cancel
        onOpened: { targetName=root.account.name; choice=""; avatarPassword.clear() }
        onClosed: avatarPassword.clear()
        onAccepted: kcm.avatar(targetName,choice,avatarPassword.text)
        Component.onCompleted: standardButton(QQC.Dialog.Ok).enabled = Qt.binding(function() {
            return choice.toString() !== "" && avatarPassword.text.length > 0
        })
        contentItem: ColumnLayout {
            UserAvatar { source: pictureDialog.choice; Layout.alignment: Qt.AlignHCenter }
            QQC.Label { text: root.tr("Choose a Plasma picture"); visible: kcm.avatars.length > 0 }
            QQC.ScrollView {
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(180, Math.ceil(kcm.avatars.length / 5)*60)
                visible: kcm.avatars.length > 0
                GridView {
                    id: avatarGrid
                    cellWidth: 60; cellHeight: 60
                    model: kcm.avatars
                    clip: true
                    delegate: QQC.ItemDelegate {
                        required property var modelData
                        width: 60; height: 60
                        highlighted: pictureDialog.choice.toString() === modelData.toString()
                        contentItem: UserAvatar { source: modelData }
                        onClicked: pictureDialog.choice = modelData
                    }
                }
            }
            QQC.Button { text: root.tr("Choose image file"); icon.name: "document-open"; onClicked: fileDialog.open() }
            Kirigami.FormLayout {
                Layout.fillWidth: true
                PasswordInput { id: avatarPassword; Kirigami.FormData.label: root.tr("Current password") }
            }
        }
    }
}
