# 0032 Hazard results on the MapSPAM grid and totalled by GAUL 2024 unit

**Status:** Draft, 19 Dec 2026. Not built. Filed on Pete's ruling of 19 Dec 2026 ("Commit and re-pin (Recommended)"). Two rulings by Pete, given on question cards in the CC4A orchestrator session on 18 Dec 2026:

- Moving hazard results onto the MapSPAM grid: **"Area-weighted mean (Recommended)"**. The question read: "Hazard results are on a 0.05° grid; MapSPAM is 5 arc-minutes, and the grids never line up. How should hazard results (tier probabilities, expected loss) be moved onto the MapSPAM grid?"
- Cells that straddle an admin boundary: **"Split by coverage (Recommended)"**. The question read: "For county or district totals: a grid cell that straddles a boundary (GAUL 2024) has to be assigned somehow. Which rule?"

A third ruling, on 19 Dec 2026, settles the coast cells of point 3: **"Keep and flag (Recommended)"**. The question read: "when results move to the MapSPAM grid, some coast cells are partly sea and so only partly covered by hazard data. What should happen to cells with less than half coverage?" The option read: keep every cell, rescale the weights to the covered part, and flag cells below half coverage.

These follow Pete's ruling of the same day that the two benefits are joined on the MapSPAM grid with GAUL 2024 units ("MapSPAM grid, GAUL 2024 (Recommended)"; CC4A evidence decision 0019, points 6, 8 and 9). Everything below that these rulings do not settle is proposed and **Pending expert review**.

## Context

The hazard pipeline works on the 0.05° lattice of CHIRPS and CHIRTS-ERA5 ([decision 0005](0005-working-grid.md)). Crop production comes from MapSPAM 2020, on a 5 arc-minute grid (1/12°). Both lattices are anchored on whole degrees, so their cell edges meet only every 0.25°: three MapSPAM cells to five run cells along each axis. In between, two of every three MapSPAM edges cut through a run cell, so the grids cannot be aligned and one must be moved onto the other.

Evidence decision 0019 sets what the pipeline delivers: tier probabilities and the expected loss `E[L]` per crop, season and cell on the MapSPAM grid, and totals by GAUL 2024 unit, admin-0 to admin-2. The `exposure` and `admin` stages that will do this (phase 4) are not built.

The pipeline already moves one layer the other way. The `perennials` stage reads MapSPAM's irrigated share of sugarcane and gives each 0.05° cell the share of the MapSPAM cell that holds its centre, with no averaging ([decision 0030](0030-perennial-windows-and-tiers.md), point 9).

## Decision

### 1. What is moved: results, never climate inputs

Only results are moved to 5 arc-minutes: per crop, season (or harvest) and cell, the probability of each tier and, where the crop has a loss function, `E[L]`. Rainfall, temperature, degree days, the dekadal cube, per-year indices and per-year tiers are never averaged or moved. Each index is computed from daily or dekadal values at 0.05°, turned into tiers and probabilities there, and only the probabilities are moved.

Per-year tiers are categories, so they are not averaged either. They reach the MapSPAM grid only through their probabilities.

### 2. Moving results to 5 arc-minutes: area-weighted mean (ruled)

Each MapSPAM cell `J` takes the mean of the 0.05° results that overlap it, weighted by overlap area:

`x_J = Σ_i w_iJ x_i / Σ_i w_iJ`

The weights come from geometry alone. Along each axis, within each 0.25° block, the overlap of MapSPAM cell 1, 2 or 3 with run cells 1 to 5 is (in run-cell widths):

| MapSPAM cell | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|
| 1 | 1 | 2/3 | | | |
| 2 | | 1/3 | 1 | 1/3 | |
| 3 | | | | 2/3 | 1 |

The weight of a run cell in a MapSPAM cell is the product of its two axis weights. A MapSPAM cell has four contributors at the block corners, six on the block edges and nine in the middle, and the weights in each sum to 25/9, the "about 2.8 run cells" of decision 0030. The weights are built once as a sparse matrix from the two grids' origins and steps, which are read from the files, not typed in. Weights are areas in degrees. The true area of a 0.05° cell changes with latitude by about 0.1 % across one MapSPAM cell south of 35°, which is ignored.

What this gives:

