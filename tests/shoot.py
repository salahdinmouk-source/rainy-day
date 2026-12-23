"""Opens the real window off to one side, walks through it and saves pictures. usage: shoot.py out_dir WxH dark|light step [step...]
steps: home | wait:ms | topic:id | search:words | open:n | book:start | ask:question | contents | find:words | back | shot:name | scroll:units | scale"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PySide6.QtCore import QMetaObject, QObject, Q_ARG, QTimer
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQml import QQmlExpression, qmlContext
out, size, theme, steps = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]

def check(app, window, control, problems):
    window.resize(*map(int, size.split("x"))); control._dark = theme == "dark"; control.themeChanged.emit()
    began = time.time(); state = {"i": 0, "wait": 0}
    ctx = qmlContext(window)
    def js(code):
        e = QQmlExpression(ctx, window, code); v = e.evaluate()
        if e.hasError(): print("JS", code, e.error().toString())
        return v[0] if isinstance(v, tuple) else v
    def tick():
        if time.time() - began > 50: print("TIME UP at step", state["i"]); return finish()
        if time.time() < state["wait"] or not control._ready: return
        if state["i"] >= len(steps): return finish()
        what, _, more = steps[state["i"]].partition(":"); state["i"] += 1
        pause = .5
        if what == "wait": pause = int(more) / 1000
        elif what == "topic": js(f'home.choose("{more}")')
        elif what == "search": js(f'home.search("{more}")'); pause = 3
        elif what == "open": js(f'home.open(home.results[{more}].link, home.results[{more}].words)'); pause = 1.6
        elif what == "book": js(f'home.open(app.books.find(b => b.id.startsWith("{more}")).link, "")'); pause = 1.6
        elif what == "page": from rainyday.reader.article import pack; b, p = more.split("|"); bid = next(x["id"] for x in control._books if x["id"].startswith(b)); js(f'home.open("page:{pack(bid, p)}", "")'); pause = 2
        elif what == "ask": js(f'home.show({{view:"home"}}); '); QTimer.singleShot(300, lambda: js(f'(function(){{ home.children; }})()')); state["ask"] = more; ask(more); pause = 1
        elif what == "contents": js("reader.showContents = true")
        elif what == "find": js("reader.find()"); find(more); pause = 1.2
        elif what == "back": js("back()"); pause = .8
        elif what == "scroll": js(f'(reading ? reader.list : home).{"contentY" if js("reading") else "scroll"} += {more}'); pause = .6
        elif what == "shot": window.grabWindow().save(os.path.join(out, more + ".png")); print("saved", more, "->", js("w.title"))
        elif what == "perf":
            n = {"f": 0, "last": time.perf_counter(), "worst": 0}
            def swapped():
                now = time.perf_counter(); n["f"] += 1; n["worst"] = max(n["worst"], now - n["last"]); n["last"] = now
            window.frameSwapped.connect(swapped); cpu, at = time.process_time(), time.time()
            def told():
                s = time.time() - at; window.frameSwapped.disconnect(swapped)
                print(f"{more}: {n['f'] / s:.0f} frames a second, longest gap {n['worst'] * 1000:.0f} ms, {100 * (time.process_time() - cpu) / s:.0f}% of one processor core")
            QTimer.singleShot(3000, told); pause = 3.2
        elif what == "js": print(more, "=", js(more))
        state["wait"] = time.time() + pause
    def items(o):
        yield o
        for c in o.childItems(): yield from items(c)
    def by_name(name):
        return next(i for i in items(window.contentItem()) if (a := i.property("accName")) == name)
    def ask(q):
        f = next(i for i in items(window.contentItem()) if i.metaObject().className().startswith("QQuickTextEdit") and not i.property("readOnly"))
        f.setProperty("text", q); QTimer.singleShot(200, lambda: js("home.ask()"))
    def find(t):
        f = next(i for i in items(window.contentItem()) if i.metaObject().className().startswith("QQuickTextInput")); f.setProperty("text", t)
    def finish():
        real = [p for p in problems if p]; print("messages from the window:", len(real)); [print("  ", p[:260]) for p in real[:14]]
        app.quit()
    t = QTimer(window, interval=40); t.timeout.connect(tick); t.start(); window._t = t

import tempfile, rainyday.ui.program as program
Real = program.Settings; program.Settings = lambda folder: Real(tempfile.mkdtemp())   # never touch the owner's saved pages
from rainyday.ui.program import start
start(["shoot"], check)
