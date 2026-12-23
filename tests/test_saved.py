"""Checks that saved things survive: restarts, two windows, damage, a drive that cannot be written to."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rainyday.core.saved import NotSaved, Saved
d = tempfile.mkdtemp(); f = os.path.join(d, "saved.json")
a = Saved(d); b = Saved(d)
one = a.add("page", "page:x", "Burn", "Medical"); two = b.add("text", "page:x#at=3", "Burn", "Medical", text="Cool it. \u00e9\u0645 \"quotes\" <b>")
assert [i["id"] for i in Saved(d).items] == [two["id"], one["id"]], "two windows lost something"
assert a.add("page", "page:x", "Burn", "Medical")["id"] == one["id"] and len(Saved(d).items) == 2, "saved twice"
assert Saved(d).items[0]["text"] == two["text"], "text changed"
a.remove(one["id"]); assert len(Saved(d).items) == 1
a.put_back(one); a.put_back(one); assert [i["id"] for i in Saved(d).items] == [two["id"], one["id"]], "put back in the wrong place"
open(f, "w").write('{"saved": [{"id": 1, "ki'); c = Saved(d); assert c.damaged and c.items == [] and any("damaged" in n for n in os.listdir(d)), "damaged file was lost"
c.add("page", "page:y", "Y", "B"); assert len(Saved(d).items) == 1
open(f, "w").write(json.dumps({"saved": [7, {"id": 5}, {"id": 6, "kind": "page", "link": "page:z", "title": "Z", "book": ""}]})); assert len(Saved(d).items) == 1
blocked = os.path.join(d, "blocked"); open(blocked, "w").close()
try: Saved(blocked).add("page", "p", "t", "b"); raise SystemExit("no complaint about a blocked drive")
except NotSaved as x: assert "could not be saved" in str(x) or "could not be read" in str(x)
print("SAVED OK")
