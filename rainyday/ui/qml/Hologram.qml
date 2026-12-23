import QtQuick
import "."
import "hologram.js" as Shape

Item {
    id: h
    property bool running: true
    property real born: 0
    height: width
    component Layer: Text {
        x: 0; y: 0; font.family: Theme.box; font.pixelSize: 20; lineHeightMode: Text.FixedHeight; lineHeight: 20; textFormat: Text.PlainText
        color: Theme.ink; renderType: Text.QtRendering
        transform: Scale { xScale: h.width / Math.max(1, sizer.advanceWidth * Shape.COLS); yScale: h.width / (20 * Shape.ROWS) }
    }
    TextMetrics { id: sizer; font.family: Theme.box; font.pixelSize: 20; text: "#" }
    Layer { id: back; opacity: .5 }
    Layer { text: front.text; font.bold: true; color: "#ff2d69"; opacity: .45; x: .7 }
    Layer { text: front.text; font.bold: true; color: "#28beff"; opacity: .45; x: -.7 }
    Layer { id: front; font.bold: true }
    function step() { var now = Date.now(); var two = Shape.frame(now / 1000 % 100000, (now - born) / 1000, Theme.calm); back.text = two[0]; front.text = two[1] }
    Timer { interval: 70; repeat: true; running: h.running && h.visible && !Theme.calm; onTriggered: h.step() }
    Component.onCompleted: { born = Date.now(); step() }
}
