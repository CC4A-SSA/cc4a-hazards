# 0005 Working grid

**Status:** Proposed, 20 Nov 2026.

## Context

The rainfall and temperature sources are at 0.05°. The earlier pipeline averaged them to 0.25° at the first step, to match climate projections. That removes detail before any index is computed, and it changes results: counting hot days on averaged temperature is not the same as averaging counts.

## Decision

Work at the native 0.05° lattice of the sources. The cell size is a run setting. A coarser version is produced by aggregating results when projections are added.

## Consequences

- Hazards are computed at the resolution of the data.
- Results will differ from the earlier 0.25° outputs by design. Parity tests must follow the earlier order of operations to be meaningful.
- MapSPAM 2020 is on a 5 arc-minute grid (1/12°), not the 0.05° source lattice. The two share cell edges only every 0.25° (3 MapSPAM cells to 5 run cells), so they cannot be aligned. Hazards stay on the 0.05° lattice. Where a run cell needs a MapSPAM value, it takes the MapSPAM cell that holds its centre ([decision 0030](0030-perennial-windows-and-tiers.md)). Joining hazards to production on the MapSPAM grid, with GAUL 2024 (Pete, 18 Dec 2026), needs hazards moved from 0.05° to 5′. That method is set when the exposure stage is built. (Corrected 18 Dec 2026: this bullet first called the MapSPAM 2020 grid 0.05°.)
