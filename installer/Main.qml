import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import org.kde.kirigami as K

K.ApplicationWindow {
    id: win
    width: Math.min(1060, Screen.width)
    height: Math.min(680, Screen.height)
    minimumWidth: 640
    minimumHeight: 450
    property int lang: initialLanguage
    // Native names from Tuxphone mobile/{languages,keyboards}.json.
    readonly property var names: ({
        "de_DE": "Deutsch (Deutschland)",
        "de_CH": "Deutsch (Schweiz)",
        "de_AT": "Deutsch (Österreich)",
        "en_US": "English (US)",
        "en_GB": "English (UK)",
        "fr_FR": "Français (France)",
        "fr_CH": "Français (Suisse)",
        "it_IT": "Italiano (Italia)",
        "it_CH": "Italiano (Svizzera)",
        "es_ES": "Español",
        "nl_NL": "Nederlands",
        "pt_BR": "Português (Brasil)",
        "ja_JP": "日本語",
        "ch": "Deutsch (Schweiz)",
        "de": "Deutsch (Deutschland)",
        "at": "Deutsch (Österreich)",
        "us": "English (US)",
        "gb": "English (UK)",
        "fr": "Français (France)",
        "ch(fr)": "Français (Suisse)",
        "it": "Italiano (Italia)",
        "es": "Español",
        "nl": "Nederlands",
        "br": "Português (Brasil)",
        "jp": "日本語"
    })
    readonly property var defaults: [0,3,5,7,9,10,11,12]
    property int languageIndex: regions.indexOf(initialRegion) >= 0 ? regions.indexOf(initialRegion) : defaults[lang]
    property bool manualZone: false
    readonly property var zoneDefaults: ["Europe/Berlin","Europe/Zurich","Europe/Vienna",
        "America/New_York","Europe/London","Europe/Paris","Europe/Zurich","Europe/Rome",
        "Europe/Zurich","Europe/Madrid","Europe/Amsterdam","America/Sao_Paulo","Asia/Tokyo"]
    function zoneLabel(value) {
        if (value === "Europe/Zurich") return "Zürich · Europe"
        return value.replace(/_/g, " ").split("/").reverse().join(" · ")
    }
    property int pageNo: 0
    property var words: catalog[lang]
    property string heading: words[pageNo === 8 ? 86 : pageNo === 2 ? 13 : pageNo]
    readonly property bool welcomePhase: pageNo === 0 || pageNo === 1 || pageNo === 8
    readonly property var pages: welcomePhase ? [0,1,8] : [2,3,4,5,6,7]
    readonly property int activeStep: pages.indexOf(pageNo)
    property bool applyingLanguage: false
    property bool languageError: languageResumeFailed
    readonly property bool restartConfirmationVisible: restartConfirm.visible
    Component.onCompleted: {
        if (initialLayout !== "") manual=true
        if (resumePage !== 0) pageNo = resumePage
    }
    property var inventory: ({disks:[],layout:[],minimum:0})
    property bool manual: false
    property bool keyboardOK: true
    property int stageNo: 0
    property int wifiResult: -1
    readonly property bool protectedInputs: pass.echoMode===TextInput.Password && repeatPass.echoMode===TextInput.Password
    property string issue: ""
    property bool unmounting: false
    property int diskNotice: -1
    readonly property bool diskReady: !!chosen && chosen.available === true && !unmounting
    readonly property var problems: bridge ? bridge.accountErrors(request) : ({})
    readonly property var messages: ({user:63, reserved:64, name:65, host:66, long:67,
        required:73, distinct:74, short:76, control:77})
    readonly property bool validForm: !!bridge && bridge.valid(request)
    readonly property bool accountReady: diskReady && validForm && quality.value > 0
                                         && pass.text === repeatPass.text
    function fieldHint(field, reason) {
        if (!reason || (reason === "required" && !field.touched && !pass.text.length))
            return ""
        return words[messages[reason]]
    }
    function maskPasswords() {
        showPass.checked = false
        showRepeat.checked = false
    }
    onActiveChanged: if (!active) maskPasswords()
    property var chosen: drives.currentIndex < 0 ? null : inventory.disks[drives.currentIndex]
    readonly property string selectedDiskId: chosen ? chosen.id : ""
    property var request: ({user:user.text, name:full.text, host:host.text, password:pass.text,
        disk:selectedDiskId, zone:times[zone.currentIndex], layout:keys.currentText,
        region:regions[languageIndex], language:lang, erase:true, copyWifi:copyWifi.checked})
    title: "TuxOS · " + heading
    onClosing: event => {
        event.accepted = pageNo !== 6 || issue.length > 0
        if (event.accepted && !applyingLanguage) bridge.dismiss(regions[languageIndex],lang,keys.currentText,times[zone.currentIndex])
    }
    function selectLanguage(index) {
        selectVariant(defaults[index])
    }
    function selectVariant(index) {
        languageIndex=index
        lang=defaults.filter(start => start <= index).length - 1
        suggest(index)
        if (pageNo === 1 && !manual && !Qt.application.arguments.includes("--smoke")) keyboardOK=bridge.keyboard(keys.currentText)
        languageError=false
    }
    function suggest(index) {
        if (!manual) keys.currentIndex=keyboards.indexOf(mapping[index])
        const preferred=times.indexOf(zoneDefaults[index])
        if (!manualZone && preferred >= 0) zone.currentIndex=preferred
    }
    function selectLayout(index) {
        keys.currentIndex=index
        manual=true
        if (!Qt.application.arguments.includes("--smoke")) keyboardOK=bridge.keyboard(keys.currentText)
    }
    function scan() {
        diskNotice = -1
        const result = bridge.scan()
        for (const drive of result.disks) {
            drive.label = drive.baseLabel || drive.label
            if (!drive.available)
                drive.label += " · " + words[79]
            if (drive.transport === "USB")
                drive.label = words[59] + " · " + drive.path + " · " + drive.label
        }
        inventory = result
        drives.currentIndex = -1
    }
    function unmountSelected() {
        if (!chosen || !chosen.canUnmount || unmounting || pageNo !== 3) return
        unmounting = true
        diskNotice = -1
        bridge.unmount(selectedDiskId)
    }
    function applyWelcomePreferences() {
        languageError=false
        const outcome=bridge.applyPreferences(regions[languageIndex],lang,keys.currentText,times[zone.currentIndex])
        if (outcome === "keyboard") { keyboardOK=false; return }
        if (outcome === "error") { languageError=true; return }
        keyboardOK=true
        manual=true
        if (outcome === "restart") {
            applyingLanguage=true
            applyingDialog.open()
        } else pageNo=8
    }
    function chooseInstall() { if (pageNo === 8) pageNo=2 }
    function chooseTry() { win.close() }
    function back() {
        if (pageNo===8) pageNo=1
        else if (pageNo===1 || (pageNo>2 && pageNo<6)) pageNo--
    }
    function next() {
        if (pageNo === 1) {
            if (bridge.needsRelogin(regions[languageIndex],lang))
                restartConfirm.open()
            else applyWelcomePreferences()
            return
        }
        if (pageNo === 8) return
        if (pageNo === 2) scan()
        if (pageNo === 3 && !diskReady) return
        if ((pageNo === 4 || pageNo === 5) && !accountReady) return
        if (pageNo === 5) {
            pageNo = 6
            bridge.submit(request)
            pass.clear()
            repeatPass.clear()
        } else if (pageNo === 7) bridge.reboot()
        else pageNo++
    }
    function cancelLanguageRestart() { restartConfirm.close() }
    function confirmLanguageRestart() {
        if (!restartConfirmationVisible) return
        restartConfirm.close()
        applyWelcomePreferences()
    }
    C.Dialog {
        id: restartConfirm
        title: words[93]
        modal: true
        anchors.centerIn: parent
        width: Math.min(win.width-48, 420)
        contentItem: ColumnLayout {
            Note { text: words[91]; Layout.fillWidth: true }
            RowLayout {
                Layout.alignment: Qt.AlignRight
                C.Button { text: words[23]; onClicked: cancelLanguageRestart() }
                C.Button { text: words[93]; highlighted: true; onClicked: confirmLanguageRestart() }
            }
        }
    }
    C.Dialog {
        id: applyingDialog
        modal: true
        closePolicy: C.Popup.NoAutoClose
        anchors.centerIn: parent
        width: Math.min(win.width-48, 370)
        contentItem: ColumnLayout {
            spacing: K.Units.largeSpacing
            K.Icon { source: "tuxos"; Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 64; Layout.preferredHeight: 64 }
            K.Heading { text: words[90]; level: 3; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap }
            C.BusyIndicator { running: applyingLanguage; Layout.alignment: Qt.AlignHCenter }
        }
    }
    Connections {
        target: bridge
        function onLanguageFailed() { applyingLanguage=false; applyingDialog.close(); languageError=true }
        function onUnmounted(ok) {
            win.scan()
            win.unmounting = false
            win.diskNotice = ok ? 72 : 71
        }
        function onStage(n) { stageNo = n }
        function onWifiTransferred(copied) { wifiResult = copied ? 98 : 99 }
        function onResult(ok,detail) {
            if (ok) pageNo=7
            else if (detail==="error cancelled") issue=words[56]
            else if (detail==="error disk") issue=words[57]
            else if (detail.startsWith("error console")) issue=words[58]
            else issue=words[29]+" · "+detail
        }
    }
    component Field: C.TextField {
        Layout.fillWidth: true
        Accessible.name: placeholderText
        selectByMouse: true
        property bool touched: false
        onEditingFinished: touched = true
    }
    component Note: C.Label {
        Layout.fillWidth: true
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
    }
    component Hint: Note {
        visible: text.length > 0
        color: K.Theme.negativeTextColor
    }
    component LowerField: Field {
        onTextChanged: {
            const lower = text.toLowerCase()
            if (lower !== text) {
                const position = cursorPosition
                text = lower
                cursorPosition = position
            }
        }
    }
    component Eye: C.ToolButton {
        checkable: true
        icon.name: checked ? "password-show-off" : "password-show-on"
        text: checked ? win.words[62] : win.words[61]
        display: passwordIcons ? C.AbstractButton.IconOnly : C.AbstractButton.TextOnly
        Accessible.name: text
        C.ToolTip.visible: hovered || activeFocus
        C.ToolTip.text: text
    }
    component SummaryRow: RowLayout {
        id: entry
        required property string caption
        required property string value
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        spacing: K.Units.largeSpacing
        C.Label {
            Layout.preferredWidth: Math.min(190, entry.width * 0.38)
            Layout.minimumWidth: 0
            Layout.alignment: Qt.AlignTop
            text: entry.caption
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            color: K.Theme.textColor
            opacity: 0.8
        }
        Note {
            Layout.minimumWidth: 0
            text: entry.value
        }
    }
    component SummaryTitle: RowLayout {
        required property string titleText
        required property string symbol
        Layout.fillWidth: true
        Layout.topMargin: K.Units.largeSpacing
        K.Icon {
            source: parent.symbol
            Layout.preferredWidth: K.Units.iconSizes.smallMedium
            Layout.preferredHeight: K.Units.iconSizes.smallMedium
        }
        Note { Layout.fillWidth: false; text: parent.titleText; font.bold: true }
        K.Separator { Layout.fillWidth: true }
    }
    component WelcomeAction: C.Button {
        id: actionCard
        required property string titleText
        text: ""
        required property string detail
        required property string symbol
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumWidth: 0
        Layout.minimumHeight: 118
        Accessible.name: titleText
        Accessible.description: detail
        padding: K.Units.largeSpacing
        contentItem: ColumnLayout {
            spacing: K.Units.smallSpacing
            K.Icon { source: actionCard.symbol; Layout.preferredWidth: 42; Layout.preferredHeight: 42; Layout.alignment: Qt.AlignHCenter }
            C.Label { objectName: actionCard.objectName + "Title"; text: actionCard.titleText; font.bold: true; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap }
            C.Label { objectName: actionCard.objectName + "Detail"; text: actionCard.detail; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; opacity: 0.8 }
        }
    }
    component Choice: C.ComboBox {
        Layout.fillWidth: true
        implicitContentWidthPolicy: C.ComboBox.ContentItemImplicitWidth
    }
    onPageNoChanged: {
        if (pageNo !== 4) maskPasswords()
        if (pageNo===1 && !Qt.application.arguments.includes("--smoke")) keyboardOK=bridge.keyboard(keys.currentText)
    }
    pageStack.globalToolBar.style: K.ApplicationHeaderStyle.None
    pageStack.initialPage: K.Page {
        padding: 0
        RowLayout {
            anchors.fill: parent
            spacing: 0
            Rectangle {
                id: sidebar
                Layout.preferredWidth: Math.min(310, Math.max(210, win.width * 0.29))
                Layout.fillHeight: true
                color: "#090e1a"
                clip: true
                Image {
                    anchors.fill: parent
                    source: "file:///usr/share/tuxos/installer-space.jpg"
                    fillMode: Image.PreserveAspectCrop
                    verticalAlignment: Image.AlignBottom
                    asynchronous: true
                    opacity: 1.0
                }
                Rectangle {
                    anchors.fill: parent
                    // Preserve the planets above the navigation, then shade the
                    // image behind the steps, even when the window is compact.
                    gradient: Gradient {
                        GradientStop { position: 0.0; color: "#24091325" }
                        GradientStop {
                            position: Math.max(0.06, Math.min(0.75,
                                (sidebarContent.y + stepList.y - 40) / Math.max(1, sidebar.height)))
                            color: "#30091325"
                        }
                        GradientStop {
                            position: Math.max(0.12, Math.min(0.85,
                                (sidebarContent.y + stepList.y + 12) / Math.max(1, sidebar.height)))
                            color: "#b0091325"
                        }
                        GradientStop { position: 1.0; color: "#ed090e1a" }
                    }
                }
                ColumnLayout {
                    id: sidebarContent
                    objectName: "sidebarContent"
                    anchors.fill: parent
                    anchors.topMargin: Math.min(32, Math.max(12, sidebar.height * 0.048))
                    anchors.bottomMargin: Math.min(48, Math.max(12, (sidebar.height - 390) * 0.20))
                    anchors.leftMargin: Math.min(42, Math.max(16, (sidebar.width - 170) * 0.30))
                    anchors.rightMargin: Math.min(28, Math.max(12, (sidebar.width - 170) * 0.20))
                    spacing: K.Units.smallSpacing
                    C.Label {
                        id: sidebarBrand
                        objectName: "sidebarBrand"
                        text: "TUXOS"
                        color: "white"
                        font.bold: true
                        font.letterSpacing: 5
                        font.pointSize: K.Theme.defaultFont.pointSize + 2
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                    }
                    GridLayout {
                        objectName: "greetings"
                        visible: pageNo === 0
                        Layout.fillWidth: true
                        columns: 2
                        columnSpacing: K.Units.smallSpacing
                        rowSpacing: sidebar.height > 580 ? K.Units.largeSpacing : K.Units.smallSpacing
                        Layout.topMargin: K.Units.largeSpacing
                        Repeater {
                            model: ["Welcome","Willkommen","Bienvenue","Benvenuto","Bienvenido","Welkom","Bem-vindo","ようこそ"]
                            delegate: C.Label {
                                required property string modelData
                                Layout.fillWidth: true
                                Layout.minimumWidth: 0
                                horizontalAlignment: Text.AlignHCenter
                                text: modelData
                                color: "#d4dce6"
                                font.pointSize: Math.max(8, K.Theme.defaultFont.pointSize - 1)
                                opacity: 0.9
                                wrapMode: Text.Wrap
                            }
                        }
                    }
                    Item { Layout.fillHeight: true; Layout.minimumHeight: K.Units.smallSpacing }
                    ColumnLayout {
                        id: stepList
                        objectName: "stepList"
                        Layout.fillWidth: true
                        spacing: sidebar.height >= 580 ? 12 : 6
                        Repeater {
                            model: win.pages
                            delegate: RowLayout {
                                required property int index
                                required property int modelData
                                Layout.fillWidth: true
                                spacing: 14
                                Rectangle {
                                    Layout.preferredWidth: 28
                                    Layout.preferredHeight: 28
                                    Layout.alignment: Qt.AlignVCenter
                                    radius: 14
                                    color: index === win.activeStep ? "#ffca77" : "transparent"
                                    border.color: index <= win.activeStep ? "#ffca77" : "#7085a3"
                                    C.Label {
                                        anchors.centerIn: parent
                                        text: index < win.activeStep ? "✓" : String(index + 1)
                                        font.bold: index === win.activeStep
                                        color: index === win.activeStep ? "#281b0b" :
                                               index < win.activeStep ? "#ffca77" : "#c1cbd9"
                                    }
                                }
                                C.Label {
                                    Layout.fillWidth: true
                                    Layout.alignment: Qt.AlignVCenter
                                    text: words[modelData === 8 ? 86 : modelData === 2 ? 13 : modelData]
                                    wrapMode: Text.Wrap
                                    font.pointSize: K.Theme.defaultFont.pointSize + 1
                                    color: index === win.activeStep ? "white" : "#c1cbd9"
                                    font.bold: index === win.activeStep
                                }
                            }
                        }
                    }
                }
            }
            K.ScrollablePage {
                Layout.fillWidth: true
                Layout.fillHeight: true
                title: ""
        ColumnLayout {
            anchors.leftMargin: K.Units.largeSpacing
            anchors.rightMargin: K.Units.largeSpacing
            spacing: K.Units.largeSpacing
            // The first interactive control is the language picker. Every
            // choice is named in its own language, even before localization.
            RowLayout {
                visible: pageNo===0
                Layout.fillWidth: true
                spacing: K.Units.largeSpacing
                K.Icon {
                    source: "preferences-desktop-locale"
                    Layout.preferredWidth: K.Units.iconSizes.smallMedium
                    Layout.preferredHeight: K.Units.iconSizes.smallMedium
                }
                Note { text: words[9]; font.bold: true; Layout.fillWidth: false }
                Choice {
                    objectName: "languages"
                    model: regions.map(code => win.names[code])
                    currentIndex: win.languageIndex
                    Accessible.name: words[9]
                    onActivated: index => selectVariant(index)
                }
            }
            K.Heading { text: heading; level: 1; Layout.fillWidth:true; wrapMode:Text.Wrap }
            ColumnLayout {
                visible: pageNo===0
                Layout.fillWidth: true
                Note { text: words[8]; font.pointSize: K.Theme.defaultFont.pointSize+2 }
                Note { text: words[40] }
                ColumnLayout {
                    objectName: "welcomeFeatures"
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    Layout.topMargin: K.Units.largeSpacing
                    spacing: K.Units.largeSpacing
                    Repeater {
                        model: [
                            {word: 41, icon: "system-software-update"},
                            {word: 43, icon: "security-high"},
                            {word: 45, icon: "plasmadiscover"}
                        ]
                        delegate: RowLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.minimumWidth: 0
                            spacing: K.Units.largeSpacing
                            K.Icon {
                                source: modelData.icon
                                Layout.preferredWidth: K.Units.iconSizes.medium
                                Layout.preferredHeight: K.Units.iconSizes.medium
                                Layout.alignment: Qt.AlignTop
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                Layout.minimumWidth: 0
                                spacing: K.Units.smallSpacing
                                K.Heading {
                                    text: words[modelData.word]
                                    level: 3
                                    font.bold: true
                                    Layout.fillWidth: true
                                    wrapMode: Text.Wrap
                                }
                                Note { text: words[modelData.word + 1] }
                            }
                        }
                    }
                }
            }
            ColumnLayout {
                visible: pageNo===1
                Layout.fillWidth: true
                Note { text: words[47] }
                Note { text: words[10]; font.bold:true }
                Choice {
                    id: keys
                    objectName: "layouts"
                    model: keyboards
                    displayText: win.names[currentText] || ""
                    delegate: C.ItemDelegate {
                        required property int index
                        required property string modelData
                        width: keys.width
                        text: win.names[modelData]
                        highlighted: keys.highlightedIndex === index
                    }
                    currentIndex: initialLayout !== "" ? keyboards.indexOf(initialLayout) : keyboards.indexOf(mapping[Math.max(0,languageIndex)])
                    onActivated: index => selectLayout(index)
                }
                Field { objectName: "keyboardTest"; placeholderText: words[11] }
                Note { visible: !keyboardOK; text: words[38]; color: K.Theme.negativeTextColor }
                Note { visible: languageError; text: words[92]; color: K.Theme.negativeTextColor }
            }
            ColumnLayout {
                visible: pageNo===8
                Layout.fillWidth: true
                spacing: K.Units.largeSpacing
                GridLayout {
                    objectName: "welcomeActions"
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    columns: width >= 540 ? 2 : 1
                    // Keep both choices equally prominent regardless of translation.
                    uniformCellWidths: true
                    uniformCellHeights: true
                    columnSpacing: K.Units.largeSpacing
                    rowSpacing: K.Units.largeSpacing
                    WelcomeAction {
                        objectName: "tryTuxOS"
                        titleText: words[87]; detail: words[88]; symbol: "computer"
                        onClicked: chooseTry()
                    }
                    WelcomeAction {
                        objectName: "installTuxOS"
                        titleText: words[25]; detail: words[89]; symbol: "system-software-install"
                        onClicked: chooseInstall()
                    }
                }
                K.Separator { Layout.fillWidth: true }
                Flow {
                    Layout.fillWidth: true
                    spacing: K.Units.smallSpacing
                    C.Button { objectName: "liveShutdown"; text: words[85]; icon.name: "system-shutdown"; onClicked: bridge.poweroff() }
                    C.Button { objectName: "liveRestart"; text: words[27]; icon.name: "system-reboot"; onClicked: bridge.reboot() }
                }
            }
            ColumnLayout {
                visible: pageNo===2
                Layout.fillWidth: true
                Note { text: words[48] }
                Note { text: words[13]; font.bold:true }
                Choice {
                    id: zone
                    objectName: "timeZone"
                    model: times.map(value => win.zoneLabel(value))
                    currentIndex: times.indexOf(initialZone)
                    onActivated: win.manualZone=true
                }
            }
            ColumnLayout {
                visible: pageNo===3
                Layout.fillWidth: true
                Note { text: words[49] }
                Note { text: words[14]; font.bold:true }
                Choice {
                    id: drives
                    objectName: "drives"
                    model: inventory.disks
                    textRole: "label"
                    currentIndex: -1
                    enabled: !unmounting
                    onActivated: win.diskNotice = -1
                }
                Note { visible: !!chosen; text: chosen ? chosen.label : "" }
                Note { visible: !!chosen; text: chosen ? words[chosen.available ? 78 : 79] : "" }
                Note {
                    visible: !!chosen && chosen.partitions.length > 0
                    text: chosen ? chosen.partitionDetails.map(part =>
                        part.label + (part.mounted ? " · " + words[79] : "")).join("\n") : ""
                }
                Note { text: words[37]+"   "+Math.ceil(inventory.minimum/1073741824)+" GiB" }
                Note {
                    visible: !!chosen && !chosen.available
                    text: chosen && chosen.canUnmount ? words[69] : words[81]
                }
                C.Button {
                    objectName: "unmount"
                    visible: !!chosen && !!chosen.canUnmount
                    enabled: !unmounting
                    text: words[unmounting ? 80 : 70]
                    icon.name: "media-eject"
                    onClicked: win.unmountSelected()
                }
                Note {
                    visible: diskNotice >= 0
                    text: diskNotice >= 0 ? words[diskNotice] : ""
                    color: diskNotice === 71 ? K.Theme.negativeTextColor : K.Theme.positiveTextColor
                }
                C.Button { text: words[15]; enabled: !unmounting; icon.name:"view-refresh"; onClicked: scan() }
            }
            ColumnLayout {
                objectName: "accountForm"
                visible: pageNo===4
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                // Keep the whole form readable on larger screens without
                // sacrificing the available width on compact windows.
                Layout.maximumWidth: 440
                Layout.alignment: Qt.AlignLeft
                spacing: K.Units.smallSpacing
                Note { objectName: "accountIntro"; text: words[50] }
                Note { text: words[16]; font.bold: true }
                Field { id:full; objectName:"full"; placeholderText:words[16] }
                Hint { text: fieldHint(full, problems.name) }
                Note { text: words[17]; font.bold: true }
                LowerField { id:user; objectName:"user"; placeholderText:words[17] }
                Hint { objectName: "userHint"; text: fieldHint(user, problems.user) }
                Note { text: words[18]; font.bold:true }
                LowerField { id:host; objectName:"host"; placeholderText:words[18]; text:"tuxos" }
                Hint { text: fieldHint(host, problems.host) }
                Note { objectName: "passwordInstructions"; text: words[21] }
                RowLayout {
                    objectName: "passwordRow"
                    Layout.fillWidth: true
                    Field {
                        id: pass
                        objectName: "pass"
                        placeholderText: words[19]
                        echoMode: showPass.checked ? TextInput.Normal : TextInput.Password
                        inputMethodHints: Qt.ImhSensitiveData | Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase
                    }
                    Eye { id: showPass; objectName: "showPass" }
                }
                C.ProgressBar {
                    id: quality
                    objectName: "passwordStrength"
                    Layout.fillWidth: true
                    Accessible.name: words[82]
                    to: 100
                    value: !bridge || problems.password ? 0 : bridge.strength(pass.text)
                }
                Hint {
                    objectName: "passwordHint"
                    text: problems.password ? fieldHint(pass, problems.password) : quality.value > 0 ? "" : words[75]
                }
                RowLayout {
                    objectName: "repeatPasswordRow"
                    Layout.fillWidth: true
                    Field {
                        id: repeatPass
                        objectName: "repeatPass"
                        placeholderText: words[20]
                        echoMode: showRepeat.checked ? TextInput.Normal : TextInput.Password
                        inputMethodHints: Qt.ImhSensitiveData | Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase
                    }
                    Eye { id: showRepeat; objectName: "showRepeat" }
                }
                Note {
                    objectName: "repeatHint"
                    visible: repeatPass.text.length > 0 || repeatPass.touched || pass.text.length > 0
                    text: !repeatPass.text.length ? words[20] : pass.text === repeatPass.text ? words[83] : words[68]
                    color: !repeatPass.text.length ? K.Theme.textColor :
                           pass.text === repeatPass.text ? K.Theme.positiveTextColor : K.Theme.negativeTextColor
                }
                Hint { text: !diskReady || (!validForm && !Object.keys(problems).length) ? words[84] : "" }
            }
            ColumnLayout {
                visible: pageNo===5
                Layout.fillWidth: true
                spacing: K.Units.smallSpacing
                Note { text: words[51] }
                SummaryTitle { titleText: words[14]; symbol: "drive-harddisk" }
                Note { text: chosen ? chosen.label : ""; font.bold: true }
                Note { text: words[22]; color: K.Theme.negativeTextColor }
                C.CheckBox {
                    id: copyWifi
                    objectName: "copyWifi"
                    Layout.fillWidth: true
                    text: words[94]
                    checked: false
                }
                Note { text: words[95]; visible: copyWifi.checked }
                C.ToolButton {
                    id: partitionDetails
                    text: ["Partitionen","Partitions","Partitions","Partizioni","Particiones","Partities","Partições","パーティション"][win.lang] + " (" + inventory.layout.length + ")"
                    checkable: true
                    icon.name: checked ? "arrow-down" : "arrow-right"
                }
                ColumnLayout {
                    visible: partitionDetails.checked
                    Layout.fillWidth: true
                    Repeater {
                        model: inventory.layout
                        delegate: SummaryRow {
                            required property var modelData
                            caption: modelData[1]
                            value: modelData[2] + (modelData[3] === null ? "+ " :
                                modelData[3] === modelData[2] ? " " : " – " + modelData[3] + " ") + "MiB"
                        }
                    }
                }
                SummaryTitle { titleText: words[2]; symbol: "preferences-desktop-locale" }
                SummaryRow { caption: words[9]; value: win.names[regions[win.languageIndex]] || "" }
                SummaryRow { caption: words[10]; value: keys.displayText }
                SummaryRow { caption: words[13]; value: zone.currentText }
                SummaryTitle { titleText: words[4]; symbol: "user-identity" }
                SummaryRow { caption: words[16]; value: full.text }
                SummaryRow { caption: words[17]; value: user.text }
                SummaryRow { caption: words[18]; value: host.text }
                SummaryRow { caption: "LUKS2"; value: "/home/" + user.text }
            }
            ColumnLayout {
                visible: pageNo===6
                Layout.fillWidth: true
                Note { text: words[52] }
                Note { text: issue || (stageNo===0 ? words[30] : words[29+stageNo]); font.bold:true }
                C.ProgressBar { Layout.fillWidth:true; from:0; to:7; value:stageNo; indeterminate:stageNo===0 && !issue }
            }
            ColumnLayout {
                visible: pageNo===7
                Layout.fillWidth: true
                spacing: K.Units.largeSpacing
                SummaryTitle { titleText: words[36]; symbol: "emblem-success" }
                Note { text: words[53] }
                Note { visible: wifiResult >= 0; text: wifiResult >= 0 ? words[wifiResult] : "" }
                SummaryRow { caption: words[14]; value: chosen ? chosen.label : "" }
                SummaryRow { caption: words[17]; value: user.text }
                SummaryRow { caption: words[18]; value: host.text }
                SummaryTitle { titleText: words[27]; symbol: "system-reboot" }
                Note { text: chosen && chosen.transport === "USB" ? words[60] : words[26]; font.bold: true }
            }
        }
        footer: C.ToolBar {
            implicitHeight: 48
            RowLayout {
                anchors.fill: parent
                anchors.margins: K.Units.smallSpacing
                C.Button { visible:pageNo!==6 || !!issue; text:words[pageNo===0 || pageNo>=6?28:39]; onClicked:win.close() }
                Item { Layout.fillWidth:true }
                C.Button { enabled: !unmounting; objectName: "backButton"; visible:pageNo>0 && pageNo!==2 && (pageNo<6 || pageNo===8); text:words[23]; icon.name:"go-previous"; onClicked:back() }
                C.Button {
                    highlighted:true
                    visible:pageNo!==6 && pageNo!==8
                    text:words[pageNo===7?27:pageNo===5?25:24]
                    icon.name:pageNo===7?"system-reboot":"go-next"
                    objectName: "nextButton"
                    enabled: pageNo === 3 ? diskReady : (pageNo === 4 || pageNo === 5) ?
                             accountReady : true
                    onClicked:next()
                }
            }
        }
              }
        }
    }
}
