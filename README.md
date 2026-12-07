# dance-culling-gpu-sre

GPU-aware culling pipeline for high-volume stage dance photography, built with SRE practices.

Full coverage of a dance show can produce up to ~5,000 frames, while the deliverable is
~12–18 photos per song or section.
Manual culling is the slowest part of the workflow. `dancefilter` aims to shrink it by grouping
bursts, discarding obvious rejects (blinks, broken framing, severe *unintentional* blur), and
ranking candidates per song — while treating the pipeline itself as a production service:
bounded VRAM, adaptive batching, retries, metrics, and a concurrency/scaling controller.

> **Status:** Phase 0 — project skeleton. See [Roadmap](#roadmap).

## Success metrics

- **Culling time saved** per show, versus fully manual culling.
- **Recall of the photographer's own picks** in the shortlist, plus precision@k per song,
  measured on a fixed, versioned evaluation set of past shows.

## Privacy first

**No photo of any kind is ever committed** — not samples, not test fixtures, not screenshots.
Tests generate synthetic images at runtime.
This is enforced by `.gitignore`, a pre-commit/pre-push hook, and CI
([ADR-0001](docs/adr/0001-no-media-in-repository.md)). Original RAW files and catalogs are
treated as read-only ([ADR-0002](docs/adr/0002-originals-are-read-only.md)).

## Quickstart

Requirements: Linux or WSL2, Python 3.11+, [uv](https://docs.astral.sh/uv/). An NVIDIA GPU is
recommended but optional; the pipeline falls back to CPU.

```bash
# CUDA (local development on an NVIDIA GPU)
uv sync --extra cu132

# or CPU-only (what CI uses)
uv sync --extra cpu

pre-commit install           # installs pre-commit and pre-push hooks
uv run dancefilter --help
uv run pytest
```

See [ADR-0003](docs/adr/0003-pytorch-cpu-and-cuda-extras.md) for why PyTorch is selected
through extras.

## Roadmap

| Phase | Scope |
|---|---|
| 0 | Skeleton, preview extraction & ingestion by song, GPU/VRAM check, baseline timing/memory |
| 1 | Burst grouping + obvious reject filtering, preserving intentional motion blur |
| 2 | Ranking calibrated on historical selections, with a fixed evaluation set |
| 3 | SRE layer: queue, VRAM-aware concurrency, retries, metrics, autoscaling (K8s/KEDA) |
| 4 | Feedback loop from manual overrides to refine ranking |

## Architecture decisions

Decisions and trade-offs are recorded in [`docs/adr/`](docs/adr/).
