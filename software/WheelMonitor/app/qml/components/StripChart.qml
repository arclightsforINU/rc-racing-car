import QtQuick

// A scrolling line chart. series: [{ values: [number|null], color, label }]; null leaves a gap.
// All series share minValue..maxValue; `marks` draws dashed reference lines: [{ value, color }].
Item {
    id: chart
    property var series: []
    property real minValue: 0
    property real maxValue: 100
    property var marks: []
    property int gridLines: 4
    property string unit: ""

    implicitHeight: 160
    implicitWidth: 400

    onSeriesChanged: canvas.requestPaint()
    onMarksChanged: canvas.requestPaint()
    onWidthChanged: canvas.requestPaint()
    onHeightChanged: canvas.requestPaint()
    Connections { target: Theme; function onNightChanged() { canvas.requestPaint() } }

    Canvas {
        id: canvas
        anchors.fill: parent
        renderStrategy: Canvas.Cooperative
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            var w = width, h = height, span = chart.maxValue - chart.minValue
            function yOf(v) { return h - 1 - (v - chart.minValue) / span * (h - 2) }

            ctx.strokeStyle = Theme.stroke
            ctx.lineWidth = 1
            for (var g = 0; g <= chart.gridLines; ++g) {
                var gy = Math.round(g * (h - 1) / chart.gridLines) + 0.5
                ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(w, gy); ctx.stroke()
            }
            for (var m = 0; m < chart.marks.length; ++m) {
                ctx.strokeStyle = chart.marks[m].color
                ctx.setLineDash([3, 5])
                var my = Math.round(yOf(chart.marks[m].value)) + 0.5
                ctx.beginPath(); ctx.moveTo(0, my); ctx.lineTo(w, my); ctx.stroke()
            }
            ctx.setLineDash([])
            ctx.lineJoin = "round"
            for (var s = 0; s < chart.series.length; ++s) {
                var values = chart.series[s].values || []
                if (values.length < 2) continue
                var step = w / (values.length - 1)
                ctx.strokeStyle = chart.series[s].color
                ctx.lineWidth = 1.5
                ctx.beginPath()
                var pen = false
                for (var i = 0; i < values.length; ++i) {
                    var v = values[i]
                    if (v === null || v === undefined) { pen = false; continue }
                    var x = i * step, y = yOf(Math.max(chart.minValue, Math.min(chart.maxValue, v)))
                    if (pen) ctx.lineTo(x, y); else ctx.moveTo(x, y)
                    pen = true
                }
                ctx.stroke()
            }
        }
    }
    Text {
        anchors { right: parent.right; top: parent.top; margins: 4 }
        text: chart.maxValue + (chart.unit ? " " + chart.unit : "")
        color: Theme.textFaint
        font.pixelSize: Theme.caption
        font.features: { "tnum": 1 }
    }
    Text {
        anchors { right: parent.right; bottom: parent.bottom; margins: 4 }
        text: chart.minValue + (chart.unit ? " " + chart.unit : "")
        color: Theme.textFaint
        font.pixelSize: Theme.caption
        font.features: { "tnum": 1 }
    }
}
