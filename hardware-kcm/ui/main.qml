// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as QQC
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    id: root
    implicitWidth: 760
    implicitHeight: 660
    leftPadding: Kirigami.Units.largeSpacing * 2
    rightPadding: Kirigami.Units.largeSpacing * 2
    function tr(text) { return i18nd("kcm_tuxos_hardwaredrivers", text) }
    readonly property var sections: [
        { key:"printers", title:tr("Printers & Scanners"), icon:"printer" },
        { key:"graphics", title:tr("Graphics"), icon:"video-display" },
        { key:"network", title:tr("Network & Bluetooth"), icon:"network-wireless" },
        { key:"virtual", title:tr("Virtual Machines"), icon:"computer" }
    ]
    readonly property var observedCategories: kcm.inventory.categories || ({})
    function rows(key) { return root.observedCategories[key] || [] }
    function label(device) {
        if (device.status === "configured") return tr("Configured printer queue")
        if (device.status === "bound") return tr("Driver active")
        return tr("Detected — no driver reported")
    }
    Component.onCompleted: kcm.refresh()
    ColumnLayout {
        width: parent.width
        spacing: Kirigami.Units.largeSpacing
        RowLayout {
            Layout.fillWidth: true
            Kirigami.Heading {
                level: 1
                text: root.tr("Hardware Drivers")
                Layout.fillWidth: true
            }
            QQC.Button {
                text: root.tr("Refresh")
                icon.name: "view-refresh"
                enabled: !kcm.busy
                onClicked: kcm.refresh()
            }
        }
        QQC.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: root.tr("Your system uses its integrated drivers first. Review detected hardware and available driver information.")
        }
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: true
            type: Kirigami.MessageType.Information
            text: kcm.inventory.live === true
                  ? root.tr("Live session: information only. Driver installation is not available.")
                  : root.tr("Preview: information only. Additional drivers are not yet enabled.")
        }
        QQC.BusyIndicator {
            visible: kcm.busy
            running: kcm.busy
            Layout.alignment: Qt.AlignHCenter
        }
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: kcm.failed
            type: Kirigami.MessageType.Error
            text: root.tr("Hardware information could not be read. Try Refresh.")
        }
        Repeater {
            model: root.sections
            delegate: ColumnLayout {
                required property var modelData
                Layout.fillWidth: true
                RowLayout {
                    Layout.fillWidth: true
                    Kirigami.Icon {
                        source: modelData.icon
                        Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                        Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                    }
                    Kirigami.Heading {
                        level: 2
                        text: modelData.title
                        Layout.fillWidth: true
                    }
                    QQC.Button {
                        visible: modelData.key === "printers"
                        text: root.tr("Printer Settings")
                        icon.name: "configure"
                        onClicked: kcm.openPrinters()
                    }
                }
                QQC.Label {
                    visible: root.rows(modelData.key).length === 0 && !kcm.busy && !kcm.failed
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: modelData.key === "printers" && kcm.inventory.printer_scan_ok === false
                        ? root.tr("Printer queues could not be queried. Open Printer Settings.")
                        : root.tr("No devices reported in this category.")
                    opacity: 0.80
                }
                Repeater {
                    model: root.rows(modelData.key)
                    delegate: QQC.Frame {
                        required property var modelData
                        Layout.fillWidth: true
                        contentItem: ColumnLayout {
                            spacing: Kirigami.Units.smallSpacing
                            QQC.Label {
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                textFormat: Text.PlainText
                                font.bold: true
                                text: modelData.name + (modelData.identifier ? " (" + modelData.identifier + ")" : "")
                            }
                            QQC.RadioButton {
                                visible: modelData.kind !== "queue"
                                checked: modelData.driver !== ""
                                enabled: false
                                text: modelData.driver ? modelData.driver + " — " + root.tr("Current driver") : root.tr("No active driver reported")
                            }
                            QQC.Label {
                                visible: modelData.kind === "queue"
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                text: root.label(modelData)
                            }
                            QQC.RadioButton {
                                visible: modelData.alternative !== ""
                                enabled: false
                                text: modelData.alternative === "nvidia" ? root.tr("Debian NVIDIA driver (DKMS)") : root.tr("Debian Broadcom driver (wl)")
                            }
                            QQC.Label {
                                visible: modelData.alternative !== ""
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                text: root.tr("Not yet available: compatibility and Secure Boot enrollment must first be verified.")
                            }
                        }
                    }
                }
                Kirigami.Separator { Layout.fillWidth: true }
            }
        }
    }
}
