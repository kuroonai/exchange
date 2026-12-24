#!/usr/bin/env python3
"""Compile Extension Changer into a standalone application with Nuitka.

Usage (from the repository root, with the package and
packaging/requirements-build.txt installed):

    python packaging/build.py

Result, in build/nuitka/:
    Windows, Linux:  app/            folder holding the extension-changer binary
    macOS:           Extension Changer.app
"""

import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESOURCES = ROOT / "src" / "extension_changer" / "resources"
OUT = ROOT / "build" / "nuitka"
APP_NAME = "Extension Changer"
BINARY_NAME = "extension-changer"


def read_version():
    text = (ROOT / "src" / "extension_changer" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r"__version__\s*=\s*['\"]([^'\"]+)['\"]", text).group(1)


def main():
    version = read_version()
    numeric_version = ".".join(re.findall(r"\d+", version)[:4])

    if OUT.exists():
        shutil.rmtree(OUT)

    cmd = [
        sys.executable, "-m", "nuitka",
        "--enable-plugin=pyside6",
        "--include-package=extension_changer",
        "--include-package-data=extension_changer",
        "--assume-yes-for-downloads",
        f"--output-dir={OUT}",
        f"--output-filename={BINARY_NAME}",
        "--company-name=Naveen Vasudevan",
        f"--product-name={APP_NAME}",
        f"--file-version={numeric_version}",
        f"--product-version={numeric_version}",
        "--file-description=Batch change file extensions",
    ]
    if sys.platform == "win32":
        cmd += [
            "--mode=standalone",
            "--windows-console-mode=disable",
            f"--windows-icon-from-ico={RESOURCES / 'icon.ico'}",
        ]
    elif sys.platform == "darwin":
        cmd += [
            "--mode=app",
            f"--macos-app-name={APP_NAME}",
            f"--macos-app-icon={RESOURCES / 'icon.icns'}",
            f"--macos-app-version={numeric_version}",
        ]
    else:
        cmd += [
            "--mode=standalone",
            f"--linux-icon={RESOURCES / 'icon.png'}",
        ]
    cmd.append(str(ROOT / "packaging" / "launcher.py"))

    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)

    # Give the result a stable name whatever Nuitka called it
    if sys.platform == "darwin":
        (bundle,) = OUT.glob("*.app")
        result = OUT / f"{APP_NAME}.app"
    else:
        (bundle,) = OUT.glob("*.dist")
        result = OUT / "app"
    if bundle != result:
        bundle.rename(result)
    print(f"Built {result}")


if __name__ == "__main__":
    main()
