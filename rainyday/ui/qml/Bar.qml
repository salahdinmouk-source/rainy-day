import QtQuick
import QtQuick.Controls.Basic
import "."

ScrollBar {
    id: b
    policy: size < 1 ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff; padding: 3; minimumSize: .05
    contentItem: Rectangle { implicitWidth: 7; color: b.pressed || b.hovered ? Theme.ink : Theme.soft; opacity: b.pressed || b.hovered ? 1 : .7 }
    background: Item {}
}
