import QtQuick
import "."
import "art.js" as Drawings

Item {
    id: a
    property string name: ""
    property color colour: Theme.ink
    property bool build: false     // appear block by block
    readonly property real unit: width / 17
    height: width
    Repeater {
        model: Drawings.cells(a.name)
        Rectangle {
            required property var modelData
            x: modelData.x * a.unit; y: modelData.y * a.unit; width: modelData.s * a.unit; height: width
            antialiasing: true
            color: modelData.kind === 2 ? "transparent" : a.colour; opacity: modelData.kind === 1 ? .8 : 1
            border.width: modelData.kind === 2 ? Math.max(1, a.unit * .1) : 0; border.color: a.colour
            scale: a.build && !Theme.calm ? 0 : 1
            Component.onCompleted: if (scale === 0) grow.start()
            SequentialAnimation on scale { id: grow; running: false; PauseAnimation { duration: Math.random() * 380 } NumberAnimation { to: .34; duration: 1 } PauseAnimation { duration: 90 } NumberAnimation { to: .67; duration: 1 } PauseAnimation { duration: 90 } NumberAnimation { to: 1; duration: 1 } }
        }
    }
}
