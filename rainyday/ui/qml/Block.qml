import QtQuick
import QtQuick.Controls.Basic
import "."

// One piece of a page: a paragraph, a heading, a picture, a table… drawn by the program itself. The text can be selected and copied.
Item {
    id: b
    property var block: ({})
    property string hit: ""              // words being looked for on this page
    property real size: 17 * Theme.zoom
    readonly property string kind: block.kind || "para"
    readonly property bool text: kind === "para" || kind === "item" || kind === "heading" || kind === "title" || kind === "code" || kind === "label"
    readonly property real inset: (block.indent || 0) * 26 * Math.min(1.3, Theme.zoom) + (block.quote ? 22 : 0)
    signal follow(string link)
    property bool own: true              // the mouse selects inside this piece; the reader turns it off and selects across pieces itself
    property var picked: null            // [from, to] in letters
    property var marks: []               // highlights: [{from, to, id}]
    readonly property var editor: words.item ? words.item : other.item && other.item.editor ? other.item.editor : null
    function spotAt(x, y) { if (!editor) return 0; var p = editor.mapFromItem(b, x, y); return editor.positionAt(p.x, p.y) }
    function linkAt(x, y) { if (!editor) return ""; var p = editor.mapFromItem(b, x, y); return editor.contains(p) ? editor.linkAt(p.x, p.y) : "" }
    function wordAt(at) { editor.cursorPosition = at; editor.selectWord(); var w = [editor.selectionStart, editor.selectionEnd]; showPick(); return w }
    function pictureAt(x, y) { return !!other.item && x >= other.x && x <= other.x + (other.item.shown || 0) && y >= above && y <= above + other.item.height }
    // The words as plain text, one letter for one letter. Qt marks table cells with an invisible sign: a tab, or a new line where a row starts.
    property var known: ({})
    function plain() {
        if (!editor) return ""
        var t = editor.getText(0, editor.length)
        if (t.indexOf("\ufdd0") < 0 && t.indexOf("\ufdd1") < 0) return t
        if (known.raw === t) return known.text
        var out = t.split(""), before = 1e9
        for (var i = 0; i < out.length; i++) {
            if (out[i] === "\ufdd1") out[i] = "\n"
            else if (out[i] === "\ufdd0") { var x = editor.positionToRectangle(i + 1).x; out[i] = x <= before + 1 ? "\n" : "\t"; before = x }
        }
        known = { raw: t, text: out.join("") }
        return known.text
    }
    function markAt(at) { var m = marks.find(m => at >= m.from && at < m.to); return m ? m.id : 0 }
    // buttons and sideways scroll bars keep their own mouse
    function grabs(x, y) { return kind === "manual" || kind === "table" && !!other.item && other.item.slides && y > height - below - 16 }
    function showPick() { if (!editor || own) return; if (picked && picked[1] > picked[0]) editor.select(picked[0], Math.min(picked[1], editor.length)); else editor.deselect() }
    onPickedChanged: showPick()
    onEditorChanged: showPick()
    readonly property real above: kind === "title" ? 8 : kind === "heading" ? (block.level <= 2 ? 34 : 24) : kind === "item" ? 3 : kind === "label" ? 26 : kind === "manual" ? 0 : 8
    readonly property real below: kind === "title" ? 14 : kind === "heading" ? 6 : kind === "item" ? 3 : kind === "manual" ? 0 : 8
    implicitHeight: above + below + (words.active ? words.item.height : other.item ? other.item.height : 0)

    function lit(html) {
        if (!hit) return html
        var plain = hit.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
        return html.replace(new RegExp("(<[^>]*>)|(" + plain + ")", "gi"), (all, tag, word) => tag ? tag : "<hit>" + word + "</hit>")
    }

    Dots { visible: b.kind === "heading" && b.block.level <= 2; width: parent.width; y: 14 }
    Rectangle { visible: !!b.block.quote; width: 3; x: b.inset - 18; y: 0; height: parent.height; color: Theme.mark }
    Say { visible: b.kind === "item"; text: b.block.marker || ""; x: b.inset - width - 9; y: b.above; font.pixelSize: b.size * (b.block.small ? .86 : 1); lineHeight: 1.55; font.family: "Arial"; font.features: { "tnum": 1 } }

    Loader {
        id: words
        active: b.text; y: b.above; x: b.inset; width: b.width - x
        sourceComponent: TextEdit {
            readonly property bool named: b.kind === "title" || b.kind === "heading" || b.kind === "label"
            width: words.width; readOnly: true; selectByMouse: b.own; persistentSelection: !b.own; wrapMode: TextEdit.Wrap; textFormat: TextEdit.RichText
            color: b.kind === "label" || b.block.small ? Theme.soft : Theme.ink; selectionColor: Theme.ink; selectedTextColor: Theme.paper
            font.family: named ? Theme.box : b.kind === "code" ? "Consolas" : "Arial"
            font.pixelSize: Math.round(b.kind === "title" ? 32 * Math.min(1.4, Theme.zoom) : b.kind === "heading" ? b.size * [1.32, 1.32, 1.32, 1.1, 1.02, 1, 1][b.block.level || 3] : b.block.small ? b.size * .86 : b.kind === "code" ? b.size * .9 : b.size)
            font.bold: b.kind === "heading" && b.block.level > 3
            text: (b.kind === "code" ? "<pre style=\"white-space:pre-wrap\">" : `<div style="line-height:${named ? 125 : 152}%">`) + Theme.dress(b.lit(b.block.html || "")) + (b.kind === "code" ? "</pre>" : "</div>")
            onLinkActivated: link => b.follow(link)
            onTextChanged: Qt.callLater(b.showPick)
            Highlights { editor: parent; marks: b.marks }
            HoverHandler { cursorShape: parent.hoveredLink ? Qt.PointingHandCursor : Qt.IBeamCursor }
        }
    }

    Loader {
        id: other
        active: !b.text; y: b.above; x: b.inset; width: b.width - x
        sourceComponent: b.kind === "image" ? picture : b.kind === "table" ? table : b.kind === "manual" ? manual : rule
    }
    Component { id: rule; Dots { width: other.width; colour: Theme.hex(Theme.soft) } }
    Component {
        id: picture
        Item {
            readonly property real natural: b.block.wide || image.implicitWidth
            readonly property real shown: Math.min(other.width, 900, natural * Math.max(1.25, Theme.zoom))
            readonly property bool gone: image.status === Image.Error || image.status === Image.Ready && image.implicitWidth <= 1
            width: other.width; height: gone ? 0 : image.status === Image.Ready ? image.height : (b.block.tall ? b.block.tall / Math.max(1, b.block.wide) * shown : 120)
            Image {
                id: image
                asynchronous: true; mipmap: true; fillMode: Image.PreserveAspectFit; visible: !parent.gone
                width: parent.shown; height: implicitWidth ? width * implicitHeight / implicitWidth : 0
                source: b.block.pic ? "image://pic/" + (Theme.dark ? "dark" : "light") + "/" + b.block.pic : ""
                Accessible.role: Accessible.Graphic; Accessible.name: b.block.alt || "Picture"
                HoverHandler { cursorShape: Qt.PointingHandCursor }
                TapHandler { onTapped: b.follow("zoom:" + b.block.pic) }
            }
        }
    }
    Component {
        id: table
        Flickable {
            id: slide
            readonly property var editor: cells
            readonly property bool slides: interactive
            width: other.width; height: cells.height + (contentWidth > width + 1 ? 14 : 0); contentWidth: cells.width; contentHeight: height; clip: true
            flickableDirection: Flickable.HorizontalFlick; acceptedButtons: Qt.NoButton; boundsBehavior: Flickable.StopAtBounds; interactive: contentWidth > width + 1
            ScrollBar.horizontal: Bar { policy: slide.interactive ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff }
            TextEdit {
                id: cells
                // a table with many columns keeps a readable width and slides sideways instead of being crushed
                width: Math.max(slide.width, (b.block.columns || 1) * 78 * Theme.zoom)
                readOnly: true; selectByMouse: b.own; persistentSelection: !b.own; wrapMode: TextEdit.Wrap; textFormat: TextEdit.RichText; color: Theme.ink; selectionColor: Theme.ink; selectedTextColor: Theme.paper
                font.family: "Arial"; font.pixelSize: Math.round(b.size * .88)
                text: `<table border="1" cellspacing="0" cellpadding="6" style="border-collapse:collapse;border-color:${Theme.mark}">` + Theme.dress(b.lit(b.block.html || "")).replace(/<th/g, "<th align=\"left\"") + "</table>"
                onLinkActivated: link => b.follow(link)
                onTextChanged: Qt.callLater(b.showPick)
                Highlights { editor: cells; marks: b.marks }
                HoverHandler { cursorShape: cells.hoveredLink ? Qt.PointingHandCursor : Qt.IBeamCursor }
            }
        }
    }
    Component {
        id: manual
        Press {
            id: row
            width: other.width; text: b.block.html || ""; onClicked: b.follow(b.block.link)
            contentItem: Row { spacing: 12; padding: 9; Say { width: row.width - 60; text: row.text; wrapMode: Text.Wrap; color: row.hovered ? Theme.paper : Theme.ink } Say { text: "→"; color: row.hovered ? Theme.paper : Theme.ink } }
            background: Rectangle { color: row.hovered ? Theme.ink : "transparent" }
        }
    }
}
