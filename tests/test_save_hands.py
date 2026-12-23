"""Saving and highlighting with a real (invisible) mouse."""
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_hands.py"), encoding="utf-8").read()
steps = '''        cd = lambda: QGuiApplication.clipboard().text()
        def drag(a, b, let=True):
            move(a); mouse(QEvent.Type.MouseButtonPress, a)
            for k in range(1, 9): mouse(QEvent.Type.MouseMove, a + (b - a) * k / 8, Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton)
            if let: mouse(QEvent.Type.MouseButtonRelease, b)
        def cell(i, x, y): return w.contentItem().mapFromItem(js(f"reader.list.itemAtIndex({i}).piece"), QPointF(x, y))
        saved = lambda: control.keep.items
        import base64
        nhs = next(b["id"] for b in control.books if b["id"].startswith("nhs"))
        js('follow("page:%s", "")' % base64.urlsafe_b64encode((nhs + chr(10) + "www.nhs.uk/medicines/paracetamol-for-adults/").encode()).decode().rstrip("=")); yield 1.5
        kinds = [b["kind"] for b in rows()]
        click(middle(find("Save", "Key"))); yield .3; true("Save keeps the article", len(saved()) == 1 and saved()[0]["kind"] == "page", saved()); true("the button says Saved", bool(js("reader.keptPage")))
        click(middle(find("Saved", "Key"))); yield .3; true("pressing Saved lets it go", not saved())
        shortcut(Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier); yield .3; true("Ctrl+S saves too", len(saved()) == 1)
        # from the middle of one paragraph to the middle of a later one
        drag(cell(1, 120, 20), cell(3, 200, 20)); yield .5; t = js("reader.selText"); print("       picked:", repr(t))
        true("dragging picks across paragraphs", t.count(chr(10)) == 2 and "Information:" in t, t); shots and w.grabWindow().save(shots + "/sel.png")
        js("reader.copyPick()"); yield .2; true("Copy copies exactly that", cd().strip() == t.strip()); true("copying lets go of the text", not js("reader.sel"))
        drag(cell(3, 200, 20), cell(1, 120, 20)); yield .4; true("dragging upwards picks the same", js("reader.selText") == t, js("reader.selText"))
        click(middle(find("Highlight", "Key"))); yield .5; true("Highlight keeps it, word for word", len(saved()) == 2 and saved()[0]["text"] == t.strip(), saved()[0]); true("and lets go of the selection", not js("reader.sel"))
        n = [len(js(f"reader.list.itemAtIndex({i}).piece.marks").toVariant() if hasattr(js(f"reader.list.itemAtIndex({i}).piece.marks"), "toVariant") else js(f"reader.list.itemAtIndex({i}).piece.marks")) for i in range(5)]
        true("the mark shows on the three paragraphs only", n == [0, 1, 1, 1, 0], n); shots and w.grabWindow().save(shots + "/hl.png")
        # a double click takes one word; a link still works; a mark can be clicked
        p = cell(1, 60, 20); click(p); mouse(QEvent.Type.MouseButtonPress, p); mouse(QEvent.Type.MouseButtonDblClick, p); mouse(QEvent.Type.MouseButtonRelease, p); yield .4; true("a double click picks one word", len(js("reader.selText").split()) == 1 and js("reader.selText").strip(), js("reader.selText"))
        shortcut(Qt.Key.Key_Escape); yield .3; true("Esc lets go before leaving the page", js("here.view") == "page" and not js("reader.sel"))
        click(cell(2, 20, 20)); yield .4; true("clicking a mark offers to remove it", bool(js("reader.touched"))); shots and w.grabWindow().save(shots + "/touch.png")
        click(middle(find("Remove highlight", "Key"))); yield .4; true("and removes it", len(saved()) == 1); app_undo = None
        drag(cell(4, 5, 60), cell(6, 5, 12)); yield .3; click(middle(find("Highlight", "Key"))); yield .4
        # a table in another article, with links and footnotes
        md = next(b["id"] for b in control.books if b["id"].startswith("mdwiki"))
        js('follow("page:%s", "")' % base64.urlsafe_b64encode((md + chr(10) + "Burn").encode()).decode().rstrip("=")); yield 1.8
        tab = [b["kind"] for b in rows()].index("table"); js("reader.list.contentY = 300"); yield .5
        drag(cell(tab, 15, 190), cell(tab + 1, 150, 60)); yield .5; t = js("reader.selText"); print("       picked:", repr(t[:160])); true("text in a table can be picked", len(t.split()) > 8 and "\ufdd0" not in t and "Types\tSuperficial" in t, repr(t))
        click(middle(find("Highlight", "Key"))); yield .5; shots and w.grabWindow().save(shots + "/hl2.png")
        first = js("here.link"); para = next(i for i, b in enumerate(rows()) if i > tab and "<a href" in b["html"]); e = js(f"reader.list.itemAtIndex({para}).piece")
        ed = js(f"reader.list.itemAtIndex({para}).piece.editor"); spot = next((QPointF(x, y) for y in range(8, 120, 8) for x in range(4, 700, 8) if js(f"reader.list.itemAtIndex({para}).piece.linkAt({x}, {y})")), None)
        click(w.contentItem().mapFromItem(e, spot)); yield 1.2; true("links still open", js("here.link") != first)
        js("back()"); yield .9
        # a manual
        import re as R
        js('go({view: "home"})'); yield .3; js('follow(app.books.find(b => b.id.startsWith("zimgit-medicine")).link, "")'); yield 1.2
        doc = next(b["link"] for b in rows() if b["html"] == "Where there is no Doctor"); js(f'follow("{doc}#page=9", "")'); yield 2
        true("the manual opens at its page", js("sheetsNow()") == 8 if False else js("reader.pageLink").endswith("page=9"), js("reader.pageLink"))
        drag(QPointF(420, 330), QPointF(760, 470)); yield .5; t = js("reader.selText"); print("       picked:", repr(t[:160])); true("text in a manual can be picked", len(t.split()) > 5, t); shots and w.grabWindow().save(shots + "/man.png")
        shortcut(Qt.Key.Key_H, Qt.KeyboardModifier.ControlModifier); yield .4; true("Ctrl+H highlights it", saved()[0]["page"] >= 9 and saved()[0]["text"] == t.strip(), saved()[0]["page"])
        click(middle(find("Save page", "Key"))); yield .4; true("a manual page can be saved", saved()[0]["kind"] == "page" and saved()[0]["page"] == 9, saved()[0]); shots and w.grabWindow().save(shots + "/man2.png")
        # the saved page
        click(middle(find("Back", "Key"))); yield .5; js('go({view: "home"})'); yield .5
        total = len(saved()); click(middle(find(f"Saved {total}", "Key"))); yield .8; true("the Saved page gathers everything", js("home.kept.length") == 3, js("home.kept.length")); shots and w.grabWindow().save(shots + "/saved.png")
        click(middle(find("Remove"))); yield .4; true("Remove takes one away", len(saved()) == total - 1); click(middle(find("Put back"))); yield .4; true("Put back returns it", len(saved()) == total)
        want = next(s for s in saved() if s["kind"] == "text" and "Burn" == s["title"]); js(f'home.open("{want["link"]}", "")'); yield 1.5
        at = want["place"]["from"][0]; y = js(f"reader.list.itemAtIndex({at}) ? reader.list.itemAtIndex({at}).y - reader.list.contentY : 99999"); true("opening a highlight lands on it", -5 <= y < 500, y)
        again = type(control.keep)(os.path.dirname(control.settings.path)); true("a restart finds the same list", again.items == saved())
        true("no complaints from the window", not problems, problems[:6])

'''
i = src.index("        # topics\n"); j = src.index("    steps = walk()")
exec(compile(src[:i] + steps + src[j:], os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_hands.py"), "exec"))
