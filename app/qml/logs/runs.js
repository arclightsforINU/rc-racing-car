.pragma library

var NAME_PATTERN = /^run_(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})\.csv$/
var KB_PER_MB = 1024

// The start time carried by a log file name (carlink.logger), or null for any other name.
function startOf(name) {
    var m = NAME_PATTERN.exec(name)
    return m ? new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +m[6]) : null
}

function sizeText(kb) {
    return kb >= KB_PER_MB ? (kb / KB_PER_MB).toFixed(1) + " MB" : kb.toFixed(kb < 10 ? 1 : 0) + " KB"
}

// Consecutive samples in one gear become one segment. t and gear are parallel arrays; a segment
// ends where the next one starts, the last at durationS.
function gearSegments(t, gear, durationS) {
    var segments = []
    for (var i = 0; i < gear.length; ++i) {
        if (i > 0 && gear[i] === gear[i - 1]) continue
        if (segments.length) segments[segments.length - 1].to = t[i]
        segments.push({ gear: gear[i], from: t[i], to: durationS })
    }
    return segments
}

// The first multiple of `step` above the largest value, so the line stays clear of the axis label,
// but not below `floor`.
function niceMax(values, floor, step) {
    var top = 0
    for (var i = 0; i < values.length; ++i)
        if (values[i] !== null && values[i] > top) top = values[i]
    return Math.max(floor, (Math.floor(top / step) + 1) * step)
}