- **A weighted mean is a convex combination**, so moved tier probabilities stay between 0 and 1 and keep their sum.
- **`E[L]` is linear in the tier probabilities** when each tier's loss is fixed per crop. Then moving `E[L]` gives the same value as computing it from moved probabilities. The stage checks this.
- **The moved probability reads as the expected share of the MapSPAM cell's area in that tier in a year.** This assumes the crop is spread evenly within the 5 arc-minute cell. MapSPAM gives no location below its own cell, so no other assumption is available from it.

This is first-order conservative remapping, the method climate and Earth-system models use to move fields between grids (Jones 1999; Taylor 2024). The first-order value is a weighted mean of the source cells, so it stays within their range (Taylor 2024). Averaging is safe here only because what is moved is linear in the cells' values. A quantity such as "the chance that any part of the MapSPAM cell is in a tier" cannot be averaged and is not produced.

### 3. Missing values and coast cells

A 0.05° cell has no value for a crop and season where a source has none (the sea: 6.9 % of the Kenya run grid, all of it Indian Ocean), or where the stage writes none (no such season in that cell; cane drought blanked by the irrigation cut of decision 0030). Lakes are not missing. In the Kenya run, both CHIRPS v3 and CHIRTS-ERA5 carry values over Lake Victoria. MapSPAM puts no crop there, so lakes add nothing to totals.

The rule (ruled 19 Dec 2026, "Keep and flag"):

- **Renormalise.** The mean is taken over the contributors that have a value: the sums in point 2 run over those cells only.
- **Write the coverage.** Each MapSPAM cell gets `coverage`, the share of its area that has a value (per crop and season, in whole percent). Coverage 0 means no value.
- **No minimum in the central run; flag below one half.** A cell with coverage under 0.5 is flagged `low_coverage`. The exposure report gives the production in flagged cells and in cells with no value.

Why: a coastal MapSPAM cell that is partly sea still holds the production MapSPAM puts in it, and MapSPAM puts it on land. Dropping the cell would lose that production. Renormalising assumes the crop is on the land part, which is where it is.

Conservative remapping treats missing source cells the same way. Masked cells get weight 0, the result is divided by the sum of the remaining weights, and a cell with no valid source is missing (Taylor 2024). The xESMF library calls this `conservative_normed`. Its `na_thres` option drops a cell when the missing fraction passes a threshold. That is the nearest precedent for a minimum; no reference found gives a value for one, so 0.5 here is our choice. The coast is taken from the overlap of valid cells, not from a separate land mask (Taylor 2024 warns that outside masks can distort a remap).

Three kinds of "no number" stay apart:

- **No value** (no coverage): written as no value.
- **Not estimated**: the four tree crops with percentile tiers have no loss function (decision 0030; evidence stress level `no_estimate`). Their probabilities are moved; their `E[L]` is not computed and is not 0.
- **Zero**: a real zero probability or loss.

A season that only part of a MapSPAM cell has (for example a second season in some of its 0.05° cells) is averaged over the part that has it, and `coverage` says how large that part is. Whether production is split between seasons, and by what, is the exposure stage's business and is not decided here.

### 4. Totals by GAUL 2024 unit: split by coverage (ruled)

For each MapSPAM cell and each GAUL 2024 admin-2 unit, `f` is the share of the cell's area inside the unit. It is computed from the exact intersection of polygon and cell, once per GAUL version, and stored with its checksum. A cell that straddles a boundary is shared between the units in proportion to `f`, not given whole to the unit that holds its centre.

Fractional cover of each cell by each polygon is what exactextract computes (Baston 2023). With `q` the cell's production of the crop (MapSPAM):

- production of unit `u`: `Q_u = Σ_J f_Ju q_J`
- production-weighted mean probability or `E[L]`: `x_u = Σ_J f_Ju q_J x_J / Q_u`
- expected tonnes lost: `Σ_J f_Ju q_J E[L]_J`

Admin-1 and admin-0 totals are sums of admin-2 totals, so the three levels nest exactly. Where part of a cell lies outside every unit (the sea, or a gap between polygons), the cell's `f` values are renormalised over the units it touches, so every MapSPAM tonne is counted once. Cells that touch no unit are listed in the report. Units are taken as GAUL 2024 draws them, with no reassignment. Like point 2, this assumes production is spread evenly within a MapSPAM cell. This is areal weighting, the simplest of the areal interpolation methods; dasymetric methods would use an ancillary layer to place the crop (Comber and Zeng 2019; Gotway and Young 2002 for the change-of-support problem). Means are weighted by production times coverage, not by coverage alone.

