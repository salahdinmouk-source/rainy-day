import multiprocessing, os, sys, traceback

if not getattr(sys, "frozen", False):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    try:
        if sys.argv[1:] == ["--index"]:  # makes the PDF manuals searchable, without a window
            from rainyday.core.manuals import build
            from rainyday.core.places import home
            build(os.path.join(home(), "library"), os.path.join(home(), "data", "manuals.sqlite"), lambda text: None)
            return 0
        from rainyday.ui.program import start
        check = None
        if len(sys.argv) == 3 and sys.argv[1] == "--check":
            from rainyday.ui.selfcheck import checker
            check = checker(sys.argv[2])
        return start(sys.argv[:1], check)
    except Exception:
        traceback.print_exc() if sys.stderr else None
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, "Rainy Day could not start.\n\n" + traceback.format_exc()[-900:], "Rainy Day", 0x10)
        return 1


if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(main())
