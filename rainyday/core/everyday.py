"""What people say, and what the books call it. When a question matches, the second wording is searched as well.
Only for subjects where the everyday words lead somewhere else: most names (heart attack, high blood pressure) are already known to the books."""
import re

SAID = [
    (r"(stop|heavy|severe|control|bad)\w* .*bleed|bleed\w* (out|heavily|a lot|badly|to death)|bleeding wound", "hemorrhage control bleeding tourniquet direct pressure"),
    (r"broken (leg|arm|bone|wrist|ankle|foot|hand|finger)|broke (my|his|her|their|a|an) ", "fracture splint first aid"),
    (r"low (blood )?sugar", "hypoglycemia"),
    (r"allergic reaction|throat (is )?(swelling|closing)", "anaphylaxis"),
    (r"(isn.?t|not|stopped|can.?t) breath", "rescue breathing cardiopulmonary resuscitation"),
    (r"passed out|unconscious|fainted", "unconscious recovery position first aid"),
    (r"\b(tylenol|panadol|doliprane|efferalgan|acetaminophen)\b", "paracetamol"),
    (r"\b(advil|nurofen|motrin)\b", "ibuprofen"),
    (r"tooth ?ache|tooth hurts", "toothache dental pain treatment"),
    (r"(give|giving) birth|(deliver\w*|having) (a |the )?baby|birth .*home", "childbirth delivery midwife"),
    (r"infected (cut|wound)|wound .*infect|clean (a |the )?(cut|wound)", "wound infection cleaning dressing"),
    (r"(pur\w+|clean|safe|filter|treat|boil|drink\w*|disinfect)\b.*\bwater|water.*\b(pur\w+|safe|filter|treat|boil|drink\w*|disinfect)", "water purification disinfection boiling"),
    (r"(start|make|build|light)\w* (a |the )?(camp ?)?fire\b", "fire building tinder kindling"),
    (r"(build|make|need)\w* (a |the )?shelter", "survival shelter building"),
    (r"\b(car|truck|van|engine|motorbike)\b.*(won.?t|not|doesn.?t|can.?t) (start|turn)", "engine cranks no start"),
    # asked in French, Darija or Arabic
    (r"scorpions? .*(maroc|morocc)|piq[u\u00fb]\w* .*scorpion|scorpion .*piq|\b(l?[a3]+[gq]r?r?ab|laqrab)\b|\u0639\u0642\u0631\u0628", "scorpion sting in morocco"),
    (r"(mor[sd]\w*|piq\w*) .*(serpent|vip[e\u00e8]re|cobra)|\u062d\u0646\u0634|\u0623\u0641\u0639\u0649|\u062b\u0639\u0628\u0627\u0646", "snakebite in morocco"),
    (r"empoisonn|intoxication|centre anti.?poison|\u062a\u0633\u0645\u0645", "poisoning in morocco"),
    (r"num[e\u00e9]ros? d.?urgence|\bsamu\b|\burgences?\b", "emergency numbers in morocco"),
]
SAID = [(re.compile(pattern, re.I), words.split()) for pattern, words in SAID]


def book_words(question):
    return next((words for pattern, words in SAID if pattern.search(question)), None)
