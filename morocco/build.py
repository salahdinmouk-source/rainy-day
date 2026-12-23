"""Builds library file morocco_en_2026-12.zim: plant pages, guides, the papers and the French pages. Usage: tools\\python\\python.exe morocco\\build.py <output.zim>"""
import glob, html, json, os, re, sys
import xml.etree.ElementTree as ET
from collections import Counter, OrderedDict, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.stdout.reconfigure(encoding="utf-8")
from urllib.parse import quote, unquote
import plants
from doses import DOSES
from facts import CARE, DANGER, NAMES, SAME
from guides import GUIDES
from libzim.writer import Creator, Hint, Item, StringProvider
E, OUT = html.escape, sys.argv[1]
MOVE = {"Artemisia absinthum": "Artemisia absinthium", "Olea europea": "Olea europaea", "Ziziphus jujube": "Ziziphus jujuba", "Thymus saturejoides": "Thymus satureioides", "Ephedra alata": "Ephedra alata"}
DANGER, CARE = dict(DANGER), dict(CARE)
for k in ("Myristica fragrans", "Cannabis sativa", "Solanum nigrum"): CARE[k] = DANGER.pop(k)
CARE["Mentha piperita"] = ""
canon = lambda s: MOVE.get(SAME.get(s, s), SAME.get(s, s))

# ---- papers
def meta(root):
    g = lambda p: next((plants.text(x) for x in root.iterfind(p)), "")
    names = [" ".join(filter(None, (plants.text(n.find("given-names")) if n.find("given-names") is not None else "", plants.text(n.find("surname"))))) for n in root.iterfind(".//contrib-group/contrib/name") if n.find("surname") is not None]
    year = min((int(x.text) for x in root.iterfind(".//article-meta/pub-date/year") if x.text), default=0)
    lic = re.search(r"creativecommons\.org/licenses/([a-z-]+)", ET.tostring(root.find(".//permissions"), "unicode"))
    return dict(title=re.sub(r"\s+", " ", g(".//article-meta/title-group/article-title")), names=names, year=year, journal=g(".//journal-title"), lic="CC " + lic[1].upper())
ROOTS = {re.search(r"PMC(\d+)", f)[1]: ET.parse(f).getroot() for f in sorted(glob.glob(f"{HERE}/sources/PMC*.xml"))}
META = {i: meta(r) for i, r in ROOTS.items()}
def short(i):
    m = META[i]; who = m["names"][0].split()[-1] if m["names"] else m["journal"]
    return f'<a href="paper_PMC{i}">{E(who)}{" and others" if len(m["names"]) > 2 else ""}, {m["year"]}</a>'
def flow(n):
    """Inline text of a paper, keeping italics, bold, raised and lowered text."""
    keep = {"italic": "i", "bold": "b", "sup": "sup", "sub": "sub"}; tag = n.tag if isinstance(n.tag, str) else ""
    inner = E(n.text or "") + "".join(flow(k) + E(k.tail or "") for k in n)
    return f"<{keep[tag]}>{inner}</{keep[tag]}>" if tag in keep else inner + (" " if tag in ("p", "break", "label", "title") else "")
def block(n, depth):
    t = n.tag
    if t == "title": return f"<h{min(depth, 5)}>{flow(n)}</h{min(depth, 5)}>"
    if t == "sec": return "".join(block(k, depth + 1) for k in n)
    if t in ("table-wrap", "fig"):
        cap = " ".join(flow(k) for k in n if k.tag in ("label", "caption"))
        if t == "fig": return f"<p><small>{cap} (The picture is not included.)</small></p>"
        body = "".join("<tr>" + "".join(f'<{c.tag} colspan="{c.get("colspan") or 1}" rowspan="{c.get("rowspan") or 1}">{flow(c).strip()}</{c.tag}>' for c in r if c.tag in ("td", "th")) + "</tr>" for r in n.iter("tr"))
        return f"<h5>{cap}</h5><table>{body}</table>" + "".join(f"<p><small>{flow(f)}</small></p>" for f in n.iter("table-wrap-foot"))
    if t == "list": return "<ul>" + "".join(f"<li>{''.join(flow(k) for k in li)}</li>" for li in n.iter("list-item")) + "</ul>"
    if t == "p":  # tables and lists can sit inside a paragraph
        out, buf = [], E(n.text or "")
        for k in n:
            if k.tag in ("table-wrap", "fig", "list", "fig-group"): out.append(f"<p>{buf}</p>" + block(k, depth)); buf = ""
            else: buf += flow(k)
            buf += E(k.tail or "")
        return "".join(out) + (f"<p>{buf}</p>" if buf.strip() else "")
    if t in ("fig-group", "table-wrap-group", "boxed-text", "disp-quote", "ack", "app", "app-group", "glossary", "notes"): return "".join(block(k, depth) for k in n)
    return f"<p>{flow(n)}</p>" if isinstance(t, str) and "".join(n.itertext()).strip() else ""
