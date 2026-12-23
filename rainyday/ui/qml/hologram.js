.pragma library
// The hologram: a skin that never keeps its shape, threads running out of a bright core, and broken rings turning around it.
// Everything is loose points in space, counted per character; the far side is drawn faintly behind the near side.
var COLS = 60, ROWS = 36, MARKS = " ·:+x*#"
var S = Math.sin, C = Math.cos
function spread(n) { var a = []; for (var i = 0; i < n; i++) { var y = 1 - 2 * (i + .5) / n, r = Math.sqrt(1 - y * y), t = i * 2.39996; a.push([C(t) * r, y, S(t) * r]) } return a }
var SKIN = spread(5200), THREADS = spread(13), RINGS = [[1.0, .1, .5, 0, 4.4, 0], [1.02, -.75, -.36, 1, 2.6, 3], [1.0, 1.3, .3, 3, .9, 2]]
var near = new Float32Array(COLS * ROWS), far = new Float32Array(COLS * ROWS)
var ct, st, cl, sl, open

function swell(x, y, z, t) { return .62 + .27 * S(2.3 * x + 1.4 * y + t * .7 + 1.9 * S(1.8 * z - t * .43)) + .17 * S(3.6 * y - 2.7 * z + t * .95 + S(2.9 * x + t * .3)) + .06 * S(7 * z + 5 * x - t * 1.6) }
function put(x, y, z, w, spin) {
    if (spin) { var a = x * ct + z * st; z = z * ct - x * st; x = a }
    var b = y * cl - z * sl; z = y * sl + z * cl; y = b
    var k = open * 2.15 / (2.2 - z * .55), c = Math.round((x * k * .5 / 1.08 + .5) * COLS - .5), r = Math.round((y * k * .5 / 1.08 + .5) * ROWS - .5)
    if (c >= 0 && c < COLS && r >= 0 && r < ROWS) { if (z > -.08) near[r * COLS + c] += w; else far[r * COLS + c] += w }
}
function draw(cells, hide, slip, at) {
    var rows = []
    for (var r = 0; r < ROWS; r++) {
        var line = ""
        for (var c = 0; c < COLS; c++) { var k = r * COLS + c, v = cells[k]; line += (hide && near[k] > .12) || v < .12 ? " " : MARKS[Math.min(6, 1 + Math.floor(v * 2.8))] }
        rows.push(slip && r >= at && r < at + 4 ? " ".repeat(slip) + line.slice(0, -slip) : line)
    }
    return rows.join("\n")
}
// seconds: the clock; age: seconds since it appeared; calm: one still picture. Returns [far side, near side].
function frame(seconds, age, calm) {
    var t = seconds + 20, turn = t * .26, lean = .35 + .15 * S(t * .21), i
    open = calm ? 1 : 1 - Math.pow(1 - Math.min(1, age / 1.2), 3)
    near.fill(0); far.fill(0)
    ct = C(turn); st = S(turn); cl = C(lean); sl = S(lean)
    // skin: only its ridges show, so it reads as strands instead of a surface
    for (i = 0; i < SKIN.length; i++) {
        var p = SKIN[i], x = p[0], y = p[1], z = p[2]
        var ridge = 1 - Math.abs(S(3.1 * x + 2 * S(2.2 * y + t * .5) + 2.4 * z - t * .35)), web = 1 - Math.abs(S(4.2 * y - 2.6 * x + 1.6 * S(2.5 * z - t * .6)))
        var w = Math.max(ridge, web * .92)
        if (w > .8) { var r = swell(x, y, z, t); put(x * r, y * r, z * r, (w - .8) * 5.2, true) }
    }
    // threads from the core to the skin, with a pulse travelling along each
    for (i = 0; i < THREADS.length; i++) {
        var q = THREADS[i], reach = swell(q[0], q[1], q[2], t), pulse = (t * .32 + i * .37) % 1
        for (var s = .12; s < 1; s += .035) { var b = .2 * S(s * 5 + t * .8 + i) * s * (1 - s) * 3; put((q[0] * s + b * q[1]) * reach, (q[1] * s + b * q[2]) * reach, (q[2] * s - b * q[0]) * reach, Math.abs(s - pulse) < .07 ? 1.5 : .32, true) }
    }
    // core
    for (i = 0; i < 170; i++) { var n = SKIN[i * 30], m = .13 + .05 * S(5 * n[0] + t * 2.1) + .04 * S(6 * n[1] - t * 1.7); put(n[0] * m, n[1] * m, n[2] * m, .4, true) }
    // rings: arcs with gaps, each on its own tilt and speed
    for (var j = 0; j < RINGS.length; j++) {
        var R = RINGS[j], gap = R[5]
        for (i = 0; i < R[4] * 44; i++) { if (gap && i % (gap * 2) >= gap) continue; var a = R[3] + i / 44 + t * R[2], o = S(a) * R[0]; put(C(a) * R[0], o * S(R[1]), o * C(R[1]), .34, false) }
    }
    // now and then a few rows slip sideways, like a weak signal
    var beat = Math.floor(t * 9), slip = !calm && S(beat * 12.9898) > .965 ? 1 + beat % 2 : 0, at = beat * 7 % (ROWS - 5)
    return [draw(far, true, slip, at), draw(near, false, slip, at)]
}
