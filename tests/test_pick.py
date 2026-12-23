"""Picks text in a real manual and shows that the words between two spots come back in order."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.stdout.reconfigure(encoding="utf-8")
from rainyday.core.library import Library
from rainyday.reader.manual import Manual
L = Library(os.path.join(os.environ["RAINY_DAY_HOME"], "library"), "none"); b = next(b for b in L.books.values() if b.id.startswith("zimgit-medicine"))
from rainyday.core.manuals import manuals_in
path = next(p for p, t in manuals_in(os.path.join(os.environ["RAINY_DAY_HOME"], "data", "manuals.sqlite"), b.id) if t == "Where there is no Doctor")
m = Manual(b.item(path)[3]); n = m.find("Snakebite")[1]; w = m.words(n)
t = time.time(); text, boxes = m.pick((n, w[5][0], w[5][1] + .002), (n, w[60][2], w[60][3] - .002)); print(f"{(time.time() - t) * 1000:.1f} ms, {len(text.split())} words, {len(boxes[n])} lines\n{text}")
back, _ = m.pick((n, w[60][2], w[60][3] - .002), (n, w[5][0], w[5][1] + .002)); assert back == text, "upwards differs from downwards"
two, boxes = m.pick((n, .5, .9), (n + 1, .5, .1)); assert set(boxes) == {n, n + 1}, boxes.keys(); print("two pages:", len(two.split()), "words"); print("PICK OK")
