import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Effects
import QtQuick.Window
import "."

ApplicationWindow {
    id: w
    visible: true; width: 1280; height: 860; minimumWidth: 420; minimumHeight: 480; title: "Rainy Day"; color: Theme.paper
    Binding { target: Theme; property: "dots"; value: w.Screen.devicePixelRatio }

    // ---- moving around: a simple pile of places, the top one is on screen
    property var trail: []
    property var here: ({ view: "home" })
    readonly property bool reading: here.view === "page"
    function go(place) { here.scroll = reading ? reader.list.contentY : home.scroll; trail = trail.concat([here]); arrive(place) }
    function back() {
        if (reading && (reader.sel || reader.touched)) return reader.letGo()
        if (reader.finding && reading) return reader.endFind()
        if (!trail.length) return
        var place = trail[trail.length - 1]; trail = trail.slice(0, -1); arrive(place, true)
    }
    function arrive(place, returning) {
        here = place
        if (place.view === "page") {
            if (returning && place.page) { reader.opening = place.opening; reader.show(place.page, place.scroll); if (place.page.kind === "manual") { reader.waiting = true; pending = { place: place, at: place.scroll }; reader.opening = app.open(place.link, place.words || "") } }
            else { reader.page = null; reader.waiting = true; pending = { place: place }; reader.opening = app.open(place.link, place.words || "") }
        } else home.show(place, returning)
    }
    property var pending: ({})
    function say(text) { toast.say(text) }
    Component.onCompleted: app.startupNews()
    Connections {
        target: app
        function onTold(text) { toast.say(text) }
        function onPageReady(number, page) { if (number === reader.opening) { pending.place.page = page; pending.place.opening = number; reader.show(page, pending.at) } }
    }
    function follow(link, words) {
        if (link.startsWith("web:")) return toast.say("That link goes to the internet, so it is not in the library.")
        if (link.startsWith("zoom:")) { zoomed.pic = link.slice(5).replace(/^ink-/, ""); return }
        // a link to a spot on the page already open only moves the page
        var spot = link.split("#")
        if (reading && spot.length > 1 && here.link && here.link.split("#")[0] === spot[0] && reader.page && reader.page.kind === "article") { here.link = link; pending = { place: here }; reader.opening = app.open(link, ""); return }
        go({ view: "page", link: link, words: words || "" })
    }

    Rectangle { anchors.fill: parent; color: Theme.paper }
    Pattern { kind: "grid"; colour: Theme.grid; anchors.fill: parent; visible: !Theme.plain }

    // everything that is lit throws a soft glow around itself, like a screen in a dark room
    MultiEffect { source: home; anchors.fill: home; visible: home.visible && !Theme.plain && glows; blurEnabled: true; blurMax: 20; blur: 1; brightness: 1; colorization: 1; colorizationColor: Theme.glow; opacity: Theme.glowing; autoPaddingEnabled: false }
    readonly property bool glows: GraphicsInfo.api !== GraphicsInfo.Software
    Home { id: home; anchors.fill: parent; visible: !w.reading; layer.enabled: visible && w.glows && !Theme.plain; onOpen: (link, words) => w.follow(link, words); onVisit: place => w.go(place); onReset: { w.trail = []; w.arrive({ view: "home" }) } }
    Reader { id: reader; anchors.fill: parent; visible: w.reading; onBack: w.back(); onFollow: link => w.follow(link, ""); onTold: text => toast.say(text) }

    // one picture, as large as the window allows
    Rectangle {
        id: zoomed
        property string pic: ""
        visible: pic !== ""; anchors.fill: parent; color: Theme.page
        Image { anchors.fill: parent; anchors.margins: 30; asynchronous: true; mipmap: true; fillMode: Image.PreserveAspectFit; source: zoomed.pic ? "image://pic/" + (Theme.dark ? "dark" : "light") + "/" + zoomed.pic : "" }
        TapHandler { onTapped: zoomed.pic = "" }
        Key { text: "Close"; tall: 38; x: 19; y: 12; onClicked: zoomed.pic = "" }
    }

    Tube { anchors.fill: parent; reading: w.reading }

    Rectangle {
        id: toast
        function say(text) { words.text = text; opacity = 1; gone.restart() }
        opacity: 0; visible: opacity > 0; anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 24 }
        width: Math.min(w.width * .9, words.implicitWidth + 44); height: words.height + 26; color: Theme.ink
        Say { id: words; anchors.centerIn: parent; width: Math.min(implicitWidth, w.width * .9 - 44); wrapMode: Text.Wrap; color: Theme.paper }
        Timer { id: gone; interval: 3500; onTriggered: toast.opacity = 0 }
    }

    Shortcut { sequences: ["Escape"]; onActivated: zoomed.pic ? zoomed.pic = "" : w.back() }
    Shortcut { sequences: [StandardKey.Back, "Alt+Left"]; onActivated: w.back() }
    Shortcut { sequences: [StandardKey.Find]; onActivated: w.reading ? reader.find() : home.focusField() }
    Shortcut { sequences: ["Ctrl++", "Ctrl+="]; onActivated: { app.textSize += .1; toast.say("Reading size " + Math.round(app.textSize * 100) + "%") } }
    Shortcut { sequences: ["Ctrl+-"]; onActivated: { app.textSize -= .1; toast.say("Reading size " + Math.round(app.textSize * 100) + "%") } }
    Shortcut { sequences: ["Ctrl+0"]; onActivated: { app.textSize = 1; toast.say("Reading size 100%") } }
    Shortcut { sequences: [StandardKey.Save]; enabled: w.reading; onActivated: reader.keepPage() }
    Shortcut { sequences: ["Ctrl+H"]; enabled: w.reading; onActivated: reader.highlight() }
    Shortcut { sequences: [StandardKey.Copy]; enabled: w.reading && (reader.selText !== "" || !!reader.touched); onActivated: reader.copyPick() }
    Shortcut { sequences: ["F11"]; onActivated: w.visibility = w.visibility === Window.FullScreen ? Window.Windowed : Window.FullScreen }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.BackButton; onClicked: w.back() }
}
