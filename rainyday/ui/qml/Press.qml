import QtQuick
import QtQuick.Controls.Basic
import "."

// Anything that can be pressed: by mouse, finger or keyboard, with a clear frame while the keyboard is on it.
AbstractButton {
    id: b
    hoverEnabled: true; focusPolicy: Qt.TabFocus
    Accessible.role: Accessible.Button; Accessible.name: text
    Keys.onReturnPressed: click(); Keys.onEnterPressed: click()
    HoverHandler { cursorShape: b.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor }
    Rectangle { visible: b.visualFocus; anchors.fill: parent; anchors.margins: -5; color: "transparent"; border.width: 2; border.color: Theme.ink; z: 5 }
}
