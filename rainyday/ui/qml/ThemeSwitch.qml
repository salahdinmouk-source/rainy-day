import QtQuick
import "."

Press {
    text: "Dark"; checkable: false
    Accessible.role: Accessible.CheckBox; Accessible.checkable: true; Accessible.checked: Theme.dark
    onClicked: app.dark = !app.dark
    contentItem: Row {
        Repeater {
            model: ["Light", "Dark"]
            Rectangle {
                required property int index
                required property string modelData
                readonly property bool on: (index === 1) === Theme.dark
                width: word.implicitWidth + 20; height: 31; color: on ? Theme.ink : "transparent"; border.width: 1; border.color: Theme.ink
                Say { id: word; anchors.centerIn: parent; caps: true; text: parent.modelData; lineHeight: 1; color: parent.on ? Theme.paper : Theme.ink }
            }
        }
    }
}
