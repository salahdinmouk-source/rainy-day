"""Makes rainyday/assets/words.txt: every word the library really uses, with how many pages or titles hold it. The search uses it to spot typing mistakes.
Run again after adding books: set RAINY_DAY_HOME, then tools\\python\\python.exe tools\\make_words.py"""
import os, re, sqlite3, sys, time
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rainyday.core.catalog import is_forum
from rainyday.core.library import Library
HOME = os.environ["RAINY_DAY_HOME"]; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
index = next(p for p in (os.path.join(HOME, "data", "manuals.sqlite"), os.path.join(HOME, "app", "manuals.sqlite")) if os.path.exists(p))
word = re.compile(r"[a-z]{3,20}"); pages, titles, vouched, t = Counter(), Counter(), set(), time.time()
db = sqlite3.connect(f"file:{index}?mode=ro", uri=True)
for (body,) in db.execute("SELECT body FROM pages"): pages.update(set(word.findall(body.lower())))
print(len(pages), "words in the manuals", round(time.time() - t), "s")
for b in Library(os.path.join(HOME, "library"), index).books.values():
    n = b.zim.all_entry_count
    if b.id.startswith("cd3wd") or is_forum(b.id): continue  # forum posts are full of the very mistakes this list must catch
    start, own, wiki = time.time(), Counter(), b.id.startswith("wikipedia_en")
    for i in range(n):
        try:
            entry = b.zim.get_entry_by_id(i); name = entry.title
            if wiki and entry.is_redirect: continue  # Wikipedia keeps redirects for common typing mistakes
        except Exception: continue
        if "/" in name and "." in name or len(name) > 160: continue
        own.update(set(word.findall(name.lower())))
        if time.time() - start > 25: print("cut short:", b.name, i, "of", n); break
    if b.id.startswith("ifixit"): own = Counter({w: c for w, c in own.items() if c >= 10})  # written by its visitors
    if wiki: vouched = {w for w, c in own.items() if c >= 5}; continue  # known words, so not "corrected", but hardly ever offered as a correction
    titles.update(own)
print(len(titles), "words in titles", round(time.time() - t), "s")
keep = {w: pages[w] + 3 * titles[w] for w in pages.keys() | titles.keys() if pages[w] >= 4 or titles[w] >= 1 and pages[w] + titles[w] >= 2}
for w in vouched: keep.setdefault(w, 1)
with open(os.path.join(ROOT, "rainyday", "assets", "words.txt"), "w", encoding="ascii", newline="\n") as f:
    f.writelines(f"{w} {n}\n" for w, n in sorted(keep.items()))
print(len(keep), "words kept", round(time.time() - t), "s", {w: keep.get(w) for w in ("dehydration", "tourniquet", "atack", "attack", "watter", "water", "paracetamol", "parcetamol", "diarrhoea", "diarrhea", "purfy", "snakebite", "recieve", "brulure", "diahrrea", "recipie", "recipe", "hemmorage", "hemorrhage", "carburator", "carburetor", "scren", "screen", "iphone", "macbook", "honda")})
