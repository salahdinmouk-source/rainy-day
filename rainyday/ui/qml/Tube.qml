import QtQuick
import "."

// The old TV screen in front of everything: crawling lines, darker corners, one slow band of light. Lets every click through.
Item {
    id: s
    property bool reading: false
    property int step: 0
    readonly property int every: Math.max(3, Math.round(3 * Theme.dots))
    visible: !Theme.plain; opacity: reading ? .55 : 1; clip: true; enabled: false
    Image { anchors.fill: parent; source: "image://pattern/edge/" + Theme.edge + "/100" }
    Pattern {
        id: lines
        kind: "lines"; colour: Theme.scan; width: parent.width; height: parent.height + 6; y: (s.step - s.every) / Theme.dots
        SequentialAnimation on opacity { running: s.visible && !s.reading && !Theme.calm; loops: Animation.Infinite
            NumberAnimation { from: 1; to: .72; duration: 2500; easing.type: Easing.InOutSine } NumberAnimation { to: 1; duration: 2500; easing.type: Easing.InOutSine } }
    }
    Timer { interval: 800 / s.every; repeat: true; running: s.visible && !s.reading && !Theme.calm; onTriggered: s.step = (s.step + 1) % s.every }
    Rectangle {
        visible: !s.reading && !Theme.calm; width: parent.width; height: parent.height * .32
        gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: .5; color: Theme.band } GradientStop { position: 1; color: "transparent" } }
        NumberAnimation on y { running: s.visible && !s.reading && !Theme.calm; loops: Animation.Infinite; from: -s.height * .32; to: s.height; duration: 9000 }
    }
}
