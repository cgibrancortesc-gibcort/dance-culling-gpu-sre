#!/usr/bin/env python3
"""Privacy guard: refuse any photo, RAW, video, catalog, or archive in the repository.

The project processes photos of minors, so no image-like content may ever reach
Git/GitHub (see docs/adr/0001-no-media-in-repository.md). Files are rejected by
extension *and* by magic bytes, so renaming ``photo.jpg`` to ``photo.txt`` does
not bypass the check.

Modes:
  check_no_media.py FILE [FILE ...]     check files on disk (pre-commit / pre-push)
  check_no_media.py --all-tracked       check every file tracked by git
  check_no_media.py --git-range A..B    check every blob added/modified by each
                                        commit in the range, so a photo added and
                                        later deleted inside a PR is still caught

Standard library only, so it runs anywhere without installing the project.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

HEADER_BYTES = 32

BLOCKED_EXTENSIONS: frozenset[str] = frozenset(
    {
        # raster images
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tif", ".tiff",
        ".heic", ".heif", ".avif", ".psd",
        # camera RAW
        ".cr3", ".cr2", ".dng", ".nef", ".arw", ".raf", ".orf", ".rw2",
        # video
        ".mp4", ".mov",
        # sidecars / Lightroom
        ".xmp", ".lrcat", ".lrprev",
        # archives
        ".zip", ".7z", ".rar", ".tar", ".gz",
    }
)  # fmt: skip

# ISO-BMFF brands (bytes 8..12 after "ftyp"): CR3, HEIF/HEIC, AVIF, MP4, QuickTime.
# Any "ftyp" container is rejected; the brand only makes the message clearer.
_FTYP_BRANDS: dict[bytes, str] = {
    b"crx ": "Canon CR3",
    b"heic": "HEIC",
    b"heix": "HEIC",
    b"mif1": "HEIF",
    b"avif": "AVIF",
    b"qt  ": "QuickTime",
}


@dataclass(frozen=True)
class Violation:
    path: str
    reason: str
    commit: str | None = None

    def __str__(self) -> str:
        where = f"{self.commit[:12]}:{self.path}" if self.commit else self.path
        return f"{where}: {self.reason}"


# (offset, magic bytes, description). First match wins.
_SIGNATURES: tuple[tuple[int, bytes, str], ...] = (
    (0, b"\xff\xd8\xff", "JPEG"),
    (0, b"\x89PNG\r\n\x1a\n", "PNG"),
    (0, b"GIF87a", "GIF"),
    (0, b"GIF89a", "GIF"),
    (0, b"II*\x00", "TIFF-based (TIFF/CR2/NEF/ARW/DNG)"),
    (0, b"MM\x00*", "TIFF-based (TIFF/CR2/NEF/ARW/DNG)"),
    (8, b"WEBP", "WebP"),
    (0, b"8BPS", "Photoshop PSD"),
    (0, b"SQLite format 3\x00", "SQLite database (possible Lightroom catalog)"),
    (0, b"PK\x03\x04", "ZIP archive"),
    (0, b"7z\xbc\xaf\x27\x1c", "7-Zip archive"),
    (0, b"Rar!\x1a\x07", "RAR archive"),
    (0, b"\x1f\x8b", "gzip archive"),
)


def sniff(header: bytes) -> str | None:
    """Return a human-readable media type if ``header`` looks like media, else None."""
    if header[4:8] == b"ftyp":
        return _FTYP_BRANDS.get(header[8:12], "ISO-BMFF container (photo/video)")
    for offset, magic, description in _SIGNATURES:
        if header[offset : offset + len(magic)] == magic:
            return description
    return None


def check_blob(path: str, header: bytes, commit: str | None = None) -> list[Violation]:
    violations: list[Violation] = []
    suffix = Path(path).suffix.lower()
    if suffix in BLOCKED_EXTENSIONS:
        violations.append(Violation(path, f"blocked extension '{suffix}'", commit))
    media_type = sniff(header)
    if media_type is not None:
        violations.append(Violation(path, f"content looks like {media_type}", commit))
    return violations


def check_files(paths: Iterable[str]) -> list[Violation]:
    violations: list[Violation] = []
    for raw in paths:
        path = Path(raw)
        if not path.is_file():  # deleted in this change, or a directory
            continue
        with path.open("rb") as fh:
            header = fh.read(HEADER_BYTES)
        violations.extend(check_blob(raw, header))
    return violations


def _git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def check_all_tracked() -> list[Violation]:
    tracked = _git("ls-files", "-z").decode().split("\0")
    return check_files(p for p in tracked if p)


def check_git_range(rev_range: str) -> list[Violation]:
    violations: list[Violation] = []
    commits = _git("rev-list", "--reverse", rev_range).decode().split()
    for commit in commits:
        changed = _git(
            "diff-tree", "--root", "--no-commit-id", "-r", "-z",
            "--diff-filter=ACMR", "--name-only", commit,
        ).decode().split("\0")  # fmt: skip
        for path in filter(None, changed):
            header = _git("cat-file", "blob", f"{commit}:{path}")[:HEADER_BYTES]
            violations.extend(check_blob(path, header, commit))
    return violations


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--all-tracked", action="store_true", help="check every tracked file")
    mode.add_argument("--git-range", metavar="A..B", help="check every commit in a git range")
    parser.add_argument("files", nargs="*", help="files to check")
    args = parser.parse_args(argv)

    if args.all_tracked:
        violations = check_all_tracked()
    elif args.git_range:
        violations = check_git_range(args.git_range)
    else:
        violations = check_files(args.files)

    if violations:
        print("Privacy guard: media or personal-data files are not allowed in this repo.")
        for violation in violations:
            print(f"  - {violation}")
        print("See docs/adr/0001-no-media-in-repository.md")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
