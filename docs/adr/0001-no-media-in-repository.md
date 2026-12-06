# ADR-0001: No media in the repository

- **Status:** Accepted
- **Date:** 2026-12-06

## Context

The pipeline processes photos of stage dance shows, most of them from children's academies.
The repository is public. A single leaked photo — even a "harmless" test fixture or a
screenshot of results — is an unacceptable privacy incident and cannot be fully undone once
pushed (forks, caches, and clones may retain it).

## Decision

No image, RAW, video, sidecar, Lightroom catalog, or archive is ever committed. Enforced in
layers, because each one alone can be bypassed:

1. **`.gitignore`** for all media/catalog extensions, written case-insensitively
   (camera files are typically uppercase, e.g. `IMG_0001.CR3`), plus `data/` and `outputs/`.
2. **pre-commit and pre-push hooks** running `tools/check_no_media.py`, which rejects files
   by extension **and by magic bytes**, so renaming a JPEG to `.txt` does not bypass it.
3. **CI** runs the same check on every tracked file and on **every commit of a pull
   request**, so a photo added and deleted within the same PR is still detected. Local hooks
   can be skipped with `--no-verify`; CI cannot.

Additionally:

- Tests generate synthetic images at runtime (in `tmp_path`); no fixture images exist.
- Committed reports, logs, and docs contain aggregate numbers only — no real file names,
  folder names (which may contain academy or child names), EXIF, or GPS data.
- Container images never contain photos; data is mounted at runtime.

## Consequences

- Visual examples in docs are limited to diagrams and synthetic renders.
- Layers 1–2 are preventive; layer 3 is detective. If CI ever flags a pushed commit, treat it
  as an incident: rewrite the branch history to purge the blob, force-push, and ask GitHub
  Support to purge cached views if the commit was ever public.
