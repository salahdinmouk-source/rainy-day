import QtQuick
import "."

// An amount: a row of blocks between brackets, the last one lit.
Row {
    id: g
    property int on: 0
    property int of: 10
    property bool working: false
    property color cell: Theme.cell
    property color peak: Theme.dark ? Theme.ink : Theme.cell
    property color soft: Theme.soft
    property color line: Theme.ink
    property int beat: 0
    spacing: 3
    Timer { interval: 120; repeat: true; running: g.working && g.visible && !Theme.calm; onTriggered: g.beat = (g.beat + 1) % 10 }
    Say { text: "["; lineHeight: 1; color: g.line; height: 18; verticalAlignment: Text.AlignVCenter }
    Repeater {
        model: g.of
        Rectangle {
            required property int index
            readonly property bool lit: g.working ? (g.beat - index + 10) % 10 < 5 : index < g.on
            width: 8; height: 17; anchors.verticalCenter: parent.verticalCenter
            color: !lit ? "transparent" : index === g.on - 1 || g.working ? g.peak : g.cell; border.width: lit ? 0 : 1; border.color: g.soft
            Rectangle { visible: !parent.lit; anchors.centerIn: parent; width: 2; height: 6; color: g.soft }
        }
    }
    Say { text: "]"; lineHeight: 1; color: g.line; height: 18; verticalAlignment: Text.AlignVCenter }
}
