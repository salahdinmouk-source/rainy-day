# The packing recipe. Run it through build.cmd, not directly.
import os
from PyInstaller.utils.win32.versioninfo import FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo

ROOT = os.path.dirname(SPECPATH)
VERSION = open(os.path.join(ROOT, "VERSION")).read().strip()
SP = os.path.join(SPECPATH, "python", "Lib", "site-packages")
native = [(os.path.join(SP, f), ".") for f in os.listdir(SP) if f.lower().endswith((".pyd", ".dll"))]  # the reader of the book files
parts = tuple(int(x) for x in VERSION.split(".")) + (0,)
about = VSVersionInfo(ffi=FixedFileInfo(filevers=parts, prodvers=parts), kids=[
    StringFileInfo([StringTable("040904B0", [StringStruct("FileDescription", "Rainy Day"), StringStruct("ProductName", "Rainy Day"), StringStruct("FileVersion", VERSION),
                                             StringStruct("ProductVersion", VERSION), StringStruct("OriginalFilename", "Rainy Day.exe")])]), VarFileInfo([VarStruct("Translation", [1033, 1200])])])

a = Analysis([os.path.join(ROOT, "main.py")], pathex=[ROOT], binaries=native,
             datas=[(os.path.join(ROOT, "rainyday", "ui", "qml"), "rainyday/ui/qml"), (os.path.join(ROOT, "rainyday", "assets"), "rainyday/assets")],
             hiddenimports=["rainyday.ui.selfcheck", "uuid", "pathlib", "datetime", "base64", "enum", "io", "traceback", "types", "typing"],
             excludes=["tkinter", "setuptools", "PyInstaller", "numpy", "PIL", "PySide6.QtWidgets", "unittest", "pydoc"])
# parts of the toolkit this program never uses
DROP = ("fluentwinui3", "imagine", "material", "universal", "fusion", "labsstylekit", "virtualkeyboard", "quick3d", "qt6pdf", "qpdf", "qt6test", "quicktest", "qtquick/test", "scene2d", "scene3d", "particles", "qmltooling",
        "assetdownloader", "qtquick/dialogs", "qtquick\\dialogs", "quickdialogs", "localstorage", "/translations/", "\\translations\\", "timeline", "nativestyle", "libwrapper", "libzim.cpp")
keep = lambda entry: not any(d in entry[0].lower() for d in DROP)
a.binaries = [t for t in a.binaries if keep(t)]
a.datas = [t for t in a.datas if keep(t)]
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="Rainy Day", console=False, icon=os.path.join(ROOT, "rainyday", "assets", "rainy-day.ico"), version=about, contents_directory="program")
COLLECT(exe, a.binaries, a.datas, name="Rainy Day")
