import os, sys, traceback

if not getattr(sys, "frozen", False):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    try:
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
    sys.exit(main())
