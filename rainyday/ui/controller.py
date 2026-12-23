"""The bridge between the window and the core. Slow work happens on other threads; results come back here as signals."""
import json, os, re, threading, traceback

from PySide6.QtCore import Property, QObject, QRunnable, Qt, QThreadPool, QTimer, Signal, Slot
from PySide6.QtGui import QGuiApplication

from ..core import manuals
from ..core.catalog import TOPICS
from ..core.library import Library
from ..core.model import Model, Stopped
from ..core.saved import NotSaved, Saved
from ..core.text import keywords, snippet
from ..reader.article import Article, pack, unpack
from ..reader.manual import Manual
from .writing import answer_blocks, marked, used


class Job(QRunnable):
    def __init__(self, work):
        super().__init__()
        self.work = work

    def run(self):
        try:
            self.work()
        except RuntimeError:
            pass  # the window has already closed
        except Exception:
            traceback.print_exc()


class Controller(QObject):
    libraryChanged = Signal()
    modelChanged = Signal()
    themeChanged = Signal()
    textSizeChanged = Signal()
    savedChanged = Signal()
    told = Signal(str)                                          # a short message for the person
    searched = Signal(int, "QVariantList", str, str)           # search number, results, problem, the question with typing mistakes put right
    pageReady = Signal(int, "QVariantMap")                      # opening number, page
    found = Signal(int, "QVariantList")                         # opening number, places
    asked = Signal(int, str, "QVariant")                        # question number, what happened, details

    def __init__(self, home, settings, calm, plain):
        super().__init__()
        self.home, self.settings = home, settings
        self._calm, self._plain = calm, plain
        self.index = next((p for p in (os.path.join(home, "data", "manuals.sqlite"), os.path.join(home, "app", "manuals.sqlite")) if os.path.exists(p)), os.path.join(home, "data", "manuals.sqlite"))
        self.library, self._books, self._ready = None, [], False
        self.model, self._ml = Model(settings["ml_address"], settings["ml_model"]), ""
        self.pool = QThreadPool(self); self.pool.setMaxThreadCount(6)
        self._number = self._searching = 0
        self._opening, self._manual, self._question, self._stop = 0, None, 0, threading.Event()
        self._history = []
        self._dark = settings["theme"] == "dark" if settings["theme"] else QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        try:
            self.keep, self._keep_problem = Saved(os.path.dirname(settings.path)), ""
            if self.keep.damaged:
                self._keep_problem = "The list of saved pages was damaged. The old file was kept in the data folder."
        except NotSaved as problem:
            self.keep, self._keep_problem = None, str(problem)
        self.work(self._load)
        self.watch = QTimer(self, interval=10000)
        self.watch.timeout.connect(lambda: self.work(self._look_for_model))
        self.watch.start()

    def work(self, job):
        self.pool.start(Job(job))

    def number(self):
        self._number += 1
        return self._number

    # ---- the library
    def _load(self):
        library = Library(os.path.join(self.home, "library"), self.index)
        pages = library.manual_pages()
        self._books = [{"id": b.id, "name": b.name, "topic": b.topic, "about": b.about, "pages": max(b.zim.article_count, pages.get(b.id, 0)), "link": "book:" + b.id}
                       for b in library.books.values()]
        self.library, self._ready = library, True
        self.libraryChanged.emit()
        self._look_for_model()

    def _look_for_model(self):
        name = self.model.name() or ""
        if name != self._ml:
            self._ml = name
            self.modelChanged.emit()

    def book(self, book_id):
        if not self.library:
            return None
        found = self.library.books.get(book_id)
        if not found:  # a saved page from an older edition of the same book: the edition is the date at the end of the name
            edition = lambda name: re.sub(r"_\d{4}-\d\d[a-z]?$", "", name)
            found = next((b for i, b in self.library.books.items() if edition(i) == edition(book_id)), None)
        return found

    def manual(self, opening):
        return self._manual if opening == self._opening else None

    books = Property("QVariantList", lambda self: self._books, notify=libraryChanged)
    ready = Property(bool, lambda self: self._ready, notify=libraryChanged)
    broken = Property("QVariantList", lambda self: [b[0] for b in self.library.broken] if self.library else [], notify=libraryChanged)
    folder = Property(str, lambda self: os.path.join(self.home, "library"), constant=True)
    topics = Property("QVariantList", lambda self: [{"id": k, "name": v, "count": n} for k, v in TOPICS.items() if (n := sum(b["topic"] == k for b in self._books))], notify=libraryChanged)
    ml = Property(bool, lambda self: bool(self._ml), notify=modelChanged)
    calm = Property(bool, lambda self: self._calm, constant=True)
    plain = Property(bool, lambda self: self._plain, constant=True)

    def _set_dark(self, value):
        if value != self._dark:
            self._dark = value
            self.settings["theme"] = "dark" if value else "light"
            self.themeChanged.emit()
    dark = Property(bool, lambda self: self._dark, _set_dark, notify=themeChanged)

    def _set_size(self, value):
        value = round(min(2.0, max(0.7, value)), 2)
        if value != self.settings["text_size"]:
            self.settings["text_size"] = value
            self.textSizeChanged.emit()
    textSize = Property(float, lambda self: float(self.settings["text_size"]), _set_size, notify=textSizeChanged)

    # ---- searching
    def _shown(self, doc, terms):
        spot = f"#page={doc['page']}" if doc["page"] else ""
        return {"title": doc["title"], "book": doc["book"].name, "page": doc["page"] or 0, "link": "page:" + pack(doc["book"].id, doc["path"]) + spot,
                "snippet": marked(snippet(doc, terms), terms), "words": " ".join(terms)}

    @Slot(str, str, bool, result=int)
    def search(self, text, topic, exact):
        """With exact, the words are searched as typed, mistakes and all."""
        number = self._searching = self.number()
        old = lambda: number != self._searching  # the person has already asked something else

        def job():
            if old():
                return
            try:
                docs, fixed = self.library.answer(text[:300], topic or None, exact, stopped=old) if self.library else ([], "")
                self.searched.emit(number, [self._shown(d, d["terms"]) for d in docs], "", fixed)
            except Exception:
                traceback.print_exc()
                self.searched.emit(number, [], "Something went wrong reading the library. Check that the drive is still plugged in.", "")
        self.work(job)
        return number

    # ---- opening pages
    @Slot(str, str, result=int)
    def open(self, link, words):
        """link is "page:<token>#spot" or "book:<id>". The answer comes with pageReady."""
        number = self._opening = self.number()

        def job():
            try:
                page = self._book_page(link[5:]) if link.startswith("book:") else self._page(link[5:], number, words)
            except Exception:
                traceback.print_exc()
                page = self._sorry("This page could not be read", "The file may be damaged, or the drive was unplugged.")
            if number == self._opening:
                self.pageReady.emit(number, page)
        self.work(job)
        return number

    @staticmethod
    def _sorry(title, why):
        plain = {"indent": 0, "marker": "", "quote": False, "small": False, "level": 1}
        return {"kind": "article", "title": title, "book": "", "blocks": [dict(plain, kind="title", html=title), dict(plain, kind="para", html=why)], "contents": [], "at": 0, "link": ""}

    def _page(self, rest, number, words):
        token, _, spot = rest.partition("#")
        book_id, path = unpack(token)
        book = self.book(book_id)
        got = book and book.item(path)
        if not got and book and "?" in path:
            got = book.item(path.partition("?")[0])
        if not got:
            return self._sorry("This page is not in the library", "The library was made smaller to fit, so some links lead to pages that were left out.")
        final, title, kind, data = got
        if kind.startswith("application/pdf"):
            manual = Manual(data)
            manual.marks = [w for w in words.split() if len(w) > 2]
            if number == self._opening:
                self._manual = manual
            at = re.search(r"page=(\d+)", spot)
            name = next((t for p, t in manuals.manuals_in(self.index, book_id) if p == final), "") or title.rsplit("/", 1)[-1]
            return {"kind": "manual", "title": name, "book": book.name, "sizes": [{"w": w, "h": h} for w, h in manual.sizes], "at": min(len(manual.sizes), int(at[1])) - 1 if at else 0,
                    "link": "page:" + pack(book.id, final), "contents": [{"text": t, "level": v, "at": p} for t, v, p in manual.contents], "searchable": manual.searchable}
        if kind.startswith("image/"):
            block = {"kind": "image", "html": "", "pic": pack(book_id, final), "wide": 0, "tall": 0, "alt": "", "link": "", "indent": 0, "marker": "", "quote": False, "small": False}
            return {"kind": "article", "title": title, "book": book.name, "blocks": [block], "contents": [], "at": 0, "link": "page:" + pack(book.id, final)}
        if "html" not in kind:
            return self._sorry("This page cannot be shown", "It holds something this program cannot open, such as a video or a data file.")
        article = Article(book.id, final, data.decode("utf-8", "replace"), title)
        if not article.blocks:
            return self._sorry(title or "Empty page", "There is no text on this page.")
        block = re.fullmatch(r"at=(\d+)", spot)  # the place a saved piece of text came from
        at = min(int(block[1]), len(article.blocks) - 1) if block else article.anchors.get(spot, 0)
        return {"kind": "article", "title": article.title or title or book.name, "book": book.name, "blocks": article.blocks, "at": at, "link": "page:" + pack(book.id, final),
                "contents": [{"text": t, "level": v, "at": i} for t, v, i in article.contents()]}

    def _book_page(self, book_id):
        """The front page of a book: its own one, or a list of manuals when the book is a pile of PDFs."""
        book = self.book(book_id)
        if not book:
            return self._sorry("This book is not in the library", "")
        plain = {"indent": 0, "marker": "", "quote": False, "small": False, "level": 1}
        rows = manuals.manuals_in(self.index, book_id)
        article = None
        if not rows or "irp.fas" not in book_id and book.zim.article_count > 200:
            got = book.item(book.home())
            if got and "html" in got[2]:
                article = Article(book_id, got[0], got[3].decode("utf-8", "replace"), book.name)
        head = [dict(plain, kind="title", html=book.name), dict(plain, kind="para", html=book.about)]
        if article and len(article.blocks) > 2:
            blocks = head + [b for b in article.blocks if b["kind"] != "title"]
            return {"kind": "article", "title": book.name, "book": "", "blocks": blocks, "contents": [], "at": 0, "link": "book:" + book_id}
        if rows:
            blocks = head + [dict(plain, kind="manual", html=title or path.rsplit("/", 1)[-1], link="page:" + pack(book_id, path)) for path, title in rows]
        else:
            blocks = head + [dict(plain, kind="para", html="This book has no front page. Use Search to look inside it.")]
        return {"kind": "article", "title": book.name, "book": "", "blocks": blocks, "contents": [], "at": 0, "link": "book:" + book_id}

    @Slot(str)
    def find(self, text):
        """Finds words in the open manual. Articles are searched by the window itself."""
        number, manual = self._opening, self._manual
        if not manual:
            return
        manual.marks = [text] if text.strip() else []
        self.work(lambda: self.found.emit(number, manual.find(text) if text.strip() else []))

    @Slot("QVariantList", "QVariantList", result="QVariantMap")
    def pick(self, start, end):
        """The words between two spots in the open manual."""
        manual = self._manual
        if not manual:
            return {"text": "", "boxes": {}}
        last = len(manual.sizes) - 1
        spots = [(max(0, min(last, int(n))), float(x), float(y)) for n, x, y in (start, end)]
        text, boxes = manual.pick(*spots)
        return {"text": text, "boxes": {str(n): rows for n, rows in boxes.items()}}

    # ---- keeping things
    saved = Property("QVariantList", lambda self: self.keep.items if self.keep else [], notify=savedChanged)

    @Slot()
    def startupNews(self):
        if self._keep_problem:
            self.told.emit(self._keep_problem)

    def _change(self, action):
        try:
            if self.keep is None:  # the list could not be read at the start: try again
                self.keep = Saved(os.path.dirname(self.settings.path))
            action()
            return True
        except NotSaved as problem:
            self.told.emit(str(problem))
            return False
        finally:
            self.savedChanged.emit()

    @Slot(str, str, str, str, int, str, str, result=bool)
    def save(self, kind, link, title, book, page, text, place):
        """place: where a highlight sits, as JSON. Blocks and letters for an article, boxes per page for a manual."""
        return self._change(lambda: self.keep.add(kind, link, title, book, page, text.strip(), json.loads(place) if place else None))

    @Slot(float, result=bool)
    def unsave(self, number):
        return self._change(lambda: self.keep.remove(int(number)))

    @Slot("QVariantMap", result=bool)
    def putBack(self, item):
        item = dict(item, id=int(item["id"]), page=int(item.get("page") or 0))
        return self._change(lambda: self.keep.put_back(item))

    @Slot(str)
    def copy(self, text):
        QGuiApplication.clipboard().setText(text)

    # ---- asking
    @Slot(str, str, result=int)
    def ask(self, question, topic):
        self.stop()
        number = self._question = self.number()
        stop = self._stop = threading.Event()
        history = list(self._history)
        tell = lambda what, details=None: self.asked.emit(number, what, details)

        def job():
            text, links, sources, last = "", {}, [], 0
            try:
                import time
                for what, more in self.model.ask(self.library, question, history, topic or None, stop.is_set):
                    if what == "sources":
                        terms = keywords(question)
                        sources = [dict(self._shown(s["doc"], terms), number=s["number"]) for s in more]
                        links = {s["number"]: s["link"] for s in sources}
                        tell("sources", len(sources))
                    elif what == "token":
                        text += more
                        if time.time() - last > 0.06:
                            last = time.time()
                            tell("answer", answer_blocks(text, links))
                    else:
                        tell(what, more)
            except Stopped:
                tell("stopped")
            except Exception as problem:
                traceback.print_exc()
                tell("error", f"The ML model stopped answering ({type(problem).__name__}). Searching still works.")
            if text:
                tell("answer", answer_blocks(text, links))
                self._history = history + [{"role": "user", "content": question}, {"role": "assistant", "content": text}]
            tell("done", [s for s in sources if used(text, s["number"])])
        self.work(job)
        return number

    @Slot()
    def stop(self):
        self._stop.set()

    @Slot()
    def forget(self):
        """Starts a new conversation."""
        self.stop()
        self._history = []
