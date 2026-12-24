"""
File operations for Extension Changer.

This module deliberately has no Qt imports: multiprocessing workers import it,
and they should start quickly without loading the GUI toolkit.
"""

import os
import pathlib
import shutil

# Characters that can never be part of a file extension on at least one
# supported platform.
_INVALID_EXT_CHARS = set('/\\:*?"<>|')


def normalize_extension(ext):
    """Return ``ext`` with exactly one leading dot, e.g. ``"txt"`` -> ``".txt"``.

    Raises ValueError if the extension is empty or contains characters that
    are not allowed in file names.
    """
    ext = (ext or "").strip()
    if ext.startswith("."):
        ext = ext[1:]
    if not ext:
        raise ValueError("The extension is empty")
    if ext.endswith("."):
        raise ValueError("An extension cannot end with a dot")
    bad = sorted(c for c in set(ext) if c in _INVALID_EXT_CHARS or ord(c) < 32)
    if bad:
        raise ValueError(
            "An extension cannot contain: " + " ".join(repr(c)[1:-1] for c in bad)
        )
    return "." + ext


def has_extension(file_path, extension):
    """True if the file's final suffix is exactly ``extension`` (with dot)."""
    return pathlib.Path(file_path).suffix == extension


def new_path_for(file_path, to_ext):
    """Return the path ``file_path`` would have with the extension ``to_ext``."""
    return pathlib.Path(file_path).with_suffix(normalize_extension(to_ext))


def change_extension(file_path, to_ext, keep_original=False):
    """Change one file's extension.

    Renames the file, or copies it when ``keep_original`` is true. An existing
    file is never overwritten.

    Returns ``(ok, new_path, message)``. ``message`` is empty on success and
    explains the problem otherwise.
    """
    try:
        path = pathlib.Path(file_path)
        new_path = new_path_for(path, to_ext)

        if str(new_path) == str(path):
            return False, str(path), "already has this extension"

        if os.path.lexists(new_path):
            # On case-insensitive file systems "a.TXT" and "a.txt" are the same
            # file; renaming between them is safe, copying is not.
            same_file = path.exists() and os.path.samefile(path, new_path)
            if not same_file:
                return False, str(new_path), f"{new_path.name} already exists"
            if keep_original:
                return False, str(new_path), (
                    f"{new_path.name} is the same file on this file system"
                )

        if keep_original:
            shutil.copy2(path, new_path)
        else:
            path.rename(new_path)
        return True, str(new_path), ""
    except Exception as e:  # report every per-file failure to the caller
        return False, str(file_path), str(e) or e.__class__.__name__


def _change_extension_job(job):
    """Pool worker: ``job`` is ``(file_path, to_ext, keep_original)``."""
    file_path, to_ext, keep_original = job
    ok, new_path, message = change_extension(file_path, to_ext, keep_original)
    return file_path, ok, new_path, message


def rename_file(file_path, from_ext, to_ext, keep_original):
    """Backwards-compatible wrapper around :func:`change_extension`."""
    ok, _, message = change_extension(file_path, to_ext, keep_original)
    if not ok:
        print(f"Error processing {file_path}: {message}")
    return ok
