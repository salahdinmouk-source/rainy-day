"""Reads many pages of every book and checks that no words were lost and nothing crashed."""
import os, re, sys, time, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rainyday.core.library import Library
from rainyday.core.text import html_to_text
from rainyday.reader.article import Article, words_of
sys.stdout.reconfigure(encoding="utf-8", errors="replace"); HOME = os.environ.get("RAINY_DAY_HOME", r"E:\Rainy Day"); only = sys.argv[1:]
L = Library(os.path.join(HOME, "library"), "none")
W = re.compile(r"[^\W_]{2,}"); end = time.time() + 45; bad = 0
books = [b for b in L.books.values() if not only or b.id.startswith(tuple(only))]
for b in books:
    n = b.zim.all_entry_count; pages = 0; slow = 0; worst = (1, ""); total = lost = 0; missing = collections.Counter(); stop = time.time() + 42 / len(books)
    for i in range(7, n, max(1, n // 220)):
        if time.time() > stop: break
        e = b.zim.get_entry_by_id(i)
        if e.is_redirect: continue
        it = e.get_item()
        if "html" not in it.mimetype: continue
        page = bytes(it.content).decode("utf-8", "replace"); t = time.time()
        try: a = Article(b.id, e.path, page, e.title)
        except Exception as x: bad += 1; print("CRASH", b.id, e.path, repr(x)[:200]); continue
        slow = max(slow, time.time() - t); pages += 1
        want = collections.Counter(W.findall(html_to_text(page).lower())); have = collections.Counter(W.findall(words_of(a.blocks).lower()))
        gone = want - have; w = sum(want.values()); g = sum(gone.values()); total += w; lost += g; missing.update(set(gone))
        if w > 60 and 1 - g / w < worst[0]: worst = (1 - g / w, e.path)
    if pages: print(f"{b.name[:26]:26} {pages:4} pages  kept {1 - lost / max(1, total):6.1%}  worst {worst[0]:4.0%} {worst[1][-60:]}  slowest {slow:.2f}s  missing: {' '.join(k for k, _ in missing.most_common(14))}")
print("CRASHES", bad)
