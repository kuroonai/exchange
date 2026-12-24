# Building and releasing Extension Changer

## Releasing

Releases are made by [.github/workflows/release.yml](.github/workflows/release.yml).

1. Set the new version in `src/extension_changer/__init__.py` (`__version__`).
   This is the only place the version is stored.
2. Commit and push to `master`.
3. Tag the commit with the same version and push the tag:

   ```bash
   git tag v1.0.2
   git push origin v1.0.2
   ```

The workflow then:

1. runs the tests and builds the sdist and wheel,
2. compiles the app with [Nuitka](https://nuitka.net/) on Windows, macOS
   (Apple silicon and Intel) and Linux, runs a smoke test against each compiled
   app, and packages the installers,
3. publishes the sdist and wheel to PyPI through
   [trusted publishing](https://docs.pypi.org/trusted-publishers/) (the `pypi`
   GitHub environment; no API token is stored),
4. creates a GitHub release with all the files attached.

Nothing is published unless every build succeeded. The workflow fails early if
the tag does not match `__version__`. PyPI does not allow a version to be
uploaded twice, so a failed release after step 3 needs a new version number.

To try the whole build without publishing, run the workflow manually
(*Actions → Release → Run workflow*). The installers are attached to the run as
artifacts.

### What a release contains

| File | Built on |
| --- | --- |
| `extension_changer-<v>.tar.gz`, `extension_changer-<v>-py3-none-any.whl` | `ubuntu-latest` |
| `ExtensionChanger-<v>-windows-x64-setup.exe`, `...-portable.zip` | `windows-latest` |
| `ExtensionChanger-<v>-macos-arm64.dmg` | `macos-15` |
| `ExtensionChanger-<v>-macos-x64.dmg` | `macos-15-intel` |
| `ExtensionChanger-<v>-linux-x86_64.AppImage`, `...tar.gz`, `extension-changer_<v>_amd64.deb` | `ubuntu-22.04` |

The Windows and macOS builds are not code-signed or notarized.

## Building locally

You can only build for the system you are on. From the repository root, in a
virtual environment with Python 3.12:

```bash
pip install -r packaging/requirements-build.txt
pip install .
python packaging/build.py
```

Nuitka needs a C compiler. On Windows it offers to download one; on macOS
install the Xcode command line tools; on Linux install `gcc` and `patchelf`.

The result is in `build/nuitka/`:

- Windows and Linux: `app/`, a folder holding `extension-changer` (`.exe`)
- macOS: `Extension Changer.app`

Then package it:

**Windows** (needs [Inno Setup 6](https://jrsoftware.org/isinfo.php)):

```powershell
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /DAppVersion=1.0.2 packaging\installer.iss
```

**macOS:**

```bash
mkdir -p build/dmg dist
ditto "build/nuitka/Extension Changer.app" "build/dmg/Extension Changer.app"
ln -s /Applications build/dmg/Applications
hdiutil create -volname "Extension Changer" -srcfolder build/dmg -ov -format UDZO dist/ExtensionChanger.dmg
```

**Linux** (creates the `.tar.gz`, `.deb` and AppImage in `dist/`):

```bash
bash packaging/linux.sh 1.0.2
```

## Python package

```bash
pip install build twine
python -m build
twine check dist/*
```

## Website

The site at https://kuroonai.github.io/exchange/ is the `docs/` folder, served
by GitHub Pages from the `master` branch. Edit `docs/index.html` and
`docs/style.css` and push. Its download links are filled in from the latest
GitHub release when the page loads.
