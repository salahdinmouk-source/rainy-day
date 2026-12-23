import QtQuick
import "."

// Marker strokes behind the text, one box per line.
Item {
    id: h
    property var editor
    property var marks: []
    property var boxes: []
    z: -1
    function measure() {
        var out = []
        for (var m of marks) {
            var row = null, end = Math.min(m.to, editor.length)
            for (var i = m.from; i < end; i++) {
                var a = editor.positionToRectangle(i), z = editor.positionToRectangle(i + 1), right = Math.abs(z.y - a.y) < 2 && z.x >= a.x ? z.x : a.x + 1
                if (row && Math.abs(row.y - a.y) < 2 && a.x >= row.x && a.x - row.right < 30) row.right = Math.max(row.right, right)
                else out.push(row = { x: a.x, y: a.y, right: right, h: a.height })
            }
        }
        boxes = out.filter(r => r.right - r.x > 1.5)
    }
    function later() { Qt.callLater(measure) }
    onMarksChanged: later()
    Component.onCompleted: later()
    Connections { target: h.editor; enabled: h.marks.length > 0; function onWidthChanged() { h.later() } function onContentHeightChanged() { h.later() } function onTextChanged() { h.later() } }
    Repeater { model: h.boxes; Rectangle { required property var modelData; x: modelData.x - 2; y: modelData.y - 1; width: modelData.right - modelData.x + 4; height: modelData.h + 2; color: Theme.mark } }
}
