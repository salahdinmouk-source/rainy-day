"""Turns a library page (HTML of many kinds) into a plain list of blocks the window can draw itself.

Every block is a dict with a "kind": title, heading, para, item, quote, code, image, table, rule or label.
Text is only left out when it is page furniture (menus, search boxes, scripts), never when it is content."""
import base64, html, re
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urljoin

from ..core.text import first_title, real_title

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
SKIP = {"script", "style", "noscript", "noframes", "svg", "nav", "head", "footer", "template", "button", "select", "input", "textarea", "iframe", "object", "map", "audio"}
FURNITURE = {"mw-editsection", "navbox", "s-topbar", "site-header", "left-sidebar", "sidebar-right", "toc", "mw-jump-link", "mw-empty-elt", "nhsuk-header", "nhsuk-breadcrumb",
             "nhsuk-skip-link", "visually-hidden", "v-visible-sr", "s-pagination", "navigation-not-searchable", "authority-control", "catlinks", "printfooter"}
INLINE = {"b": "b", "strong": "b", "i": "i", "em": "i", "cite": "i", "dfn": "i", "var": "i", "u": "u", "ins": "u", "s": "s", "strike": "s", "del": "s", "sub": "sub", "sup": "sup",
          "code": "code", "kbd": "code", "samp": "code", "tt": "code"}
THROUGH = {"span", "font", "small", "big", "abbr", "bdi", "bdo", "time", "mark", "q", "label", "acronym", "nobr", "data", "ruby", "rt", "rp", "o:p", "address", "o", "xml", "picture", "wbr"}
CLOSES = {"li": ({"li"}, {"ul", "ol"}), "dt": ({"dt", "dd"}, {"dl"}), "dd": ({"dt", "dd"}, {"dl"}), "tr": ({"tr", "td", "th"}, {"table"}), "td": ({"td", "th"}, {"tr", "table"}),
          "th": ({"td", "th"}, {"tr", "table"}), "tbody": ({"tbody", "thead", "tfoot", "tr", "td", "th"}, {"table"}), "option": ({"option"}, {"select"})}
ENDS_P = {"p", "div", "ul", "ol", "dl", "table", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre", "hr", "section", "article", "figure", "header", "footer", "form", "center"}
INSIDE = "http://inside.invalid/"  # stands for "in this book" while addresses are worked out
SPACE = re.compile(r"[ \t\r\n\f]+")
BARE = re.compile(r"<(?!img\b)[^>]*>|\s|&nbsp;|\u00a0|\u200b")


RAISED = str.maketrans("0123456789+-\u2212=()n", "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207a\u207b\u207b\u207c\u207d\u207e\u207f")
LOWERED = str.maketrans("0123456789+-\u2212=()", "\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089\u208a\u208b\u208b\u208c\u208d\u208e")
RAISE = re.compile(r"<su([bp])>((?:(?!</?su[bp]>).)*)</su\1>", re.S)


def level_out(text):
    """Footnote numbers become small text on the line, and simple powers become real characters (m\u00b2, CO\u2082)."""
    def one(m):
        plain = html.unescape(re.sub(r"<[^>]+>", "", m[2])).strip()
        if m[1] == "p" and ("<a " in m[2] or plain.startswith("[")):
            return f"<note>{m[2]}</note>"
        table = RAISED if m[1] == "p" else LOWERED
        return plain.translate(table) if plain and all(ord(c) in table for c in plain) else m[0]
    return RAISE.sub(one, text)


def pack(book_id, path):
    return base64.urlsafe_b64encode(f"{book_id}\n{path}".encode()).decode().rstrip("=")


def unpack(token):
    return tuple(base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)).decode().split("\n", 1))


class Node:
    __slots__ = ("tag", "at", "kids", "up")

    def __init__(self, tag, at=(), up=None):
        self.tag, self.at, self.kids, self.up = tag, dict(at), [], up

    def classes(self):
        return set((self.at.get("class") or "").split())

    def all(self, *tags):
        stack = [self]
        while stack:
            n = stack.pop()
            for k in reversed(n.kids):
                if isinstance(k, Node):
                    stack.append(k)
            if n is not self and (not tags or n.tag in tags):
                yield n

    def text(self):
        return "".join(k if isinstance(k, str) else "" if k.tag in SKIP else " " if k.tag == "br" else k.text() for k in self.kids)


