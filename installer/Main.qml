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
    property int pageNo: 0
    property var words: catalog[lang]
    property string heading: words[pageNo]
    property var inventory: ({disks:[],layout:[],minimum:0})
    property bool manual: false
    property bool keyboardOK: true
    property int stageNo: 0
    readonly property bool protectedInputs: pass.echoMode===TextInput.Password && repeatPass.echoMode===TextInput.Password
    property string issue: ""
    property var chosen: drives.currentIndex < 0 ? null : inventory.disks[drives.currentIndex]
    property var request: ({user:user.text, name:full.text, host:host.text, password:pass.text,
        disk:chosen ? chosen.id : "", zone:zone.currentText, layout:keys.currentText,
        region:region.currentText, erase:erase.checked})
    title: "TuxOS · " + heading
    onClosing: event => {event.accepted = pageNo !== 6 || issue.length > 0}
    function selectLanguage(index) {
        lang=index
        region.currentIndex=[0,3,5,7,9,10,11,12][index]
        if (!manual) keys.currentIndex=keyboards.indexOf(mapping[region.currentIndex])
    }
    function selectLayout(index) {
        keys.currentIndex=index
        manual=true
        if (!Qt.application.arguments.includes("--smoke")) keyboardOK=bridge.keyboard(keys.currentText)
    }
    function scan() {
        inventory = bridge.scan()
        drives.currentIndex = -1
        erase.checked = false
    }
    function next() {
        if (pageNo === 1 && !(keyboardOK = bridge.keyboard(keys.currentText))) return
        if (pageNo === 2) scan()
        if (pageNo === 4) erase.checked = false
        if (pageNo === 5) {
            if (!erase.checked || !bridge.valid(request)) return
            pageNo = 6
            bridge.submit(request)
            pass.clear()
            repeatPass.clear()
        } else if (pageNo === 7) bridge.reboot()
        else pageNo++
    }
    Connections {
        target: bridge
        function onStage(n) { stageNo = n }
        function onResult(ok,detail) { if (ok) pageNo=7; else issue=words[29]+" · "+detail }
    }
    component Field: C.TextField {
        Layout.fillWidth: true
        Accessible.name: placeholderText
        selectByMouse: true
    }
    component Note: C.Label {
        Layout.fillWidth: true
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
    }
    component Choice: C.ComboBox {
        Layout.fillWidth: true
        implicitContentWidthPolicy: C.ComboBox.ContentItemImplicitWidth
    }
    onPageNoChanged: if (pageNo===1 && !Qt.application.arguments.includes("--smoke")) keyboardOK=bridge.keyboard(keys.currentText)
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
                    Item { Layout.fillHeight: true; Layout.minimumHeight: K.Units.smallSpacing }
                    ColumnLayout {
                        id: stepList
                        objectName: "stepList"
                        Layout.fillWidth: true
                        spacing: sidebar.height >= 580 ? 12 : 6
                        Repeater {
                            model: 8
                            delegate: RowLayout {
                                required property int index
                                Layout.fillWidth: true
                                spacing: 14
                                Rectangle {
                                    Layout.preferredWidth: 28
                                    Layout.preferredHeight: 28
                                    Layout.alignment: Qt.AlignVCenter
                                    radius: 14
                                    color: index === win.pageNo ? "#ffca77" : "transparent"
                                    border.color: index <= win.pageNo ? "#ffca77" : "#7085a3"
                                    C.Label {
                                        anchors.centerIn: parent
                                        text: index < win.pageNo ? "✓" : String(index + 1)
                                        font.bold: index === win.pageNo
                                        color: index === win.pageNo ? "#281b0b" :
                                               index < win.pageNo ? "#ffca77" : "#c1cbd9"
                                    }
                                }
                                C.Label {
                                    Layout.fillWidth: true
                                    Layout.alignment: Qt.AlignVCenter
                                    text: words[index]
                                    wrapMode: Text.Wrap
                                    font.pointSize: K.Theme.defaultFont.pointSize + 1
                                    color: index === win.pageNo ? "white" : "#c1cbd9"
                                    font.bold: index === win.pageNo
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
            K.Heading { text: heading; level: 1; Layout.fillWidth:true; wrapMode:Text.Wrap }
            ColumnLayout {
                visible: pageNo===0
                Layout.fillWidth: true
                Note { text: words[8]; font.pointSize: K.Theme.defaultFont.pointSize+2 }
                Note { text: words[40] }
                Note { text: words[9]; font.bold: true }
                Choice {
                    objectName: "languages"
                    model: languages
                    currentIndex: lang
                    onActivated: index => selectLanguage(index)
                }
                ColumnLayout {
                    objectName: "welcomeFeatures"
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    Layout.topMargin: Math.min(2 * K.Units.gridUnit, Math.max(K.Units.largeSpacing, win.height * 0.045))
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
                    currentIndex: keyboards.indexOf(mapping[Math.max(0,region.currentIndex)])
                    onActivated: index => selectLayout(index)
                }
                Field { placeholderText: words[11] }
                Note { visible: !keyboardOK; text: words[38]; color: K.Theme.negativeTextColor }
            }
            ColumnLayout {
                visible: pageNo===2
                Layout.fillWidth: true
                Note { text: words[48] }
                Note { text: words[12]; font.bold:true }
                Choice {
                    id: region
                    model: regions
                    currentIndex: regions.indexOf(initialRegion)>=0 ? regions.indexOf(initialRegion) : [0,3,5,7,9,10,11,12][lang]
                    onActivated: index => {
                        if (!manual) {
                            keys.currentIndex=keyboards.indexOf(mapping[index])
                            keyboardOK=bridge.keyboard(keys.currentText)
                        }
                    }
                }
                Note { text: words[13]; font.bold:true }
                Choice { id:zone; model: times; currentIndex: times.indexOf(initialZone) }
            }
            ColumnLayout {
                visible: pageNo===3
                Layout.fillWidth: true
                Note { text: words[49] }
                Note { text: words[14]; font.bold:true }
                Choice { id:drives; objectName:"drives"; model:inventory.disks; textRole:"label"; currentIndex:-1 }
                Note { visible: !!chosen; text: chosen ? chosen.label : "" }
                Note { visible: !!chosen; text: chosen ? chosen.vendor+" · "+chosen.model+" · "+chosen.transport+" · "+chosen.size_label : "" }
                Note { visible: !!chosen; text: chosen ? chosen.mount_status : "" }
                Note { visible: !!chosen && chosen.partitions.length>0; text: chosen ? chosen.partitions.join("\\n") : "" }
                Note { text: words[37]+"   "+Math.ceil(inventory.minimum/1073741824)+" GiB" }
                C.Button { text: words[15]; icon.name:"view-refresh"; onClicked: scan() }
            }
            ColumnLayout {
                visible: pageNo===4
                Layout.fillWidth: true
                Note { text: words[50] }
                Field { id:full; objectName:"full"; placeholderText:words[16] }
                Field { id:user; objectName:"user"; placeholderText:words[17] }
                Note { text: words[18]; font.bold:true }
                Field { id:host; placeholderText:words[18]; text:"tuxos" }
                Field { id:pass; objectName:"pass"; placeholderText:words[19]; echoMode:TextInput.Password }
                C.ProgressBar { id:quality; Layout.fillWidth:true; to:100; value:pass.text.length ? bridge.strength(pass.text) : 0 }
                Field { id:repeatPass; objectName:"repeatPass"; placeholderText:words[20]; echoMode:TextInput.Password }
                Note { text: words[21] }
            }
            ColumnLayout {
                visible: pageNo===5
                Layout.fillWidth: true
                Note { text: words[51] }
                Note { text: words[12]; font.bold:true }
                Note { text: languages[lang]+" · "+region.currentText+" · "+keys.currentText+" · "+zone.currentText }
                Note { text: words[4]; font.bold:true }
                Note { text: user.text+"@"+host.text+"   ·   LUKS2 /home/"+user.text }
                Note { text: words[3]; font.bold:true }
                Note { text: chosen ? chosen.label : "" }
                Note { text: inventory.layout.map(p=>p[1]+"   "+p[2]+" MiB"+(p[3]===null?" +":"")).join("\n") }
                Note { text: words[22]; color:K.Theme.negativeTextColor; font.bold:true }
                C.CheckBox { id:erase; objectName:"erase"; text: words[25]; icon.name:"drive-harddisk" }
            }
            ColumnLayout {
                visible: pageNo>=6
                Layout.fillWidth: true
                Note { text: pageNo===7 ? words[53] : words[52] }
                Note { text: issue || (pageNo===7 ? words[36] : (stageNo===0 ? words[30] : words[29+stageNo])); font.bold:true }
                C.ProgressBar { visible:pageNo===6; Layout.fillWidth:true; from:0; to:7; value:stageNo; indeterminate:stageNo===0 && !issue }
                Note { visible: pageNo===7; text: words[26] }
            }
        }
        footer: C.ToolBar {
            implicitHeight: 48
            RowLayout {
                anchors.fill: parent
                anchors.margins: K.Units.smallSpacing
                C.Button { visible:pageNo!==6 || !!issue; text:words[pageNo>=6?28:39]; onClicked:win.close() }
                Item { Layout.fillWidth:true }
                C.Button { visible:pageNo>0 && pageNo<6; text:words[23]; icon.name:"go-previous"; onClicked:pageNo-- }
                C.Button {
                    highlighted:true
                    visible:pageNo!==6
                    text:words[pageNo===5?25:pageNo===7?27:24]
                    icon.name:pageNo===7?"system-reboot":"go-next"
                    enabled:pageNo===3 ? !!chosen : pageNo===4 ?
                        quality.value>0 && pass.text===repeatPass.text && bridge.valid(Object.assign({},request,{erase:true})) :
                        pageNo===5 ? erase.checked : pageNo===2 ? keyboardOK : true
                    onClicked:next()
                }
            }
        }
              }
        }
    }
}