def paper(i):
    r, m = ROOTS[i], META[i]
    top = f'<p>{E(", ".join(m["names"][:8]))}{" and others" if len(m["names"]) > 8 else ""}. {E(m["journal"])}, {m["year"]}. Free to share, {m["lic"]}. PubMed Central: PMC{i}</p>'
    abstract = "".join("<h2>Summary</h2>" + "".join(block(k, 2) for k in a if k.tag != "title") for a in r.iterfind(".//article-meta/abstract") if not a.get("abstract-type"))
    refs = [re.sub(r"\s+", " ", " ".join(x for x in ref.itertext())).strip() for ref in r.iterfind(".//ref-list/ref")]
    return f'<h1>{E(m["title"])}</h1>{top}{abstract}{"".join(block(k, 1) for k in (r.find("body") if r.find("body") is not None else []))}' + ("<h2>References</h2><ol>" + "".join(f"<li><small>{E(x)}</small></li>" for x in refs) + "</ol>" if refs else "")

# ---- French pages
def french():
    known, pages = {}, {}
    for f in glob.glob(f"{HERE}/sources/fr_*.json"):
        d = json.load(open(f, encoding="utf-8")); t = d["parse"]["title"]; pages[t] = d["parse"]; known[t] = known[d["asked"]] = t
        for r in d["parse"].get("redirects", []): known[r["from"]] = t
    for t, d in pages.items():
        x = re.sub(r'<(table|div)[^>]*class="[^"]*(?:navbox|bandeau|ambox|metadata|toc)[^"]*".*?</\1>', "", d["text"], flags=re.S)
        x = re.sub(r"<(style|script)\b.*?</\1>|<img[^>]*>|<sup[^>]*class=\"reference\".*?</sup>", "", x, flags=re.S)
        def link(m):
            to = known.get(unquote(m[1]).split("#")[0].replace("_", " ")); return f'<a href="fr_{quote(to.replace(" ", "_"))}">{m[2]}</a>' if to else m[2]
        x = re.sub(r'<a [^>]*?href="(?:/wiki/|//fr\.wikipedia\.org/wiki/|/w/)([^"]*)"[^>]*>(.*?)</a>', link, x, flags=re.S)
        x = re.sub(r"<h2[^>]*>\s*(?:<[^>]+>\s*)*(Notes et références|Voir aussi|Liens externes|Références)\b.*", "", x, flags=re.S)
        yield t, f"<h1>{E(t)}</h1>{x}<p><small>Wikipédia en français, version {d['revid']}, CC BY-SA 4.0. Auteurs : voir l'historique de la page.</small></p>"

