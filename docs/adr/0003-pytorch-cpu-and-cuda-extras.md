# ADR-0003: PyTorch via mutually exclusive CPU/CUDA extras

- **Status:** Accepted
- **Date:** 2026-12-06

## Context

The GPU path is a first-class feature (target: RTX 3070 Ti Laptop, 8 GB VRAM, WSL2, driver
supporting CUDA 13.x). CI runners have no GPU, and CUDA wheels add gigabytes of downloads that
CI does not need. The environment must still be reproducible from a single lockfile.

## Decision

PyTorch is declared through two conflicting extras resolved against PyTorch's own indexes:

- `cu132` → `https://download.pytorch.org/whl/cu132` (local development)
- `cpu` → `https://download.pytorch.org/whl/cpu` (CI and CPU-only machines)

uv's `conflicts` setting lets both variants live in one `uv.lock`. The lock is restricted to
Linux, the only supported platform.

## Consequences

- `uv sync --extra cu132` locally, `uv sync --extra cpu` in CI.
- Code must run correctly on both: GPU-specific paths are guarded at runtime, and CPU fallback
  is tested in CI.
- PyTorch 2.15 ships no Python 3.10 wheels, so the project requires Python 3.11+.
- Bumping the CUDA variant (e.g. cu132 → newer) is a deliberate change to the extras and indexes.
