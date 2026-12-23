import QtQuick
import "."

// One line or paragraph in the program's own letters.
Text {
    property bool caps: false
    color: Theme.ink; font.family: Theme.box; font.pixelSize: 16; font.capitalization: caps ? Font.AllUppercase : Font.MixedCase
    lineHeight: 1.32; textFormat: Text.PlainText
}
