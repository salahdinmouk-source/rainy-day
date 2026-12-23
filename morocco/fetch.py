"""Downloads the sources of the Morocco book: open papers (PubMed Central) and French Wikipedia pages. Keeps what is already here."""
import json, os, re, sys, time, urllib.parse, urllib.request
sys.stdout.reconfigure(encoding="utf-8"); OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sources")
PAPERS = "8226742 4919798 8426073 11846941 6838988 8468912 6328421 7452457 11420034 11507334 12009623 9690511 12099448 7689164 5960541 7704184 3384669 9308024 7808807 11300070 8922891 12888713 13109073 11125721 8987801 6178366 8766645 11772813 5415126 12075655 10661520 9268262 11677364".split()
PAGES = "Thym|Menthe pouliot|Armoise blanche|Armoise herbe blanche|Peganum harmala|Harmal|Arganier|Huile d'argan|Marrube blanc|Ajuga iva|Euphorbia resinifera|Atractylis gummifera|Chardon à glu|Ricin commun|Laurier-rose|Nigelle cultivée|Fenugrec|Verveine odorante|Romarin|Lavande dentée|Caroubier|Henné|Safran|Rose de Damas|Figuier de Barbarie|Jujubier|Câprier|Thuya de Barbarie|Pistachier lentisque|Globularia alypum|Dysphania ambrosioides|Ammi visnaga|Khella|Coloquinte|Datura stramoine|Vipère à cornes|Cerastes cerastes|Bitis arietans|Daboia mauritanica|Naja haje|Macrovipera mauritanica|Androctonus mauritanicus|Androctonus australis|Buthus occitanus|Khettara|Foggara|Séisme de 2023 au Maroc|Séisme d'Agadir de 1960|Pisé|Climat du Maroc|Géographie du Maroc|Agriculture au Maroc|Oued|Ighrem|Smen|Khlii|Figuier|Palmier dattier|Olivier|Paraphénylènediamine|Cade|Genévrier oxycèdre|Anacyclus pyrethrum|Lawsonia inermis|Mauve sylvestre|Ortie|Absinthe (plante)|Myrte commun|Laurier noble|Grenadier commun|Orpin|Garou|Daphne gnidium|Thapsia garganica|Ephedra|Inule visqueuse|Dittrichia viscosa|Flore du Maroc".split("|")
def get(url):
    for wait in (20, 40, 60, 90, 0):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "RainyDayOfflineLibrary/1.0 (personal offline copy)"}), timeout=60).read()
        except Exception as x:
            if not wait: raise
            print("again", repr(x)[:80]); time.sleep(wait)
need = [i for i in PAPERS if not os.path.exists(f"{OUT}/PMC{i}.xml")]
for k in range(0, len(need), 6):
    text = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=" + ",".join(need[k:k + 6])).decode("utf-8"); time.sleep(.5)
    for a in re.findall(r"<article[ >].*?</article>", text, re.S):
        i = re.search(r'pub-id-type="pmc(?:id|aid)?">(?:PMC)?(\d+)', a)[1]
        open(f"{OUT}/PMC{i}.xml", "w", encoding="utf-8").write(a)
have = {}
for t in PAGES:
    name = f"{OUT}/fr_" + re.sub(r"\W+", "_", t) + ".json"
    if not os.path.exists(name):
        d = json.loads(get("https://fr.wikipedia.org/w/api.php?" + urllib.parse.urlencode(dict(action="parse", page=t, redirects=1, prop="text|revid|displaytitle", format="json", formatversion=2, disableeditsection=1)))); time.sleep(2.5)
        if "parse" not in d: print("no page:", t); continue
        d["asked"] = t; json.dump(d, open(name, "w", encoding="utf-8"), ensure_ascii=False)
    d = json.load(open(name, encoding="utf-8")); have.setdefault(d["parse"]["title"], []).append(t)
print(len([f for f in os.listdir(OUT) if f.endswith(".xml")]), "papers;", len(have), "French pages")
