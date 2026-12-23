"""Makes the ready-made download, dist\\Rainy-Day-<version>-windows.zip, from dist\\Rainy Day (run build.cmd first) and the download folder."""
import hashlib, os, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = open(os.path.join(ROOT, "VERSION")).read().strip()
OUT = os.path.join(ROOT, "dist", f"Rainy-Day-{VERSION}-windows.zip")


def files(folder):
    for at, _, names in os.walk(folder):
        for name in sorted(names):
            path = os.path.join(at, name)
            yield path, os.path.relpath(path, folder).replace("\\", "/")


with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for path, name in files(os.path.join(ROOT, "dist", "Rainy Day")):
        z.write(path, "Rainy Day/" + name)
    for path, name in files(os.path.join(ROOT, "download")):
        name = "program/" + name if name.endswith(".ps1") else name
        with open(path, encoding="utf-8") as f:  # Notepad and cmd want Windows line endings
            z.writestr("Rainy Day/" + name, f.read().replace("\n", "\r\n"), zipfile.ZIP_DEFLATED)
    z.writestr("Rainy Day/library/", "")
print(OUT, round(os.path.getsize(OUT) / 1e6, 1), "MB")
print("sha256", hashlib.sha256(open(OUT, "rb").read()).hexdigest())
