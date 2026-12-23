"""Scores the search: real questions, each with the pages that would be a good answer. Shows where the first good one lands.
usage: test_search.py [-v] [--new] [--morocco]   (-v prints the first results of every miss, --new asks the second set)"""
import os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.stdout.reconfigure(encoding="utf-8")
from rainyday.core.library import Library
from rainyday.core.text import keywords
HOME = os.environ["RAINY_DAY_HOME"]
INDEX = next(p for p in (os.path.join(HOME, "data", "manuals.sqlite"), os.path.join(HOME, "app", "manuals.sqlite")) if os.path.exists(p))
# question: (good titles, must be among the first n)
WANT = {
    "heart attack": ("myocardial infarction", 1), "having a stroke": (r"^stroke", 2), "someone is choking": (r"^choking$", 1), "CPR": ("cardiopulmonary|^cpr$", 1),
    "stop heavy bleeding": (r"hemorrhage control|bleeding control|^bleeding|^tourniquet|first aid|direct pressure", 1), "snake bite": ("^snakebite", 1), "tourniquet": ("^tourniquet", 1),
    "allergic reaction": ("anaphylaxis|^allergy|allergic reaction", 2), "bee sting": ("sting", 2), "diarrhoea": ("^diarrh", 2), "diarrhea baby": ("diarrhea|rehydration|doctor", 2),
    "rehydration salts recipe": ("rehydration", 1), "tooth abscess": ("dental abscess", 1), "toothache": ("toothache|dentist|dental", 1), "high blood pressure": ("^hypertension|high blood pressure", 1),
    "low blood sugar": ("hypoglyc", 1), "broken arm": ("fracture|splint|^first aid", 1), "broken leg": ("fracture|splint|^first aid", 1), "poisoning": ("poison", 1), "heat stroke": ("^heat ?stroke|heat illness", 1),
    "frostbite": ("^frostbite", 1), "hypothermia": ("^hypothermia$", 1), "seizure": ("seizure", 1), "fever": ("^fever", 1), "paracetamol overdose": ("paracetamol poisoning", 3), "whooping cough": ("whooping cough|pertussis", 1),
    "chickenpox": ("chickenpox", 1), "concussion": ("^concussion", 1), "treat a burn": ("^burn$|burn", 1), "nosebleed": ("nosebleed", 1),
    "purify water": ("water purif|purif|treatment|disinfect", 1), "make water safe to drink": (r"purif|disinfect|treat|safe water|safe drinking water(?! act)|boil", 1), "how much bleach to purify water": ("purif|bleach|disinfect|chlor", 1),
    "start a fire": (r"fire(?! tv| hd).*(start|build|mak|light)|(start|build|mak|light)\w* .*fire(?! tv| hd)|^open fire|^campfire|^fire", 1), "start a fire without matches": (r"fire", 1), "earthquake": (r"^earthquakes?$|earthquakes?(?! (cult|chain|till|auger|mc|cs|log|gen))", 1),
    "flood": ("^flood", 1), "build a shelter": ("shelter", 1), "find north without a compass": ("north|direction|find-your-way", 1), "tie a bowline knot": ("bowline", 1), "grow tomatoes": ("tomato", 1), "grow potatoes": ("potato(?!.*agar)", 1),
    "make soap": ("soap", 1), "rocket stove": ("rocket stove", 1), "compost toilet": ("compost", 1), "solar panel wiring": (r"solar(?!.*(texas|ti-|acurite))", 1), "replace iphone battery": ("iphone.*battery", 1), "fix a flat bicycle tire": ("tire|tube|tyre|puncture", 1),
    "car wont start": ("start", 1), "macbook screen": ("macbook.*(screen|display|lcd)|(screen|display).*macbook", 1), "ham radio antenna": ("radio|antenna", 1), "trap rabbit": ("trap|rabbit", 1), "canning tomatoes": ("tomato|canning", 1),
    # typing mistakes
    "heart atack": ("myocardial infarction", 1), "dehydraton": ("dehydration", 1), "purfy watter": ("purif|water", 1), "tourniqet": ("tourniquet", 1), "hypothermea": ("hypothermia", 1), "parcetamol": ("paracetamol", 2), "earthqake": ("^earthquakes?$", 1), "snakebte": ("snakebite", 1),
}
NEW = {
    "asthma attack": ("asthma", 1), "ear infection": ("otitis|ear infection", 1), "pink eye": ("conjunctivitis|pink ?eye", 1), "food poisoning": ("food ?borne|food poisoning", 1), "stomach ulcer": ("ulcer", 1), "kidney stones": ("kidney stone", 1),
    "blood in urine": ("hematuria|blood in", 1), "appendicitis": ("^appendicitis", 1), "dislocated shoulder": ("shoulder", 1), "head lice": ("lice|louse", 1), "tetanus": ("^tetanus", 1), "rabies dog bite": ("rabies|bite", 1), "drowning": ("^drowning", 1),
    "electric shock": ("electri", 1), "smoke inhalation": ("smoke inhalation", 1), "tylenol": ("paracetamol|tylenol", 1), "amoxicillin dose": ("amoxicillin", 1), "keep chickens": ("chicken|poultry|hen", 1), "raise goats": ("goat", 1), "beekeeping": ("bee", 1),
    "make bread": ("bread", 1), "smoke fish": ("smok|fish", 1), "store potatoes": ("potato|stor", 1), "dig a well": ("well", 1), "build a latrine": ("latrine", 1), "rainwater collection": ("rain", 1), "make charcoal": ("charcoal", 1), "wind turbine": ("wind", 1),
    "mud brick house": ("brick|adobe|earth", 1), "sharpen a knife": ("sharpen|knife|knives", 1), "clogged drain": ("drain|clog", 1), "leaking roof": ("roof|leak", 1), "change engine oil": ("oil", 1), "dead car battery": ("battery|jump", 1), "quicksand": ("quicksand|swamp|water|survival", 1),
    "tsunami": ("tsunami", 1), "hurricane": ("hurricane|tropical cyclone", 1), "bear attack": ("bear", 1), "fishing without a rod": ("fish", 1), "signal for help": ("signal", 1),
    "pnemonia": ("pneumonia", 1), "diahrrea": ("diarrhea", 1), "hemorage": ("hemorrhag|bleeding", 1), "recipie for bread": ("bread", 1), "asma": ("asthma", 1), "athritis": ("arthritis", 1), "iphnoe scren": ("iphone.*screen", 1), "carburator": ("carburet", 1), "tomatos": ("tomato", 1), "antibiotcs": ("antibiotic", 1),
}
MOROCCO = {
    "fliou": ("Mentha pulegium", 1), "addad": ("Atractylis", 1), "louiza": ("Aloysia", 1), "zaatar": ("Origanum", 1), "chih": ("Artemisia herba", 1), "harmel": ("Peganum harmala", 1), "mkhinza": ("Dysphania", 1), "khettara": ("khettara|foggara", 1), "takawt": ("poisoning in morocco", 1), "katran": ("Juniperus oxycedrus", 1),
    "\u0641\u0644\u064a\u0648": ("Mentha pulegium", 1), "\u0627\u0644\u062d\u0631\u0645\u0644": ("Peganum harmala", 1), "\u0639\u0642\u0631\u0628": ("Scorpion sting in Morocco", 1), "verveine": ("Aloysia|verveine", 1), "chardon \u00e0 glu": ("Atractylis|chardon", 1), "argan oil": ("argan", 1),
    "scorpion sting": ("scorpion", 1), "scorpion sting morocco": ("Scorpion sting in Morocco", 1), "piq\u00fbre de scorpion": ("Scorpion sting in Morocco", 1), "snakebite morocco": ("Snakebite in Morocco", 1), "poison centre": ("poison", 1), "emergency number morocco": ("Emergency numbers in Morocco", 1), "SAMU": ("Emergency numbers", 1),
    "moroccan plants for cough": ("plants by problem|useful plants|thym", 2), "how to prepare plants": ("How to prepare plants", 1), "decoction": ("prepare plants|decoction", 1), "wild plants to eat morocco": ("Wild plants to eat", 1), "poisonous plants morocco": ("poisonous plants of morocco|toxic plants in morocco", 1), "earthquake morocco": ("haouz|maroc|earthquake", 1), "plants for diabetes morocco": ("diabetes|by problem", 1),
}
if __name__ == "__main__":
    L = Library(os.path.join(HOME, "library"), INDEX)
    ask = NEW if "--new" in sys.argv else MOROCCO if "--morocco" in sys.argv else WANT
    good, slow, misses = 0, [], []
    for q, (want, first) in ask.items():
        t = time.time(); got = L.answer(q)[0] if hasattr(L, "answer") else L.search(keywords(q)); took = time.time() - t; slow.append(took)
        where = next((i + 1 for i, d in enumerate(got) if re.search(want, d["title"], re.I)), 0)
        if where and where <= first: good += 1
        else: misses.append(q); print(f"miss  {q:34} good page at {where or 'nowhere'} | " + " | ".join(d["title"][:44] + f" [{d['book'].name[:12]}]" for d in got[: 4 if "-v" in sys.argv else 2]))
    slow.sort(); bad = sum(d["title"].startswith("Page of CD3WD") for q in ("pump", "well", "brick", "latrine", "goat", "maize", "windmill") for d in L.search(keywords(q)))
    print(f"{good} of {len(ask)} right | typical {slow[len(slow) // 2]:.2f}s, slowest {slow[-1]:.2f}s | useless titles: {bad}")