### 5. What this means for the cane centre lookup (decision 0030)

Decision 0030 moves a MapSPAM layer the other way: each 0.05° cell takes the irrigated share of sugarcane from the MapSPAM cell holding its centre, and cane drought is blanked where the share is 0.8 or more.

**The centre lookup stays.** The share describes the crop's land in a MapSPAM cell. It is not a field, and averaging it would blur the 0.8 cut. A 0.05° cell that straddles a MapSPAM edge has two thirds of its area on the side that holds its centre, so the lookup takes the majority side. MapSPAM has no information below its own cell, so the lookup adds no false detail. If a share ever has to be averaged, irrigated and total area are averaged separately and then divided (Taylor 2024's rule for ratios), not the share itself. MapSPAM's irrigated shares rest partly on expert judgement and proxies (Yu et al. 2020).

The round trip does not close, though. When the cane results come back to 5 arc-minutes, a MapSPAM cell can take in 0.05° cells that were given a neighbouring MapSPAM cell's share. Per axis, a middle MapSPAM cell takes 2/5 of its weight from such cells; in two dimensions, a middle cell takes 64 %. Measured on the shipped share file (`cane_irrigated_share.npz`; the sub-Saharan extent, 32,669 MapSPAM cells with cane, 10,269 of them at 0.8 or more):

- in 15 % of cane cells, part of the weight comes from 0.05° cells on the other side of the 0.8 cut;
- that part averages 3.8 % of the weight over all cane cells, and 9.4 % over cells at 0.8 or more (35 % of which are touched).

These counts are not weighted by cane area.

**Proposed: the exposure stage applies the cut again, at 5 arc-minutes, on each MapSPAM cell's own share.** A cell at 0.8 or more gets no cane drought. Drought is scored on MapSPAM's own rain-fed cane and heat on its own irrigated cane, as decision 0014 and 0030 point 9 ask. The 0.05° blanking then only lowers `coverage` next to irrigated cells.

No MapSPAM cell loses all its contributors this way: every MapSPAM cell keeps at least the 0.05° cells whose centres it holds, at least 36 % of its weight. This needs no change to the `perennials` store, its keys or decision 0030's rule. Decision 0030 gains one sentence pointing here.

### 6. Where it is done, and inputs

- The `exposure` stage does points 1, 2, 3 and 5.
- The `admin` stage does point 4.
- Both read MapSPAM 2020 and GAUL 2024 files from the data root, pinned by SHA-256 in the run settings, like the cane share (decision 0030).
- Neither file is downloaded yet. The download of GAUL 2024, and of any MapSPAM band beyond the cane share already on disk, needs Pete's word.

## Why

- **Results, not inputs.** The indices are nonlinear: counting hot days on averaged temperature is not the same as averaging counts ([decision 0005](0005-working-grid.md)). Yield responds steeply above a temperature threshold (Schlenker and Roberts 2009), so the transform belongs at the fine scale, before any averaging. The handling of weather data in nonlinear models is reviewed by Auffhammer et al. (2013) and Hsiang (2016); only their abstracts were read.
- **Overlap-area weights** are exact here, because both grids are regular and anchored on whole degrees, and they conserve the area integral of what is moved (Jones 1999; Taylor 2024).
- **Split by coverage** avoids giving a whole straddling cell to one unit. At 5 arc-minutes (about 9 km), that would move production across many small admin-2 boundaries. Fractional cover is the standard input to zonal statistics (Baston 2023).
- **MapSPAM is 5 arc-minutes** in both the 2010 method paper (Yu et al. 2020) and the 2020 release (IFPRI 2024), and it allocates within sub-national units, so no sub-cell placement is available from it.

## Consequences

- MapSPAM cells near the coast and next to irrigated cane carry a `coverage` below 1; the report says how much production that touches.
- Exposure and admin outputs carry the assumption that production is spread evenly within a 5 arc-minute cell. Totals for small units, a few MapSPAM cells across, are the most sensitive to it.
- The `perennials` stage and decision 0030's rule are unchanged; the irrigation cut is applied twice, once per grid, consistently.
- Stage keys of existing stores do not change. The new stages get their own keys.

