"""Checks the core against the real library on the drive. Run: tools\\python\\python.exe tests\\test_core.py"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rainyday.core.library import Library
from rainyday.core.manuals import manuals_in
from rainyday.core.text import keywords, snippet

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HOME = os.environ.get("RAINY_DAY_HOME", r"E:\Rainy Day")
INDEX = next(p for p in (os.path.join(HOME, "data", "manuals.sqlite"), os.path.join(HOME, "app", "manuals.sqlite")) if os.path.exists(p))
t = time.time(); L = Library(os.path.join(HOME, "library"), INDEX)
print(len(L.books), "books opened in", round(time.time() - t, 2), "s; damaged:", L.broken)
for q in ("Make river water safe to drink", "treat a burn", "splint a broken leg", "charge a battery from the sun", "grow potatoes"):
    t = time.time(); terms = keywords(q); found = L.search(terms)
    assert found, q
    print(f"{time.time() - t:5.2f}s {len(found):2} {q} -> {found[0]['title'][:50]} ({found[0]['book'].name}) | {snippet(found[0], terms, 60)}")
for b in L.books.values():
    m = manuals_in(INDEX, b.id)
    if m: print(b.name, len(m), "manuals, first:", m[0])
print("CORE OK")
