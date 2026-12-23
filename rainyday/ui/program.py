"""Starts the program: fonts, picture sources, the bridge and the window."""
import ctypes, os, sys

from PySide6.QtCore import QtMsgType, QUrl, qInstallMessageHandler
from PySide6.QtGui import QFontDatabase, QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from ..core.places import Settings, home
from .controller import Controller
from .pictures import BookPictures, ManualPages, Patterns

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")


def wants_calm():
    """True when Windows is set to show no animations."""
    try:
        on = ctypes.c_int(1)
        ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)
        return not on.value
    except (AttributeError, OSError):
        return False


def wants_plain():
    """True when Windows is in a high contrast theme."""
    try:
        class Info(ctypes.Structure):
            _fields_ = [("size", ctypes.c_uint), ("flags", ctypes.c_uint), ("name", ctypes.c_wchar_p)]
        info = Info(ctypes.sizeof(Info))
        ctypes.windll.user32.SystemParametersInfoW(0x42, info.size, ctypes.byref(info), 0)
        return bool(info.flags & 1)
    except (AttributeError, OSError):
        return False


def colour_title_bar(window, dark):
    """The title bar takes the colour of the paper (Windows 11; older versions ignore it)."""
    try:
        paper, ink = (0x050505, 0xE1E6E8) if dark else (0xA2B2BF, 0x10131A)
        for what, value in ((20, int(dark)), (35, paper), (36, ink)):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(window.winId())), what, ctypes.byref(ctypes.c_int(value)), 4)
    except (AttributeError, OSError):
        pass


def start(argv, check=None):
    # its own taskbar entry instead of sharing Python's
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("RainyDay")
    except (AttributeError, OSError):
        pass
    problems = []

    def heard(kind, where, text):
        if kind != QtMsgType.QtDebugMsg and "connectFinished() called when not loading" not in text:  # that one only means a small picture was asked for twice
            problems.append(text)
            if sys.stderr:
                print(text, file=sys.stderr, flush=True)
    qInstallMessageHandler(heard)
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(argv)
    app.setApplicationName("Rainy Day")
    app.setWindowIcon(QIcon(os.path.join(ASSETS, "rainy-day.ico")))
    for name in ("box.ttf", "box-bold.ttf"):
        number = QFontDatabase.addApplicationFont(os.path.join(ASSETS, name))
    family = QFontDatabase.applicationFontFamilies(number)[0]

    folder = home()
    control = Controller(folder, Settings(os.path.join(folder, "data")), wants_calm(), wants_plain())
    engine = QQmlApplicationEngine()
    engine.addImageProvider("pic", BookPictures(control.book))
    engine.addImageProvider("sheet", ManualPages(control.manual))
    engine.addImageProvider("pattern", Patterns())
    engine.rootContext().setContextProperty("app", control)
    engine.rootContext().setContextProperty("boxFamily", family)
    engine.load(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    if not engine.rootObjects():
        raise RuntimeError("\n".join(problems[:4]) or "The window could not be drawn.")
    window = engine.rootObjects()[0]
    tint = lambda: colour_title_bar(window, control.dark)
    control.themeChanged.connect(tint)
    tint()
    if check:
        check(app, window, control, problems)
    code = app.exec()
    control.stop()
    control.pool.waitForDone(1500)
    sys.stdout and sys.stdout.flush()
    os._exit(code)  # nothing is left to save, and a slow book must not keep the drive busy
