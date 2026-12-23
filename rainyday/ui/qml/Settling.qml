import QtQuick
import "."

// A title that fills in from the left: a dot, then heavier and heavier marks, then the letter.
Item {
    id: s
    property string text
    property alias font: real.font
    property alias color: real.color
    property alias wrapMode: real.wrapMode
    property alias lineHeight: real.lineHeight
    property bool fringe: false
    property int wait: 0
    property int steps: 22
    property bool play: true
    property var starts: []
    property int n: 0
    implicitWidth: real.implicitWidth; implicitHeight: real.implicitHeight
    Say { id: real; width: s.width; text: s.text; visible: !run.running }
    Say { id: red; visible: s.fringe; z: -1; width: s.width; x: .8; text: (run.running ? moving : real).text; font: real.font; wrapMode: real.wrapMode; lineHeight: real.lineHeight; color: "#ff2d69"; opacity: .4 }
    Say { visible: s.fringe; z: -1; width: s.width; x: -.8; text: red.text; font: real.font; wrapMode: real.wrapMode; lineHeight: real.lineHeight; color: "#28beff"; opacity: .35 }
    Say { id: moving; width: s.width; visible: run.running; font: real.font; wrapMode: real.wrapMode; lineHeight: real.lineHeight; color: real.color }
    Timer { id: run; interval: 35; repeat: true; onTriggered: s.draw() }
    function draw() {
        var marks = ".:=+*#", busy = false, out = ""
        for (var i = 0; i < text.length; i++) {
            if (text[i] === " " || n >= starts[i] + marks.length) out += text[i]
            else { busy = true; out += marks[Math.max(0, Math.floor(n - starts[i]))] }
        }
        moving.text = out; n++
        if (!busy) run.stop()
    }
    function settle() {
        if (Theme.calm || !text) return
        var pace = Math.min(1, steps / text.length)
        starts = Array.from(text, (_, i) => wait + i * pace + Math.random() * 5); n = 0; draw(); run.start()
    }
    Component.onCompleted: if (play) settle()
}
