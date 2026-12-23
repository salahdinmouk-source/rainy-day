"""Reads the plant tables of the papers into one list of plants: names, uses, parts, reported harm, each with its source."""
import glob, os, re, sys
import xml.etree.ElementTree as ET
from collections import Counter, OrderedDict, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
# paper: [(words that must be in the table's heading row, columns by their heading, kind of use)]
TABLES = {
    "8226742": [("Toxic Signs", dict(sci="Scientific Name", local="Local Name", uses="Traditional Uses", part="Poisonous Part", harm="Toxic Signs"), "")],
    "8426073": [("Voucher codes", dict(sci="Plant species", local="Vernacular", part="Parts used", how="Preparation mode", uses="Utilisation"), "")],
    "8468912": [("Local/English Name", dict(sci="Scientific Name", local="Local/English", uses="Therapeutic Uses", how="Part Used", dose="Common Trad"), "")],
    "11420034": [("Local name", dict(sci="Scientific", local="Local name", uses="Therapeutic uses", part="Part used", how="Mode of preparation"), "")],
    "6838988": [("Local name", dict(sci="Scientific name", local="Local name", part="Parts used", how="Preparation", uses="Medicinal uses"), "")],
    "6328421": [("Vernacular name", dict(sci="scientific", local="Vernacular", part="Part used", how="Preparation", uses="therapeutic ef"), "")],
    "7452457": [("Herbarium", dict(sci="Latin names", local="Local names", part="Used part", how="Method of prep", uses="Treated", harm="Toxicity"), "")],
    "11846941": [("Local name", dict(sci="Scientific name", local="Local name", part="Part used", how="Method of traditional", uses="Pathologies", harm="Side effects", dose="Dosage"), "")],
    "12099448": [("Vernacular name", dict(sci="Plant species", local="Vernacular", how="Preparation method", part="Used parts", uses="Reason of use"), "")],
    "9690511": [("Reason for Use", dict(sci="Scientific Name", local="Vernacular", how="Mode of Preparation", uses="Reason for Use"), "")],
    "11507334": [("Local Name(s)", dict(sci="Scientific Name", local="Local Name", part="Used Part", how="Mode(s) of Use"), "Diabetes")],
    "3384669": [("Vernacular name", dict(sci="Putative scientific", local="Vernacular"), "")],
    "8922891": [("Edible part", dict(sci="Species", local="Common name", part="Edible part", food="Food category"), ""), ("Form of preparation", dict(sci="Species", local="Common name", how="Form of preparation"), "")],
    "12888713": [("Use categories", dict(sci="Botanical name", local="Local name", part="Used parts", food="Use categories"), "")],
    "9308024": [("Preserved product", dict(sci="Botanical name", local="Local name", keeps="Preserved product"), "")],
    "7689164": [("Vernacular name", dict(sci="Mentha species", local="Vernacular", part="Used parts", uses="Uses"), "")],
}
def text(e):
    out = []
    def walk(n):
        tag = n.tag.rsplit("}", 1)[-1]
        if tag in ("xref",) and n.get("ref-type") in ("bibr", "table-fn", "fn"): pass
        else:
            if n.text: out.append(n.text)
            for k in n:
                walk(k)
                if k.tag in ("p", "break", "list-item"): out.append(" ; ")
                if k.tail: out.append(k.tail)
    walk(e); return re.sub(r"\s+", " ", "".join(out)).strip(" ;,")
def grid(table):
    """Rows of cells, with cells that span several rows or columns repeated."""
    rows, held = [], {}
    for tr in table.iter("tr"):
        row, c = [], 0
        def fill():
            nonlocal c
            while c in held:
                left, value = held[c]; row.append(value)
                if left > 1: held[c] = (left - 1, value)
                else: del held[c]
                c += 1
        for cell in tr:
            if cell.tag not in ("td", "th"): continue
            fill()
            for _ in range(int(cell.get("colspan") or 1)):
                row.append(text(cell))
                if int(cell.get("rowspan") or 1) > 1: held[c] = (int(cell.get("rowspan")) - 1, row[-1])
                c += 1
        fill(); rows.append(row)
    return rows
NAME = re.compile(r"([A-Z][a-zë]{2,}(?:aceae)?)\s+(?:[x×]\s+)?([a-zë][a-zë-]{2,}(?: [a-z]{3,})?)")
NOT = {"sp", "spp", "var", "subsp", "and", "the", "species", "family", "genus", "seeds"}
def key(s):
    for m in NAME.finditer(re.sub(r"\([^)]*HUMPOM[^)]*\)", "", s.replace(" ;", " ").replace("  ", " "))):
        g, e = m[1], m[2].split()[0]
        if not g.endswith("aceae") and e not in NOT: return f"{g} {e}".replace("herba alba", "herba-alba")
def rows():
    for paper, wants in TABLES.items():
        root = ET.parse(f"{HERE}/sources/PMC{paper}.xml").getroot()
        for mark, cols, kind in wants:
            n = 0
            for t in root.iter("table-wrap"):
                g = grid(t); head = next((i for i, r in enumerate(g[:4]) if any(mark.lower() in c.lower() for c in r)), None)
                if head is None: continue
                at = {}
                for k, w in cols.items():
                    at[k] = next((i for i, c in enumerate(g[head]) if w.lower() in c.lower()), None)
                    if at[k] is None: print("NO COLUMN", paper, k, w, g[head], file=sys.stderr)
                last = None
                for r in g[head + 1:]:
                    d = {k: r[i] if i is not None and i < len(r) else "" for k, i in at.items()}
                    if len(set(r)) <= 1: continue
                    sci = key(d["sci"])
                    if not sci: continue
                    n += 1; yield paper, sci, dict(d, kind=kind)
            print("PMC" + paper, mark, n, "rows", file=sys.stderr)
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); all_rows = list(rows()); seen = {}
    for p, s, d in all_rows:
        seen.setdefault(p, []).append((s, d))
    for p, x in seen.items():
        for s, d in x[3:6]: print(p, s, "|", {k: v[:70] for k, v in d.items() if k != "sci"})
    c = Counter(s for _, s, _ in all_rows); print(len(c), "names;", c.most_common(25))
