"""One library file: opening it, searching inside it, reading pages out of it."""
import ast, os, threading

from libzim.reader import Archive
from libzim.search import Query, Searcher
from libzim.suggestion import SuggestionSearcher

from .catalog import describe


class Book:
    def __init__(self, path):
        self.path = path
        self.id = os.path.basename(path)[:-4]
        match = describe(self.id)
        self.zim = Archive(path)
        self.lock = threading.Lock()
        if match:
            self.name, self.topic, self.about = match
        else:  # a file the owner added themself
            self.name = self.meta("Title") or self.id
            self.topic, self.about = "other", self.meta("Description")
        self.searcher = Searcher(self.zim) if self.zim.has_fulltext_index else None
        self.titles = SuggestionSearcher(self.zim) if self.zim.has_title_index else None

    def meta(self, key):
        try:
            return bytes(self.zim.get_metadata(key)).decode("utf-8", "replace")
        except Exception:
            return ""

    def home(self):
        try:
            entry = self.zim.main_entry
            while entry.is_redirect:
                entry = entry.get_redirect_entry()
            return entry.path
        except Exception:
            return ""

    def find(self, query, count):
        if not self.searcher:
            return []
        with self.lock:
            return [r.path for r in self.searcher.search(Query().set_query(query)).get_results(0, count)]

    def count(self, word):
        """Roughly how many pages use this word."""
        if not self.searcher:
            return 0
        with self.lock:
            return self.searcher.search(Query().set_query(word)).get_estimated_matches()

    def find_titles(self, query, count):
        """Pages whose title fits, as (path, title). The title may be another name that leads to the page."""
        if not self.titles:
            return []
        with self.lock:
            return [(p, self.zim.get_entry_by_path(p).title) for p in self.titles.suggest(query).get_results(0, count)]

    def called(self, names):
        """Pages with exactly one of these names, as (path, name). Encyclopedias know most things by several names."""
        out = []
        with self.lock:
            for name in names:
                path = name.replace(" ", "_")
                if self.zim.has_entry_by_path(path):
                    out.append((path, name))
        return out

    def item(self, path):
        """Returns (final path, title, type, bytes) or None."""
        with self.lock:
            try:
                entry = self.zim.get_entry_by_path(path)
                hops = 0
                while entry.is_redirect and hops < 10:
                    entry = entry.get_redirect_entry(); hops += 1
                item = entry.get_item()
                return entry.path, entry.title, item.mimetype, bytes(item.content)
            except (KeyError, RuntimeError, IndexError):
                return None


def manual_titles(book):
    """Real titles for the PDF collections: file name -> (title, description)."""
    got = book.item("database.js")
    if not got:
        return {}
    text = got[3].decode("utf-8", "replace")
    try:
        rows = ast.literal_eval(text[text.index("["): text.rindex("]") + 1])
    except (ValueError, SyntaxError):
        return {}
    return {f: (r.get("ti", ""), ". ".join(x for x in (r.get("dsc", "").strip(), r.get("aut", "").strip()) if x)) for r in rows for f in r.get("fp", [])}
