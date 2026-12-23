"""Makes the PDF manuals in the library searchable: tools\\python\\python.exe tools\\make_index.py "E:\\Rainy Day". Books it has already done are skipped."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rainyday.core.manuals import build

if __name__ == "__main__":
    home = sys.argv[1]
    build(os.path.join(home, "library"), os.path.join(home, "data", "manuals.sqlite"))
