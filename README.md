# Extension Changer

[![PyPI](https://img.shields.io/pypi/v/extension_changer)](https://pypi.org/project/extension_changer/)
[![Release](https://github.com/kuroonai/exchange/actions/workflows/release.yml/badge.svg)](https://github.com/kuroonai/exchange/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A small desktop app for Windows, macOS and Linux that changes the extension of
every matching file in a folder, for example every `.txt` to `.md`.

**Website:** https://kuroonai.github.io/exchange/

![The main window with a folder selected, converting .txt to .md](https://raw.githubusercontent.com/kuroonai/exchange/master/docs/screenshots/main.png)

## Features

- Rename one extension to another across a folder, or across files you select
- Preview the new names before anything changes
- Optionally keep the originals and create copies instead
- Never overwrites: if the new name already exists, that file is skipped and reported
- Runs in the background with a progress bar and a cancel button
- Splits large batches across the CPU cores you allow

It changes file *names*, not contents. Renaming `photo.png` to `photo.jpg` does
not convert the image.

## Install

### Installers

Download the latest build from the
[releases page](https://github.com/kuroonai/exchange/releases/latest). The
installers include everything; Python is not needed.

| System | File | Notes |
| --- | --- | --- |
| Windows 10/11 (64-bit) | `ExtensionChanger-<version>-windows-x64-setup.exe` | Installer. A portable `.zip` is also provided. |
| macOS, Apple silicon | `ExtensionChanger-<version>-macos-arm64.dmg` | Drag the app to Applications. |
| macOS, Intel | `ExtensionChanger-<version>-macos-x64.dmg` | Drag the app to Applications. |
| Linux (x86-64) | `ExtensionChanger-<version>-linux-x86_64.AppImage` | `chmod +x` it, then run it. |
| Debian / Ubuntu | `extension-changer_<version>_amd64.deb` | `sudo apt install ./extension-changer_<version>_amd64.deb` |

The builds are not code-signed:

- **Windows:** if SmartScreen appears, choose *More info*, then *Run anyway*.
- **macOS:** if the app is refused, run
  `xattr -dr com.apple.quarantine "/Applications/Extension Changer.app"` once.

### pip

Requires Python 3.9 or newer.

```bash
pip install extension_changer
extension_changer
```

## Usage

1. Click **Browse Folder** (or **Browse Files** to pick individual files).
2. Choose the extension to change in **From**. The list shows the extensions found.
3. Type the new extension in **To**, with or without the leading dot.
4. Optionally tick **Keep original files** to create copies.
5. Click **Preview** to see the old and new names side by side.
6. Click **Convert** and confirm.

| Preview | Finished |
| --- | --- |
| ![Preview dialog listing old and new file names](https://raw.githubusercontent.com/kuroonai/exchange/master/docs/screenshots/preview.png) | ![Main window after converting 12 of 12 files](https://raw.githubusercontent.com/kuroonai/exchange/master/docs/screenshots/done.png) |

Details worth knowing:

- Only the last suffix counts: with **From** set to `.gz`, `backup.tar.gz` becomes `backup.tar.<new>`.
- Matching is case-sensitive, so `.JPG` and `.jpg` are listed separately.
- Subfolders are not processed.
- Under **Advanced Options** you can turn multiprocessing off or limit the CPU cores used.

## Development

```bash
git clone https://github.com/kuroonai/exchange.git
cd exchange
pip install -e ".[dev]"
pytest
python -m extension_changer
```

`python -m extension_changer --smoke-test` builds the window off-screen and
converts a few temporary files; the release workflow runs it against every
packaged build.

See [BUILDING.md](BUILDING.md) for building the installers and for how releases
are published.

## Author

Created by Naveen Vasudevan ([@kuroonai](https://github.com/kuroonai)).

## License

MIT. See [LICENSE](LICENSE).
