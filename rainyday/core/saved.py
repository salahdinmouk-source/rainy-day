"""What the reader chose to keep: whole pages, and highlighted text with its exact place on the page. One small file on the drive.

Every change reads the file again first, so two open windows never undo each other, and is written beside the old file
before replacing it, so pulling the drive out at a bad moment cannot destroy the list."""
import json, os, time


class NotSaved(Exception):
    """The drive refused the change. The message can be shown as it is."""


class Saved:
    def __init__(self, folder):
        self.path = os.path.join(folder, "saved.json")
        self.damaged = False
        self.items = self._read()

    def _read(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                items = json.load(f)["saved"]
            return [i for i in items if isinstance(i, dict) and i.get("link") and i.get("kind") in ("page", "text") and i.get("id")]
        except FileNotFoundError:
            return []
        except OSError as problem:  # there, but unreadable right now: never carry on as if it were empty
            raise NotSaved("Your saved list could not be read. Check that the drive is still plugged in.") from problem
        except (ValueError, KeyError, TypeError):
            # keep the damaged file instead of writing over it
            self.damaged = True
            try:
                os.replace(self.path, self.path.replace(".json", time.strftime(" damaged %Y-%m-%d %H%M%S.json")))
            except OSError:
                pass
            return []

    def _write(self, items):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path + ".new", "w", encoding="utf-8") as f:
                json.dump({"saved": items}, f, ensure_ascii=False, indent=1)
                f.flush()
                os.fsync(f.fileno())
            os.replace(self.path + ".new", self.path)
        except OSError as problem:
            raise NotSaved("This could not be saved. The drive may be full, locked or unplugged.") from problem
        self.items = items

    def add(self, kind, link, title, book, page=0, text="", place=None):
        items = self._read()
        same = next((i for i in items if (i["kind"], i["link"], i.get("text", ""), i.get("place")) == (kind, link, text, place)), None)
        if same:
            self.items = items
            return same
        taken = {i["id"] for i in items}
        number = int(time.time() * 1000)
        while number in taken:
            number += 1
        item = {"id": number, "kind": kind, "link": link, "title": title, "book": book, "page": page, "text": text, "place": place, "when": time.strftime("%Y-%m-%d")}
        self._write([item] + items)
        return item

    def remove(self, number):
        self._write([i for i in self._read() if i["id"] != number])

    def put_back(self, item):
        items = self._read()
        if all(i["id"] != item["id"] for i in items):
            self._write(sorted(items + [item], key=lambda i: -i["id"]))
