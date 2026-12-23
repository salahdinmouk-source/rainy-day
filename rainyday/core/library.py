"""The whole library: every file at once, plus the page-by-page index of the PDF manuals."""
import glob, html, os, re, sqlite3, threading
from collections import Counter, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from .book import Book
from .catalog import is_forum
from .everyday import book_words
from .ranking import rank
from .spelling import Spelling, distance
from .text import first_title, html_to_text, keywords, real_title


def spellings(terms):
    """The ways an encyclopedia could write these words as a title: Snake_bite, Snakebite, Snakebites, Snake_Bite."""
    if len(terms) > 5:
        return []
    out = []
    for text in [" ".join(terms)] + (["".join(terms)] if len(terms) == 2 else []):
        for form in (text, text[:-1] if text.endswith("s") else text + "s"):
            out += [form[0].upper() + form[1:], form.title()]
    return list(OrderedDict.fromkeys(out))


class Library:
    def __init__(self, folder, index):
        self.folder, self.index = folder, index
        self.books = OrderedDict()
        self.broken = []
        for path in sorted(glob.glob(os.path.join(self.folder, "*.zim"))):
            self._open(path)
        self.pool = ThreadPoolExecutor(8)
        self.spelling = Spelling()
        self.cache = OrderedDict()
        self.cache_lock = threading.Lock()

    def _open(self, path):
        try:
            book = Book(path)
            self.books[book.id] = book
        except Exception as problem:
            self.broken.append((os.path.basename(path), str(problem)))

    def refresh(self):
        """Picks up files that finished downloading since the start."""
        for path in sorted(glob.glob(os.path.join(self.folder, "*.zim"))):
            name = os.path.basename(path)
            if name[:-4] not in self.books and name not in [b[0] for b in self.broken]:
                self._open(path)

    def manual_pages(self):
        if not os.path.exists(self.index):
            return {}
        db = sqlite3.connect(f"file:{self.index}?mode=ro", uri=True)
        try:
            return dict(db.execute("SELECT book, pages + no_text FROM done"))
        except sqlite3.Error:
            return {}
        finally:
            db.close()

    def text(self, book, path):
        key = (book.id, path)
        with self.cache_lock:
            if key in self.cache:
                self.cache.move_to_end(key)
                return self.cache[key]
        got = book.item(path)
        if not got or "html" not in got[2]:
            value = None
        else:
            page = got[3][:1_500_000].decode("utf-8", "replace")
            title = got[1]
            if not title or title == got[0]:
                found = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
                title = html.unescape(found.group(1)).strip() if found else ""
            title = re.sub(r"\s+[-|–]\s+(NHS|iFixit.*|.*Stack Exchange|LOW.TECH MAGAZINE)\s*$", "", title, flags=re.I)
            text = html_to_text(page)[:200_000]
            if not title:  # some old pages have none: their first words will do
                title = first_title(text.split("\n")) or path[:90]
            value = (got[0], real_title(title, text[:3000].split("\n")), text)
        with self.cache_lock:
            self.cache[key] = value
            while len(self.cache) > 600:
                self.cache.popitem(last=False)
        return value

    # ---- searching

    def _from_book(self, book, terms, count):
        paths, names = OrderedDict(), {}
        query = " ".join(terms)
        try:
            for path, name in book.called(spellings(terms)) + book.find_titles(query, 2):
                paths.setdefault(path)
                names.setdefault(path, name)
            for path in book.find(query, count):
                paths.setdefault(path)
            # every word is required, so loosen the search when that finds too little
            if len(paths) < 4 and 3 <= len(terms) <= 6:
                for skip in range(len(terms)):
                    for path in book.find(" ".join(terms[:skip] + terms[skip + 1:]), 4):
                        paths.setdefault(path)
        except Exception:
            pass
        out = []
        for path in list(paths)[: count + 6]:
            if re.search(r"(^|/)(tagged|users?|tags|badges)(/|$|_page)", path) or path == "home":
                continue
            if is_forum(book.id) and not re.match(r"questions/\d+/", path):
                continue
            got = self.text(book, path)
            if got and len(got[2]) > 80:
                out.append({"book": book, "path": got[0], "title": got[1], "text": got[2], "page": None, "aka": [names[path]] if path in names else []})
        return out

    def _from_manuals(self, terms, books, count):
        if not os.path.exists(self.index) or not terms:
            return []
        out, seen = [], set()
        with sqlite3.connect(f"file:{self.index}?mode=ro", uri=True) as db:
            for joiner in (" AND ", " OR "):
                query = joiner.join('"%s"' % t.replace('"', "") for t in terms)
                rows = db.execute(
                    "SELECT book, path, title, page, body FROM pages WHERE pages MATCH ? "
                    "ORDER BY bm25(pages, 0, 0, 4.0, 0, 1.0) LIMIT ?", (query, count)).fetchall()
                for book, path, title, page, body in rows:
                    if book in books and (book, path, page) not in seen:
                        seen.add((book, path, page))
                        out.append({"book": books[book], "path": path, "title": title, "text": body, "page": int(page) or None})
                if len(out) >= count // 2:
                    break
        db.close()
        return out

    def search(self, terms, topic=None, count=30, per_book=8):
        books = OrderedDict((i, b) for i, b in self.books.items() if not topic or b.topic == topic)
        jobs = [self.pool.submit(self._from_book, b, terms, per_book) for b in books.values()]
        found = self._from_manuals(terms, books, 24)
        for job in jobs:
            found += job.result()
        unique = OrderedDict()
        for doc in found:
            first = unique.setdefault((doc["book"].id, doc["path"], doc["page"]), doc)
            if first is not doc:
                first["aka"] = first.get("aka", []) + doc.get("aka", [])
        docs = rank(list(unique.values()), terms)
        # one manual should not fill the page: keep its three best pages
        kept, seen, bodies = [], Counter(), set()
        for doc in docs:
            body = hash(re.sub(r"\W+", "", doc["text"][:1500]))  # the same manual can be in two collections
            if body in bodies:
                continue
            bodies.add(body)
            key = (doc["book"].id, doc["path"])
            seen[key] += 1
            if seen[key] <= 3:
                kept.append(doc)
        return kept[:count]

    def answer(self, question, topic=None, exact=False, count=30, stopped=lambda: False):
        """The search behind the search field. Returns (pages, corrected question or ""). With exact, the words are taken as typed."""
        fixed = "" if exact else self.corrected(question)
        asked = fixed or question
        terms = keywords(asked)
        if not terms or stopped():
            return [], ""
        docs = self.search(terms, topic, count)
        other = not stopped() and book_words(asked)
        if other:
            best = OrderedDict()
            for doc in docs + [dict(d, score=d["score"] + 0.6) for d in self.search(other, topic, count)]:
                key = (doc["book"].id, doc["path"], doc["page"])
                if key not in best or best[key]["score"] < doc["score"]:
                    best[key] = doc
            docs = sorted(best.values(), key=lambda d: -d["score"])[:count]
        return docs, fixed if docs else ""

    def uses(self, word):
        return sum(self.pool.map(lambda b: b.count(word), self.books.values()))

    def corrected(self, question):
        """The question with its typing mistakes put right, or "" when there are none."""
        changes = {}
        for word in keywords(question):
            better = self.spelling.better(word)
            # a word that is not much rarer than the "better" one is no mistake, only one the list does not know
            # (two letters off needs a stronger case than one: couscous is not conscious)
            if better and (6 if distance(word, better, 1) <= 1 else 60) * self.uses(word) < self.uses(better):
                changes[word] = better
        return re.sub(r"[^\W_]+(?:'[^\W_]+)?", lambda m: changes.get(m[0].lower(), m[0]), question) if changes else ""

    def best_passages(self, searches, _=None, topic=None, count=12):
        """For the ML model: the most useful pieces of text across several searches."""
        pool = OrderedDict()
        for terms in searches:
            for place, doc in enumerate(self.search(terms, topic, 14, 6)):
                for order, part in enumerate(doc.get("parts", [])[:3]):
                    key = (doc["book"].id, doc["path"], doc["page"], part[0])
                    score = part[3] + 0.5 * doc["score"] - 0.02 * place - 0.05 * order
                    if key not in pool or pool[key][0] < score:
                        pool[key] = (score, doc, part[0])
        out, per_doc = [], Counter()
        for score, doc, part in sorted(pool.values(), key=lambda x: -x[0]):
            key = (doc["book"].id, doc["path"])
            if per_doc[key] < 3:
                per_doc[key] += 1
                out.append((doc, part))
            if len(out) == count:
                break
        return out
