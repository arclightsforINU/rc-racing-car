.pragma library

// The status tone (components/Tone) of each result outcome.
var tones = { pass: "ok", fail: "fail", refused: "warn", skipped: "off", unanswered: "idle" }

// A strings text with %1, %2 ... replaced by args.
function fill(text, args) {
    var out = text || ""
    for (var i = 0; i < args.length; ++i) out = out.replace("%" + (i + 1), args[i])
    return out
}
