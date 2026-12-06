# ADR-0002: Originals are read-only

- **Status:** Accepted
- **Date:** 2026-12-06

## Context

Source material is irreplaceable: Canon CR3 RAW files and a Lightroom Classic catalog with
years of curation (ratings). A bug that renames, rewrites, or deletes a RAW — or corrupts the
catalog — would destroy client work.

## Decision

- The pipeline never writes to source directories or touches RAW files beyond reading them.
- All processing happens on **lightweight JPEG previews** (existing camera JPEGs, or the JPEG
  preview embedded in the CR3) stored in a project-owned cache (`data/previews/`).
- The Lightroom catalog is only read from a **snapshot copy**, opened in SQLite read-only mode,
  never while Lightroom is running.
- Outputs (XMP sidecars, reports) are written to project-owned directories; existing sidecars
  are never overwritten without an explicit `--overwrite` flag.

## Consequences

- Analysis runs on camera-rendered previews, not on developed images. This is also what keeps
  training labels honest: delivered photos are edited, rejects are not, so comparing edited vs.
  unedited images would leak the label.
- Disk usage grows with the preview cache; it is disposable and can be rebuilt.
