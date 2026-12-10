import QtQuick

// Shows the newest camera frame. The image URL changes with every frame, and an Image that is
// reloading can blink; so two Images take turns, and a new one is raised only once it has loaded.
Item {
    id: root
    property string source: ""

    property Image shown: first
    property Image loading: second

    onSourceChanged: {
        if (source === "") {
            first.source = ""
            second.source = ""
            return
        }
        loading.source = source
    }

    function raise(image) {
        if (image !== loading) return
        image.z = 1
        shown.z = 0
        var old = shown
        shown = loading
        loading = old
    }

    Image {
        id: first
        anchors.fill: parent
        asynchronous: true
        cache: false
        fillMode: Image.PreserveAspectFit
        onStatusChanged: if (status === Image.Ready) root.raise(first)
    }
    Image {
        id: second
        anchors.fill: parent
        asynchronous: true
        cache: false
        fillMode: Image.PreserveAspectFit
        onStatusChanged: if (status === Image.Ready) root.raise(second)
    }
}
