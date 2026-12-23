import QtQuick
import QtQuick.Controls.Basic
import "."

// Reads one page of a book, or one manual, with its contents at the side and a way to find words in it.
Item {
    id: r
    property var page: null              // what the bridge sent
    property int opening: 0
    property bool waiting: false
    property bool showContents: false
    property bool finding: false
    property var hits: []
    property int hit: -1
    readonly property bool manual: !!page && page.kind === "manual"
    readonly property var list: manual ? sheets : article
    readonly property bool roomy: width > 1180
    // what the mouse has picked. Article: {from: {i, p, text}, to: {i, p, text}}, piece and letter. Manual: {boxes}, per page.
    property var sel: null
    property string selText: ""
    property var touched: null           // the highlight that was clicked
    readonly property string base: page && page.link ? page.link : ""
    readonly property string pageLink: !manual ? base : base + "#page=" + (sheets.now + 1)
    readonly property var kept: base ? app.saved.filter(s => s.link.split("#")[0] === base) : []
    readonly property var keptPage: kept.find(s => s.kind === "page" && (!manual || s.page === sheets.now + 1)) || null
    readonly property var lines: kept.filter(s => s.kind === "text" && s.place)
    readonly property int words: selText ? selText.trim().split(/\s+/).length : 0
    function letGo() { sel = null; selText = ""; touched = null }
    function keepPage() { if (!base) return; if (keptPage) app.unsave(keptPage.id); else app.save("page", pageLink, page.title, page.book, manual ? sheets.now + 1 : 0, "", "") }
    function highlight() {
        if (!selText.trim() || !base) return
        var first = manual ? Math.min(...Object.keys(sel.boxes).map(Number)) : 0
        var place = manual ? { boxes: sel.boxes } : { from: [sel.from.i, sel.from.p], to: [sel.to.i, sel.to.p] }
        if (app.save("text", manual ? base + "#page=" + (first + 1) : base + "#at=" + sel.from.i, page.title, page.book, manual ? first + 1 : 0, selText, JSON.stringify(place))) letGo()
    }
    function copyPick() { var t = touched ? touched.text : selText; if (t) { app.copy(t.trim()); letGo() } }
    // the part of a stretch from..to that falls in piece i
    function within(i, from, to) { return i < from[0] || i > to[0] ? null : [i === from[0] ? from[1] : 0, i === to[0] ? to[1] : 1e9] }
    function tidy(t) { return t.replace(/[\u2028\u2029]/g, "\n").replace(/\u00a0/g, " ").replace(/\ufffc/g, "") }
    function plain(block) { return (block.marker ? block.marker + " " : "") + tidy((block.html || "").replace(/<\/t[dh]>/g, "\t").replace(/<\/tr>|<br>/g, "\n").replace(/<[^>]+>/g, "").replace(/&nbsp;/g, " ").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&")).trim() }
    function pickArticle(a, b) {
        if (b.i < a.i || b.i === a.i && b.p < a.p) [a, b] = [b, a]
        sel = { from: a, to: b }
        if (a.i === b.i) { selText = tidy(a.text.slice(a.p, b.p)); return }
        var out = [tidy(a.text.slice(a.p))]
        for (var i = a.i + 1; i < b.i; i++) out.push(plain(page.blocks[i]))
        selText = out.concat(tidy(b.text.slice(0, b.p))).filter(t => t.trim()).join("\n")
    }
    signal back()
    signal follow(string link)

    function show(p, at) {
        waiting = false; letGo(); finding = false; hits = []; hit = -1; page = null; page = p
        if (!p.contents.length) showContents = false
        Qt.callLater(() => { list.forceActiveFocus(); if (at !== undefined && at !== null) list.contentY = at; else if (p.at > 0) list.positionViewAtIndex(p.at, ListView.Beginning); else list.positionViewAtBeginning() })
    }
    function look(text) {
        if (manual) return app.find(text)
        var want = text.toLowerCase(), out = []
        if (want) for (var i = 0; i < page.blocks.length; i++) if ((page.blocks[i].html || "").replace(/<[^>]+>/g, "").replace(/&amp;/g, "&").replace(/&lt;/g, "<").toLowerCase().includes(want)) out.push(i)
        landed(out)
    }
    function landed(places) { hits = places; hit = -1; if (places.length) next(1) }
    function next(way) { if (!hits.length) return; hit = (hit + way + hits.length) % hits.length; list.positionViewAtIndex(hits[hit], ListView.Center) }
    function find() { finding = true; box.forceActiveFocus(); box.selectAll() }
    function endFind() { finding = false; box.clear(); hits = []; if (manual) { app.find(""); marks.bump() } list.forceActiveFocus() }
    Connections { target: app; function onFound(number, places) { if (number === r.opening && r.finding) { marks.bump(); r.landed(places) } } }
    QtObject { id: marks; property int turn: 0; function bump() { turn++ } }

    Rectangle { anchors.fill: parent; color: Theme.page }
    Column {
        id: top
        width: parent.width; z: 2
        Item {
            width: parent.width; height: 62
            Row {
                id: left
                x: 19; anchors.verticalCenter: parent.verticalCenter; spacing: 12
                Key { text: "Back"; tall: 38; onClicked: r.back() }
                Key { visible: !!r.page && r.page.contents.length > 2; text: "Contents"; tall: 38; solid: r.showContents; onClicked: r.showContents = !r.showContents }
            }
            Say {
                anchors { left: left.right; right: right.left; leftMargin: 20; rightMargin: 20; verticalCenter: parent.verticalCenter }
                caps: true; elide: Text.ElideRight; lineHeight: 1
                text: !r.page ? "Opening…" : r.page.title + (r.page.book && r.page.book !== r.page.title ? "  ·  " + r.page.book : "")
            }
            Row {
                id: right
                anchors { right: parent.right; rightMargin: 19; verticalCenter: parent.verticalCenter } spacing: 14
                Say { visible: r.manual && r.width > 900; anchors.verticalCenter: parent.verticalCenter; lineHeight: 1; caps: true; color: Theme.soft; text: r.manual ? "Page " + (Math.max(0, sheets.now) + 1) + " of " + r.page.sizes.length : "" }
                Key { text: r.keptPage ? "Saved" : r.manual ? "Save page" : "Save"; tall: 38; visible: !!r.base; solid: !!r.keptPage; onClicked: r.keepPage() }
                Key { text: "Find"; tall: 38; visible: !!r.page; solid: r.finding; onClicked: r.finding ? r.endFind() : r.find() }
                ThemeSwitch { visible: r.width > 760; anchors.verticalCenter: parent.verticalCenter }
            }
        }
        Item {
            width: parent.width; height: r.finding ? 54 : 0; visible: r.finding; clip: true
            Row {
                x: 19; y: 4; spacing: 12
                Rectangle {
                    width: Math.min(380, r.width - 330); height: 40; color: "transparent"; border.width: 2; border.color: Theme.ink
                    TextInput { id: box; anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; verticalAlignment: TextInput.AlignVCenter; clip: true; color: Theme.ink; selectionColor: Theme.ink; selectedTextColor: Theme.paper; font.family: Theme.box; font.pixelSize: 16
                        Accessible.name: "Find on this page"
                        property string done: ""
                        onTextChanged: pause.restart()
                        Timer { id: pause; interval: 250; onTriggered: if (r.finding) { box.done = box.text; r.look(box.text.trim()) } }
                        Keys.onReturnPressed: e => r.next(e.modifiers & Qt.ShiftModifier ? -1 : 1)
                        Keys.onEscapePressed: r.endFind() }
                }
                Key { text: "Next"; tall: 40; enabled: r.hits.length > 0; onClicked: r.next(1) }
                Say { height: 40; verticalAlignment: Text.AlignVCenter; lineHeight: 1; text: !box.text ? "" : r.hits.length ? (r.hit + 1) + " of " + r.hits.length : !r.manual ? "Not on this page" : r.page.searchable ? "Not in this manual" : "This manual is a scan, so its words cannot be searched"; color: Theme.soft }
            }
        }
        Dots { width: parent.width }
    }

    // contents: beside the page when there is room, over it when there is not
    Rectangle {
        id: side
        visible: r.showContents && !!r.page && r.page.contents.length > 0; z: 1; y: top.height; width: Math.min(340, r.width * .8); height: parent.height - y; color: Theme.page
        ListView {
            id: heads
            anchors.fill: parent; anchors.margins: 10; clip: true; model: r.page ? r.page.contents : []; acceptedButtons: Qt.NoButton; boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: Bar {}
            delegate: Press {
                id: head
                required property var modelData
                width: heads.width - 12; text: modelData.text
                onClicked: { r.list.positionViewAtIndex(modelData.at, ListView.Beginning); if (!r.roomy) r.showContents = false }
                contentItem: Say { text: head.text; wrapMode: Text.Wrap; font.pixelSize: 14; leftPadding: 10 + (Math.max(0, head.modelData.level - (r.manual ? 1 : 2))) * 16; rightPadding: 8; topPadding: 6; bottomPadding: 6; color: head.hovered ? Theme.paper : head.modelData.level > 2 ? Theme.soft : Theme.ink }
                background: Rectangle { color: head.hovered ? Theme.ink : "transparent" }
            }
        }
        Pattern { kind: "updots"; width: 3; anchors { right: parent.right; top: parent.top; bottom: parent.bottom } }
    }

    ListView {
        id: article
        visible: !r.manual && !!r.page; z: 0
        x: side.visible && r.roomy ? side.width : 0; y: top.height; width: parent.width - x; height: parent.height - y; clip: true
        model: r.page && !r.manual ? r.page.blocks : []; cacheBuffer: 3000; acceptedButtons: Qt.NoButton; boundsBehavior: Flickable.StopAtBounds; reuseItems: false
        header: Item { height: 26 } footer: Item { height: 110 }
        ScrollBar.vertical: Bar {}
        readonly property real column: Math.min(width - 56, 780 * Math.max(1, Math.min(1.5, Theme.zoom)))
        delegate: Item {
            required property var modelData
            required property int index
            readonly property alias piece: piece
            width: article.width; height: piece.implicitHeight
            Block { id: piece; x: (parent.width - width) / 2; width: article.column; height: implicitHeight; block: modelData; own: false
                picked: r.sel && r.sel.from && !r.manual ? r.within(parent.index, [r.sel.from.i, r.sel.from.p], [r.sel.to.i, r.sel.to.p]) : null
                marks: r.manual ? [] : r.lines.map(s => { var w = s.place.from ? r.within(parent.index, s.place.from, s.place.to) : null; return w ? { from: w[0], to: w[1], id: s.id } : null }).filter(m => m)
                hit: r.finding && !r.manual ? box.done.trim() : ""; onFollow: link => r.follow(link) }
        }
        Keys.onPressed: e => r.keys(e, article)
    }

    ListView {
        id: sheets
        visible: r.manual; x: article.x; y: top.height; width: article.width; height: article.height; clip: true
        model: r.manual ? r.page.sizes : []; spacing: 14; cacheBuffer: height; acceptedButtons: Qt.NoButton; boundsBehavior: Flickable.StopAtBounds
        header: Item { height: 18 } footer: Item { height: 60 }
        ScrollBar.vertical: Bar {}
        readonly property int now: { var i = indexAt(width / 2, contentY + height * .4); return i < 0 ? Math.max(0, indexAt(width / 2, contentY + height * .4 + 16)) : i }
        readonly property real column: Math.min(width - 40, 900 * Theme.zoom)
        contentWidth: Math.max(width, 900 * Theme.zoom)
        delegate: Item {
            id: sheet
            required property var modelData
            required property int index
            width: sheets.width; height: sheets.column * modelData.h / modelData.w
            Rectangle { anchors.fill: leaf; color: Theme.dark ? "#b9b4aa" : "#d9cfc2" }
            Image {
                id: leaf
                width: sheets.column; height: parent.height; x: (parent.width - width) / 2; asynchronous: true; cache: false; retainWhileLoading: true
                source: `image://sheet/${Theme.dark ? "dark" : "light"}/${r.opening}/${sheet.index}/${Math.round(sheets.column * Theme.dots)}/${marks.turn}`
                Accessible.role: Accessible.Graphic; Accessible.name: "Page " + (sheet.index + 1)
            }
            component Strokes: Repeater {
                property color tone
                property real strength
                Rectangle { required property var modelData; x: leaf.x + modelData[0] * leaf.width - 1; y: modelData[1] * leaf.height - 1; width: (modelData[2] - modelData[0]) * leaf.width + 2; height: (modelData[3] - modelData[1]) * leaf.height + 2; color: tone; opacity: strength }
            }
            Strokes { tone: "#8a6f45"; strength: .38; model: r.lines.reduce((all, s) => all.concat(s.place.boxes && s.place.boxes[sheet.index] || []), []) }
            Strokes { tone: "#1a1310"; strength: .4; model: r.sel && r.sel.boxes && r.sel.boxes[sheet.index] || [] }
        }
        Keys.onPressed: e => r.keys(e, sheets)
    }

    // The mouse on the page: drag to pick text across paragraphs and pages, click for links, pictures and highlights.
    MouseArea {
        id: hand
        property var start: null
        property point down
        property bool dragging: false
        property bool twice: false
        x: article.x; y: article.y; width: article.width - 14; height: article.height; visible: !!r.page
        onVisibleChanged: dragging = false
        function under(px, py) {
            var view = r.list, y = py + view.contentY, x = px + view.contentX, i = view.indexAt(view.width / 2, y)
            if (i < 0) i = view.indexAt(view.width / 2, y + 16)
            if (i < 0) { i = y < 0 ? 0 : view.count - 1 }
            var item = view.itemAtIndex(i)
            if (!item) return null
            if (r.manual) { var wide = sheets.column; return { page: i, x: (x - (item.width - wide) / 2) / wide, y: (y - item.y) / item.height } }
            var p = item.piece, bx = x - p.x, by = y - item.y
            return { i: i, p: p.spotAt(bx, by), text: p.plain(), piece: p, bx: bx, by: by }
        }
        function stretch() {
            var end = under(mouseX, Math.max(2, Math.min(height - 2, mouseY)))
            if (!end || !start) return
            if (r.manual) { var got = app.pick([start.page, start.x, start.y], [end.page, end.x, end.y]); r.sel = { boxes: got.boxes }; r.selText = got.text }
            else r.pickArticle(start, end)
        }
        onPressed: m => {
            var u = under(m.x, m.y)
            if (!u || !r.manual && u.piece.grabs(u.bx, u.by)) { m.accepted = false; return }
            r.list.cancelFlick(); start = u; down = Qt.point(m.x, m.y); dragging = false; twice = false
            r.list.forceActiveFocus()
        }
        onPositionChanged: m => { if (!pressed || twice) return; if (!dragging && Math.abs(m.x - down.x) + Math.abs(m.y - down.y) > 6) { dragging = true; r.touched = null } if (dragging && !soon.running) soon.start() }
        onReleased: { if (dragging) { stretch(); if (!r.selText.trim()) { r.letGo(); if (r.manual && !r.page.searchable) r.told("This page is a scan, so its text cannot be picked. Save the page instead.") } } dragging = false }
        onCanceled: dragging = false
        onClicked: m => {
            if (Math.abs(m.x - down.x) + Math.abs(m.y - down.y) > 6 || twice) return
            var u = under(m.x, m.y); r.letGo()
            if (!u) return
            if (r.manual) { r.touched = r.lines.find(s => (s.place.boxes && s.place.boxes[u.page] || []).some(b => u.x >= b[0] && u.x <= b[2] && u.y >= b[1] && u.y <= b[3])) || null; return }
            var link = u.piece.linkAt(u.bx, u.by)
            if (link) return r.follow(link)
            if (u.piece.kind === "image" && u.piece.pictureAt(u.bx, u.by)) return r.follow("zoom:" + u.piece.block.pic)
            var id = u.piece.markAt(u.p); if (id) r.touched = r.lines.find(s => s.id === id) || null
        }
        onDoubleClicked: m => {
            twice = true
            var u = under(m.x, m.y); if (!u) return
            if (r.manual) { var got = app.pick([u.page, u.x, u.y], [u.page, u.x, u.y]); r.sel = { boxes: got.boxes }; r.selText = got.text; return }
            if (!u.piece.editor) return
            var w = u.piece.wordAt(u.p); r.pickArticle({ i: u.i, p: w[0], text: u.text }, { i: u.i, p: w[1], text: u.text })
        }
        Timer { id: soon; interval: 30; onTriggered: if (hand.dragging) hand.stretch() }
        // holding the mouse at the edge keeps the page moving
        Timer { interval: 30; repeat: true; running: hand.dragging && (hand.mouseY < 24 || hand.mouseY > hand.height - 24)
            onTriggered: { var v = r.list, step = hand.mouseY < 24 ? hand.mouseY - 24 : hand.mouseY - hand.height + 24; v.contentY = Math.max(v.originY, Math.min(Math.max(v.originY, v.originY + v.contentHeight - v.height), v.contentY + Math.max(-40, Math.min(40, step)))); hand.stretch() } }
    }

    // what to do with the picked text
    Rectangle {
        visible: !hand.dragging && (r.selText.trim() !== "" || !!r.touched); z: 3
        anchors { bottom: parent.bottom; left: parent.left; right: parent.right } height: 66; color: Theme.page
        MouseArea { anchors.fill: parent }
        Dots { width: parent.width }
        Row {
            anchors.centerIn: parent; anchors.verticalCenterOffset: 1; spacing: 12
            Key { tall: 40; solid: true; visible: !!r.base; text: r.touched ? "Remove highlight" : "Highlight"; onClicked: { if (r.touched) { app.unsave(r.touched.id); r.letGo() } else r.highlight() } }
            Key { tall: 40; text: "Copy"; onClicked: r.copyPick() }
            Say { visible: !r.touched && r.width > 560; anchors.verticalCenter: parent.verticalCenter; lineHeight: 1; color: Theme.soft; text: r.words + (r.words === 1 ? " word" : " words") }
        }
    }
    signal told(string text)

    function keys(e, view) {
        var far = view.height * .88, last = Math.max(view.originY, view.originY + view.contentHeight - view.height)
        function to(y) { view.contentY = Math.max(view.originY, Math.min(last, y)); e.accepted = true }
        if (e.key === Qt.Key_Down) to(view.contentY + 70); else if (e.key === Qt.Key_Up) to(view.contentY - 70)
        else if (e.key === Qt.Key_PageDown || e.key === Qt.Key_Space && !(e.modifiers & Qt.ShiftModifier)) to(view.contentY + far); else if (e.key === Qt.Key_PageUp || e.key === Qt.Key_Space) to(view.contentY - far)
        else if (e.key === Qt.Key_Home) { view.positionViewAtBeginning(); e.accepted = true } else if (e.key === Qt.Key_End) { view.positionViewAtEnd(); e.accepted = true }
    }
}
