import QtQuick

// The small spaced label above a group, a value or a field (DESIGN.md rule 5).
Text {
    color: Theme.textFaint
    font.pixelSize: Theme.label
    font.weight: Theme.weightLabel
    font.letterSpacing: Theme.labelSpacing
    font.capitalization: Font.AllUppercase
    elide: Text.ElideRight
}
