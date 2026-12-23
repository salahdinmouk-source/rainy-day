"""Turns an answer or a snippet into the same kind of blocks the reader draws."""
import html, re

from ..core.text import WORD, stem


def marked(text, terms):
    wanted = {stem(t) for t in terms}
    out, at = [], 0
    for m in WORD.finditer(text):
        if stem(m.group()) in wanted:
            out += [html.escape(text[at:m.start()], quote=False), "<mark>", html.escape(m.group(), quote=False), "</mark>"]
            at = m.end()
    return "".join(out) + html.escape(text[at:], quote=False)


def answer_blocks(text, links):
    """links: source number -> address. Numbers that match no source are dropped, never shown as if they were real."""
    def cites(m):
        return "".join(f'<a cite href="{links[int(n)]}">&nbsp;{int(n)}&nbsp;</a> ' for n in re.findall(r"\d+", m[1]) if int(n) in links).rstrip()

    def inline(s):
        s = html.escape(s, quote=False)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"(^|\s)\*([^*\s][^*]*)\*", r"\1<i>\2</i>", s)
        return re.sub(r"\[(\d+(?:\s*,\s*\d+)*)\]", cites, s)

    out = []
    def add(kind, content, marker="", indent=0, level=0):
        out.append({"kind": kind, "html": inline(content), "marker": marker, "indent": indent, "quote": False, "small": False, "level": level})
    for line in text.split("\n"):
        if m := re.match(r"\s*(?:([-*\u2022])|(\d+)[.)])\s+(.*)", line):
            add("item", m[3], "\u2022" if m[1] else m[2] + ".", 1)
        elif m := re.match(r"#+\s+(.*)", line):
            add("heading", m[1], level=3)
        elif line.strip():
            add("para", line)
    return out


def used(text, number):
    return bool(re.search(rf"\[[^\]]*\b{number}\b[^\]]*\]", text))
