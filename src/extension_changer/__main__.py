#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extension Changer main entry point
"""

import multiprocessing
import os
import sys


def find_icon():
    """Return the path of the best icon for this platform, or None."""
    resource_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources")
    if sys.platform == "darwin":
        names = ["icon.icns", "icon.png", "icon.ico"]
    elif sys.platform == "win32":
        names = ["icon.ico", "icon.png", "icon.icns"]
    else:
        names = ["icon.png", "icon.ico", "icon.icns"]
    for name in names:
        path = os.path.join(resource_dir, name)
        if os.path.exists(path):
            return path
    return None


def smoke_test():
    """Build the window and convert a few temporary files, without showing anything.

    Used by the release workflow to check that a packaged build really works,
    including the multiprocessing path. Returns a process exit code.
    """
    import tempfile

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtWidgets import QApplication

    from .extension_changer import ConversionThread, ExtensionChanger

    app = QApplication.instance() or QApplication(sys.argv[:1])
    window = ExtensionChanger(find_icon())

    with tempfile.TemporaryDirectory() as folder:
        for i in range(6):
            with open(os.path.join(folder, f"file{i}.txt"), "w") as f:
                f.write("x")
        if not window.load_folder(folder):
            return 1
        files = window.get_files_with_extension(".txt")

        outcome = []
        loop = QEventLoop()
        thread = ConversionThread(files, ".md", False, True, 2)
        thread.conversion_finished.connect(lambda ok, total, results: outcome.append((ok, total)))
        thread.finished.connect(loop.quit)
        QTimer.singleShot(120000, loop.quit)
        thread.start()
        loop.exec()
        thread.wait()

        converted = sorted(os.listdir(folder))
        expected = [f"file{i}.md" for i in range(6)]

    del window, app
    if outcome != [(6, 6)] or converted != expected:
        sys.stderr.write(f"smoke test failed: {outcome} {converted}\n")
        return 1
    return 0


def main():
    """Main entry point for the application"""
    # Must run first in frozen builds: worker processes re-enter here.
    multiprocessing.freeze_support()

    args = sys.argv[1:]
    if "--version" in args:
        from . import __version__
        print(f"extension_changer {__version__}")
        return 0
    if "--smoke-test" in args:
        return smoke_test()

    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from .extension_changer import ExtensionChanger

    if sys.platform == "win32":
        # Give the taskbar our own icon instead of the Python interpreter's
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "kuroonai.extension_changer"
            )
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName("Extension Changer")
    app.setStyle("Fusion")  # Use Fusion style for a consistent look

    icon_path = find_icon()
    if icon_path:
        app.setWindowIcon(QIcon(icon_path))

    window = ExtensionChanger(icon_path)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
