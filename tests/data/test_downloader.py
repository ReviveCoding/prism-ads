from __future__ import annotations

import gzip
import zipfile
from pathlib import Path

from prism_ads.data.downloader import validate_archive


def test_validate_gzip(tmp_path: Path) -> None:
    target = tmp_path / "sample.csv.gz"
    with gzip.open(target, "wb") as handle:
        handle.write(b"x,y\n1,2\n")
    result = validate_archive(target, "gzip")
    assert result["archive_integrity"] == "PASS"
    assert result["uncompressed_bytes"] == 8


def test_validate_zip(tmp_path: Path) -> None:
    target = tmp_path / "sample.zip"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("sample.csv", "x,y\n1,2\n")
    result = validate_archive(target, "zip")
    assert result["archive_integrity"] == "PASS"
    assert result["members"] == ["sample.csv"]


def test_validate_nested_gzip_in_zip(tmp_path: Path) -> None:
    compressed = gzip.compress(b"x,y\n1,2\n")
    target = tmp_path / "sample.zip"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("sample.tsv.gz", compressed)
    result = validate_archive(target, "zip")
    assert result["nested_gzip_integrity"] == "PASS"
    assert result["nested_gzip_uncompressed_bytes"] == {"sample.tsv.gz": 8}


def test_validate_zip_reads_members_once_and_checks_both_layers(tmp_path: Path, monkeypatch) -> None:
    import pytest
    from prism_ads.data.downloader import DownloadValidationError

    target = tmp_path / "sample.zip"
    compressed = gzip.compress(b"inner")
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("dir/", b"")
        archive.writestr("plain", b"outer-check")
        archive.writestr("dir/nested.gz", compressed)
    original = zipfile.ZipFile.open
    visited = []

    def open_member(archive, info, *args, **kwargs):
        visited.append(info.filename)
        return original(archive, info, *args, **kwargs)

    monkeypatch.setattr(zipfile.ZipFile, "open", open_member)
    result = validate_archive(target, "zip")
    assert visited == ["dir/", "plain", "dir/nested.gz"]
    assert result["members"] == ["plain", "dir/nested.gz"]
    assert result["uncompressed_bytes"] == len(compressed) + 11
    assert result["nested_gzip_uncompressed_bytes"] == {"dir/nested.gz": 5}
    target.write_bytes(target.read_bytes().replace(b"outer-check", b"outer-CHECK"))
    with pytest.raises(DownloadValidationError, match="ZIP CRC failure: plain"):
        validate_archive(target, "zip")

    monkeypatch.undo()
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("bad.gz", compressed[:-3])
    with pytest.raises(EOFError):
        validate_archive(target, "zip")
