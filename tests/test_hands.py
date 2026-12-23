"""Uses the real window the way a person does: clicks, typing, wheel, keys. Each step says what should be true afterwards."""
import os, sys, time, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QKeyEvent, QMouseEvent, QWheelEvent
from PySide6.QtQml import QQmlExpression, qmlContext
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", QT_QPA_FONTDIR=r"C:\\Windows\\Fonts")   # invisible, so it never gets in the way of whoever is using the computer
import rainyday.ui.program as program
Real = program.Settings; program.Settings = lambda folder: Real(tempfile.mkdtemp())   # never touch the owner's settings
bad = []

def check(app, w, control, problems):
    w.resize(1280, 860); w.requestActivate(); ctx = qmlContext(w); shots = sys.argv[1] if len(sys.argv) > 1 else ""
    def js(code):
        e = QQmlExpression(ctx, w, code); v = e.evaluate()
        if e.hasError(): print("JS", code, e.error().toString())
        return v[0] if isinstance(v, tuple) else v
    def items(o):
        for c in o.childItems():
            if c.isVisible(): yield c; yield from items(c)
    def find(text, kind="", nth=0):
        hits = [i for i in items(w.contentItem()) if i.property("text") == text and i.width() > 0 and (kind in i.metaObject().className())]
        assert len(hits) > nth, f"nothing on screen says {text!r}"
        return hits[nth]
    def middle(i): return i.mapToScene(QPointF(i.width() / 2, i.height() / 2))
    def mouse(kind, p, button=Qt.MouseButton.LeftButton, held=None):
        held = (button if kind != QEvent.Type.MouseButtonRelease else Qt.MouseButton.NoButton) if held is None else held
        app.sendEvent(w, QMouseEvent(kind, p, w.mapToGlobal(p), button, held, Qt.KeyboardModifier.NoModifier))
    def move(p): mouse(QEvent.Type.MouseMove, p, Qt.MouseButton.NoButton)
    def click(p, button=Qt.MouseButton.LeftButton): move(p); mouse(QEvent.Type.MouseButtonPress, p, button); mouse(QEvent.Type.MouseButtonRelease, p, button)
    def key(k, text="", mod=Qt.KeyboardModifier.NoModifier):
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease): app.sendEvent(w, QKeyEvent(kind, k, mod, text))
    def shortcut(k, mod=Qt.KeyboardModifier.NoModifier):
        from PySide6.QtGui import QKeySequence
        app.sendEvent(w, QKeyEvent(QEvent.Type.ShortcutOverride, k, mod)); key(k, "", mod)
    def typed(t):
        for c in t: key(0, c)
    def wheel(p, down):
        e = QWheelEvent(p, w.mapToGlobal(p), QPoint(), QPoint(0, -down), Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
        e.setTimestamp(int(time.time() * 1000) % 10 ** 9); app.sendEvent(w, e)  # without a time the wheel is ignored
    def true(what, value, saw=""):
        print("ok     " if value else "FAILED ", what, saw if not value else ""); value or bad.append(what)

    def rows():
        v = js("reader.page.blocks"); return v.toVariant() if hasattr(v, "toVariant") else v

    def walk():
        while not control.ready: yield .1
        yield 1.2
        # topics
        t = find("Medicine", "Press"); move(middle(t)); yield .5
        true("resting on a topic shows its picture", js("home.peek") == "medicine", js("home.peek"))
        click(middle(t)); yield .3; true("clicking a topic chooses it", js("home.topic") == "medicine")
        click(middle(find("Everything", "Press"))); yield .3; true("Everything goes back to all", js("home.topic") == "")
        # typing and searching
        click(QPointF(js("home.width") * .5, 290)); typed("treat a burn"); yield .2
        key(Qt.Key.Key_Return); yield 2.5
        n = js("home.results.length"); true("typing and Enter searches", js("here.view") == "search" and n > 5, n)
        wheel(QPointF(640, 600), 480); yield .8; y = js("home.scroll"); true("the wheel scrolls the results", y > 50, y)
        titles = [js(f"home.results[{i}].title") for i in range(8)]
        seen = [i for i in items(w.contentItem()) if "Press" in i.metaObject().className() and i.property("text") in titles and 200 < middle(i).y() < 780]
        title = seen[0].property("text"); click(middle(seen[0])); yield 1.2
        true("clicking a result opens it", js("here.view") == "page" and bool(js("reader.page")), js("here.view")); true("it is the right page", js("reader.page.title") == title, js("reader.page.title"))
        wheel(QPointF(640, 600), 720); yield .8; r = js("reader.list.contentY"); key(Qt.Key.Key_PageDown); yield .4; true("wheel and Page Down move the page", js("reader.list.contentY") > r + 200)
        # find on the page
        shortcut(Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier); yield .3; typed("burn"); yield .8
        true("Ctrl+F finds words", js("reader.hits.length") > 0, js("reader.hits.length")); key(Qt.Key.Key_Return); yield .3; true("Enter goes to the next one", js("reader.hit") == 1, js("reader.hit"))
        shortcut(Qt.Key.Key_Escape); yield .3; true("Esc closes find, not the page", js("here.view") == "page" and not js("reader.finding"))
        # a link inside the page, then back twice
        link = next(m for b in rows() for m in __import__("re").findall(r'href="(page:[^"#]+)"', b["html"]) if m != js("here.link").split("#")[0])
        js(f'reader.follow("{link}")'); yield 1.2; true("a link opens another page", js("here.link") == link)
        shortcut(Qt.Key.Key_Escape); yield .8; true("back returns to the page before", js("reader.page.title") == title, js("reader.page.title"))
        click(middle(find("Back", "Key"))); yield .6; true("Back returns to the results, at the same place", js("here.view") == "search" and abs(js("home.scroll") - y) < 2, js("home.scroll"))
        # theme and size
        wheel(QPointF(640, 600), -3000); yield .8; dark = control.dark; click(middle(find("Dark", "ThemeSwitch"))); yield .3; true("the switch changes light and dark", control.dark != dark); click(middle(find("Dark", "ThemeSwitch"))); yield .2
        shortcut(Qt.Key.Key_Equal, Qt.KeyboardModifier.ControlModifier); yield .2; true("Ctrl and = makes reading text larger", control.textSize > 1, control.textSize); shortcut(Qt.Key.Key_0, Qt.KeyboardModifier.ControlModifier); yield .2; true("Ctrl and 0 puts it back", control.textSize == 1)
        # home, a shortcut, a book, a manual
        click(middle(find("Rainy Day", "Press"))); yield .8; true("the name goes home", js("here.view") == "home" and js("trail.length") == 0)
        click(middle(find("Treat a burn", "Press"))); yield 2; true("an emergency shortcut searches", js("here.view") == "search" and js("home.results.length") > 5)
        shortcut(Qt.Key.Key_Escape); yield .6; js("home.scroll = 700"); yield .6
        click(middle(find("Medical Manuals", "Press"))); yield 1.2; true("a book opens its list of manuals", js("reader.page.blocks.length") >= 12, js("reader.page.blocks.length"))
        click(middle(find("Where there is no Doctor", "Press"))); yield 1.8; true("a manual opens", js("reader.page.kind") == "manual", js("reader.page.kind"))
        shots and w.grabWindow().save(shots + "/manual.png"); js("reader.find()"); yield .2; typed("snake"); yield 4
        true("finding works inside a manual", js("reader.hits.length") > 0 or not js("reader.page.searchable"), js("reader.hits.length")); yield .8; shots and w.grabWindow().save(shots + "/manual2.png")
        shortcut(Qt.Key.Key_Escape); yield .2
        # odd input
        js('go({view: "search", text: "zzqqxx", topic: ""})'); yield 1.5; true("nonsense says nothing was found", js("home.note").startswith("Nothing found"), js("home.note"))
        js('home.search("\\"; <b>&%$ \\\\")'); yield 1.2; js('home.search("   ")'); js('follow("page:bm9wZQpub3BlLmh0bWw", "")'); yield .8; true("a missing page says so", "not in the library" in js("reader.page.title"), js("reader.page.title"))
        for _ in range(6): js('home.search("water filter")'); js("back()"); js('follow(app.books[3].link, "")')
        yield 1.5; true("fast clicking leaves it in order", js("here.view") == "page" and bool(js("reader.page")))
        js('home.search("dehydraton")'); yield 1.5; true("a typing mistake is understood", js("home.fixed") == "dehydration" and js("home.results.length") > 5, js("home.fixed")); click(middle(find("Search for \u201cdehydraton\u201d instead", ""))); yield 1.2; true("and can be searched as typed", js("home.fixed") == "" and js("home.results.length") == 0, js("home.fixed"))
        true("no complaints from the window", not problems, problems[:5])

    steps = walk()
    def step():
        try: QTimer.singleShot(int(next(steps) * 1000), step)
        except StopIteration: print("HANDS", "FAILED: " + "; ".join(bad) if bad else "ALL GOOD"); app.quit()
        except Exception as x: import traceback; traceback.print_exc(); print("HANDS STOPPED"); app.quit()
    step()
program.start(["hands"], check)
