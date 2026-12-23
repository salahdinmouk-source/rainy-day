import QtQuick
import "."

Press {
    id: k
    property bool solid: false
    property real tall: 60
    readonly property bool lit: enabled && (solid || hovered || down)
    implicitWidth: label.implicitWidth + 48; implicitHeight: tall
    contentItem: Say { id: label; text: k.text; caps: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; lineHeight: 1
        color: !k.enabled ? Theme.soft : k.lit ? Theme.paper : Theme.ink }
    background: Rectangle { color: !k.lit ? "transparent" : k.solid && k.hovered || k.down ? Theme.soft : Theme.ink; border.width: 2; border.color: k.enabled ? (k.solid && k.hovered || k.down ? Theme.soft : Theme.ink) : Theme.soft
        opacity: k.enabled ? 1 : .6 }
}