# ---- the plant tables, in plain words
PART = dict(bu="bulb", st="stem", fr="fruit", wp="whole plant", ap="above-ground part", lf="leaf", rt="root", rh="rhizome", se="seed", tw="twig", fl="flower", ba="bark", sta="stamen", lv="leaf", sd="seed", ab="buds", fb="flower buds")
HOW = dict(jui="juice", dec="decoction", inf="infusion", mac="maceration", pow="powder", tis="tea", oin="ointment", mas="massage", ing="eaten", fum="fumigation", coo="cooked", pou="poultice", cat="poultice", cataplasm="poultice", vin="vinegar", crude="raw", poudre="powder", decoctions="decoction", dried="dried", nd="", other="", per="")
TEETH = dict(GD="gum disease", DP="toothache", H="bad breath", ORU="mouth ulcers", DS="stained teeth", TD="tooth decay")
METAB = dict(DT="diabetes", AN="anaemia", HC="high cholesterol", OB="overweight", HT="overactive thyroid")
FOOD = dict(ff="flavouring", fr="fruit", rf="eaten raw", veg="cooked as a vegetable")
SAMEPART = {"leaves": "leaf", "seeds": "seed", "grains": "seed", "roots": "root", "stems": "stem", "flowers": "flower", "fruits": "fruit", "aerial part": "above-ground part", "aerial plants": "above-ground part", "whole plants": "whole plant", "rhizomes": "rhizome", "nd": "", "gums": "resin", "resins": "resin", "flower bud": "flower buds", "cloves": "clove", "pulps": "pulp", "stigmas": "stigma", "flower stigma": "stigma", "tubers": "tuber", "inflorescences": "flower", "inflorescence": "flower", "aerial parts": "above-ground part", "whole": "whole plant", "bulbs": "bulb", "bark of the root": "root bark", "barks": "bark", "underground part": "root or bulb"}
USE = {"gastrointestinal disorders": "stomach and gut trouble", "gastrointestinal diseases": "stomach and gut trouble", "digestive system disorders": "digestive trouble", "digestive disorders": "digestive trouble", "disorders digestive": "digestive trouble", "respiratory diseases": "breathing trouble", "dental pain": "toothache", "abdominal pain": "belly pain", "diabete": "diabetes", "nausea and vomissement": "nausea and vomiting", "skin pathologies": "skin trouble", "facial pills": "", "gastric pain": "stomach pain", "flu": "flu", "grippe": "flu", "cold": "cold", "mouth care": "mouth care", "gum": "gum trouble", "food": "", "magic": "", "none": "", "-": "", "nd": "", "yes": "", "no": "", "diseases": "", "pain general": "pain", "renal insufficiency": "weak kidneys", "renal colic": "kidney colic", "kidney lithiasis": "kidney stones", "renal lithiasis": "kidney stones", "polycystic kidney disease": "kidney cysts", "diuretic": "to pass more water", "hepatic colic": "liver or gallbladder pain", "antispasmodic": "cramps", "antiseptic": "to clean wounds", "anthelmintic": "worms", "emmenagogue": "to bring on periods", "hypertension": "high blood pressure", "hypercholesterolemia": "high cholesterol"}
USE.update({x: "" for x in "illnesses|abdominal|teeth|to relieve|intestine|kidneys|digestive|undefined symptoms|cod|poisoning|scorpion bite|cancer|uterus cancer|liver cancer|general health|digestive system|bad spirit|immunity|cosmetic|healing|hydration|analgesic|eliminate intestinal gas in infants|glue for vision correction|the oil relieves muscular|the oil is very nourishing|detoxification|gynecological and endocrinological injuries|oto-laryngological and pediatric illnesses|infectious and parasitic diseases|respiratory system|musculo-skeletal|micronutrient deficiency|antibiotic|disinfectant".split("|")})
for good, bad in {"cold": "colds|common cold", "flu": "influenza", "diarrhoea": "diarrhea|chronic diarrhea|antidiarrhea", "anaemia": "anemia", "rheumatism": "rheumatic pain|rheumatic pains|inflammatory rheumatism", "liver disease": "liver diseases|hepatoprotective effect|liver congestion", "digestive trouble": "digestive problems|digestive disease|digestive system pathologies|digestive tract disorders|digestive system stimulation|digestion|promotes digestion|facilitates digestion", "stomach pain": "stomach ache|stomachache|gastric disorders", "stomach and gut trouble": "gastro-intestinal disorders", "wind": "intestinal gas|intestinal bloating|abdominal pain intestinal gas", "breathing trouble": "respiratory disorders|respiratory problems|problems of the respiratory system", "chest infection": "respiratory infection|respiratory infections|against respiratory infections|bronchitis and lung infection", "kidney stones": "kidney stone|reduces the risk of kidney stones", "kidney pain": "renal pain|pains of renal colic", "kidney trouble": "renal diseases|renal pathologies", "to pass more water": "diuretic effect", "toothache": "tooth pain|dental abscesses toothache", "mouth ulcers": "mouth-ulcers|stomatitis|stomatite", "gum disease": "gingivitis|gingivites|gingival bleeding gingivites|gingival bleeding gingivitis|gingival bleeding|swollen gums", "tooth decay": "dental caries", "worms": "wormer|helminthiasis|intestinal worms|intestinal parasites|antiparasitic", "loss of appetite": "lack of appetite|appetite|aperitif|stimulates the appetite|anorexia", "skin trouble": "skin diseases|skin problems|dermatological problems|dermatological affections|dermatosis", "skin infection": "skin infections", "eczema": "ezcema", "itching": "pruritus", "high blood pressure": "hypertention|treat high blood pressure|hypotensive", "high cholesterol": "against cholesterol", "diabetes": "antidiabetic|hypoglycemic|lowers blood glucose levels|diabetes management", "heart trouble": "cardiac diseases|heart disease|heart problems", "constipation": "against constipation|relieves constipation|the constipation|purgative", "cough": "against coughing", "fever": "against fever", "acne": "against acne", "dandruff": "against dandruff|anti dandruff", "hair care": "hair|hair protection|strengthen hair|hair strengthening|softens and strengthens hair", "hair growth": "hair lengthening and thickening|hair elongation|lengthening hair", "trouble sleeping": "sleep disorder|sleep disorders|insomnia", "stress and nerves": "stress|anxiety|against anxiety and stress|to relieve and reduce stress|nervousness|nervous disorders|calming|relaxing|sedative|calming for nervous people", "period pain": "menstrual pain|painful menstrual periods", "irregular periods": "menstrual disorders|regulation of the menstrual cycle|regulates the menstrual cycle|regularization of periods in young girls|amenorrhea|delayed menstruation|to bring on periods", "breast milk": "maternal milk|promote the production of breast milk|increased milk for lactating women", "to bring on labour": "induce labor|to induce labor|accelerate labor|facilte labor|facilitates childbirth|facilitation of childbirth|ease childbirth", "infertility": "sterility|women sterility|female sterility|fertility", "piles": "hemoroids|hemorrhoids", "vomiting": "vomissement|prevent vomiting", "wounds": "wound healing|wound inflammation|inflammation of wounds", "heartburn": "pyrosis|digestive reflux", "urinary infection": "urinary tract infection|cystitis|calms urinary tract infections|urinary burns", "urinary trouble": "urinary system disorder|urinary system problem|genito-urinary diseases", "tiredness": "weakness", "overweight": "obesity|weight loss|lose weight", "to gain weight": "weight gain|to weight gain|to increase weight", "pain": "pains|pain killer|relieved pain", "joint pain": "osteoarticular pain|knee pains|joint inflammation|arthritis", "belly pain": "intestinal pain|intestinal colic", "ear infection": "otitis|ear infections|ear pain", "tooth whitening": "whiten the teeth|tooth whitening toothache"}.items():
    USE.update({b: good for b in bad.split("|")})