class Tree(HTMLParser):
    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.top = self.now = Node("top")
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, at):
        if tag in CLOSES:
            shut, stop = CLOSES[tag]
            n, last = self.now, None
            while n and n.tag not in stop:
                if n.tag in shut:
                    last = n
                n = n.up
            if last:
                self.now = last.up
        elif tag in ENDS_P:
            n = self.now
            while n and n.tag in INLINE or n and n.tag in THROUGH or n and n.tag == "a":
                n = n.up
            if n and n.tag == "p":
                self.now = n.up
        node = Node(tag, at, self.now)
        self.now.kids.append(node)
        if tag not in VOID:
            self.now = node

    def handle_startendtag(self, tag, at):
        self.handle_starttag(tag, at)
        if tag not in VOID and tag not in ("a", "span", "div", "p", "td", "th", "b", "i"):
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        n = self.now
        while n and n.tag != tag:
            if n.tag in ("td", "th", "table") and tag not in ("table", "tr", "tbody", "thead", "tfoot", "td", "th", "body", "html"):
                return
            n = n.up
        if n and n.up:
            self.now = n.up

    def handle_data(self, text):
        self.now.kids.append(text)


def number(value):
    found = re.match(r"\s*(\d+(?:\.\d+)?)\s*(ex|em)?", value or "")
    return round(float(found[1]) * {"ex": 8, "em": 16}.get(found[2], 1)) if found else 0


