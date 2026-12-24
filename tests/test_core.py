import os

import pytest

from extension_changer.core import (
    change_extension, has_extension, new_path_for, normalize_extension, rename_file,
)


def make(tmp_path, name, content="data"):
    p = tmp_path / name
    p.write_text(content)
    return p


@pytest.mark.parametrize("raw,expected", [("txt", ".txt"), (".txt", ".txt"), (" md ", ".md"), ("tar.gz", ".tar.gz")])
def test_normalize_extension(raw, expected):
    assert normalize_extension(raw) == expected


@pytest.mark.parametrize("raw", ["", ".", "  ", "a/b", "a\\b", "txt.", "a:b", "a*"])
def test_normalize_extension_rejects_invalid(raw):
    with pytest.raises(ValueError):
        normalize_extension(raw)


def test_has_extension_matches_only_the_real_suffix(tmp_path):
    assert has_extension("a.txt", ".txt")
    assert not has_extension("a.mtxt", ".txt")
    assert not has_extension("txt", ".txt")
    assert has_extension("a.tar.gz", ".gz")


def test_new_path_for():
    assert new_path_for("dir/a.b.txt", "md").name == "a.b.md"


def test_rename(tmp_path):
    src = make(tmp_path, "a.txt")
    ok, new_path, message = change_extension(str(src), "md")
    assert ok and message == ""
    assert not src.exists()
    assert (tmp_path / "a.md").read_text() == "data"
    assert new_path == str(tmp_path / "a.md")


def test_copy_keeps_original(tmp_path):
    src = make(tmp_path, "a.txt")
    ok, _, _ = change_extension(str(src), ".md", keep_original=True)
    assert ok
    assert src.read_text() == "data"
    assert (tmp_path / "a.md").read_text() == "data"


@pytest.mark.parametrize("keep", [False, True])
def test_never_overwrites_existing_file(tmp_path, keep):
    src = make(tmp_path, "a.txt", "new")
    other = make(tmp_path, "a.md", "precious")
    ok, _, message = change_extension(str(src), ".md", keep_original=keep)
    assert not ok and "already exists" in message
    assert other.read_text() == "precious"
    assert src.read_text() == "new"


@pytest.mark.parametrize("keep", [False, True])
def test_same_extension_does_not_destroy_file(tmp_path, keep):
    src = make(tmp_path, "a.txt")
    ok, _, _ = change_extension(str(src), ".txt", keep_original=keep)
    assert not ok
    assert src.read_text() == "data"


def test_case_only_change(tmp_path):
    src = make(tmp_path, "a.TXT")
    ok, _, _ = change_extension(str(src), ".txt")
    assert ok
    assert os.listdir(tmp_path) == ["a.txt"]
    assert (tmp_path / "a.txt").read_text() == "data"


def test_missing_file_reports_failure(tmp_path):
    ok, _, message = change_extension(str(tmp_path / "nope.txt"), ".md")
    assert not ok and message


def test_rename_file_wrapper(tmp_path):
    src = make(tmp_path, "a.txt")
    assert rename_file(str(src), ".txt", ".md", False) is True
    assert rename_file(str(src), ".txt", ".md", False) is False
