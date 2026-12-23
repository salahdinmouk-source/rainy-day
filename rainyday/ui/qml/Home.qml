import QtQuick
import QtQuick.Controls.Basic
import "."

// The front of the program: the search field, the topics, and below them either shortcuts and the shelf, the results, or the answers.
Item {
    id: h
    property string view: "home"
    property string topic: ""
    property string peek: ""             // topic under the mouse
    property int searching: 0
    property var results: []
    property string note: ""
    property string fixed: ""            // the question as it was understood, when it held typing mistakes
    property bool answering: false
    property alias scroll: flick.contentY
    readonly property bool narrow: width < 640
    readonly property bool middle: width < 992
    readonly property bool ready: app.ready
    property var gone: []                // removed while looking at the saved page, so they can be put back
    // everything saved, gathered per article or manual, newest first
    readonly property var kept: {
        if (view !== "saved") return []
        var all = app.saved.concat(gone.filter(g => !app.saved.some(s => s.id === g.id))).sort((a, b) => b.id - a.id), by = {}, out = []
        all.forEach(s => { var k = s.link.split("#")[0]; if (!by[k]) out.push(by[k] = { link: k, title: s.title, book: s.book, items: [] }); by[k].items.push(s) })
        out.forEach(g => g.items.sort((a, b) => a.kind !== b.kind ? (a.kind === "page" ? -1 : 1) : a.page - b.page || (a.place && a.place.from && b.place && b.place.from ? a.place.from[0] - b.place.from[0] || a.place.from[1] - b.place.from[1] : a.id - b.id)))
        return out
    }
    signal open(string link, string words)
    signal visit(var place)
    signal reset()

    readonly property var urgent: [["Stop heavy bleeding", "control bleeding direct pressure tourniquet"], ["Treat a burn", "burns first aid"], ["Splint a broken leg", "splint leg fracture"], ["Spot dehydration", "signs of dehydration"], ["Make water safe to drink", "purify drinking water disinfection"]]
    readonly property var everyday: [["Build a shelter", "survival shelter"], ["Start a fire", "fire starting tinder"], ["Store food for months", "drying preserving food storage"], ["Grow potatoes", "growing potatoes"], ["Charge a battery from the sun", "solar panel battery charge controller"]]

    function focusField() { field.forceActiveFocus(); field.selectAll() }
    function show(place, returning) {
        view = place.view; if (place.topic !== undefined) topic = place.topic
        if (view === "search") { field.text = place.text; if (returning && place.results) { results = place.results; note = place.note; fixed = place.fixed || "" } else { results = []; note = "Searching…"; fixed = ""; searching = app.search(place.text, topic, !!place.exact); w.here.number = searching } }
        else if (view === "home") { field.text = ""; title.settle() }
        else if (view === "saved" && !returning) { field.text = ""; gone = [] }
        Qt.callLater(() => { flick.contentY = returning ? place.scroll || 0 : 0; if (!returning) field.forceActiveFocus() })
    }
    function search(text) { text = text.trim(); if (text && ready) visit({ view: "search", text: text, topic: topic }) }
    function ask() {
        if (answering) return app.stop()
        var q = field.text.trim()
        if (!q) return field.forceActiveFocus()
        talk.append({ question: q, number: 0, stage: 0, looked: "", problem: "", blocks: "[]", sources: "[]", finished: false })
        if (view !== "ask") visit({ view: "ask" })
        talk.setProperty(talk.count - 1, "number", app.ask(q, topic)); answering = true; field.text = ""
        Qt.callLater(() => { var last = answers.itemAt(talk.count - 1); if (last) flick.contentY = Math.min(last.mapToItem(page, 0, 0).y - 12, Math.max(0, flick.contentHeight - flick.height)) })
    }
    function choose(t) { topic = t; if (view === "search") visit({ view: "search", text: w.here.text, topic: t, exact: !!w.here.exact }) }
    ListModel { id: talk }
    Connections {
        target: app
        function onSearched(number, results, problem, fixed) {
            if (number !== h.searching) return
            h.results = results; h.fixed = fixed
            h.note = problem || (results.length ? "" : "Nothing found. Try fewer or simpler words" + (h.topic ? ", or look in Everything." : "."))
            if (w.here.view === "search") { w.here.results = results; w.here.note = h.note; w.here.fixed = fixed }
        }
        function onAsked(number, what, details) {
            for (var i = talk.count - 1; i >= 0; i--) if (talk.get(i).number === number || talk.get(i).number === 0) break
            if (i < 0) return
            var set = (k, v) => talk.setProperty(i, k, v)
            if (what === "searches") { set("stage", 1); set("looked", details.join(", ")) }
            else if (what === "sources") set("stage", 2)
            else if (what === "answer") set("blocks", JSON.stringify(details))
            else if (what === "error") set("problem", details)
            else if (what === "stopped") set("problem", "Stopped.")
            else if (what === "done") { set("sources", JSON.stringify(details)); set("finished", true); if (i === talk.count - 1) h.answering = false }
        }
        function onLibraryChanged() { if (app.ready) { title.settle(); field.forceActiveFocus() } }
    }

    Flickable {
        id: flick
        anchors.fill: parent; contentWidth: width; contentHeight: page.height + 90; acceptedButtons: Qt.NoButton; boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: Bar {}
        Column {
            id: page
            readonly property real side: h.narrow ? 16 : 24
            width: Math.min(flick.width, 1168) - 2 * side; x: Math.max(side, (flick.width - width) / 2); topPadding: 19

            // name and state
            Dots { width: parent.width }
            Item {
                width: parent.width; height: h.narrow ? 78 : 58
                Press { id: name; text: "Rainy Day"; y: (58 - height) / 2; onClicked: { app.forget(); talk.clear(); h.answering = false; h.topic = ""; h.reset() } contentItem: Say { text: name.text; caps: true; font.bold: true; lineHeight: 1 } }
                Say {
                    x: h.narrow ? 0 : name.width + 18; y: h.narrow ? 54 : (58 - height) / 2; caps: true; lineHeight: 1; font.pixelSize: h.narrow ? 14 : 16
                    text: (h.narrow ? "" : "•  ") + (!app.ready ? "Opening the library…" : [app.books.length + " books", app.books.reduce((n, b) => n + b.pages, 0).toLocaleString(Qt.locale("en_US"), "f", 0) + " pages", app.ml ? "ML ready" : "No ML, search only"].join("  •  "))
                }
                Row {
                    anchors.right: parent.right; y: (58 - height) / 2; spacing: 12
                    Key { tall: 31; implicitWidth: savedWord.width + 28; text: "Saved" + (app.saved.length ? " " + app.saved.length : ""); solid: h.view === "saved"; onClicked: if (h.view !== "saved") h.visit({ view: "saved" })
                        TextMetrics { id: savedWord; font.family: Theme.box; font.pixelSize: 16; text: ("Saved" + (app.saved.length ? " " + app.saved.length : "")).toUpperCase() } }
                    ThemeSwitch {}
                }
            }
            Dots { width: parent.width }

            // the picture, the question, the field
            Item {
                width: parent.width; height: h.view !== "home" ? form.y + form.height : Math.max(form.y + form.height, h.narrow ? 0 : pictures.height + 22)
                Item {
                    id: pictures
                    visible: h.view === "home"; width: h.narrow ? 230 : h.middle ? 224 : 320; height: width; y: h.narrow ? 12 : 22; x: h.narrow ? (parent.width - width) / 2 : 0
                    readonly property string wanted: h.peek || h.topic
                    Hologram { width: parent.width; visible: !pictures.wanted; running: h.visible && h.view === "home" && w.visibility !== 3 && flick.contentY < 420 }
                    Loader { active: !!pictures.wanted; property string name: pictures.wanted; anchors.centerIn: parent; onNameChanged: { active = false; active = Qt.binding(() => !!pictures.wanted) }
                        sourceComponent: Art { width: pictures.width * .76; name: pictures.wanted; build: true } }
                }
                Column {
                    id: form
                    x: h.view !== "home" || h.narrow ? 0 : pictures.width + (h.middle ? 26 : 45); width: parent.width - x
                    y: h.view !== "home" ? 26 : h.narrow ? pictures.y + pictures.height + 14 : Math.max(22, 22 + (pictures.height - height) / 2); spacing: 22
                    Settling { id: title; visible: h.view === "home"; width: parent.width; text: "What do you need to know?"; font.pixelSize: h.narrow ? 24 : h.middle ? 28 : 34; font.letterSpacing: -.5; lineHeight: 1.15; wrapMode: Text.Wrap; fringe: true; play: false }
                    Grid {
                        id: controls
                        width: parent.width; columns: h.narrow ? 1 : 2; spacing: 12
                        Rectangle {
                            width: h.narrow ? parent.width : parent.width - keys.width - 12; height: Math.max(60, Math.min(180, field.contentHeight + 32)); color: "transparent"; border.width: field.activeFocus ? 3 : 2; border.color: Theme.ink
                            Say { text: ">"; x: 16; y: 18; font.pixelSize: 18; lineHeight: 1 }
                            Flickable {
                                id: inner
                                anchors { fill: parent; leftMargin: 38; rightMargin: 14; topMargin: 18; bottomMargin: 10 } clip: true; contentHeight: field.contentHeight; acceptedButtons: Qt.NoButton; boundsBehavior: Flickable.StopAtBounds
                                TextEdit {
                                    id: field
                                    width: inner.width; height: Math.max(inner.height, contentHeight); focus: true; wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText; color: Theme.ink; selectionColor: Theme.ink; selectedTextColor: Theme.paper; font.family: Theme.box; font.pixelSize: 18; selectByMouse: true
                                    Accessible.name: "Search or ask a question"
                                    onCursorRectangleChanged: { var c = cursorRectangle; if (c.y < inner.contentY) inner.contentY = c.y; else if (c.y + c.height > inner.contentY + inner.height) inner.contentY = c.y + c.height - inner.height }
                                    Keys.onPressed: e => { if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && !(e.modifiers & Qt.ShiftModifier)) { e.accepted = true; h.search(text) } else if (e.key === Qt.Key_Tab) { e.accepted = true; nextItemInFocusChain().forceActiveFocus(Qt.TabFocusReason) } }
                                    cursorDelegate: Rectangle { id: caret; width: 9; color: Theme.ink; visible: field.activeFocus; SequentialAnimation on opacity { running: caret.visible && !Theme.calm; loops: Animation.Infinite; PropertyAction { value: .75 } PauseAnimation { duration: 550 } PropertyAction { value: 0 } PauseAnimation { duration: 450 } } }
                                    Say { visible: !field.text; text: "Make river water safe to drink"; font.pixelSize: 18; lineHeight: 1; color: Theme.soft; x: 12; width: field.width - 12; elide: Text.ElideRight }
                                    HoverHandler { cursorShape: Qt.IBeamCursor }
                                }
                            }
                        }
                        Row {
                            id: keys
                            spacing: 12
                            readonly property real each: h.narrow ? (controls.width - 12) / 2 : 0
                            Key { text: "Search"; solid: true; width: keys.each || implicitWidth; enabled: app.ready; onClicked: h.search(field.text) }
                            Key { text: h.answering ? "Stop" : "Ask"; width: keys.each || implicitWidth; enabled: app.ready && (app.ml || h.answering); onClicked: h.ask() }
                        }
                    }
                    Say { visible: app.ready && !app.ml; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: 14; color: Theme.soft; text: "Ask needs an ML model running on this computer. Search works without it." }
                }
            }

            // topics, like the times of day on a forecast
            Item { width: 1; height: 27 }
            Dots { width: parent.width }
            Item { width: 1; height: 27 }
            Grid {
                id: filters
                readonly property var all: [{ id: "", name: "Everything", count: app.books.length }].concat(app.topics)
                visible: app.ready && h.view !== "saved"; width: parent.width; columnSpacing: 6; rowSpacing: 6; columns: h.narrow ? 3 : h.middle ? 4 : Math.min(all.length, Math.floor((width + 6) / 121))
                Repeater {
                    model: filters.all
                    Press {
                        id: t
                        required property var modelData
                        required property int index
                        readonly property bool on: h.topic === modelData.id
                        text: modelData.name; width: (filters.width - (filters.columns - 1) * 6) / filters.columns; height: h.view === "home" ? 146 : 52
                        Accessible.checkable: true; Accessible.checked: on
                        onClicked: h.choose(modelData.id)
                        onHoveredChanged: h.peek = hovered && h.view === "home" ? modelData.id : ""
                        background: Rectangle { color: t.on ? Theme.ink : "transparent"; border.width: t.hovered && !t.on ? 2 : 0; border.color: Theme.ink
                            Rectangle { visible: t.index % filters.columns > 0; x: -4; y: h.view === "home" ? 18 : 16; width: 2; height: 12; color: Theme.ink } }
                        contentItem: Item {
                            Say { id: label; width: parent.width - 8; x: 4; y: h.view === "home" ? 8 : 0; height: h.view === "home" ? 38 : parent.height; caps: true; text: t.modelData.name; font.pixelSize: h.narrow ? 12 : 14; lineHeight: 1.1; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; color: t.on ? Theme.paper : Theme.ink }
                            Art { visible: h.view === "home"; width: 64; y: 48; anchors.horizontalCenter: parent.horizontalCenter; name: t.modelData.id; colour: t.on ? Theme.paper : Theme.ink }
                            Say { visible: h.view === "home"; y: 120; anchors.horizontalCenter: parent.horizontalCenter; caps: true; font.pixelSize: h.narrow ? 12 : 14; lineHeight: 1; text: t.modelData.count + (t.modelData.count === 1 ? " book" : " books"); color: t.on ? Theme.paper : Theme.soft }
                        }
                    }
                }
            }

            // no books: say what to do
            Column {
                visible: app.ready && !app.books.length; width: parent.width; topPadding: 10; spacing: 8
                Say { width: parent.width; wrapMode: Text.Wrap; color: Theme.alert; text: "No books were found." }
                Say { width: parent.width; wrapMode: Text.Wrap; text: "Close this and double-click \"Get the books\", in the same folder as the program.\n\nBooks you already have (.zim files) belong here:\n" + app.folder }
            }

            // shortcuts
            Column {
                visible: h.view === "home" && !h.topic && app.books.length > 0; width: parent.width
                Item { width: 1; height: 27 }
                Dots { width: parent.width }
                Item { width: 1; height: 27 }
                Grid {
                    id: two
                    width: parent.width; columns: h.narrow ? 1 : 2; columnSpacing: 72; rowSpacing: 26
                    Repeater {
                        model: [{ name: "Emergency", rows: h.urgent, alert: true }, { name: "Getting by", rows: h.everyday, alert: false }]
                        Column {
                            id: list
                            required property var modelData
                            width: (two.width - (two.columns - 1) * 72) / two.columns
                            Say { caps: true; font.bold: true; text: list.modelData.name; color: list.modelData.alert ? Theme.alert : Theme.ink; bottomPadding: 8 }
                            Repeater {
                                model: list.modelData.rows
                                Press {
                                    id: s
                                    required property var modelData
                                    x: -10; width: list.width + 20; height: 40; text: modelData[0]
                                    onClicked: h.visit({ view: "search", text: modelData[1], topic: "" })
                                    background: Rectangle { color: s.hovered ? Theme.ink : "transparent" }
                                    contentItem: Item { Say { x: 10; anchors.verticalCenter: parent.verticalCenter; lineHeight: 1; text: s.text; color: s.hovered ? Theme.paper : Theme.ink } Say { anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } lineHeight: 1; text: "→"; color: s.hovered ? Theme.paper : Theme.ink } }
                                }
                            }
                        }
                    }
                }
            }

            // the shelf
            Column {
                visible: h.view === "home" && app.books.length > 0; width: parent.width
                Item { width: 1; height: 27 }
                Dots { width: parent.width }
                Say { topPadding: 27; bottomPadding: 16; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: 14; color: Theme.soft; text: "Pages in each book. Every block means four times more." }
                Row {
                    id: shelf
                    readonly property var groups: app.topics.filter(t => !h.topic || t.id === h.topic)
                    readonly property int sides: h.topic || h.middle ? 1 : 2
                    // two columns of about the same height
                    readonly property var halves: { if (sides === 1) return [groups]; var left = [], right = [], a = 0, all = groups.reduce((n, g) => n + g.count + 1.6, 0); groups.forEach(g => { if (a < all / 2 - 1) { left.push(g); a += g.count + 1.6 } else right.push(g) }); return [left, right] }
                    width: parent.width; spacing: 72
                    Repeater {
                        model: shelf.halves
                        Column {
                            id: half
                            required property var modelData
                            width: (shelf.width - (shelf.sides - 1) * 72) / shelf.sides; spacing: 19
                            Repeater {
                                model: half.modelData
                                Column {
                                    id: group
                                    required property var modelData
                                    width: half.width
                                    Say { visible: !h.topic; caps: true; font.pixelSize: 14; color: Theme.soft; text: group.modelData.name; bottomPadding: 3 }
                                    Repeater {
                                        model: app.books.filter(b => b.topic === group.modelData.id)
                                        Press {
                                            id: k
                                            required property var modelData
                                            readonly property color front: hovered ? Theme.paper : Theme.ink
                                            x: -10; width: group.width + 20; height: h.topic ? 62 : 33; text: modelData.name; onClicked: h.open(modelData.link, "")
                                            Accessible.description: modelData.about
                                            background: Rectangle { color: k.hovered ? Theme.ink : "transparent" }
                                            contentItem: Item {
                                                Say { x: 10; y: 7; width: parent.width - amount.width - count.width - 50; elide: Text.ElideRight; caps: true; lineHeight: 1; font.pixelSize: h.narrow ? 13 : 16; text: k.modelData.name; color: k.front }
                                                Gauge { id: amount; y: 7; anchors { right: count.left; rightMargin: 14 } on: Math.min(10, Math.max(1, Math.round(Math.log2(k.modelData.pages || 1) / 2))); line: k.front; cell: k.hovered ? Theme.paper : Theme.cell; peak: k.hovered ? Theme.paper : Theme.ink; soft: k.hovered ? Theme.mark : Theme.soft }
                                                Say { id: count; y: 7; width: h.narrow ? 62 : 80; anchors { right: parent.right; rightMargin: 10 } horizontalAlignment: Text.AlignRight; lineHeight: 1; font.pixelSize: h.narrow ? 13 : 16; text: Number(k.modelData.pages).toLocaleString(Qt.locale("en_US"), "f", 0); color: k.front }
                                                Say { visible: !!h.topic; x: 10; y: 32; width: parent.width - 20; elide: Text.ElideRight; font.pixelSize: 14; text: k.modelData.about; color: k.hovered ? Theme.paper : Theme.soft }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                Say { visible: app.broken.length > 0; topPadding: 20; width: parent.width; wrapMode: Text.Wrap; color: Theme.alert; text: "Skipped a damaged file: " + app.broken.join(", ") }
            }

            // results
            Column {
                visible: h.view === "search"; width: Math.min(parent.width, 832)
                Item { width: 1; height: 27 }
                Dots { width: page.width }
                Item { width: 1; height: 27 }
                Column {
                    visible: !!h.fixed; width: parent.width; spacing: 6; bottomPadding: 24
                    Say { width: parent.width; wrapMode: Text.Wrap; text: "Showing results for “" + h.fixed + "”" }
                    Press { id: asTyped; text: "Search for “" + (w.here.text || "") + "” instead"; onClicked: h.visit({ view: "search", text: w.here.text, topic: h.topic, exact: true })
                        contentItem: Say { text: asTyped.text; color: Theme.soft; font.underline: true; width: Math.min(implicitWidth, h.width - 60); elide: Text.ElideRight } }
                }
                Say { visible: !!h.note; width: parent.width; wrapMode: Text.Wrap; text: h.note; color: h.note === "Searching…" ? Theme.soft : Theme.ink }
                Repeater {
                    model: h.view === "search" ? h.results : []
                    Column {
                        id: r
                        required property var modelData
                        required property int index
                        width: parent.width; spacing: 5; bottomPadding: 22
                        Dots { visible: r.index > 0; width: parent.width; colour: Theme.hex(Theme.soft) }
                        Item { visible: r.index > 0; width: 1; height: 13 }
                        Press {
                            id: link
                            text: r.modelData.title; width: Math.min(r.width, heading.implicitWidth); onClicked: h.open(r.modelData.link, r.modelData.words)
                            contentItem: Settling { id: heading; text: link.text; font.pixelSize: 18; font.bold: true; font.underline: link.hovered; wrapMode: Text.Wrap; wait: r.index; steps: 10; play: r.index < 8 }
                        }
                        Say { caps: true; font.pixelSize: 14; color: Theme.soft; text: r.modelData.book + (r.modelData.page ? " : page " + r.modelData.page : "") }
                        Say { width: parent.width; wrapMode: Text.Wrap; textFormat: Text.RichText; text: Theme.dress(r.modelData.snippet) }
                    }
                }
            }

            // saved pages and highlights
            Column {
                visible: h.view === "saved"; width: Math.min(parent.width, 832)
                Say { visible: !h.kept.length; width: parent.width; wrapMode: Text.Wrap; color: Theme.soft; text: "Nothing saved yet. Press Save on a page to keep it, or select some text and press Highlight." }
                Repeater {
                    model: h.kept
                    Column {
                        id: k
                        required property var modelData
                        required property int index
                        width: parent.width; spacing: 6; bottomPadding: 24
                        Dots { visible: k.index > 0; width: parent.width; colour: Theme.hex(Theme.soft) }
                        Item { visible: k.index > 0; width: 1; height: 13 }
                        Press { id: name2; text: k.modelData.title; width: Math.min(k.width, keptTitle.implicitWidth); onClicked: h.open(k.modelData.items[0].link, "")
                            contentItem: Say { id: keptTitle; text: name2.text; font.pixelSize: 18; font.bold: true; font.underline: name2.hovered; wrapMode: Text.Wrap } }
                        Say { visible: !!text; caps: true; font.pixelSize: 14; color: Theme.soft; text: k.modelData.book }
                        Repeater {
                            model: k.modelData.items
                            Item {
                                id: one
                                required property var modelData
                                readonly property bool lost: !app.saved.some(s => s.id === modelData.id)
                                readonly property bool line: modelData.kind === "text"
                                width: k.width; height: Math.max(piece.height, 30) + (line ? 34 : 4)
                                Rectangle { visible: one.line; width: 3; height: piece.height; y: 4; color: Theme.mark }
                                Press {
                                    id: piece
                                    x: one.line ? 18 : 0; y: 4; width: one.line ? parent.width - x : Math.min(implicitWidth, parent.width - 200); opacity: one.lost ? .45 : 1
                                    text: one.line ? one.modelData.text : one.modelData.page ? "Page " + one.modelData.page : "Whole article"; onClicked: h.open(one.modelData.link, "")
                                    contentItem: Say { text: piece.text; textFormat: Text.PlainText; wrapMode: Text.Wrap; maximumLineCount: 10; elide: Text.ElideRight; font.underline: piece.hovered && !one.line }
                                }
                                Row {
                                    x: one.line ? 18 : piece.width + 24; y: one.line ? piece.height + 8 : 6; spacing: 18
                                    component Small: Press { id: small; contentItem: Say { caps: true; font.pixelSize: 14; lineHeight: 1; text: small.text; color: Theme.soft; font.underline: small.hovered } }
                                    Say { visible: one.line && one.modelData.page > 0; caps: true; font.pixelSize: 14; lineHeight: 1; color: Theme.soft; text: "Page " + one.modelData.page }
                                    Small { visible: one.line && !one.lost; text: "Copy"; onClicked: { app.copy(one.modelData.text); w.say("Copied") } }
                                    Small { text: one.lost ? "Put back" : "Remove"; onClicked: { if (one.lost) app.putBack(one.modelData); else { var it = one.modelData; h.gone = h.gone.filter(g => g.id !== it.id).concat([it]); app.unsave(it.id) } } }
                                }
                            }
                        }
                    }
                }
            }

            // questions and answers
            Column {
                visible: h.view === "ask"; width: Math.min(parent.width, 832)
                Item { width: 1; height: 27 }
                Dots { width: page.width }
                Item { width: 1; height: 27 }
                Repeater {
                    id: answers
                    model: talk
                    Column {
                        id: a
                        required property string question
                        required property int stage
                        required property string looked
                        required property string problem
                        required property string blocks
                        required property string sources
                        required property bool finished
                        readonly property var used: JSON.parse(sources)
                        width: parent.width; spacing: 12; bottomPadding: 44
                        Settling { width: parent.width; text: a.question; font.pixelSize: 25; lineHeight: 1.15; wrapMode: Text.Wrap }
                        Column {
                            visible: !a.finished; spacing: 5
                            Repeater {
                                model: ["Choosing words", "Reading the library", "Writing"]
                                Row { required property int index; required property string modelData; spacing: 19
                                    Say { width: 200; caps: true; lineHeight: 1.1; text: modelData; color: index <= a.stage ? Theme.ink : Theme.soft }
                                    Gauge { on: index < a.stage ? 10 : 0; working: index === a.stage } }
                            }
                        }
                        Say { visible: !!a.looked; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: 14; color: Theme.soft; text: "Looked for " + a.looked }
                        Say { visible: !!a.problem; width: parent.width; wrapMode: Text.Wrap; text: a.problem; color: a.problem === "Stopped." ? Theme.soft : Theme.alert }
                        Column {
                            width: parent.width; visible: a.blocks.length > 2
                            Repeater { model: JSON.parse(a.blocks); Block { required property var modelData; width: a.width; height: implicitHeight; block: modelData; onFollow: link => h.open(link, "") } }
                        }
                        Column {
                            visible: a.used.length > 0; width: parent.width; spacing: 4
                            Repeater {
                                model: a.used
                                Press {
                                    id: source
                                    required property var modelData
                                    text: modelData.title; width: a.width; height: 34; onClicked: h.open(modelData.link, "")
                                    contentItem: Row { spacing: 12
                                        Rectangle { width: tag.implicitWidth + 14; height: 24; color: Theme.ink; anchors.verticalCenter: parent.verticalCenter; Say { id: tag; anchors.centerIn: parent; lineHeight: 1; font.pixelSize: 14; text: source.modelData.number; color: Theme.paper } }
                                        Say { width: Math.min(implicitWidth, a.width * .6); elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; lineHeight: 1; text: source.text; font.underline: source.hovered }
                                        Say { width: Math.min(implicitWidth, a.width * .3); elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter; lineHeight: 1; font.pixelSize: 14; color: Theme.soft; text: source.modelData.book + (source.modelData.page ? ", page " + source.modelData.page : "") } }
                                }
                            }
                        }
                        Say { visible: a.finished && a.blocks.length > 2; width: parent.width; wrapMode: Text.Wrap; color: Theme.alert
                            text: a.used.length ? "The ML model can misread a page. Open the source before you act on it, above all for medicine." : "This answer names no source, so don't rely on it." }
                    }
                }
            }
        }
    }
    Component.onCompleted: { if (app.ready) title.settle(); field.forceActiveFocus() }
}