## Not decided

1. Whether to weight within a MapSPAM cell by a finer cropland layer instead of assuming the crop is spread evenly. No such layer is pinned, and its licence would need checking.
2. How production is split between seasons for two-season crops (exposure stage).
3. Whether 0.5 is the right coverage for the flag. Cells below it are kept (ruled, 19 Dec 2026).
4. Which MapSPAM 2020 release is pinned. The cane share came from the Adaptation Atlas's sub-Saharan version; on 19 Dec 2026 Pete chose to download MapSPAM 2020 v2.0 himself for stream C. Both are 5 arc-minutes, so the method does not change; the checksum does.
5. Spherical rather than degree-area weights (point 2): an effect of about 0.1 % south of 35°.

## References

Every DOI was checked against Crossref (DataCite for the two dataset and software DOIs) on 19 Dec 2026; all matched. What was read is said for each. No reference found evaluates a centre lookup for share variables, or gives a value for a minimum coverage.

- Auffhammer M, Hsiang SM, Schlenker W, Sobel A (2013). Using weather data and climate model output in economic analyses of climate change. *Review of Environmental Economics and Policy* 7(2): 181–198. <https://doi.org/10.1093/reep/ret016>. Abstract only.
- Baston D (2023). *exactextract* [software]. Zenodo. <https://doi.org/10.5281/zenodo.11396419>. Documentation read (HTML).
- Comber A, Zeng W (2019). Spatial interpolation using areal features: a review of methods and opportunities using new forms of data with coded illustrations. *Geography Compass* 13(10): e12465. <https://doi.org/10.1111/gec3.12465>. Abstract only.
- FAO (2025). *The Global Administrative Unit Layers (GAUL) 2024*. Technical guidelines. <https://doi.org/10.4060/cd4262en>. Not read (Crossref metadata only). Released 8 April 2025.
- Gotway CA, Young LJ (2002). Combining incompatible spatial data. *Journal of the American Statistical Association* 97(458): 632–648. <https://doi.org/10.1198/016214502760047140>. Not read (Crossref metadata only); cited for the change-of-support problem.
- Hsiang S (2016). Climate econometrics. *Annual Review of Resource Economics* 8(1): 43–75. <https://doi.org/10.1146/annurev-resource-100815-095343>. Abstract only.
- IFPRI (2024). *Global Spatially-Disaggregated Crop Production Statistics Data for 2020, Version 2.0* [data set]. Harvard Dataverse. <https://doi.org/10.7910/DVN/SWPENT>. Metadata only (DataCite): 5 arc-minute grid.
- Jones PW (1999). First- and second-order conservative remapping schemes for grids in spherical coordinates. *Monthly Weather Review* 127(9): 2204–2210. <https://doi.org/10.1175/1520-0493(1999)127%3C2204:FASOCR%3E2.0.CO;2>. Not read (Crossref metadata only); cited as the origin of first-order conservative remapping, as Taylor (2024) describes it.
- Schlenker W, Roberts MJ (2009). Nonlinear temperature effects indicate severe damages to U.S. crop yields under climate change. *PNAS* 106(37): 15594–15598. <https://doi.org/10.1073/pnas.0906865106>. Abstract only.
- Taylor KE (2024). Truly conserving with conservative remapping methods. *Geoscientific Model Development* 17(1): 415–430. <https://doi.org/10.5194/gmd-17-415-2024>. Full text (HTML), all but the last pages.
- xESMF documentation, "Masking and extrapolation" (`conservative_normed`, `na_thres`). <https://pangeo-xesmf.readthedocs.io>. Read (HTML); software documentation, no DOI.
- Yu Q, You L, Wood-Sichra U, Ru Y, Joglekar AKB, Fritz S, Xiong W, Lu M, Wu W, Yang P (2020). A cultivated planet in 2010 – Part 2: the global gridded agricultural-production maps. *Earth System Science Data* 12(4): 3545–3572. <https://doi.org/10.5194/essd-12-3545-2020>. Full text (HTML).
- Decisions [0005](0005-working-grid.md) (working grid, corrected 18 Dec 2026) and [0030](0030-perennial-windows-and-tiers.md) (cane irrigated share, centre lookup).
- CC4A evidence tables, decision 0019 (normal-season basis and join grid), points 6, 8 and 9.
