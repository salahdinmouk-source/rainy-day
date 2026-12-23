"""Spots typing mistakes by comparing with the words the library really uses (assets/words.txt, made by tools/make_words.py)."""
import os
from collections import defaultdict

from .text import STOP

LETTERS = "abcdefghijklmnopqrstuvwxyz"
FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "words.txt")


def distance(a, b, most):
    """How many letters are missing, extra, wrong or swapped. Gives up above `most`."""
    before, last = None, list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        now = [i]
        for j, y in enumerate(b, 1):
            best = min(last[j] + 1, now[-1] + 1, last[j - 1] + (x != y))
            if before and j > 1 and x == b[j - 2] and a[i - 2] == y:
                best = min(best, before[j - 2] + 1)
            now.append(best)
        if min(now) > most:
            return most + 1
        before, last = last, now
    return last[-1]


class Spelling:
    def __init__(self, file=FILE):
        self.count, self.by_start = {}, defaultdict(list)
        try:
            with open(file, encoding="ascii") as f:
                for line in f:
                    word, n = line.split()
                    self.count[word] = int(n)
        except (OSError, ValueError):
            self.count = {}  # without the list, words are simply left as typed
        for word, n in self.count.items():
            if n >= 12 and word not in STOP:
                self.by_start[word[0]].append(word)

    def _near(self, word):
        cuts = [(word[:i], word[i:]) for i in range(len(word) + 1)]
        return {a + b[1:] for a, b in cuts if b} | {a + b[1] + b[0] + b[2:] for a, b in cuts if len(b) > 1} | \
               {a + c + b for a, b in cuts for c in LETTERS} | \
               ({a + c + b[1:] for a, b in cuts if a and b for c in LETTERS} if len(word) > 4 else set())  # a wrong letter in a short word makes too many others: berm, beam

    def better(self, word):
        """The word that was probably meant, or None when this one is fine or nothing is close."""
        if not self.count or word in self.count or len(word) < 4 or not (word.isascii() and word.isalpha()):
            return None
        if word.endswith("s") and word[:-1] in self.count:
            return None
        near = [w for w in self._near(word) if self.count.get(w, 0) >= 12 and w not in STOP and (w[0] == word[0] or sorted(w) == sorted(word))]  # the first letter is almost never wrong
        first = None
        if near:  # a doubled or dropped letter is the likeliest slip; then the commoner word
            first = max(near, key=lambda w: self.count[w] * (4 if set(w) == set(word) else 1))
        if len(word) >= 7:
            close = [w for w in self.by_start[word[0]] if abs(len(w) - len(word)) <= 2 and distance(word, w, 2) <= 2]
            second = max(close, key=self.count.get, default=None)
            # the nearest word can be a known misspelling itself (hemmorage): then the far commoner one was meant
            if second and (not first or self.count[second] > 20 * self.count[first]):
                return second
        return first
