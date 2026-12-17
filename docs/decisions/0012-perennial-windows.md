# 0012 Hazard windows for perennial and multi-year crops

**Status:** Superseded on 9 Dec 2026 by [decision 0014](0014-perennial-windows-second-pass.md). Accepted as working defaults, 8 Dec 2026. Pete accepted the windows below as the defaults the `calendar` stage starts from. Every window, threshold and weight is **Pending expert review**, and any of them may be replaced by a later record. Not built.

## Context

Decision 0004 sets a season window as the season start plus the crop's cycle length. That works for annual crops sown at the rains. It does not work for crops that stand in the field all year or for more than a year: coffee, cocoa, tea, banana and plantain, cassava and sugarcane. No crop calendar product gives a hazard window for them; MIRCA2000 and the FAO Crop Calendar tool record most of them as growing "all year" ([Crop calendars for sub-Saharan Africa](../research/crop-calendars-africa.md#perennials-and-multi-year-crops)).

Pete asked for a deeper review of these six crops. It is in [Hazard windows for perennial and multi-year crops](../research/perennial-windows.md), with the evidence tables, thresholds and gaps for each crop. This record takes its recommendations as working defaults.

## Decision

**Base rule.** Each perennial or multi-year crop gets a drought window and a heat window, written in terms of the rainfall onset and cessation from the `onset` stage ([decision 0011](0011-season-starts.md)): S1 is the first season, S2 the season that starts between 31 May and 27 October. A crop year is 12 months from the onset that starts the crop's cycle. Where no onset is found, the fixed months given in the research note are the fallback.

| Crop | Drought window | Pipeline mapping | Heat window and index |
|---|---|---|---|
| Arabica coffee | Flowering to end of bean filling, about 200 days | Onset of the season that triggers the main flowering + 200 d. The season is set by zone: central Kenya S1 and S2, northern Tanzania S2, Ethiopia and other one-season areas S1 | Onset + 240 d: mean Tmax above 29.5 °C, VPD above 0.82 kPa; crop-year mean Tmin above about 16 °C as a separate index |
| Robusta coffee | Each cycle, flowering to harvest, about 240 days | Onset S1 + 240 d and onset S2 + 240 d | Same windows: mean T above 28 °C, Tmin above 18.6 °C |
| Cocoa | Main dry season of the current crop year | Cessation S2 to onset S1 of the next year (one season: cessation to next onset) | Same window: days Tmax above 32 °C. Heavy-rain flag over onset S1 + 90 d |
| Tea | Two seasons: main dry season. One season: late dry season only | Cessation S2 to onset S1; one season: from mean T back above about 13 °C to onset S1 | Whole year: days with VPD above 2.3 kPa; regional heatwave Tmax. Separate cold index |
| Banana and plantain | Trailing 12 months; lowest 6-month total as a sub-index | Crop year from onset S1, or calendar year | Whole year: mean T against a 30 °C optimum |
| Cassava | About months 1 to 8 after planting | Onset + 30 d to onset + 240 d (S2 too where cassava is planted then) | Onset + 365 d: days Tmax above 37 °C |
| Sugarcane | Rain-fed: wet season before the crush. Irrigated: not applicable | Onset S1 to cessation S1 (south-east); crop year from onset S1 (bimodal west Kenya); irrigated: flag (decision 0004, point 8) | About December to March, or onset S1 + 120 d: days Tmax at or above 38 °C, scored on irrigated cane too |

Sensitivity runs named in the research note are kept: cocoa's previous-year dry season; cassava's first-pass window (onset + 150 d); sugarcane heat at 35 °C; cocoa heat at 33 °C.

Where two windows count for one crop (arabica in central Kenya, robusta), they are weighted by each one's share of the harvest. No share was found; until one is, the weight is a placeholder and flagged.

Coconut, rubber, oil palm, citrus and other fruit get a crop year only, flagged `perennial_default`, until evidence is found.

## Why

- **It reuses what the pipeline already computes.** Onset and cessation come from decision 0011, so the windows move with each year's rains and need no new calendar dataset.
- **The windows follow the studies that compared windows in Africa.** For cocoa in Ghana, the dry season of the current crop year (Albright et al. 2026, 66 districts and 24 seasons). For tea in Kenya, the dry season (Rigden et al. 2020). For cassava in East Africa, rain in months 0 to 6 limited yield and rain in months 0 to 3 did not (Fermont et al. 2009). For highland banana in Uganda, rain over the 12 months before harvest (van Asten et al. 2011). For arabica in Tanzania, crop-year minimum temperature was the best single predictor and did as well as sub-seasons (Craparo et al. 2015).
- **Arabica needs a zone rule** because its main flowering follows the long rains in central Kenya but the short rains in northern Tanzania (Craparo et al. 2015; FAO MAFAP 2013).
- **One rule per crop** that a reader can check.

