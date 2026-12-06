"""Tests for the privacy guard. All "media" here is a few magic bytes, never a real image."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from tools.check_no_media import check_files, check_git_range, main, sniff

REPO_ROOT = Path(__file__).resolve().parents[1]

MAGIC_SAMPLES: dict[str, bytes] = {
    "jpeg": b"\xff\xd8\xff\xe0" + b"\x00" * 28,
    "png": b"\x89PNG\r\n\x1a\n" + b"\x00" * 24,
    "gif": b"GIF89a" + b"\x00" * 26,
    "tiff_le": b"II*\x00" + b"\x00" * 28,
    "tiff_be": b"MM\x00*" + b"\x00" * 28,
    "webp": b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 20,
    "cr3": b"\x00\x00\x00\x18ftypcrx " + b"\x00" * 20,
    "heic": b"\x00\x00\x00\x18ftypheic" + b"\x00" * 20,
    "mp4": b"\x00\x00\x00\x18ftypisom" + b"\x00" * 20,
    "psd": b"8BPS" + b"\x00" * 28,
    "sqlite": b"SQLite format 3\x00" + b"\x00" * 16,
    "zip": b"PK\x03\x04" + b"\x00" * 28,
    "gzip": b"\x1f\x8b\x08" + b"\x00" * 29,
}


@pytest.mark.parametrize("kind", sorted(MAGIC_SAMPLES))
def test_sniff_detects_media_headers(kind: str) -> None:
    assert sniff(MAGIC_SAMPLES[kind]) is not None


@pytest.mark.parametrize(
    "header",
    [b"", b"# A markdown file\n", b"[project]\nname = 'x'\n", b'{"key": "value"}', b"BM is text"],
)
def test_sniff_ignores_text(header: bytes) -> None:
    assert sniff(header) is None


def test_renamed_jpeg_is_caught_by_content(tmp_path: Path) -> None:
    disguised = tmp_path / "notes.txt"
    disguised.write_bytes(MAGIC_SAMPLES["jpeg"])
    violations = check_files([str(disguised)])
    assert len(violations) == 1
    assert "JPEG" in violations[0].reason


@pytest.mark.parametrize("name", ["IMG_0001.CR3", "photo.JPG", "show.lrcat", "edit.xmp"])
def test_blocked_extension_is_case_insensitive(tmp_path: Path, name: str) -> None:
    path = tmp_path / name
    path.write_text("not really media")
    assert any("extension" in v.reason for v in check_files([str(path)]))


def test_clean_files_and_missing_paths_pass(tmp_path: Path) -> None:
    ok = tmp_path / "module.py"
    ok.write_text("print('hello')\n")
    assert check_files([str(ok), str(tmp_path / "deleted.py")]) == []


def test_main_exit_codes(tmp_path: Path) -> None:
    ok = tmp_path / "ok.md"
    ok.write_text("# fine\n")
    bad = tmp_path / "bad.bin"
    bad.write_bytes(MAGIC_SAMPLES["png"])
    assert main([str(ok)]) == 0
    assert main([str(ok), str(bad)]) == 1


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def test_git_range_catches_media_deleted_later(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A photo committed and then removed in the same PR still lives in history."""
    _git(tmp_path, "init", "-q")
    (tmp_path / "README.md").write_text("base\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _git(tmp_path, "rev-parse", "HEAD")

    (tmp_path / "sneaky.dat").write_bytes(MAGIC_SAMPLES["jpeg"])
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "add")
    (tmp_path / "sneaky.dat").unlink()
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "remove")

    monkeypatch.chdir(tmp_path)
    violations = check_git_range(f"{base}..HEAD")
    assert [v.path for v in violations] == ["sneaky.dat"]
    assert violations[0].commit is not None


@pytest.mark.parametrize(
    "name",
    ["IMG_0001.CR3", "img_0001.cr3", "IMG_0001.JPG", "photo.jpeg", "catalog.lrcat", "show.zip"],
)
def test_gitignore_covers_media_regardless_of_case(name: str) -> None:
    result = subprocess.run(
        ["git", "check-ignore", "-q", "--no-index", name], cwd=REPO_ROOT, check=False
    )
    assert result.returncode == 0, f"{name} is not ignored by .gitignore"
