""""Rainy Day.exe" --check report.txt : opens every book, searches, opens a page and a manual, writes what happened, and closes."""
import os, sys, time

from PySide6.QtCore import QTimer


def checker(report):
    lines, began = [], time.time()

    def say(ok, text):
        lines.append(("ok      " if ok else "FAILED  ") + text)

    def check(app, window, control, problems):
        got = {}
        control.searched.connect(lambda n, results, problem, fixed: got.__setitem__("results", (results, problem)))
        control.pageReady.connect(lambda n, page: got.__setitem__("page", page))

        def finish():
            say(not problems, f"{len(problems)} messages from the window" + "".join("\n          " + p[:200] for p in problems[:5]))
            window.grabWindow().save(os.path.splitext(report)[0] + ".png")
            with open(report, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + f"\n{'ALL GOOD' if all(x.startswith('ok') for x in lines) else 'SOMETHING FAILED'} after {time.time() - began:.1f} seconds\n")
            app.quit()

        def steps():
            while not control.ready:
                yield 0.1
            b = control.books
            say(bool(b), f"{len(b)} books, {sum(x['pages'] for x in b):,} pages, opened in {time.time() - began:.1f} seconds from {control.home}")
            say(not control.broken, f"{len(control.broken)} damaged files")
            say(os.path.exists(control.index), "the index of the manuals is there")
            for words in ("treat a burn", "make water safe to drink"):
                got.clear(); at = time.time(); control.search(words, "", False)
                while "results" not in got and time.time() - at < 60:
                    yield 0.05
                results, problem = got.get("results", ([], "no answer"))
                say(bool(results), f"search \"{words}\": {len(results)} results in {time.time() - at:.1f} seconds" + (f", first: {results[0]['title']}" if results else problem))
            for r in ([x for x in results if not x["page"]][:1] + [x for x in results if x["page"]][:1]):
                got.clear(); window.setProperty("trail", []); at = time.time(); window.follow(r["link"], r["words"])
                while "page" not in got and time.time() - at < 30:
                    yield 0.05
                page = got.get("page") or {}
                say(bool(page.get("blocks") or page.get("sizes")), f"open \"{r['title']}\" ({page.get('kind')}, {len(page.get('blocks') or page.get('sizes') or [])} parts) in {time.time() - at:.1f} seconds")
                yield 1.5
            say(True, "ML model: " + (control.model.name() or "none running, search only"))

        walk = steps()

        def step():
            try:
                QTimer.singleShot(int(next(walk) * 1000), step)
            except StopIteration:
                finish()
            except Exception as problem:
                say(False, repr(problem)); finish()
        step()
    return check