## Consequences

- **The `calendar` stage** can be built for these crops with the onset stage as its only calendar input, plus a zone table for arabica and an irrigated-cane layer.
- **New inputs are needed for some indices.** VPD (coffee, tea) needs humidity, and soil water deficit (tea) needs a water balance. Neither is in the pipeline, and no source has been chosen; decision 0010 and the source rules limit temperature to CHIRTS-ERA5. Until one is chosen, these indices are not computed and the rain or Tmax index stands in.
- **Heavy rain (cocoa) and cold (tea)** are outside heat and drought. They are listed so the hazard set does not miss them; whether they enter it is not decided.
- **Heat thresholds are weak.** Most come from reviews, Asian farm data or grey literature. Banana, cassava and sugarcane have no peer-reviewed open source for an upper limit.

## Not decided

1. Which onset triggers the main arabica flowering in each coffee zone (Kenya, Uganda, Rwanda, Burundi, Tanzania, Ethiopia).
2. The share of the harvest from each flowering or cycle.
3. Which layer gives irrigated sugarcane by country.
4. Whether VPD, soil water deficit, heavy rain and cold enter the hazard set, and from which sources.
5. Whether to test whole-year against sub-season windows on district or national yields, crop by crop.

## References

DOIs were checked on Crossref on 8 Dec 2026 by the research session; the research note's reference list gives the full set and what was read. The works this record rests on:

- Albright AL, Berkoh-Oforiwaa R, Huybers P (2026). Rainfall extremes drive cocoa yield losses across the tropics. *Proceedings of the National Academy of Sciences* 123: e2606123123. <https://doi.org/10.1073/pnas.2606123123> Read: full text.
- Craparo ACW, Van Asten PJA, Läderach P, Jassogne LTP, Grab SW (2015). *Coffea arabica* yields decline in Tanzania due to climate change: global implications. *Agricultural and Forest Meteorology* 207: 1-10. <https://doi.org/10.1016/j.agrformet.2015.03.005> Read: abstract, and the content as a thesis chapter (Craparo 2017).
- Dunning CM, Black ECL, Allan RP (2016). The onset and cessation of seasonal rainfall over Africa. *Journal of Geophysical Research: Atmospheres* 121: 11405-11424. <https://doi.org/10.1002/2016JD025428> See [decision 0011](0011-season-starts.md).
- FAO MAFAP (2013). *Analysis of incentives and disincentives for coffee in Kenya.* Technical note, FAO. No DOI. Read: p. 5.
- Fermont AM, van Asten PJA, Tittonell P, van Wijk MT, Giller KE (2009). Closing the cassava yield gap: an analysis from smallholder farms in East Africa. *Field Crops Research* 112: 24-36. <https://doi.org/10.1016/j.fcr.2009.01.009> Read: full text as a thesis chapter (Fermont 2009, <https://doi.org/10.18174/7784>).
- Kath J, Craparo A, Fong Y, Byrareddy V, Davis AP, King R and others (2022). Vapour pressure deficit determines critical thresholds for global coffee production under climate change. *Nature Food* 3: 871-880. <https://doi.org/10.1038/s43016-022-00614-8> Read: abstract.
- Mittal N, Rowell DP, Dougill AJ, Becker B, Marsham JH, Bore J and others (2021). Tailored climate projections to assess site-specific vulnerability of tea production. *Climate Risk Management* 34: 100367. <https://doi.org/10.1016/j.crm.2021.100367> Read: full text.
- Rigden AJ, Ongoma V, Huybers P (2020). Kenyan tea is made with heat and water: how will climate change influence its yield? *Environmental Research Letters* 15: 044003. <https://doi.org/10.1088/1748-9326/ab70be> Read: full text.
- van Asten PJA, Fermont AM, Taulya G (2011). Drought is a major yield loss factor for rainfed East African highland banana. *Agricultural Water Management* 98: 541-552. <https://doi.org/10.1016/j.agwat.2010.10.005> Read: full text as a thesis chapter (Taulya 2015).
- Concern Worldwide (2017) and the heat windows of annual crops: see [decision 0007](0007-heat-windows.md).
