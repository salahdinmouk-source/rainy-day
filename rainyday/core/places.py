"""Where things are. The program, the books and the settings all travel together on the drive."""
import json, os, sys


def home():
    """The folder that holds "library". Looks next to the program first, then upwards, so the drive letter never matters."""
    chosen = os.environ.get("RAINY_DAY_HOME")
    if chosen:
        return chosen
    here = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    folder = here
    while True:
        if os.path.isdir(os.path.join(folder, "library")):
            return folder
        up = os.path.dirname(folder)
        if up == folder:
            return here
        folder = up


class Settings:
    """A small file on the drive. If the drive cannot be written to, choices simply last until the program closes."""
    START = {"theme": "", "text_size": 1.0, "ml_address": "http://127.0.0.1:1234/v1", "ml_model": "", "window": []}

    def __init__(self, folder):
        self.path = os.path.join(folder, "settings.json")
        self.values = dict(self.START)
        try:
            with open(self.path, encoding="utf-8-sig") as f:
                saved = json.load(f)
            self.values.update({k: v for k, v in saved.items() if k in self.START and type(v) in (type(self.START[k]), int if k == "text_size" else type(self.START[k]))})
        except (OSError, ValueError, AttributeError):
            pass

    def __getitem__(self, key):
        return self.values[key]

    def __setitem__(self, key, value):
        self.values[key] = value
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path + ".new", "w", encoding="utf-8") as f:
                json.dump(self.values, f, indent=1)
            os.replace(self.path + ".new", self.path)
        except OSError:
            pass
