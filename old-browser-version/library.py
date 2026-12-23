"""The library: opens the .zim files, searches all of them at once, reads pages out of them."""
import ast, glob, html, math, os, re, sqlite3, threading
from collections import Counter, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from libzim.reader import Archive
from libzim.search import Query, Searcher
from libzim.suggestion import SuggestionSearcher

APP = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(os.path.dirname(APP), "library")
PDF_INDEX = os.path.join(APP, "manuals.sqlite")

# start of file name -> (name shown, topic, what it is)
BOOKS = {
    "mdwiki_en_all": ("Medical Encyclopedia", "medicine", "Illnesses, injuries, medicines and treatment"),
    "zimgit-medicine": ("Medical Manuals", "medicine", "First aid, field medicine and dentistry manuals"),
    "irp.fas.org_en_military-medicine": ("Military Medicine", "medicine", "Army medical field manuals"),
    "nhs.uk_en_medicines": ("Medicines A to Z", "medicine", "What each medicine does, doses and side effects"),
    "zimgit-water": ("Water Manuals", "water", "Finding, collecting and cleaning water"),
    "zimgit-food-preparation": ("Food Manuals", "water", "Storing and preparing food"),
    "usda-2015": ("Home Canning Guide", "water", "Preserving food safely in jars"),
    "cooking.stackexchange": ("Cooking Answers", "water", "Cooking and food safety questions"),
    "zimgit-post-disaster": ("Disaster Manuals", "outdoors", "Shelter, sanitation and staying alive after a disaster"),
    "zimgit-knots": ("Knot Manuals", "outdoors", "Knots, splices and ropework"),
    "outdoors.stackexchange": ("Outdoors Answers", "outdoors", "Camping, navigation and survival questions"),
    "gardening.stackexchange": ("Gardening Answers", "growing", "Growing food, soil and pests"),
    "gardenology": ("Plant Encyclopedia", "growing", "How to grow thousands of plants"),
    "cd3wdproject": ("Village Technology", "building", "Low-tech building, farming and tools"),
    "appropedia": ("Appropedia", "building", "Practical projects you can build"),
    "energypedia": ("Energypedia", "building", "Solar, wind, stoves and off-grid power"),
    "solar.lowtechmagazine": ("Low-tech Magazine", "building", "Old and simple technology that still works"),
    "sustainability.stackexchange": ("Sustainable Living Answers", "building", "Saving energy, reusing, living with less"),
    "ifixit": ("iFixit Repair Guides", "repair", "Step-by-step repairs with photos"),
    "diy.stackexchange": ("Home Repair Answers", "repair", "Plumbing, wiring and building questions"),
    "mechanics.stackexchange": ("Car Repair Answers", "repair", "Cars, engines and motorbikes"),
    "ham.stackexchange": ("Radio Answers", "repair", "Two-way radio and antennas"),
    "wikipedia_en": ("Wikipedia", "wikipedia", "The million most-read articles"),
}

STOP = set("""a an and any are as at be been but by can could did do does for from get give had has have having he her
him his how i if in into is it its make makes making me my need needs of on or our she should so some someone tell than
that the their them then there these they this to up us use using want was way ways we were what when where which who
why will with without would you your about please explain best""".split())


def stem(word):
    word = word.lower()
    for end in ("ments", "ment", "ications", "ication", "ations", "ation", "ying", "ings", "ing", "iers", "ier", "ies", "ied", "edly", "ed", "es", "s", "ly", "y", "e"):
        if word.endswith(end) and len(word) - len(end) >= 3:
            word = word[: -len(end)]
            break
    if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "aeiou":
        word = word[:-1]
    if word.endswith("i") and len(word) > 3:
        word = word[:-1]
    return word


WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?")


def words(text):
    return WORD.findall(text)


def keywords(question):
    all_words = [w.lower() for w in words(question)]
    kept = [w for w in all_words if w not in STOP]
    return list(OrderedDict.fromkeys(kept or all_words))[:9]


CUT = re.compile(r"<(script|style|noscript|svg|nav|head|header|footer|template|button|select)\b.*?</\1\s*>|<!--.*?-->", re.S | re.I)
BLOCK = re.compile(r"</?(p|div|br|li|ul|ol|h[1-6]|tr|table|section|article|dd|dt|dl|blockquote|pre|figure|figcaption|details|summary)\b[^>]*>", re.I)
CELL = re.compile(r"</t[dh]\s*>", re.I)
TAG = re.compile(r"<[^>]+>")


# How far to trust each kind of book when ranking: manuals and medical references first, forum posts last.
def trust(book):
    if "stackexchange" in book.id:
        return -0.45
    if book.topic == "medicine":
        return 0.2
    return 0.0 if book.topic == "wikipedia" else 0.12


def html_to_text(page):
    page = CUT.sub(" ", page)
    page = BLOCK.sub("\n", CELL.sub("  ", page))
    page = html.unescape(TAG.sub("", page))
    page = re.sub(r"\[(?:\d+|edit|citation needed)\]", "", page)
    page = re.sub(r"[^\S\n]+", " ", page)
    page = re.sub(r"\b(Asked|Active)\s+[A-Z][a-z]{2} \d\d[\s\S]{0,20}?\d\d:\d\d|\bViewed\s+[\d,.km]+\s+times", " ", page)
    return re.sub(r"\s*\n\s*", "\n", page).strip()


