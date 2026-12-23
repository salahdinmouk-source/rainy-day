"""What each library file is called, which topic it belongs to, and how far to trust it."""

# start of file name -> (name shown, topic, what it is)
BOOKS = {
    "mdwiki_en_all": ("Medical Encyclopedia", "medicine", "Illnesses, injuries, medicines and treatment"),
    "zimgit-medicine": ("Medical Manuals", "medicine", "First aid, field medicine and dentistry manuals"),
    "irp.fas.org_en_military-medicine": ("Military Medicine", "medicine", "Army medical field manuals"),
    "nhs.uk_en_medicines": ("Medicines A to Z", "medicine", "What each medicine does, doses and side effects"),
    "zimgit-water": ("Water Manuals", "water", "Finding, collecting and cleaning water"),
    "zimgit-food-preparation": ("Food Manuals", "water", "Storing and preparing food"),
    "usda-2015": ("Home Canning Guide", "water", "Preserving food safely in jars"),
    "cooking.stackexchange": ("Cooking Answers", "water", "Cooking and food safety questions"),
    "zimgit-post-disaster": ("Disaster Manuals", "outdoors", "Shelter, sanitation and staying alive after a disaster"),
    "zimgit-knots": ("Knot Manuals", "outdoors", "Knots, splices and ropework"),
    "outdoors.stackexchange": ("Outdoors Answers", "outdoors", "Camping, navigation and survival questions"),
    "gardening.stackexchange": ("Gardening Answers", "growing", "Growing food, soil and pests"),
    "gardenology": ("Plant Encyclopedia", "growing", "How to grow thousands of plants"),
    "cd3wdproject": ("Village Technology", "building", "Low-tech building, farming and tools"),
    "appropedia": ("Appropedia", "building", "Practical projects you can build"),
    "energypedia": ("Energypedia", "building", "Solar, wind, stoves and off-grid power"),
    "solar.lowtechmagazine": ("Low-tech Magazine", "building", "Old and simple technology that still works"),
    "sustainability.stackexchange": ("Sustainable Living Answers", "building", "Saving energy, reusing, living with less"),
    "ifixit": ("iFixit Repair Guides", "repair", "Step-by-step repairs with photos"),
    "diy.stackexchange": ("Home Repair Answers", "repair", "Plumbing, wiring and building questions"),
    "mechanics.stackexchange": ("Car Repair Answers", "repair", "Cars, engines and motorbikes"),
    "ham.stackexchange": ("Radio Answers", "repair", "Two-way radio and antennas"),
    "morocco_en": ("Morocco", "morocco", "Moroccan plants and how to use them, dangers and local know-how"),
    "wikipedia_ary": ("Wikipedia in Darija", "morocco", "The encyclopedia in Moroccan Arabic"),
    "wikipedia_en": ("Wikipedia", "wikipedia", "The million most-read articles"),
}

TOPICS = {"medicine": "Medicine", "water": "Water and food", "growing": "Growing", "building": "Building and power",
          "repair": "Repair and radio", "outdoors": "Outdoors", "morocco": "Morocco", "wikipedia": "Wikipedia", "other": "My own files"}


def describe(book_id):
    return next((v for k, v in BOOKS.items() if book_id.startswith(k)), None)


def is_forum(book_id):
    return "stackexchange" in book_id


# How far to trust each kind of book when ranking: manuals and medical references first, forum posts last.
def trust(book):
    if is_forum(book.id):
        return -0.45
    if book.topic == "medicine":
        return 0.2
    return -0.2 if book.topic == "wikipedia" else 0.12  # Wikipedia knows of everything, the other books say what to do
