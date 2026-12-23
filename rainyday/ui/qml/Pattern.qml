import QtQuick
import "."

// A small picture repeated in real screen dots, so it stays sharp at every display zoom.
Item {
    id: p
    property string kind: "dots"
    property string colour: Theme.hex(Theme.ink)
    clip: true
    Image {
        width: Math.ceil(p.width * Theme.dots); height: Math.ceil(p.height * Theme.dots)
        scale: 1 / Theme.dots; transformOrigin: Item.TopLeft
        smooth: false; fillMode: Image.Tile; horizontalAlignment: Image.AlignLeft; verticalAlignment: Image.AlignTop
        source: "image://pattern/" + p.kind + "/" + p.colour + "/" + Math.round(Theme.dots * 100)
    }
}