class Article:
    def __init__(self, book_id, path, page, title=""):
        self.book, self.path, self.blocks, self.anchors, self.title = book_id, path, [], {}, title
        self.base = INSIDE + quote(path, safe="/:@!$&'()*+,;=~")
        self.buf, self.open, self.waiting = [], [], []
        self.indent, self.marker, self.quote, self.small, self.score = 0, "", 0, False, None
        top = Tree(page).top
        for b in top.all("base"):
            if b.at.get("href"):
                self.base = urljoin(self.base, b.at["href"])
        self.forum = "stackexchange" in book_id
        body = next(top.all("body"), top)
        self.flow(self.root(body))
        self.flush()
        self.tidy()

    def root(self, body):
        for test in ((lambda n: self.forum and n.at.get("id") == "content"), (lambda n: n.tag == "main"), (lambda n: n.at.get("id") in ("content", "mw-content-text"))):
            for n in body.all():
                if test(n) and len(n.text()) > 0.4 * len(body.text()):
                    return n
        return body

    # ---- where links and pictures point
    def target(self, href):
        full, _, spot = urljoin(self.base, href.strip()).partition("#")
        if full.startswith(INSIDE):
            path = unquote(full[len(INSIDE):])
            return "page:" + pack(self.book, path) + ("#" + unquote(spot) if spot else "")
        return "web:" + full

    # ---- collecting text
    def flush(self, kind="para", **more):
        text = "".join(self.buf) + "".join(f"</{c}>" for _, c in reversed(self.open))
        self.buf = [o for o, _ in self.open]
        if not BARE.sub("", text):
            return
        text = level_out(text)
        text = re.sub(r"^((?:<[^>]+>)*)\s+", r"\1", text)
        text = re.sub(r"(?:\s|<br>)+((?:</[^>]+>)*)$", r"\1", text)
        text = re.sub(r"^(?:<br>\s*)+", "", text)
        self.add({"kind": "item" if self.marker and kind == "para" else kind, "html": text, **more})

    def add(self, block):
        block.update(indent=self.indent, marker=self.marker, quote=bool(self.quote), small=self.small)
        self.marker = ""
        for spot in self.waiting:
            self.anchors.setdefault(spot, len(self.blocks))
        self.waiting = []
        self.blocks.append(block)

    def wrap(self, node, start, end):
        self.buf.append(start); self.open.append((start, end))
        self.flow(node)
        self.open.pop(); self.buf.append(f"</{end}>")

    # ---- walking the page
    def skip(self, n):
        if n.tag in SKIP or n.classes() & FURNITURE or n.at.get("role") == "navigation":
            return True
        if n.tag == "header" and not any(n.all("h1")):
            return True
        return bool(re.search(r"display\s*:\s*none", n.at.get("style") or ""))

    def flow(self, node):
        for k in node.kids:
            if isinstance(k, str):
                text = html.escape(SPACE.sub(" ", k), quote=False)
                if text != " " or self.buf and not self.buf[-1].endswith(" "):
                    self.buf.append(text)
            elif "mwe-math-element" in k.classes():
                self.formula(k)
            elif not self.skip(k):
                for spot in (k.at.get("id"), k.at.get("name") if k.tag == "a" else None):
                    if spot:
                        self.waiting.append(spot)
                self.element(k)

    def element(self, n):
        tag = n.tag
        if tag in INLINE:
            self.wrap(n, f"<{INLINE[tag]}>", INLINE[tag])
        elif tag == "a" and n.at.get("href") and not n.at["href"].startswith(("javascript:", "data:")):
            self.wrap(n, '<a href="%s">' % html.escape(self.target(n.at["href"])), "a")
        elif tag == "a" or tag in THROUGH:
            self.flow(n)
        elif tag == "br":
            self.buf.append("<br>")
        elif tag == "img":
            self.image(n)
        elif tag == "math":
            self.formula(n)
        elif re.fullmatch(r"h[1-6]", tag):
            self.flush()
            keep, self.indent = self.indent, 0
            self.flow(n)
            self.buf = [re.sub(r"</?a\b[^>]*>", "", x) for x in self.buf]
            self.flush("title" if tag == "h1" else "heading", level=int(tag[1]))
            self.indent = keep
        elif tag == "hr":
            self.flush(); self.add({"kind": "rule", "html": ""})
        elif tag == "pre":
            self.flush()
            text = n.text().strip("\n")
            if text.strip():
                self.add({"kind": "code", "html": html.escape(text, quote=False)})
        elif self.forum and self.post(n):
            pass
        elif tag in ("ul", "ol", "menu", "dir"):
            self.list(n)
        elif tag == "table":
            self.table(n)
        elif tag == "blockquote":
            self.flush(); self.quote += 1; self.flow(n); self.flush(); self.quote -= 1
        elif tag == "dt":
            self.flush(); self.wrap(n, "<b>", "b"); self.flush()
        elif tag == "dd":
            self.flush(); self.indent += 1; self.flow(n); self.flush(); self.indent -= 1
        elif tag in ("figcaption", "caption"):
            self.flush(); keep, self.small = self.small, True; self.flow(n); self.flush(); self.small = keep
        elif tag == "summary":
            self.flush(); self.wrap(n, "<b>", "b"); self.flush()
        elif tag == "video":
            self.flush(); self.add({"kind": "label", "html": "There is a video here, which this program cannot play."})
        else:
            self.flush(); self.flow(n); self.flush()

    def list(self, n):
        self.flush()
        count = number(n.at.get("start")) or 1
        plain = "list-style:none" in (n.at.get("style") or "").replace(" ", "") or bool(n.classes() & {"gallery", "comments-list", "plainlist"})
        self.indent += 1
        for k in n.kids:
            if isinstance(k, Node) and k.tag == "li":
                if self.skip(k):
                    continue
                if k.at.get("id"):
                    self.waiting.append(k.at["id"])
                self.marker = "" if plain else f"{number(k.at.get('value')) or count}." if n.tag == "ol" else "\u2022"
                count += 1
                self.flow(k); self.flush(); self.marker = ""
            elif isinstance(k, Node):
                self.flow(Holder(k)); self.flush()
            elif k.strip():
                self.flow(Holder(k)); self.flush()
        self.indent -= 1

    def post(self, n):
        """Question and answer sites: names each answer and its score, and keeps the votes column out of the text."""
        kinds = n.classes()
        if "fw-wrap" in kinds and SPACE.sub(" ", n.text()).strip().startswith("Asked"):  # asked, active, viewed: one quiet line
            self.flush(); self.add({"kind": "label", "html": " \u00b7 ".join(html.escape(SPACE.sub(" ", k.text()).strip()) for k in n.kids if isinstance(k, Node) and k.text().strip())})
            return True
        if "s-user-card--awards" in kinds or "-flair" in kinds or n.tag == "ul" and any("badge" in " ".join(k.classes()) for k in n.all()):
            return True
        if "votecell" in kinds:
            found = re.search(r"-?\d+", n.text())
            who = n.up
            while who and not who.classes() & {"answer", "question"}:
                who = who.up
            if who and "answer" in who.classes():
                good = "accepted-answer" in who.classes()
                self.flush(); self.add({"kind": "label", "html": f"{'Accepted answer' if good else 'Answer'}, {found[0] if found else 0} votes"})
            return True
        if kinds & {"comments", "js-comments-container"}:
            self.flush(); keep, self.small = self.small, True
            self.indent += 1; self.flow(n); self.flush(); self.indent -= 1; self.small = keep
            return True
        return False

    def formula(self, n):
        image = n if n.tag == "img" else next(n.all("img"), None)
        if image is not None and image.at.get("src"):
            return self.image(image, True)
        note = next(n.all("annotation"), None)
        maths = n if n.tag == "math" else next(n.all("math"), None)
        text = (note.text() if note else "") or (maths.at.get("alttext") if maths else "") or n.text()
        text = re.sub(r"^\{\\displaystyle\s*(.*)\}$", r"\1", SPACE.sub(" ", text).strip())
        self.buf.append(f"<code>{html.escape(text, quote=False)}</code>")

    def image(self, n, ink=False):
        src = n.at.get("src") or n.at.get("data-src") or ""
        if not src or src.startswith("data:"):
            return
        target = self.target(src)
        if target.startswith("web:"):
            return
        style = n.at.get("style") or ""
        size = [number(n.at.get(k)) or number((re.search(rf"(?<![-\w]){k}\s*:\s*([\d.]+\s*\w*)", style) or [0, ""])[1]) for k in ("width", "height")]
        if (n.at.get("height") == "1" or n.at.get("width") == "1") and not ink:
            return
        token = ("ink-" if ink else "") + target[5:].partition("#")[0]
        if ink or 0 < size[0] <= 40 or 0 < size[1] <= 28:
            shape = "".join(f' {k}="{v}"' for k, v in zip(("width", "height"), size) if v)
            self.buf.append(f'<img src="pic:{token}"{shape}>')
            return
        link = next((o[9:-2] for o, c in reversed(self.open) if c == "a"), "")
        self.flush()
        self.add({"kind": "image", "html": "", "pic": token, "wide": size[0], "tall": size[1], "alt": (n.at.get("alt") or "").strip(), "link": html.unescape(link)})

    # ---- tables
    def rows(self, table):
        for part in table.kids:
            if isinstance(part, Node):
                if part.tag == "tr":
                    yield part
                elif part.tag in ("tbody", "thead", "tfoot"):
                    yield from (r for r in part.kids if isinstance(r, Node) and r.tag == "tr")

    def table(self, n):
        self.flush()
        for cap in (k for k in n.kids if isinstance(k, Node) and k.tag == "caption"):
            self.wrap(cap, "<b>", "b"); self.flush()
        rows = [[c for c in r.kids if isinstance(c, Node) and c.tag in ("td", "th")] for r in self.rows(n) if not self.skip(r)]
        rows = [r for r in rows if r]
        wide = max((len(r) for r in rows), default=0)
        layout = wide < 2 or any(n.all("table", "h1", "h2", "h3", "hr", "pre")) or any(len(c.text()) > 900 for r in rows for c in r)
        if layout:  # a table used only to place things on the page: read it cell by cell
            for r in rows:
                for c in r:
                    self.flow(Holder(c, unwrap=True)); self.flush()
            for k in n.kids:  # broken tables sometimes hold text outside any row
                if isinstance(k, str) and k.strip() or isinstance(k, Node) and k.tag not in ("tr", "tbody", "thead", "tfoot", "caption", "colgroup", "col"):
                    self.flow(Holder(k)); self.flush()
            return
        outer, out, pictures, cells = (self.buf, self.open), [], [], 0
        for r in rows:
            line = []
            for c in r:
                text, found = self.cell(c)
                pictures += found
                cells += bool(BARE.sub("", text))
                span = "".join(f' {k}="{number(c.at.get(k))}"' for k in ("colspan", "rowspan") if number(c.at.get(k)) > 1)
                line.append(f"<{c.tag}{span}>{text}</{c.tag}>")
            if any(BARE.sub("", x) for x in line):
                out.append("<tr>" + "".join(line) + "</tr>")
        self.buf, self.open = outer
        for p in pictures:
            self.add(p)
        if cells:
            self.add({"kind": "table", "html": "".join(out), "columns": wide})

    def cell(self, c):
        """One table cell as a single piece of text; larger pictures are handed back separately."""
        keep = self.blocks, self.buf, self.open, self.indent, self.marker, self.quote, self.small, self.waiting
        self.blocks, self.buf, self.open, self.indent, self.marker, self.quote, self.waiting = [], [], [], 0, "", 0, []
        self.flow(Holder(c, unwrap=True)); self.flush()
        made, spots = self.blocks, self.waiting
        self.blocks, self.buf, self.open, self.indent, self.marker, self.quote, self.small, self.waiting = keep
        self.waiting += spots
        text = "<br>".join((b["marker"] + " " if b.get("marker") else "") + b["html"] for b in made if b["kind"] != "image" and b["html"])
        return text, [b for b in made if b["kind"] == "image"]

    # ---- finishing
    def tidy(self):
        plain = lambda b: html.unescape(re.sub(r"<[^>]+>", "", b["html"])).strip().lower()
        self.title = real_title(self.title, [x for b in self.blocks[:30] for x in plain_text(b).split("\n")]) if self.title else ""
        titles = [i for i, b in enumerate(self.blocks) if b["kind"] == "title"]
        if titles:
            self.title = html.unescape(re.sub(r"<[^>]+>", "", self.blocks[titles[0]]["html"])).strip()
        elif not self.title or self.title in (self.path, self.path.rsplit("/", 1)[-1]) or self.title.startswith("www."):
            first = self.first_words()  # no title anywhere: the first words will do
            self.title = first if len(first) < 90 else first[:80].rsplit(" ", 1)[0] + "\u2026"
        elif not (self.blocks and plain(self.blocks[0]) == self.title.lower()):
            self.blocks.insert(0, {"kind": "title", "html": html.escape(self.title, quote=False), "indent": 0, "marker": "", "quote": False, "small": False, "level": 1})
            self.anchors = {k: v + 1 for k, v in self.anchors.items()}

    def first_words(self):
        return first_title(SPACE.sub(" ", plain_text({"html": piece})) for b in self.blocks[:12] for piece in re.split(r"</t[dh]>|<br>", b["html"]))

    def contents(self):
        """The headings, for the list at the side: (text, level, block number)."""
        return [(html.unescape(re.sub(r"<[^>]+>", "", b["html"])).strip(), b["level"], i) for i, b in enumerate(self.blocks) if b["kind"] == "heading" and b["level"] <= 3]


class Holder:
    """Lets flow() walk one loose piece, or only the inside of a table cell."""
    def __init__(self, piece, unwrap=False):
        self.kids = piece.kids if unwrap else [piece]


def plain_text(block):
    return html.unescape(re.sub(r"<[^>]+>", "", block["html"])).strip()


def words_of(blocks):
    return html.unescape(" ".join(re.sub(r"<[^>]+>", " ", b["html"]) for b in blocks))