def passages(text, size=900):
    out, now = [], ""
    for line in text.split("\n"):
        while len(line) > size:
            cut = line.rfind(". ", size // 2, size) + 1 or line.rfind(" ", size // 2, size) or size
            if now:
                out.append(now); now = ""
            out.append(line[:cut].strip()); line = line[cut:].strip()
        if len(now) + len(line) > size and now:
            out.append(now); now = ""
        now = f"{now}\n{line}" if now else line
    if now:
        out.append(now)
    return out


class Book:
    def __init__(self, path):
        self.path = path
        self.id = os.path.basename(path)[:-4]
        match = next((v for k, v in BOOKS.items() if self.id.startswith(k)), None)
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

    def find_titles(self, query, count):
        if not self.titles:
            return []
        with self.lock:
            return list(self.titles.suggest(query).get_results(0, count))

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


class Library:
    def __init__(self):
        self.books = OrderedDict()
        self.broken = []
        for path in sorted(glob.glob(os.path.join(FOLDER, "*.zim"))):
            self._open(path)
        self.pool = ThreadPoolExecutor(8)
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
        for path in sorted(glob.glob(os.path.join(FOLDER, "*.zim"))):
            name = os.path.basename(path)
            if name[:-4] not in self.books and name not in [b[0] for b in self.broken]:
                self._open(path)

    def manual_pages(self):
        if not os.path.exists(PDF_INDEX):
            return {}
        db = sqlite3.connect(f"file:{PDF_INDEX}?mode=ro", uri=True)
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
                title = html.unescape(found.group(1)).strip() if found else path
            title = re.sub(r"\s+[-|–]\s+(NHS|iFixit.*|.*Stack Exchange|LOW.TECH MAGAZINE)\s*$", "", title, flags=re.I)
            value = (got[0], title, html_to_text(page)[:200_000])
        with self.cache_lock:
            self.cache[key] = value
            while len(self.cache) > 600:
                self.cache.popitem(last=False)
        return value

    # ---- searching

    def _from_book(self, book, terms, count):
        paths = OrderedDict()
        query = " ".join(terms)
        try:
            for path in book.find_titles(query, 2):
                paths.setdefault(path)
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
            if "stackexchange" in book.id and not re.match(r"questions/\d+/", path):
                continue
            got = self.text(book, path)
            if got and len(got[2]) > 80:
                out.append({"book": book, "path": got[0], "title": got[1], "text": got[2], "page": None})
        return out

    def _from_manuals(self, terms, books, count):
        if not os.path.exists(PDF_INDEX) or not terms:
            return []
        out, seen = [], set()
        with sqlite3.connect(f"file:{PDF_INDEX}?mode=ro", uri=True) as db:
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
            unique.setdefault((doc["book"].id, doc["path"], doc["page"]), doc)
        docs = self._rank(list(unique.values()), terms)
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

    def _rank(self, docs, terms):
        stems = [stem(t) for t in terms]
        wanted = set(stems)
        if not docs or not wanted:
            return docs
        for doc in docs:
            doc["parts"] = []
            for part in passages(doc["text"])[:120]:
                tokens = [stem(w) for w in words(part)]
                hits = Counter(t for t in tokens if t in wanted)
                if hits:
                    doc["parts"].append([part, hits, len(tokens)])
            doc["heads"] = {stem(w) for w in words(doc["title"])}
            doc["has"] = set().union(*(p[1].keys() for p in doc["parts"])) if doc["parts"] else set()
        weight = {t: math.log(1 + len(docs) / (1 + sum(t in d["has"] for d in docs))) + 0.35 for t in wanted}
        total = sum(weight.values())
        for doc in docs:
            for part in doc["parts"]:
                score = sum(weight[t] * n * 2.2 / (n + 0.6 + 0.6 * part[2] / 150) for t, n in part[1].items())
                part.append(score / total * (0.4 + 0.6 * sum(weight[t] for t in part[1]) / total))
            doc["parts"].sort(key=lambda p: -p[3])
            best = doc["parts"][0][3] if doc["parts"] else 0
            whole = sum(weight[t] for t in doc["has"]) / total
            title = sum(weight[t] for t in wanted & doc["heads"]) / total
            exact = 0.35 if doc["heads"] and doc["heads"] <= wanted else 0
            doc["score"] = best + 0.7 * whole + 0.9 * title + exact + trust(doc["book"])
        return sorted(docs, key=lambda d: -d["score"])

    def best_passages(self, searches, question_terms, topic=None, count=12):
        """For the AI: the most useful pieces of text across several searches."""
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


def snippet(doc, terms, size=260):
    part = doc["parts"][0][0] if doc.get("parts") else doc["text"][: size * 2]
    part = re.sub(r"\s+", " ", part)
    wanted = {stem(t) for t in terms}
    spots = [m.start() for m in WORD.finditer(part) if stem(m.group()) in wanted]
    start = 0
    if spots:
        start = max(spots, key=lambda s: sum(s <= x < s + size for x in spots))
        start = max(0, start - 50)
        if start:
            start = part.find(" ", start) + 1
    piece = part[start: start + size]
    if start + size < len(part):
        piece = piece.rsplit(" ", 1)[0] + " …"
    return ("… " if start else "") + piece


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
