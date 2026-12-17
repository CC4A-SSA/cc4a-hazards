# 0003 Named dimensions

**Status:** Proposed, 20 Nov 2026.

## Context

In the earlier pipeline a layer name packs nine fields separated by underscores, hazards are packed into one integer code, and directory trees copy the layout of another dataset. No field may contain an underscore, and a second growing season has nowhere to go.

## Decision

Working data is held as cubes with named dimensions: `crop`, `season`, `year`, `severity`, `y`, `x`. Each hazard is its own variable. Meaning lives in dimensions, coordinates and attributes, never in a file or layer name.

Published files (GeoTIFF and Parquet) still need paths. Those are written from the dimensions by one function at publish time.

## Consequences

- A second season is one more step along `season`.
- No naming rules to remember, and no parsing of names.
- The link to the earlier outputs is a documented mapping, used by the parity tests.
