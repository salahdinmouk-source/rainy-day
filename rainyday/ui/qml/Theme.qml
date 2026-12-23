pragma Singleton
import QtQuick

// Every colour and size in one place. A solid block means "press this" or "this one is on"; pink is only for emergencies and trouble.
QtObject {
    readonly property bool dark: app.dark
    readonly property bool calm: app.calm
    readonly property bool plain: app.plain
    readonly property string box: boxFamily
    readonly property real zoom: app.textSize          // reading size, chosen by the reader
    property real dots: 1          // screen dots per unit
    readonly property color paper: dark ? "#050505" : "#bfb2a2"
    readonly property color page: dark ? "#050505" : "#c6baab"
    readonly property color ink: dark ? "#e8e6e1" : "#1a1310"
    readonly property color soft: dark ? "#a5a29c" : "#463d34"
    readonly property color cell: dark ? "#55534f" : "#1a1310"
    readonly property color mark: dark ? "#3c3a37" : "#a39584"
    readonly property color alert: dark ? "#ff3d74" : "#860a2e"
    readonly property color glow: dark ? "#e8e6e1" : "#fff3de"
    readonly property real glowing: dark ? .5 : .75
    readonly property string grid: dark ? "0effffff" : "12463728"
    readonly property string scan: dark ? "3d000000" : "123c2a19"
    readonly property string edge: dark ? "73000000" : "3d3c2a19"
    readonly property color band: dark ? "#09e8e6e1" : "#29fff6e6"
    function hex(c) { return String(c).replace("#", "").padStart(8, "f") }
    // colours that only the current theme knows are filled in just before text is shown
    function dress(html) {
        // Raised or lowered text pulls every underline on its line up with it, which looks like crossed-out words.
        // The reader already avoids most of it; where some is left, links are shaded instead of underlined.
        var shaded = /<su[bp]>/.test(html) ? `background-color:${mark};text-decoration:none;` : ""
        return html.replace(/<a cite /g, `<a style="background-color:${ink};color:${paper};text-decoration:none" `).replace(/<a href/g, `<a style="color:${ink};${shaded}" href`)
            .replace(/<note>/g, `<span style="font-size:${Math.round(12 * zoom)}px">`).replace(/<\/note>/g, "</span>").replace(/<mark>/g, `<span style="background-color:${mark}">`).replace(/<\/mark>/g, "</span>")
            .replace(/<hit>/g, `<span style="background-color:${ink};color:${paper}">`).replace(/<\/hit>/g, "</span>")
            .replace(/<code>/g, `<code style="font-family:Consolas">`).replace(/src="pic:/g, `src="image://pic/${dark ? "dark" : "light"}/`)
    }
}
