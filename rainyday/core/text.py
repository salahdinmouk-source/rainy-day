"""Words, stems, passages and snippets. Nothing here knows about files or windows."""
import html, re
from collections import OrderedDict

STOP = set("""a an and any are as at be been but by can could did do does for from get give had has have having he her
him his how i if in into is it its make makes making me my need needs of on or our she should so some someone tell than
that the their them then there these they this to up us use using want was way ways we were what when where which who
why will with without would you your about please explain best
wont cant dont doesnt didnt isnt wasnt couldnt wouldnt arent hasnt havent""".split())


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
DRESSED = re.compile(r"<([a-zA-Z][a-zA-Z0-9]*)\s(?:[^>\"']|\"[^\"]*\"|'[^']*')*>")  # a tag with attributes, which may themselves hold a ">"


def html_to_text(page):
    page = DRESSED.sub(r"<\1>", CUT.sub(" ", page))
    page = BLOCK.sub("\n", CELL.sub("  ", page))
    page = html.unescape(TAG.sub("", page))
    page = re.sub(r"\[(?:\d+|edit|citation needed)\]", "", page)
    page = re.sub(r"[^\S\n]+", " ", page)
    page = re.sub(r"\b(Asked|Active)\s+[A-Z][a-z]{2} \d\d[\s\S]{0,20}?\d\d:\d\d|\bViewed\s+[\d,.km]+\s+times", " ", page)
    return re.sub(r"\s*\n\s*", "\n", page).strip()


# lines at the top of old pages that only lead elsewhere
LEADING = re.compile(r"Back to |Page of CD3WD|\(introduction|Home$|Contents$|Previous|Next", re.I)


def first_title(lines, most=90):
    """A title for a page that has none: its first real line. Pages of the Village Technology books start with the book's name, then the chapter."""
    lines = [x.strip() for x in lines if x and x.strip()][:12]
    in_book = any(x.startswith("Page of CD3WD") for x in lines[:3])
    real = [x for x in lines if len(x) > 3 and not LEADING.match(x)]
    if not real:
        return ""
    title = real[0]
    if in_book:
        title = re.sub(r"\s*\([^()]*\d{4}[^()]*\)?\s*$", "", title)  # (publisher, year, pages)
        after = lines[lines.index(real[0]) + 1:][:1]
        if after and after[0] in real and len(after[0]) <= 80 and after[0][-1] not in ".,;":
            title = f"{after[0]} ({title})"
    return title if len(title) <= most else title[:most - 1].rsplit(" ", 1)[0] + "\u2026"


NUMBERED = re.compile(r"[^a-z#]*#\s*\d+[^a-z]*$")  # "TECHNICAL PAPER #75": a number, not a title


def real_title(title, lines):
    """The title itself, unless it is only a paper's number: then what the paper is called, from the capitals under that number."""
    if not NUMBERED.match(title.strip()):
        return title
    lines = [x.strip() for x in lines][:30]
    at = next((i for i, x in enumerate(lines) if NUMBERED.match(x)), None)
    name = []
    for line in lines[at + 1: at + 6] if at is not None else []:
        if not line.isupper() or re.match(r"(BY|PAR|POR|VON|DI)\b", line):
            break
        name.append(line)
    return " ".join(name).capitalize() or title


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
