# 0005 Working grid

**Status:** Proposed, 20 Nov 2026.

## Context

The rainfall and temperature sources are at 0.05°. The earlier pipeline averaged them to 0.25° at the first step, to match climate projections. That removes detail before any index is computed, and it changes results: counting hot days on averaged temperature is not the same as averaging counts.

## Decision

Work at the native 0.05° lattice of the sources. The cell size is a run setting. A coarser version is produced by aggregating results when projections are added.

## Consequences

- Hazards are computed at the resolution of the data.
- Results will differ from the earlier 0.25° outputs by design. Parity tests must follow the earlier order of operations to be meaningful.
- Whether the 0.05° MapSPAM 2020 grid lines up exactly with the source lattice is to be checked in phase 1. `Grid.is_aligned_with` exists for that check.
