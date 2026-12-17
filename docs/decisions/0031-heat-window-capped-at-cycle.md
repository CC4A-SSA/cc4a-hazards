# 0031 Heat windows in days from sowing, cut at the end of the cycle (maize and the general cereal row)

**Status:** Accepted in part, 16 Dec 2026. Pete's rulings, typed in the CC4A orchestrator session on 16 Dec 2026: "Cap at cycle" (asked "Which window should the maize heat fix count degree days over?", against "Fixed 150 days") and "Extend to cereals" (asked "Should the other cereals' heat row move to the same capped window as maize?"). How the evidence table carries the window (two day columns, cut at the cycle by rule) was agreed with stream B on 16 Dec 2026; the table's own columns are B's to write. Built in `seasons` version 4. Since 17 Dec 2026 the snapshot is cc4a-evidence commit `da8aae5f7857d9be9e948f2e95c39bc3dee851d2` (stream B's columns: maize, wheat, barley, small millets, other cereals and the general row at 0 and 150 days); the Kenya and Sahel stores are rebuilt from it.

## Context

Maize heat loss is Lobell et al. (2011)'s log-yield form, loss = 1 − exp(−k × DD), with k = 0.01 per degree day above 30 °C. Pete set the degree days on Lobell's basis on 9 Dec 2026 (CC4A evidence decision 0014, point 9): hourly temperatures on a sine curve between the daily minimum and maximum (Baskerville and Emin 1969), from sowing to 150 days after sowing. The evidence table had no way to say "150 days", so the `seasons` stage summed maize over the calendar's heat window instead, and stream B and the A2 preview asked for a window in days (schema proposed by B, 16 Dec 2026: `window_start_days` and `window_length_days`, counted from the calendar's sowing date).

The A2 preview counted a fixed 150 days and gave a mean maize loss of 55.5 % in the Sahel against 6.6 % in Kenya (as reported to the orchestrator, 16 Dec 2026). In the Sahel the calendar's maize cycle is about 90 days, so a fixed window runs about 60 days past maturity, into the hottest weeks of the dry season, when the crop is no longer in the field.

**What Lobell et al. meant by 150 days.** CC4A evidence decision 0014 checked the paper's method against the PDF and its Supplementary Information (9 Dec 2026, finding 2, confirmed by stream B): the intended window is sowing to maturity; maturity was reported at few trial sites, so the mean length, 150 days, was used for every trial ("from sowing to 150 days after sowing for each trial", main text). The trials were in eastern and southern Africa, where maize cycles are close to 150 days. So the cap keeps Lobell's intent (sowing to maturity) where the calendar knows the cycle, and keeps his 150 days where the cycle is longer. It does not conflict with the paper.

## Decision

1. **Two optional columns in the loss-function table**, `window_start_days` and `window_length_days`: the window opens `window_start_days` after the calendar's sowing date and lasts `window_length_days`. A row gives these or the cycle shares (`window_start_frac`, `window_end_frac`), never both; `validity.parse_rows` refuses a row with both, with one of a pair, with a negative start, with a length outside 1 to 365 days or with part days (the same checks as the evidence table's build, agreed with stream B on 16 Dec 2026).
2. **A day window is always cut at the end of the calendar cycle**: it ends at sowing + min(start + length, cycle). A window that would open after maturity is empty. The cut is a rule of the schema, not a third column: yield is fixed at physiological maturity (research note [Sowing date and cycle length](../research/sowing-and-cycle-length.md), *Window end*), so no heat or drought window should run past it. A cell without a cycle gets no value.
3. **Maize heat**: 0 and 150, so degree days above 30 °C from sowing to min(150 days, cycle). The cut is made in days, on calendar dates (sowing date + days); the window is then summed in whole dekads by the midpoint rule of the `seasons` stage (a dekad counts when its midpoint falls inside the window), as for every other window. Stream B's bands are counted the same way.
4. **The general cereal row** (`general`, and `wheat`, `barley`, `other_cereals` and the small millets that take it) moves to the same window, at each crop's own base (Pete, "Extend to cereals"). None of these crops is in the pipeline's calendar today (its cereals are maize, sorghum, pearl millet and rice, each with its own row), so the pipeline computes the window for them only once a calendar method is added; stream B recomputes the row's bands from what the stores give.
5. **Sorghum and pearl millet keep their cycle shares** (0.5 to 0.9, and 0 to 1), which already end at or before maturity; groundnut and pigeon pea likewise.

## Why

- **Lobell's intent was sowing to maturity**; 150 days stood in for a maturity date the trials lacked.
- **Heat after maturity does no yield damage**, and counting it is what drove the 55.5 % Sahel preview.
- **One rule for all day windows** keeps the table simple: a row cannot ask for a window past maturity by mistake.

## Consequences

- **Short-cycle maize gets fewer degree days than under a fixed 150 days**, in the Sahel most of all. k was fitted on 150-day sums at trials whose cycles were close to 150 days; for a 90-day crop the capped sum is the closer analogue of Lobell's intended predictor, but it is still applied outside the paper's sample (no Sahel trials; decision 0014, finding 6).
- **Where the calendar's cycle is wrong, the window is wrong with it.** Maize cycle lengths come from the calendar (thermal time, decision 0013), which is itself Pending expert review.
- **Stores change only for rows that carry the columns**: in the pipeline's calendar, maize heat only.

## Not decided

1. Whether the cap should be applied to Lobell's drought-regime rate (k = 0.017, the row's high value) in the same way. It is the same row and window, so it is, unless B rules otherwise.
2. Whether the window should start at rainfall onset rather than the calendar's sowing date (decision 0020 sets sowing = onset + 15 days).

## References

- Baskerville GL, Emin P (1969). Rapid estimation of heat accumulation from maximum and minimum temperatures. *Ecology* 50(3): 514–517. <https://doi.org/10.2307/1933912> (Crossref, 16 Dec 2026).
- Lobell DB, Bänziger M, Magorokosho C, Vivek B (2011). Nonlinear heat effects on African maize as evidenced by historical yield trials. *Nature Climate Change* 1(1): 42–45. <https://doi.org/10.1038/nclimate1043> (Crossref, 16 Dec 2026). Method as checked in CC4A evidence decision 0014 (findings 1, 2 and 6).
- Schlenker W, Roberts MJ (2009). Nonlinear temperature effects indicate severe damages to U.S. crop yields under climate change. *PNAS* 106(37): 15594–15598. <https://doi.org/10.1073/pnas.0906865106> (Crossref, 16 Dec 2026). Degree days summed over a fixed season; cited for the degree-day approach, not the window.
- CC4A evidence tables, decision 0014 (loss-defined severity tiers), point 9 and the line-by-line check of Lobell's method.
- Decisions [0013](0013-cycle-length-annual-crops.md), [0020](0020-sowing-delay.md), [0026](0026-seasons-stage.md).