MISS = set()   # plants that people named as causing miscarriage
def bits(s): return [b.strip(" -–−*.:") for b in re.split(r"[;,/.]| - | – |(?<=[a-z])(?=[A-Z][a-z])", re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", s)) if b.strip(" -–−*.:")]
def parts(s):
    out = []
    for b in bits(s.replace("St -", "St,")):
        for c in (b.split() if len(b.split()) == 2 and b.split()[1] in ("Flowers", "Flower") else [b]):
            c = c.lower(); c = PART.get(c, SAMEPART.get(c, c))
            if c and len(c) < 32 and not c.isdigit(): out.append(c)
    return out
def hows(s): return [h for h in (HOW.get(b.lower(), b.lower()) for x in bits(s) for b in (x.split() if x.lower() in ("decoction crude", "crude decoction", "decoction infusion", "decoction cataplasm", "poudre infusion") else [x])) if h and len(h) < 40 and h not in ("oral", "ap", "nd", "all the methods", "mec", "nature", "dec mac", "or water", "extraction", "eat")]
def uses(p, d):
    if d.get("kind"): return [d["kind"].lower()]
    s = d.get("uses", "")
    if p == "6328421": return [TEETH[b.upper()] for b in bits(s) if b.upper() in TEETH]
    if p == "6838988": return [METAB[b.upper()] for b in bits(s) if b.upper() in METAB]
    out = []
    for b in bits(s):
        for c in re.split(r"\s+and\s+(?=\w+ (?:pain|disorders|stones))", b.lower()):
            if "abort" in c or "labor" in c: MISS.add(d["key"]); continue
            c = USE.get(c, c)
            if c and 2 < len(c) < 60 and not re.search(r"\d", c): out.append(c)
    return out
ARAB = re.compile(r"[\u0600-\u06ff][\u0600-\u06ff\s]*")
def locals_(p, s):
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", s); arab = [a.strip() for a in ARAB.findall(s)]; rest = ARAB.sub(" ", s)
    out = [b.strip(" '\"‘’`´*_-–") for b in re.split(r"[;,/]| or ", rest)]
    if p in ("8468912", "12099448", "9690511"): return [], arab, [b for b in out if len(b) > 2]   # these three give English names
    return [b[:1].upper() + b[1:] for b in out if 2 < len(b) < 32 and not re.search(r"\d", b)], arab, []
class Plant:
    def __init__(self): self.local, self.arab, self.eng, self.uses, self.part, self.how, self.harm, self.food, self.keeps, self.papers, self.dose = [], [], [], defaultdict(set), Counter(), defaultdict(set), defaultdict(set), Counter(), Counter(), OrderedDict(), OrderedDict()
P = defaultdict(Plant)
for p, s, d in plants.rows():
    q = P[canon(s)]; q.papers[p] = 1; a, b, c = locals_(p, d.get("local", "")); q.local += a; q.arab += b; q.eng += c
    d["key"] = canon(s)
    for u in uses(p, d): q.uses[u].add(p)
    how = d.get("how", "")
    if p == "8468912":
        a = how.split("/"); q.part.update(parts(a[0])); how = a[1] if len(a) > 1 else ""
    if p != "8922891":
        for h in hows(how): q.how[h].add(p)
    q.part.update(set(parts(d.get("part", ""))))
    if p == "11846941" and re.search(r"[a-z]{4}", d.get("dose", "")): q.dose[re.sub(r"\s*;\s*;?\s*[-−]?", "; ", d["dose"]).strip(" -;").replace("a green of water", "a glass of water")] = p
    if p != "7452457":
        for h in bits(d.get("harm", "")):
            h = h.lower()
            if len(h) > 3 and h not in ("abdominal", "facial pills", "swilling", "due to drug interactions", "gas effects", "side effects may appear", "in case of excessive increase in blood pressure", "pain general", "sleep") and not re.match(r"no(ne|t mentioned| effect)\b|no effect", h): q.harm[h].add(p)
    if d.get("food"): q.food.update(set(FOOD.get(b.lower(), b.lower()) for b in bits(d["food"].replace("-", ",").replace("–", ","))))
    if d.get("keeps"): q.keeps.update(k for b in bits(d["keeps"]) for k in b.lower().split(" and "))
for s in list(NAMES) + list(DANGER): P[s]
del P["Rosa damascena"]
def uniq(xs):
    seen = OrderedDict()
    for x in xs: seen.setdefault(re.sub(r"[\W_]|(?<=.)[aeiouh]", "", x.lower()) if x.isascii() else x, x)
    return list(seen.values())
def names(s):
    fr, en, more = NAMES.get(s, ("", "", "")); q = P[s]; more = [m.strip() for m in more.split(",") if m.strip()]
    arab = uniq([m for m in more if not m.isascii()] + q.arab); loc = uniq([m for m in more if m.isascii()] + [n for n, _ in Counter(q.local).most_common()])
    en = uniq([e.strip() for e in en.split(",") if e.strip()] + ([e[:1].upper() + e[1:] for e in q.eng if e.isascii()] if not en else []))
    return loc[:9], arab[:4], [f.strip() for f in fr.split(",") if f.strip()], en[:4]
def title(s):
    loc, _, fr, en = names(s); return f"{s} ({', '.join(x for x in ((loc or [''])[0], (en or fr or [''])[0].lower()) if x)})".replace(" ()", "")
path = lambda s: s.replace(" ", "_").replace(".", "")
link = lambda s: f'<a href="{quote(path(s))}">{E(title(s))}</a>'
count = lambda n: f"{n} studies" if n > 1 else "1 study"
def plant(s):
    q, (loc, arab, fr, en) = P[s], names(s); o = [f"<h1>{E(title(s))}</h1>"]
    if s in DANGER: o.append(f"<p><b>{E(re.sub("^Poisonous(?=[. ])", "POISONOUS", DANGER[s]) if DANGER[s].startswith("Poisonous") else "POISONOUS. " + DANGER[s])}</b></p><p>If someone has swallowed it, call the poison centre (0801 000 180) or 141, or go to hospital, even if they feel well. See <a href='Poisoning_in_Morocco'>Poisoning</a>.</p>")
    else:
        care = " ".join(filter(None, (CARE.get(s), "Never in pregnancy: people reported that it can cause miscarriage or bring on labour." if s in MISS and "regnancy" not in CARE.get(s, "") else "")))
        if care: o.append(f"<p><b>Take care.</b> {E(care)}</p>")
    rows = [("In Morocco", ", ".join(loc)), ("Arabic", "، ".join(arab)), ("French", ", ".join(fr)), ("English", ", ".join(en)), ("Scientific", f"<i>{E(s)}</i>")]
    o.append("<h2>Names</h2><ul>" + "".join(f"<li><b>{a}:</b> {b if a == 'Scientific' else E(b)}</li>" for a, b in rows if b) + "</ul>")
    if s in DOSES:
        what, how, no, src = DOSES[s]
        o.append(f"<h2>Useful for, and safe amounts</h2><p>Long used in Europe for {E(what)}. The European Medicines Agency accepts this use.</p><ul>" + "".join(f"<li>{E(h)}</li>" for h in how) + f"</ul><p><b>Who should not:</b> {E(no)}</p><p>See a doctor if it gets worse or lasts more than a week. A level teaspoon of dried leaves is about 1 g, of seeds about 2 to 3 g.</p><p><small>Source: {E(src)}</small></p>")
    if q.uses:
        top = sorted(q.uses.items(), key=lambda x: (-len(x[1]), x[0]))[:24]
        o.append("<h2>What people in Morocco use it for</h2><p>This is what people told researchers. It does not prove that it works.</p><ul>" + "".join(f"<li>{E(u[:1].upper() + u[1:])}{f', {count(len(v))}' if len(v) > 1 else ''}</li>" for u, v in top) + "</ul>")
    if s in DANGER:
        if q.how or q.part: o.append("<h2>How it is prepared</h2><p>Left out on purpose, because this plant can kill or badly harm.</p>")
    elif q.how or q.part or q.dose:
        o.append("<h2>How people prepare it</h2><ul>" + (f"<li><b>Part used:</b> {E(', '.join(k for k, _ in q.part.most_common(6)))}</li>" if q.part else "")
                 + (f"<li><b>Prepared as:</b> {E(', '.join(k for k, _ in sorted(q.how.items(), key=lambda x: -len(x[1]))[:7]))}</li>" if q.how else "")
                 + "".join(f"<li><b>Amount one study noted:</b> {E(x)}</li>" for x in q.dose) + """</ul><p>These words are explained in <a href='How_to_prepare_plants'>How to prepare plants</a>.""" + f"{'' if s in DOSES or q.food else ' No tested safe amount was found for this plant, so keep it small or leave it.'}</p>")
    if q.food and s not in DANGER: o.append(f"<h2>As food</h2><p>Gathered and used as {E(', '.join(k for k, _ in q.food.most_common(6)))}. Be sure of the plant before you eat it: see <a href='Wild_plants_to_eat'>Wild plants to eat</a>.</p>")
    if q.keeps: o.append(f"<h2>To keep food</h2><p>Used in Fez to help keep {E(', '.join(k for k, _ in q.keeps.most_common(6)))}.</p>")
    if q.harm: o.append("<h2>Harm people reported</h2><ul>" + "".join(f"<li>{E(h[:1].upper() + h[1:])}</li>" for h in list(q.harm)[:16]) + "</ul>")
    if q.papers: o.append("<h2>Sources</h2><ul>" + "".join(f"<li>{short(p)}: {E(META[p]['title'])}</li>" for p in q.papers) + "</ul>")
    return "".join(o)

# ---- lists made from the tables
PROBLEMS = [("Cough, cold and flu", r"cough|cold|flu\b|bronch|throat|tonsil|influenza"), ("Breathing and asthma", r"asthma|breath|respirat|lung|pulmon"), ("Stomach and digestion", r"stomach|digest|bloat|gas|gastr|belly|colic|intestin|gut|nausea|vomit|cramp|spasm|ulcer(?!.*mouth)"), ("Diarrhoea", r"diarrh|dysent"), ("Constipation", r"constipat|laxat|purgat"), ("Worms", r"worm|vermi|parasit"), ("Teeth, gums and mouth", r"tooth|teeth|gum|mouth|dental|gingiv|bad breath|oral"), ("Skin, wounds and burns", r"skin|wound|burn|eczema|acne|abscess|boil|scar|itch|wart|dermat"), ("Fever", r"fever|temperature|antipyr"), ("Headache", r"headache|migraine"), ("Joints, back and muscles", r"rheum|joint|arthr|back|muscle|muscul|gout|sprain"), ("Kidneys and urine", r"kidney|renal|urin|bladder|pass more water|cystitis|nephr"), ("Liver", r"liver|hepat|jaundice|gallbladder"), ("Diabetes", r"diabet"), ("Blood pressure and heart", r"blood pressure|heart|cardi|circulat"), ("Sleep and nerves", r"sleep|insomn|stress|anxi|nerv|calm|sedat"), ("Anaemia and weakness", r"an[a]?emia|weakness|fatigue|tonic|fortif"), ("Hair", r"hair|dandruff|lice"), ("Periods", r"period|menstru|dysmen"), ("Breastfeeding", r"breast milk")]
def problems():
    o = ["<h1>Moroccan plants by problem</h1><p>Which plants people in Morocco use for what, most often named first. It does not prove that they work. The ones marked <b>amounts</b> have a safe amount from the European Medicines Agency on their page. Poisonous plants are left out.</p><p>Go to a doctor or call 141 for trouble breathing, chest pain, blood, high fever, a stiff neck, a baby who is ill, or anything that gets worse. For diabetes, blood pressure, heart, liver and kidney illness, plants do not replace the medicine.</p>"]
    for name, pat in PROBLEMS:
        pat, best = re.compile(pat), []
        for s, q in P.items():
            hit = set().union(*[v for u, v in q.uses.items() if pat.search(u)] or [set()])
            if hit and s not in DANGER: best.append((-len(hit) - (0.5 if s in DOSES else 0), s, len(hit)))
        o.append(f"<h2>{name}</h2><ul>" + "".join(f"<li>{link(s)}, {count(n)}{', <b>amounts</b>' if s in DOSES else ''}</li>" for _, s, n in sorted(best)[:14]) + "</ul>")
    return "".join(o)
def all_names():
    rows = sorted(((n, s) for s in P for n in names(s)[0]), key=lambda x: x[0].lower().lstrip("'"))
    return "<h1>Moroccan plant names A to Z</h1><p>Names as people say them, and the plant they mean. The same name can mean different plants from one region to the next, so check before you use one. POISONOUS marks the dangerous ones.</p><table><tr><th>Name in Morocco</th><th>Plant</th></tr>" + "".join(f"<tr><td>{E(n)}</td><td>{link(s)}{' POISONOUS' if s in DANGER else ''}</td></tr>" for n, s in rows) + "</table>"
def poison_list(): return "<h1>Poisonous plants of Morocco</h1><p>The plants that kill or badly harm people in Morocco. In a study of poison centre records, addad (gum thistle) was named most, then cannabis, harmel, datura and castor bean.</p><p>If someone has swallowed one, call the poison centre (0801 000 180) or 141, or go to hospital. Take a piece of the plant with you. See <a href='Poisoning_in_Morocco'>Poisoning</a>.</p>" + "".join(f"<h3>{link(s)}</h3><p>{E(DANGER[s])}</p>" for s in sorted(DANGER, key=lambda s: ("Deadly" not in DANGER[s], s)) if s in P) + f"<p>Source for the counts: {short('5960541')}</p>"
def wild(): return "<h1>Wild plants to eat in Morocco</h1><p>Wild plants that people gather, eat and sell in Morocco, from two studies in the north.</p><p><b>Eat a wild plant only when someone who knows it has shown it to you.</b> Hemlock looks like parsley and wild carrot, and kills. Mandrake leaves look like edible greens. Leave out anything that smells wrong, stings the tongue or that you are not sure of, and never gather by a road or a sprayed field.</p><table><tr><th>Plant</th><th>Part</th><th>Eaten as</th><th>Take care</th></tr>" + "".join(f"<tr><td>{link(s)}</td><td>{E(', '.join(k for k, _ in q.part.most_common(3)))}</td><td>{E(', '.join(k for k, _ in q.food.most_common(3)))}</td><td>{E(CARE.get(s, ''))}</td></tr>" for s, q in sorted(P.items()) if q.food and s not in DANGER) + f"</table><p>Sources: {short('8922891')}; {short('12888713')}</p>"
def useful(): return "<h1>Useful plants and safe amounts</h1><p>Seventeen plants found in any Moroccan market, with amounts from the European Medicines Agency. They help with small complaints. They do not cure infections or serious illness.</p><p>A level teaspoon of dried leaves is about 1 g, of seeds about 2 to 3 g. A tea glass holds about 100 to 150 ml.</p>" + "".join(f"<h3>{link(s)}</h3><p><b>For</b> {E(v[0])}.</p><ul>" + "".join(f"<li>{E(h)}</li>" for h in v[1]) + f"</ul><p><b>Who should not:</b> {E(v[2])}</p>" for s, v in DOSES.items())

# ---- put it together
class Page(Item):
    def __init__(self, at, name, body, front=True): super().__init__(); self.at, self.name, self.body, self.front = at, name, body, front
    def get_path(self): return self.at
    def get_title(self): return self.name
    def get_mimetype(self): return "text/html"
    def get_contentprovider(self): return StringProvider(f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{E(self.name)}</title></head><body>{self.body}</body></html>')
    def get_hints(self): return {Hint.FRONT_ARTICLE: self.front, Hint.COMPRESS: True}
pages, other = OrderedDict(), {}
def add(at, name, body): assert at not in pages, at; pages[at] = (name, body)
for at, (name, body, aka) in GUIDES.items():
    add(at, name, body)
    for a in aka: other.setdefault(a, at)
for at, make in (("Useful_plants", useful), ("Plants_by_problem", problems), ("Poisonous_plants", poison_list), ("Wild_plants_to_eat", wild), ("Plant_names", all_names)):
    body = make(); add(at, re.sub("<.*?>", "", body.split("</h1>")[0]), body)
for s in sorted(P): add(path(s), title(s), plant(s))
for i in ROOTS: add(f"paper_PMC{i}", META[i]["title"], paper(i))
fr = dict(french())
for t in fr: add("fr_" + t.replace(" ", "_"), t, fr[t])
plant_list = "".join(f"<li>{short(i)}: {E(META[i]['title'])}</li>" for i in sorted(ROOTS, key=lambda i: META[i]["title"]))
add("Morocco", "Morocco", "<h1>Morocco</h1><p>Plants, dangers and local know-how, made for this library from open studies and French Wikipedia.</p><h2>In trouble</h2><ul>" + "".join(f'<li><a href="{a}">{E(GUIDES[a][0])}</a></li>' for a in GUIDES if a != "How_to_prepare_plants") + '</ul><h2>Plants</h2><ul><li><a href="Useful_plants">Useful plants and safe amounts</a></li><li><a href="How_to_prepare_plants">How to prepare plants</a></li><li><a href="Plants_by_problem">Plants by problem</a></li><li><a href="Poisonous_plants">Poisonous plants</a></li><li><a href="Wild_plants_to_eat">Wild plants to eat</a></li><li><a href="Plant_names">All plant names, A to Z</a></li></ul>'
    + "<h2>In French, from Wikipedia</h2><ul>" + "".join(f'<li><a href="fr_{quote(t.replace(" ", "_"))}">{E(t)}</a></li>' for t in sorted(fr)) + f"</ul><h2>The studies</h2><ul>{plant_list}</ul>")
for s in sorted(P, key=lambda s: -len(P[s].papers)):   # every name leads to its plant; the best known plant wins a shared name
    loc, arab, f, en = names(s)
    for n in loc + arab + f + en + [s] + [a for a, b in SAME.items() if b == s]: other.setdefault(n, path(s))
final = {}
for n, at in other.items():
    for v in {n, n.lower(), n.capitalize(), n[:1].upper() + n[1:]}:
        v = v.replace(" ", "_")
        if v not in pages: final.setdefault(v, (n, at))
if os.path.exists(OUT): os.remove(OUT)
with Creator(OUT).config_indexing(True, "eng") as c:
    c.set_mainpath("Morocco")
    for at, (name, body) in pages.items(): c.add_item(Page(at, name, body))
    for v, (n, at) in final.items(): c.add_redirection(v, n, at, {Hint.FRONT_ARTICLE: False})
    for k, v in dict(Name="morocco_en", Title="Morocco", Description="Plants, dangers and local know-how", Language="eng,fra,ara", Creator="PubMed Central authors, Wikipedia, EMA", Publisher="Rainy Day", Date="2026-12-22").items(): c.add_metadata(k, v)
print(len(P), "plants,", len(pages), "pages,", len(final), "other names,", os.path.getsize(OUT), "bytes")
json.dump({a: b for a, (_, b) in pages.items()}, open(os.path.join(HERE, "pages.json"), "w", encoding="utf-8"), ensure_ascii=False)
