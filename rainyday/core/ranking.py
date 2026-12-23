"""Puts the most useful pages first."""
import math, re
from collections import Counter

from .catalog import trust
from .text import STOP, passages, stem, words

# iFixit names thousands of products after ordinary things (Fire, Earthquake), so without one of these words its pages step back
FIXING = {stem(w) for w in """fix repair replace replacement cracked disassemble disassembly teardown screen battery charger charging port keyboard button
hinge speaker microphone camera motherboard phone iphone ipad macbook laptop tablet console controller headphones printer watch tv motor engine brake tire tube zipper sew strap device""".split()}

FOOTNOTES = re.compile(r"\bArchived\b|\bRetrieved\b|\bdoi:|\bPMID\b|\bPMC\b|\bISBN\b|\bISSN\b|\bet al\b|Wayback Machine|University Press")


def rank(docs, terms):
    stems = [stem(t) for t in terms]
    wanted = set(stems)
    if not docs or not wanted:
        return docs
    fixing = bool(wanted & FIXING)
    for doc in docs:
        doc["terms"], doc["parts"] = terms, []
        for part in passages(doc["text"])[:120]:
            tokens = [stem(w) for w in words(part)]
            hits = Counter(t for t in tokens if t in wanted)
            if hits:
                doc["parts"].append([part, hits, len(tokens)])
                doc["said"] = doc.get("said") or len(stems) > 1 and any(tokens[i:i + len(stems)] == stems for i, t in enumerate(tokens) if t == stems[0])
        # a page answers to its own title, and to another name when that is word for word what was asked (else "start a fire" finds Pyromania)
        named_by = lambda name: [stem(w) for w in words(name) if w.lower() not in STOP]
        others = [n for n in map(named_by, doc.get("aka", ())) if "".join(n) == "".join(stems)]
        doc["names"] = [named_by(doc["title"])] + [stems for _ in others[:1]]
        doc["has"] = set().union(*(p[1].keys() for p in doc["parts"])) if doc["parts"] else set()
    weight = {t: math.log(1 + len(docs) / (1 + sum(t in d["has"] for d in docs))) + 0.35 for t in wanted}
    total = sum(weight.values())

    def named(name):
        """How well a title fits the question: how much of the question it covers, and how much else it is about."""
        if not name:
            return 0
        common = wanted & set(name)
        fit = 0.9 * sum(weight[t] for t in common) / total * (0.5 + 0.5 * len(common) / len(set(name)))
        return fit + (0.6 if set(name) == wanted else 0.25 if set(name) <= wanted else 0)

    for doc in docs:
        for part in doc["parts"]:
            score = sum(weight[t] * n * 2.2 / (n + 0.6 + 0.6 * part[2] / 150) for t, n in part[1].items())
            if len(FOOTNOTES.findall(part[0])) >= 3:
                score *= 0.3  # a list of references says little by itself
            part.append(score / total * (0.4 + 0.6 * sum(weight[t] for t in part[1]) / total))
        doc["parts"].sort(key=lambda p: -p[3])
        best = doc["parts"][0][3] if doc["parts"] else 0
        whole = sum(weight[t] for t in doc["has"]) / total
        doc["score"] = best + 0.7 * whole + max(map(named, doc["names"])) + (0.2 if doc.get("said") else 0) + trust(doc["book"])
        if doc["book"].id.startswith("ifixit") and not fixing:
            doc["score"] -= 0.6
        if re.search(r"\((disambiguation|film|song|album|band|TV series)\)|\bAct\b|^List of|^(Category|Template|Portal|Wikipedia):", doc["title"]):
            doc["score"] -= 0.5
    return sorted(docs, key=lambda d: -d["score"])
