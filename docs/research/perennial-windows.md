# Hazard windows for perennial and multi-year crops

**Status:** research note, first pass 8 Dec 2026, second pass 8 Dec 2026. Every window, threshold and weight below is **Pending expert review**. Nothing here is built into the pipeline. [Decision 0012](../decisions/0012-perennial-windows.md) took the first-pass windows as working defaults; [Changes in the second pass](#changes-in-the-second-pass) lists what this pass would change.

This note tests and deepens the section "Perennials and multi-year crops" of [Crop calendars for sub-Saharan Africa](crop-calendars-africa.md). It covers coffee (arabica and robusta apart), cocoa, tea, banana and plantain, cassava and sugarcane in depth, and gives a short entry for the other tree crops on the project crop list.

## Summary

- **The base design holds:** a crop year plus one or two named sensitive windows per crop, written in terms of each year's rainfall onset and cessation.
- **Arabica's main flowering is triggered by the rains that end the longest dry spell, with one exception.** That season is the second season (S2) in Rwanda, Burundi, South Kivu, western Uganda, northern Tanzania and the Meru–Machakos side of Kenya. It is the first season (S1) in Ethiopia, Cameroon, southern Africa, Mt Elgon and West Nile. Central Kenya is the exception: its main crop follows the long rains although the longest dry spell is the cool season. Across 26 zones with a calendar and a defined dry spell, the rule picked the right season in 23 (17 within a month, 6 with a longer lag at cool sites); a "larger rains" exception fixes central Kenya, and the driest three months stand in where no month is dry.
- **Cocoa and Kenyan tea keep the main dry season as the drought window.** The blind check confirmed the cocoa study it rests on. The cocoa heavy-rain flag is withdrawn for now: in that study the heavy-rain effect appeared only with one rainfall product, not with CHIRPS.
- **Heat is now scored for fewer crops.** Cocoa, Kenyan tea, banana and plantain, and cassava carry drought only. The evidence for their heat thresholds did not stand: cocoa's 32 °C is an ordinary dry-season maximum, Kenyan highland tea grows faster when warmer, the banana optimum is a fit to annual means, and cassava's 37 °C comes from a study of soil temperature and sprouting. Robusta keeps a mean-temperature index; sugarcane's threshold rises to 40 °C and applies to irrigated cane.
- **Harvest shares now have numbers, all approximate.** Kenyan arabica about 60 % main and 40 % early crop; Ugandan robusta exports about evenly split between the two cycles; West African cocoa 70–80 % main crop.
- **Irrigation:** the irrigated share in MapSPAM 2020, the release the project already uses, is the recommended layer, with MIRCA-OS as a cross-check.
- **Whole year or sub-season:** analogue studies outside Africa do not show that sub-season windows beat the crop year once overfitting is controlled. Kenyan tea is the one clear case where a window (January–April) did much better. A whole-year baseline should be kept in every test.
- **Other tree crops:** oil palm and coconut respond to drought one to two years later, outside a within-year window. Rubber and cashew get low-confidence windows. Mango, citrus and temperate fruit stay on the default crop year.

## How this was done

- Literature and data only, read from open copies by web fetch. In the second pass, twelve research threads ran in parallel, each saving notes as it read; three follow-up threads filled gaps. A separate reader re-checked fifteen load-bearing claims against their sources without being told this note's conclusions ([Verification](#verification-in-the-second-pass)).
- Closed papers were looked for as lawful open copies (repositories, theses, preprints, publisher open access) with the project's PDF finder, which checks each file against Crossref metadata. Papers that stayed closed are listed in [Papers still closed](#papers-still-closed).
- "Read" in the tables: **full** (full text), **thesis** (full text of a thesis chapter that reproduces the paper), **abstract**, **report** (grey literature read in full or in the pages named), **data** (a statistical table read and summed), **first pass** (read for the earlier note, not re-read), **snippet** (search result only; used only as a pointer).
- Each DOI was checked on 8 Dec 2026 against Crossref (DataCite where marked), and the title and first author match (two Crossref records swap given and family names; noted). See [References](#references).
- Numbers are paraphrased with their table or section. No text from no-derivatives papers is quoted.

### How windows map onto the pipeline

The `onset` stage ([decision 0011](../decisions/0011-season-starts.md), `cc4a_hazards.onset`) gives each cell one or two rainy seasons, and for each year an onset and a cessation per season. A season that starts between 31 May and 27 October is the **second season (S2)**; the other is the **first (S1)**. In bimodal East Africa S1 is the long rains (about March) and S2 the short rains (about October). In Ghana S1 is the major rains (about April) and S2 the minor rains (about September).

Windows below are written in these terms:

| Term | Meaning |
|---|---|
| onset S1 + *n* d | from that year's S1 onset to *n* days later |
| dry season | cessation of the last season of one year to onset of the first season of the next |
| crop year | 12 months from the onset that starts the crop's cycle |
| main season | the season whose onset ends the longest dry spell (used for arabica; see below) |
| fixed months | fallback where no onset is found, or where the crop does not follow the rains |

Onset is a rainfall date. Coffee flowers open about 7–10 days after the first effective shower (10 mm or more) that ends the dry spell (Burundi Ministry of Agriculture 2017; Unigarro et al. 2025). That gap is small against windows of 200 days or more.

**Two cautions from the second pass.** In southern Africa the single onset falls in October–November, across the 27 October line, so an early onset may be labelled S2 although it is the only season. In Rwanda, Burundi and Kivu the season that matters most for coffee is S2. Where a window depends on which season triggers flowering, it should be defined by the dry spell it ends, not by the S1/S2 label.

## Coffee: arabica

### Phenology

- **A dry spell, then flowering.** A dry spell of one to four months, then the first good rain, releases the flower buds (DaMatta and Ramalho 2006; Kenya Coffee Platform 2020, section 3.2). Arabica flowers on the previous season's wood (DaMatta et al. 2007).
- **Flowering to ripe cherry** averages 220–243 days, with a range of 180–330 days; cool, high sites ripen two to three months later than warm, low ones (Unigarro et al. 2025, section 3.1). The field test below found flowering + 8–10 months fits northern and southern Tanzania, south-western Uganda and Mt Elgon better than 7–9 months.
- **Stages after flowering** (DaMatta et al. 2007): pinhead to about week 6–10; rapid swelling about weeks 6–17; bean filling about weeks 17–28; ripening about weeks 24–34. **Rapid swelling is the stage most sensitive to drought.** The Kenyan manual dates rapid expansion at 7–17 weeks after flowering (Kenya Coffee Platform 2020).

### Zone calendars

| Zone | Main flowering (trigger) | Main harvest | Second crop | Source (strength) |
|---|---|---|---|---|
| Kenya: Central (Nyeri, Kirinyaga, Murang'a, Kiambu) and Upper Embu | Feb–Apr, long-rains onset (S1) | Oct–Dec | Oct–Nov flowering on the short rains; early crop matures by April, picked from about May | Kenya Coffee Platform 2020, p. 44; Wormer and Gituanja 1970 (abstract); FAO MAFAP 2013, pp. 5–6; USDA GAIN KE2024-0003 |
| Kenya: Meru, Machakos, Taita, Oloitoktok | Oct–Nov, short-rains onset (S2) | about May–Jul | not stated | Kenya Coffee Platform 2020, p. 44 |
| Kenya: west of the Rift | Feb–Mar (grouped with Central) | about Oct–Dec | not stated | Kenya Coffee Platform 2020 (one line) |
| Uganda: Mt Elgon (Bugisu, Sebei) | implied Feb–Mar (S1) | Nov–Jan | fly crop May–Jul | ICO 2019, Table 2 (from UCDA) |
| Uganda: West Nile | implied Feb–Mar (S1) | Oct–Jan | fly crop Apr–Jun | ICO 2019, Table 2 |
| Uganda: western (Rwenzori, south-west) | implied Aug–Sep (S2) | Apr–Jun | fly crop Oct–Jan | ICO 2019, Table 2 |
| Rwanda | September, first rains after the Jun–Aug dry season (S2); one crop a year | late Feb (Lake Kivu) or March to July; north to August | none | NAEB web page |
| Burundi | Aug–Oct, full bloom Sep–Oct (S2); one crop | March (Mumirwa) or April (high plateau), for about three months | none | Burundi Ministry of Agriculture 2017, sections I.4 and VIII.2 |
| Tanzania: north (Kilimanjaro, Arusha) | main Oct–Dec on the short rains (S2); on estates nearly all blocks flushed on one day in late October | Jun–Nov, peak Aug–Sep | spread flowering, not quantified | Craparo 2017, ch. 2–4; Wagner et al. 2021 |
| Tanzania: Southern Highlands, Kagera | not found; Kagera is mainly robusta | Tanzania Coffee Board seasons: South Jul–Dec; West May–Oct | — | Tanzania Coffee Board web pages |
| Ethiopia | Feb–Mar (belg rains, S1) nationally; no zone phenology found | Oct–Jan from trade calendars only | not documented | Richardson et al. 2023, Fig. 1b; Kath et al. 2022, Supplementary Information |
| Malawi north (Misuku, Phoka, Viphya) | first Oct–Nov rains after the Jun–Oct dry season (S1, inferred) | smallholders Jun–Oct | none reported | Chirwa et al. 2008 |
| Zambia north (Kasama, Mbala, Nakonde) | first Oct–Nov rains; estates irrigated | May–Sep (trade source) | none reported | FAO 1987; trade calendar |
| Zimbabwe, Chipinge | end of the May–Sep dry season; most farms irrigated | May–Sep, picking Jun–Jul | irrigated coffee may flower several times | trade and magazine sources; Masarirambi et al. 2009 not read |
| Cameroon West and North-West | first rains of 10 mm or more, about 1 March (S1) | Oct–Dec/Jan; arabica marketing year opens 1 Oct | generally one flowering | ICO 2017; IRD Babadjou study (snippet only) |
| DR Congo, South Kivu | September onset after the Jun–Aug dry season (S2) | Mar–Jul | fly crop Sep–Jan | trade sources only |
| DR Congo, North Kivu and Ituri | no clear dry season | not found | likely several flowerings | — |
| Madagascar highlands | Oct–Nov onset (S1, inferred) | not found | — | robusta is about 95 % of national output (UNCTAD 2016 slides) |

- **Kenya east of the Rift is two zones, not one.** The Kenyan coffee manual gives two fertiliser calendars: "late main crop" areas (Central, Upper Embu, west of the Rift) flower on the long rains; "early main crop" areas (Meru, Machakos, Taita, Oloitoktok) flower on the short rains. Trees east of the Rift can switch between the two rhythms with pruning, tree condition and weather (Wormer and Gituanja 1970, abstract).
- **Kath et al. (2022) country calendars disagree with the field data** for Tanzania (flowering Mar–Apr there, against late October on the Kilimanjaro estates) and treat Kenya as one season. They are generic and should not be used for zones.

### Testing a rule that needs no zone map

**Rule tested:** the main flowering follows the onset that ends the longest dry spell of the climatological year, where a dry month has less than 50 mm. Main harvest = that onset + 7–9 months. Normals were mostly World Meteorological Organization station normals from national services, 26 East African and 13 other zone-stations.

| Result | East Africa (26) | Elsewhere (13) |
|---|---|---|
| Match | 12 (4 of them Ethiopian, checked only against trade calendars) | 5: northern Malawi, northern Zambia, Chipinge, Cameroon West and North-West, South Kivu |
| Partial (right season, harvest one month off) | 6 (all fixed by an 8–10 month lag at cool sites) | — |
| Fail | 3: central Kenya (Nyeri), Upper Embu, Rwenzori | — |
| Undefined (no month under 50 mm) | 4: Kisii, Kericho, Kakamega, lowland Elgon | 3: Ituri, Madagascar east coast, North Kivu (one dry month) |
| Not testable | Kagera | Malawi south, Madagascar highlands, Guinea (no calendar) |

**Where it fails, and why.**

1. **Central Kenya and Upper Embu.** The longest dry spell is the cool, cloudy June–September season, but the main crop comes from the February–March flowering after the shorter, hot January–February dry spell. The long rains are the larger season there (March–May about 420–440 mm against October–December about 320 mm at Nyeri and Embu).
2. **No dry month.** At Kisii, Kericho and Kakamega every month has more than 70 mm. Taking the driest three months instead (December–February) gives the right answer in all four cases.
3. **Ties.** At Kasese two dry spells are equal; the station sits on the valley floor below the coffee.
4. **Equatorial sites with no dry season** (Ituri, North Kivu, Madagascar's east coast) flower several times a year; no single main window exists.
5. **Irrigated estates** (Zimbabwe, Zambia, southern Malawi) are flowered by irrigation at the end of the same dry spell, two to six weeks before the rain onset.

**Candidate improved rule (Pending expert review; needs a per-pixel test on CHIRPS).**

- A dry month is one under 50 mm or under 40 % of the site's mean monthly rain; if no run of dry months exists, use the driest three-month window; if that is not at least two months drier than the rest, class the site as having no main flowering and weight both onsets equally.
- **Default:** the main season is the one whose onset ends the longest dry spell.
- **Exception:** if the other dry spell is also at least two months long and the rainy season after it is at least 1.3 times larger (three-month totals), that larger season carries the main crop and the default season carries the early crop. This fixes Nyeri (ratio 1.38) and Embu (1.32, marginal) and leaves the other zones unchanged.
- **Known failure:** the Kilimanjaro airport normals (long rains twice the short rains) would wrongly select the long rains. Coffee-belt normals were not found. A zone override for northern Tanzania may be needed until a gridded test settles it.
- **Main harvest** = trigger + 220–243 days below about 1600 m; + 8–10 months at cool high sites.

### Harvest shares

- **Kenya, national:** in the one clean year of monthly Nairobi Coffee Exchange sales (2021/22), January–June sales (the main crop, which reaches auction about three months after picking) were 56 %, or 63 % if December is counted as main crop (USDA GAIN KE2024-0003, Graph 1, read from the chart). The only printed farm split is one Kiambu estate, 60 % main and 40 % fly (reported from the Kenya Coffee Year Book 2024/25 by Tabares Franco et al. 2026; the year book was not read). **Placeholder: main 60 % (range 55–63), early 40 %.** Exchange sales in 2022/23–2023/24 cannot be used: the exchange closed for part of 2023.
- **Uganda arabica:** months of main and fly crops by region (table above); no shares.
- **Rwanda, Burundi:** one crop a year; no weighting needed.

### Evidence

| Study | Country | Sample, years, method | Windows tested; best | Variable | Threshold | Fit | Read |
|---|---|---|---|---|---|---|---|
| Craparo et al. 2015 | Tanzania, northern highlands | National yield 1962–2013; 3 stations; correlation, all-subsets regression | Crop year Oct–Sep; flowering Oct–Feb; fruit growth and ripening Mar–Sep; pre-harvest Jun–Sep; rain totals with 2-year lags. **Best: crop-year mean Tmin** | Tmin; rain days | No hard threshold; a logistic fit has its inflection near 16.2 °C (Fig. 2.5) | −137 ± 17 kg/ha per °C; R² 0.57. Rain days in Oct–Feb were not significant alone; as a second predictor −1.6 kg/ha per day with no gain in R² | Thesis (ch. 2) |
| Craparo 2017, ch. 3 | Tanzania, Ngorongoro, 3 estates | 3 harvests 2013–15; canopy loggers | Same windows; strongest: fruit growth and ripening Tmean (r −0.55) | Canopy T, VPD, rain | Best yields at mean night T 13.5–16.5 °C and mean T 16.5–18.5 °C | Rain at flowering r +0.42 | Full (thesis) |
| Craparo et al. 2021 | Tanzania, same estates | 3 seasons of picking records | Mean night T, 1 Oct to harvest start | Night T | — | Harvest 15 days earlier per °C; harvest starts about late June | Thesis (ch. 4) |
| Kath et al. 2022 | Global, FAO yields | Threshold regression; this year's and last year's season weighted equally | Flowering and fruit growth season per country (Supplementary Information: Ethiopia Feb–Mar and Apr–Nov; Kenya Apr–May and May–Oct; Tanzania Mar–Apr and May–Nov) | Mean VPD and mean Tmax over flower and fruit development | 0.82 kPa; Tmax 29.2 °C | Yield falls fast above them | Preprint (full) and Supplementary Information |
| Richardson et al. 2023 | Top 12 producers incl. Ethiopia | 1980–2020; hazard counts (no yield model) | Flowering and growing season per country | VPD, Tmax, T, rain (season means) | Table 1: VPD > 0.82 kPa; Tmax > 29.5 °C; mean T outside 18–22 °C; annual rain outside 1400–2000 mm | Hazards rose everywhere | Full |
| Bunn et al. 2015 | Global suitability | Machine-learning suitability | — | Bioclimatic variables | Arabica limited most by warmest-quarter mean T and warmest-month Tmax; no numeric threshold | — | Full |
| Wagner et al. 2021 | Tanzania, Kilimanjaro | Station rain 2001–19; focus groups | Season timing | Rain | — | Main flowering Oct–Dec; harvest peak Aug–Sep | Full |

### Thresholds

- **Mean temperature:** optimum 18–21 °C (DaMatta and Ramalho 2006). Tanzanian field data put the yield optimum lower, at a canopy mean of 16.5–18.5 °C (Craparo 2017).
- **Minimum temperature:** yield falls as crop-year mean Tmin rises, with the steepest fall near 16.2 °C (Craparo et al. 2015). Use it as a continuous index, not a cut-off.
- **Heat at flowering:** flowers may abort above about 30 °C, especially after a long dry season (DaMatta and Ramalho 2006, citing older Brazilian work). No African field threshold was found.
- **Season heat:** growing-season mean Tmax > 29.5 °C and mean VPD > 0.82 kPa (Richardson et al. 2023, Table 1). The underlying study gives 29.2 °C and 0.82 kPa as means over flower and fruit development (Kath et al. 2022, preprint p. 6); the 0.3 °C difference is immaterial against grid error. These are season means, not counts of hot days. VPD needs a humidity source ([Humidity and water balance](#humidity-and-water-balance-options)).

### Recommended windows (Pending expert review)

| | Window | Pipeline mapping | Index | Confidence |
|---|---|---|---|---|
| **Drought** | Flowering to end of bean filling, about 200 days; most weight on days 40–120 (rapid swelling) | Main-season onset + 200 d (main season by the rule above, or the zone table where the rule fails). Where both flowerings count (central Kenya; Uganda Elgon, West Nile and western), the second window is the other season's onset + 200 d | Rain or water balance deficit | Medium for stage lengths; medium–low for the zone rule |
| **Heat, chronic** | Fruit growth to harvest, plus crop-year Tmin | Main-season onset + 240 d (+ 270 d above about 1600 m); crop year from that onset | Mean Tmax > 29.5 °C; mean VPD > 0.82 kPa once a humidity source exists; crop-year mean Tmin as a continuous index | Medium |
| **Heat, acute** | About 30 days after flowering | Same onset + 30 d | Days Tmax > 30 °C | Low; rarely reached in the highlands |
| **Dry-spell break (sensitivity only)** | 2–3 months before the triggering onset | Cessation of the previous season to the triggering onset | Rain days | Low; not significant alone in the one test |

- **Weights where both flowerings count:** Kenya main 0.6, early 0.4 (placeholder from auction sales). Uganda arabica: no shares; 0.6 and 0.4 on main and fly as a placeholder.
- **Irrigated estates** (Zimbabwe, Zambia and southern Malawi estates): drought not applicable; heat scored.
- **No main flowering** (no dry season: Ituri, North Kivu): crop year with both onsets weighted equally.
- Fixed-month fallback: northern Tanzania Oct–Feb and Mar–Sep (Craparo et al. 2015); Ethiopia Feb–Mar and Apr–Nov (Richardson et al. 2023); central Kenya Mar/Apr to Oct–Dec and Oct to May (FAO MAFAP 2013); Rwanda and Burundi Sep to Mar–Jul.

### Gaps

- No open primary flowering dates for Ethiopia by zone, Tanzania's Southern Highlands, Malawi, Zambia or Kivu.
- No national harvest split for Kenya beyond one year of auction sales; none for Uganda arabica.
- Coffee-belt rainfall normals for Kilimanjaro, Mt Elgon and Rwenzori.
- No African field threshold for heat at flowering.

## Coffee: robusta

### Phenology

- Robusta flowers on the current season's growth. Flowering to ripe cherry takes about 36–55 weeks (DaMatta et al. 2007), longer than arabica.
- **Uganda has two cycles a year** (Richardson et al. 2023, Fig. 1b): flowering Dec–Apr then growth May–Oct; and flowering Jul–Nov then growth Dec–May. A Ugandan thesis gives flowering after the dry spells of Dec–Jan and Jun–Jul (Lwiza 2020, ch. 2).
- **Which cycle gives the main crop depends on the side of the equator** (ICO 2019, Table 2; UCDA monthly reports):
  - north of the equator (Central, Eastern): main crop Nov–Feb, from the flowering after the Dec–Feb dry season (S1); fly crop May–Aug;
  - south of the equator (Greater Masaka, south-west): main crop about Apr/May–Aug, from the flowering after the Jun–Aug dry season (S2); fly crop Oct–Dec.
- No calendar was found for Côte d'Ivoire, Cameroon or DR Congo. Madagascar's east-coast robusta flowers about four times a year (UNCTAD 2016 slides).

### Harvest shares

UCDA monthly export tables give five coffee years of robusta exports, 2020/21–2024/25; the monthly figures sum exactly to the annual totals.

| Coffee year | May–Sep share (southern main crop) | Oct–Apr share |
|---|---|---|
| 2020/21 | 48.8 % | 51.2 % |
| 2021/22 | 46.1 % | 53.9 % |
| 2022/23 | 51.5 % | 48.5 % |
| 2023/24 | 56.8 % | 43.2 % |
| 2024/25 | 55.5 % | 44.5 % |

- Exports peak in June–August every year and are lowest in March–April. Exports lag harvest by one to two months and stocks smooth them, so the true contrast is larger. The lowest southern share (2021/22) was a drought year in Greater Masaka and the south-west.
- These are national export shares, not regional production shares.

### Evidence

| Study | Country | Sample, years, method | Windows tested; best | Variable | Threshold | Fit | Read |
|---|---|---|---|---|---|---|---|
| Lwiza 2020, ch. 2 (thesis preceding Lwiza and Barkley 2025) | Uganda | Household panel with station weather (11 stations); temperature bins | Season temperature exposure | Daily T bins | 23–28 °C beneficial; harm from time above 28 °C | — | Thesis |
| Lwiza and Barkley 2025 | Uganda | Plot-level national panel | Not seen | Daily T | Optimum about 23–27 °C; decline above 28 °C | Not seen | Abstract |
| Richardson et al. 2023 | Uganda, 2 cycles | as for arabica | Flowering and growing per cycle | Tmin, T, rain (season means) | Growing-season mean T > 28 °C; growing-season Tmin > 18.6 °C; flowering Tmin < 15.8 °C | Hazard counts | Full |
| Kath et al. 2020 | South-east Asia (analogue), 798 farms | 10 years of farm yields | Annual temperature | Tmean | Yield peaks below about 20.5 °C annual mean | About −14 % per °C above it | Abstract |
| Venancio et al. 2020 | Brazil, Espírito Santo (analogue) | 9 municipalities, 6 seasons | Annual and sub-season rain | T, rain | 2015/16 at 26–26.6 °C annual mean: −37 % (with drought) | Heat and drought confounded | Full |
| Martins et al. 2016 | Chamber | Day/night regimes | — | Air T | Leaves tolerate 37/30 °C; damaged at 42/34 °C | — | Full |

### Thresholds

- The only African field estimates (Lwiza 2020; Lwiza and Barkley 2025) put the optimum at 23–28 °C, consistent with the 24–30 °C upper agronomic range in the reviews (DaMatta and Ramalho 2006). **The Asian optimum (about 20.5 °C, Kath et al. 2020) does not transfer:** robusta yields well at 23–26 °C in Brazil and Uganda, and the Asian sample is dominated by Vietnam's Central Highlands.
- Richardson et al. (2023) Tmin > 18.6 °C has no independent support found in this pass. It is kept as a sensitivity only.
- No study gives a number for heat at flowering, the stage most likely to be sensitive.

### Recommended windows (Pending expert review)

| | Window | Pipeline mapping | Index | Confidence |
|---|---|---|---|---|
| **Drought** | Each cycle, flowering to harvest, about 240 days | Onset S1 + 240 d and onset S2 + 240 d | Rain or water balance deficit | Low–medium |
| **Heat** | Growing season of each cycle | Same windows | Mean T > 28 °C; sensitivity: Tmin > 18.6 °C; cold flag Tmin < 15.8 °C at flowering | Low–medium |

- **Weights:** equal (0.5 and 0.5) nationally for Uganda, which the export shares support (46–57 % in the southern-main window). Regionally the main cycle is S1 north of the equator and S2 south of it; a 0.6/0.4 main/fly weight by side of the equator is a placeholder until regional shares are found.
- West and Central Africa: one window from S1 onset with the same length, flagged `perennial_default`, until calendars are found.

### Gaps

- Lwiza and Barkley (2025) itself is closed; its temperature metric and season are unseen.
- No regional production shares for the two Ugandan cycles.
- No calendar or yield–weather study for West or Central African robusta.

## Cocoa

### Phenology

- **Main crop** about October–March; **mid (light) crop** April–September in Côte d'Ivoire, Ghana and Nigeria. Cameroon's season runs August–July: main August–March, mid April–July (ICCO 2023 country annexes; USDA GAIN 2025).
- **Main crop shares:**

  | Country | Main | Mid | Source (read) |
  |---|---|---|---|
  | Côte d'Ivoire | about 72–75 % | 25–28 %; 2024/25 mid crop 500 kt of 1.75 Mt; ten-year mid-crop mean 550 kt | USDA GAIN IV2025-0015 (report) |
  | Ghana | 70–80 % of production | 20–30 % | USDA GAIN GH2025-0008 (report); Albright et al. 2026 (full) |
  | Nigeria | 70–75 % | 25–30 %; light crop later (Jun–Sep) in the South-South | ICCO 2023, Nigeria annex (report) |
  | Cameroon, Togo, Liberia | months only | — | ICCO 2023; Daymond et al. 2022, Table 10 |
  | Madagascar (Sambirano) | Jun–Jul and a larger Oct–Nov peak | — | UNCTAD 2016 slides |

  Ghana's purchase records put the light crop near 10 % because the official main-crop buying season has been extended to May; production shares should be used, not purchases.
- **Flowering and pod set** peak in the major rains, April–June in Ghana. Pods take five to six months to ripen and feed the main crop. Weather at fruit set mattered most for pod numbers in Ghana (Montero-Sánchez et al. 2025).
- **Cherelle wilt:** about 70 % of young pods wilt (Montero-Sánchez et al. 2025).
- **Harmattan:** dry north-easterly wind from November to mid-March; January–February is critical in Ghana (USDA GAIN 2025).

### Evidence

| Study | Country | Sample, years, method | Windows tested; best | Variable | Threshold | Fit | Read |
|---|---|---|---|---|---|---|---|
| Albright et al. 2026 | Ghana, 66 districts; also Ecuador, Sulawesi | District production 2000/01–2022/23; lasso, elastic net, random forest over all 2-month windows of a Mar–Feb crop year; leave-one-year-out | **Best: Apr–Jun heavy rain and Nov–Feb mean rain, both in the current crop year.** No previous-year term reported (supplementary Table S3 not read). Heat windows added nothing | 95th percentile of daily rain; mean daily rain; days Tmax > 32 °C | No mm threshold | R² 0.68 (0.57 cross-validated). Dry-season term held with TAMSAT, CHIRPS and PERSIANN and was significant in 76 % of districts north of 6° N against 33 % south. **Heavy-rain term significant only with TAMSAT** (not CHIRPS or PERSIANN) | Full |
| Montero-Sánchez et al. 2025 | Ghana, 96 farms | Pod counts every 6 weeks, 2012–14; mixed models with lagged monthly climate | Lags 1–5 months; weather at **fruit set** mattered most | Monthly T, rain | — | Higher T and higher rain both cut pod numbers | Full |
| Zuidema et al. 2005 | Sites in 8 countries | Process model (SUCROS-Cocoa); valid for mean day T 10–40 °C | Rain in the 2 driest months vs annual rain | Rain, radiation | On poor soils, under 50 mm in the 2 driest months gives under 60 % of potential yield (Fig. 8) | Rain in the 2 driest months R² 0.58 of simulated yield against 0.34 for annual rain; 0.71 with radiation (Table 3) | Full |
| Schroth et al. 2016 | West Africa | Suitability modelling | — | Dry-season Tmax, dry-season water | Dry-season Tmax 35–36 °C at the belt's northern edge; FAO upper limit 38 °C; at most about 4 months under 100 mm in the belt (Table 1) | Dry-season Tmax projected to limit cocoa as much as or more than dry-season water | Full |
| Wibaux et al. 2024 | Côte d'Ivoire, mixed genotypes | Tree-level pod counts | Seasonal rain (575–843 mm) | Rain | — | Flowering and young pods Jan–Jun, peak in the Apr–Jun rains; seasonal rain not significant; only 19 % of trees strongly alternate; tree-internal factors dominate (temperature and radiation not tested) | Full |
| Asante et al. 2021 | Ghana, on-farm | 4 seasons; model selection | Dry season Dec–Feb of current and previous year | Radiation, dry-season conditions | — | Best by fit | First pass |
| Yoroba et al. 2019 | Côte d'Ivoire, 6 areas | Station data vs production 1989–2006 | Apr–Jul rain and Aug–Sep rain mattered | Seasonal rain, T | T 25–29 °C judged fine | Large non-climate share | Abstract |
| Wilson et al. 2019 | Ghana, 96 farms | Delayed-differential model | Rain acts through flowering with a delay | Rain | — | Reproduced the seasonal pattern | Abstract |
| Mateus-Rodríguez et al. 2023 | Growth cabinet | Juvenile plants, 88 days | — | Day/night air T at fixed VPD | No fall in photosynthesis up to 36/27 °C | — | Full |
| Coulibaly and McNamara 2026 | Côte d'Ivoire | Farm survey 2022–23 and SPI | In-season moisture in the drought year | SPI | — | Deficits cost more than surpluses gain | Abstract |

### Thresholds

- **Dry months:** monthly rain below 100 mm; more than three such months is damaging (Lahive et al. 2019; Black et al. 2021, first pass).
- **Heat:** a Tmax of 32 °C is the ordinary Ghana dry-season maximum: Reading's "normal Ghana January" greenhouse regime ran 19–32 °C (Lahive et al. 2019). Photosynthesis held to 36/27 °C at low VPD (Mateus-Rodríguez et al. 2023), the cocoa model as described by Asante et al. (2022) has photosynthesis falling above about 34 °C, and chamber studies show damage at 40 °C. Dry-season Tmax already reaches 35–36 °C at the belt's northern edge, with 38 °C as the FAO limit (Schroth et al. 2016). Days above 32 °C added no skill in Ghana in any season (Albright et al. 2026). **32 °C does not stand as a heat hazard.**
- **Annual rain:** 1000–3000 mm (ICCO).
- **Harmattan dry air:** photosynthesis falls above a leaf VPD of about 1.8 kPa (Lahive et al. 2019); no field threshold.

### Recommended windows (Pending expert review)

| | Window | Pipeline mapping | Index | Confidence |
|---|---|---|---|---|
| **Drought** | Main dry season, about Nov–Feb in Ghana, in the current crop year (Mar–Feb) | Cessation S2 to onset S1 of the next year; where only one season, cessation to next onset | Mean rain, dry days, or months < 100 mm | Medium–high for Ghana (strongest north of 6° N); medium for the rest of the belt |
| **Heat** | Not scored | — | Sensitivity only: days Tmax > 35 °C in the same dry season | Low |

- One drought window serves both crops: the dry season precedes the major-rains flowering that feeds the main crop. No weighting is needed.
- **Heavy rain (withdrawn from the defaults):** the April–June heavy-rain signal was the strongest single term in southern Ghana but held only with TAMSAT rainfall. With CHIRPS, the project's rainfall, it was not significant. It stays an open question.
- Previous-year dry season: sensitivity run only.

### Gaps

- No district-level study with comparable windows for Côte d'Ivoire, Nigeria or Cameroon. Yoroba et al. (2019) point to wet-season rain in Côte d'Ivoire, unlike Ghana.
- No year-by-year main/mid crop series for any country.
- No controlled study of cocoa flowering or pod set above about 33 °C.

## Tea

### Phenology

- **Plucked all year, but output is seasonal.** Kenya, Tea Board of Kenya monthly statistics (data, 2022–23 mean shares of annual made tea):

  | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
  |---|---|---|---|---|---|---|---|---|---|---|---|
  | 9.3 | 6.7 | 7.0 | 8.2 | 9.8 | 8.2 | 7.1 | 7.3 | 7.8 | 9.4 | 9.1 | 9.9 |

  The February–March trough is the dry season and heat: in 2023 it fell to 5.7 % and 5.3 % and the Board reported moisture stress and bushes drying out; the dip carried into March after the long rains began. The July–August trough the Board puts down to cold weather. Peaks are December–January, May and October–November.
- **Uganda** export tonnes (Uganda Bureau of Statistics, 2021–23) show the same two troughs: a deep one in August–September (production in July–August, given the export lag) and a shallow one in January–April; peaks in May and October–December.
- **Malawi** (Reserve Bank of Malawi figures as reported in the press; snippet-level): about 70–80 % of the crop comes in January–June, with a deep July–November trough; late rains depress the last quarter.
- **Malawi and southern Tanzania have one rainy season (about December–April) and a cool dry season.** Growth in the cool months is held back by temperature and day length, not drought. About 19–20 % of Tanzania's tea area is irrigated. In irrigated tea the largest peak comes in September–October (Squire 1979; Matthews and Stephens 1998).
- **Base temperature differs:** about 12.5–13 °C in Malawi (Squire 1979; Tanton 1982a), but about 7.5 °C for clone S15/10 in western Kenya, where yield fell about 10 % per °C cooler (Squire et al. 1993, abstract).

### Evidence

| Study | Country | Sample, years, method | Windows tested; best | Variable | Threshold | Fit | Read |
|---|---|---|---|---|---|---|---|
| Rigden et al. 2020 | Kenya | National yields; satellite fluorescence (SIF); all runs of consecutive months | **Best window Jan–Apr** (dry season into the long-rains onset) | SIF, root-zone soil moisture, Tmax (rain not used as a predictor) | No Tmax threshold | Jan–Apr SIF r 0.93 against annual-mean SIF r 0.56; soil moisture × Tmax in Jan–Apr r 0.99 (soil moisture alone 0.92, Tmax alone 0.90). Nine years only | Full |
| Tea Board of Kenya 2022–23 | Kenya | Monthly national made tea | — | — | — | Feb–Mar trough deep in the dry 2023, mild in 2022 | Data |
| Cheserek 2013 | Kenya, 3 research stations | Monthly yields vs station weather, 13–30 years | Jul–Dec for temperature; all months for rain | Mean T, Tmin, rain | Unsuitable if annual rain < 1100 mm or mean T < 13 or > 23.5 °C | Jul–Dec: +319 kg/ha per month per °C (R² 0.93, Kericho). Monthly rain R² ≤ 0.16 | First pass (slides; not re-reached in the second pass) |
| Mittal et al. 2021 | Kenya and Malawi estates | Station data 1961–2016 and projections; metrics set with industry | Seasons: Malawi Dec–Apr and May–Nov; Kenya Oct–Mar and Apr–Sep | Heatwaves, cold nights | Heatwave ≥ 5 days Tmax > 35 °C (Malawi) or > 27 °C (Kenya); cold night Tmin < 12.5 °C (Malawi) or < 6 °C (Kenya). Thresholds set by growers, not tested against yield | Not a yield model | Full |
| Stephens and Carr 1991a, b | Southern Tanzania, irrigation trial | Line-source irrigation at 1840 m | End of a dry season of up to 6 months (potential deficit 600–700 mm) | Soil water deficit | Water use falls past 60 mm deficit; 330–350 mm extractable water | About 2.9 kg/ha made tea lost per mm of potential deficit (well fertilised); 1.4 kg/ha (low N); yield response factor 1.3 | Abstract |
| Burgess and Carr 1996 | Southern Tanzania, 6 clones | 13–16 week droughts | Dry season and whole year | Maximum soil water deficit | Critical deficit 40–50 mm for dry-season yield, 70–90 mm for annual yield (pp. 9–10) | Warm wet season gives about 65–70 % of yield (Table 2); clones differ | Full (preprint) |
| Squire 1979 | Malawi | Weekly shoot extension | Weekly | Mean T, saturation deficit | Base 12.5–13 °C while deficit ≤ 2.0 kPa | Seasonality from temperature and humidity | Abstract |
| Tanton 1982a, b | Malawi | Field and growth room | — | Air T, VPD | Shoots stop below about 12.5 °C (base 12.8 °C); growth severely depressed above 2.3 kPa daily maximum VPD | — | Abstract |
| De Costa et al. 2007 | Review | — | — | Air T | Shoot growth reduced above about 30 °C; ceiling 35–40 °C; photosynthesis falls above 35–37 °C | — | Full |
| Ndagijimana and Hafashimana 2024 | Rwanda, 4 factories | Monthly production 2017–20 (192 observations); panel regression | No windows compared | Monthly rain | — | Rain elasticity 0.215 (Tables 8–9); lowest output Jun–Aug, highest Mar–May | Full |

### Thresholds

- **Dry air:** daily maximum VPD above about 2.0–2.3 kPa depresses shoot growth (Squire 1979; Tanton 1982b). This is the best-supported African tea threshold. It needs daily maximum VPD, which CHIRTS-ERA5 alone cannot give.
- **Soil water deficit:** water use falls past 60 mm; about 2.9 kg/ha lost per mm in southern Tanzania (Stephens and Carr 1991a, b). Critical deficits of 40–50 mm for dry-season yield and 70–90 mm for annual yield (Burgess and Carr 1996). No Kenyan figure in mm was found.
- **Heat, Kenya:** the 27 °C heatwave threshold does not stand. It was set by growers, not tested against yield; 27 °C is inside the range where shoots grow fastest; Kenyan highland yields rise with warmth (Squire et al. 1993; Cheserek 2013); and CHIRTS-ERA5 reads Tmax about 2.9 °C warm over Kenya, so the threshold would fire on many days near 24 °C on the ground. Hot spells there come with drought, which the drought window already scores.
- **Heat, Malawi:** ≥ 5 days above 35 °C fits the physiology (shoot growth ceiling 35–40 °C; De Costa et al. 2007), but it too was set by growers.

### Recommended windows (Pending expert review)

| | Window | Pipeline mapping | Index | Confidence |
|---|---|---|---|---|
| **Drought, bimodal (Kenya; by analogy Rwanda, Burundi, Uganda)** | Main dry season into the start of the long rains, about Jan–Apr in Kenya | Cessation S2 to onset S1 + 30 d | Soil water deficit (or dry days) and VPD, not rain totals | Medium–high for Kenya; low elsewhere |
| **Drought, unimodal (Malawi, southern Tanzania)** | Late dry season and early rains, after the cool season | From the date mean T returns above about 13 °C (about Aug–Sep) to onset S1 + 30 d | Soil water deficit | Low–medium; flag irrigation |
| **Heat, Kenya and other highland tea** | Not scored | — | — | — |
| **Heat, Malawi and other low-altitude tea** | Whole year | Calendar year | Flag: heatwaves ≥ 5 days Tmax > 35 °C (labelled "grower threshold, not yield-tested") | Low |
| **Dry air (once a humidity source exists)** | Whole year at daily steps | Calendar year | Days with maximum VPD > 2.3 kPa | Medium for the threshold; not computable yet |
| **Cold (separate index)** | Whole year | — | Cold nights (Tmin < 12.5 °C Malawi, < 6 °C Kenya); frost flag in the Kenyan highlands | Low–medium |

- The mid-year dip in Kenya and Uganda is cold and cloud and is not scored as drought.
- Malawi's 13 °C start does not transfer to Kenya, where the main clone's base temperature is about 7.5 °C.

### Gaps

- No Kenyan soil water deficit threshold in mm; no African tea heat experiment.
- Monthly production for Burundi and Tanzania not found; Rwanda's four-factory series (2017–20) is lowest in June–August.
- The southern Tanzania numbers rest on abstracts; Carr (2010) part 2 not read.

## Banana and plantain

### Phenology

- **East African highland banana (Uganda).** Sucker emergence to flowering took roughly 400–500 days and to harvest about 500–650 days; bunch filling needed about 930 degree-days above 14 °C. Successive harvests on a mat came 257–292 days apart (Taulya 2015, chapters 2 and 4).
- **Bunches are harvested in every month.** Under bimodal rain, plants flowering September–November (south-west) or May–August (central) were most likely to have had a dry six months before flowering (van Asten et al. 2011).
- **Plantain, West Africa.** Planted at the onset of rains; 8–12 months to first harvest. Plants lose water in April–May after a five-month dry season. Output peaks December–January and is scarce May–August (Cauthen et al. 2013).

### Evidence

| Study | Country | Sample, years, method | Windows tested; best | Variable | Threshold | Fit | Read |
|---|---|---|---|---|---|---|---|
| van Asten et al. 2011 | Uganda, 3 sites | 3 trials 1997–2009, per-plant bunch records; boundary lines | Rain 6, 9, 12, 15 months before harvest; 3, 6, 9 months before flowering. **12 months before harvest tracked bunch weight best**; 6 months before flowering affected finger number only | Rain | Very dry < 693 mm in 12 months; dry 693–905 mm; normal 905–1365 mm | Each 100 mm less cut maximum bunch weight by 1.5–3.1 kg (8–10 %) over 500–1750 mm | Thesis (ch. 2) |
| Taulya 2015, ch. 3 | Uganda | Fertiliser trials | Rain in the first year after sucker emergence | Rain | Dry if < 1100 mm | Dry halved bunch weight without potassium | Full (thesis) |
| Varma and Bebber 2019 | Global incl. Africa | FAO yields | Calendar year only | Mean annual T, annual rain | Optimum mean annual T 26.7 °C globally; 30.4 °C for Africa, at the edge of the data | — | Full (author manuscript) |
| Turner and Lahav 1983 | Growth chamber | Young Cavendish | — | Day/night T | Heat injury at 37/30 °C | Unit leaf rate −70 % against the best regime | Abstract |

### Thresholds

- **Base temperature** 14 °C (Taulya 2015).
- **Heat:** the Africa optimum (30.4 °C) is a fit to mean annual temperature at the warm edge of the data. It means no warm-side decline was found in African yields, not a physiological limit, and it would almost never trigger in African banana zones. Highland banana zones are cold-limited. No temperature data were found for plantain (AAB). **Banana and plantain carry drought only.**
- Drought days in Uganda were only 0.5 °C warmer, so heat and drought can be scored apart (van Asten et al. 2011).

### Recommended windows (Pending expert review)

| | Window | Pipeline mapping | Index | Confidence |
|---|---|---|---|---|
| **Drought** | Trailing 12 months, summarised per year; optional lowest 6-month total as a pre-flowering index | Crop year from onset S1, or calendar year | Rain total or water balance; percentiles (20th, 10th) rather than site mm | Medium (one good multi-site East African study, and window lengths were compared) |
| **Heat** | Not scored | — | Exploratory only, lowland plantain: days Tmax ≥ 37 °C with Tmin ≥ 28 °C | — |

- For West African plantain the dry season is where losses occur, so the 12-month window must not be cut to the rainy season.

### Gaps

- No yield–weather study for West African plantain.
- No open primary source for an upper cardinal temperature for leaf emergence or bunch filling.

## Cassava

### Phenology

- **Planted at the onset of either season** in bimodal East Africa and coastal West Africa, and at the single onset (late November–December) in Zambia (Fermont 2009; Biratu et al. 2018).
- **Stages** (East Africa): roots form at 2–3 months; leaf area peaks about month 6; starch moves to roots mainly in months 6–10 (Fermont 2009, citing Alves 2002). Harvest from 6 to 30 months, often piece by piece.
- **Harvest timing affects yield.** In south-western Nigeria, roots harvested as the rains return after the dry season had the lowest yield and starch, because the plant draws on stored starch to regrow leaves (Enesi et al. 2022). This is not drought damage.

### Evidence

| Study | Country | Sample, years, method | Windows tested; best | Variable | Threshold | Fit | Read |
|---|---|---|---|---|---|---|---|
| Fermont et al. 2009 | Western Kenya, eastern Uganda | On-farm and station trials 2004–05; regression and boundary lines | Rain 0–3, 3–6, 6–9, 9–12, 12–15, 0–6 months after planting and whole cycle. **Boundary lines for rain 0–6 months and for rain days over the cycle; none for 0–3 months or total rain** | Rain, rain days | — (all trials had ≥ 1065 mm) | Rainfall yield gap 5.4 ± 5.5 t/ha | Thesis (ch. 4) |
| El-Sharkawy and Cadavid 2002 (as tabulated in El-Sharkawy 2007, Table 4) | Colombia (analogue) | Water withheld at 2–6, 4–8 and 6–12 months | Mean dry root yield changed −13 %, 0 % and −9 % (not significant; cultivars from −30 % to +46 %); shoot biomass −45 % after early stress | Water withheld | — | No stage consistently worst | Abstract; table in a full-text review |
| Phanthanong et al. 2025 | Thailand (analogue), 41 trials | Stepwise regression on ERA5-Land | Months 1, 2–3, 4–5, 6–10, 1–10 after planting. Rain in months 4–5 and 6–10 raised yield; temperature in months 4–10 lowered it | Rain, Tmean | — | Whole-season rain correlated less strongly than months 6–10 | Full |
| Enesi et al. 2022 | Nigeria, Oyo | Commercial fields 2017–20 | Planting and harvest date | — | — | Sep and Dec plantings best | Full |
| Santanoo et al. 2019 | Thailand, irrigated savanna | Seasonal photosynthesis | Hot vs cool season | Tmax, leaf T | Hot season mean Tmax 35 °C, leaf T 41–44 °C: photosynthesis equal to the cool season, no damage | — | Full |
| Okogbenin et al. 2013 | Review | — | Months 1–5 most damaging, up to 60 % | — | — | — | First pass |

### Thresholds

- **Temperature:** optimum 25–29 °C; tolerated about 16–38 °C (Santanoo et al. 2022, citing others). The 37 °C limit traces to Keating and Evenson (1979), a study of soil temperature and the sprouting of stem cuttings. It is an establishment threshold on soil temperature, not a season limit on air Tmax. In crop models photosynthesis runs at full rate up to a daily mean of 40 °C (DSSAT-MANIHOT; Moreno-Cadena et al. 2021); only LINTUL-Cassava cuts light-use efficiency above a 29 °C mean, without a documented source. In savanna Africa the hottest days fall in the dry season, so heat and drought overlap. **Cassava carries drought only.**
- **Drought timing:** the reviews say months 1–5; Fermont et al. (2009) found months 0–6 limiting in East Africa; the Thai trials point to later months (4–10); the Colombian stress trial found no stage consistently worst for root yield (El-Sharkawy 2007, Table 4). Leaf photosynthesis stays high at 30–40 °C leaf temperature (El-Sharkawy 2007).

### Recommended windows (Pending expert review)

| | Window | Pipeline mapping | Index | Confidence |
|---|---|---|---|---|
| **Drought** | About months 1–8 after planting | Onset S1 + 30 d to onset S1 + 240 d; also S2 where cassava is planted in the second season | Rain or water balance deficit | Low–medium |
| **Heat** | Not scored | — | Optional establishment flag: days Tmax ≥ 37 °C in onset + 30 d (soil-temperature proxy) | Low |

- Sensitivity runs: the first-pass window (onset + 150 d), and a later window (months 6–10, as in the Thai trials) for crops harvested after 12 months.
- When yields are used to check the hazard, harvest month must be controlled for (Enesi et al. 2022).

### Gaps

- No African study fits gridded weather windows to district yields.
- No African field study of cassava heat and yield.
- Planting months for southern Africa (Malawi, Mozambique) not sourced.

## Sugarcane

### Crush seasons and water

| Country or area | Crush | Water | Source (read) |
|---|---|---|---|
| South Africa, KwaZulu-Natal | late Apr/May to Dec (30–38 weeks); can end in October in drought | about 95 % rain-fed | USDA GAIN SF2025-0033; SF2024-0008 (report) |
| South Africa, Mpumalanga | Apr to Dec | irrigated | same |
| Eswatini | Apr to Nov/early Dec | mostly irrigated | USDA GAIN SZ2026-0001 (report) |
| Mozambique | May to Oct–Dec | irrigated, except over half of Marromeu (dryland, 18-month plant cane) | Locke 2003 (report) |
| Malawi | mid/late Apr to mid-Nov or early Dec | irrigated estates and grower schemes | Illovo Malawi 2018 (report) |
| Zambia | early Apr to late Nov (34 weeks) | irrigated estate and outgrowers | Zambia Sugar 2024 (report) |
| Zimbabwe lowveld | May to Dec (200–239 crushing days, 2016–20) | fully irrigated from dams | Hippo Valley Estates 2021 (report) |
| Tanzania, Kilombero | from mid-May to Dec–Mar | estate irrigated; rain-fed outgrowers supply 43–45 % of cane | company reports (report) |
| Kenya | year-round, with regulator closures | rain-fed, 93 % smallholder; 16–18-month cycle | USDA GAIN KE2026-0009 (report) |
| Ethiopia | from mid-November | all estates irrigated | Ethiopian Sugar Corporation 2019 (report); Dengia et al. 2023 |
| Sudan | about Nov/Dec to Apr/May (unverified) | fully irrigated | company page (report) |
| Côte d'Ivoire, Ferké | from about November | about 80 % of plots irrigated | Pignède et al. 2020 (report) |
| Senegal, Richard-Toll | Nov to May/Jun | irrigated | press (report) |
| Cameroon, Sosucam | Nov to May | **mostly rain-fed**: about 1000 ha irrigated of 22–25 thousand ha (2019) | press and company (report) |
| Mauritius | Jul to Dec (2024) | mostly rain-fed; current irrigated share not found | industry (report) |
| Uganda, Nigeria, Madagascar | not verified | — | — |

- Across sub-Saharan Africa about 42 % of cane area is irrigated (Hess et al. 2016, Table 1, from SPAM 2005). South Africa is mostly rain-fed, while Sudan, Eswatini and the Tanzanian estates are largely irrigated (Hess et al. 2016, Table 2).
- In the irrigated south-east the crush falls in the dry season, so the crush calendar is not itself a drought window. Drought reaches irrigated estates through reservoir storage a season later (Zimbabwe 2016/17, Zambia 2023/24; Eswatini and South Africa 2015–16).

### Evidence

| Study | Country | Sample, years, method | Windows tested; best | Variable | Threshold | Fit | Read |
|---|---|---|---|---|---|---|---|
| Mbhamali 2020; Mbhamali and Jury 2021 | South Africa, Eswatini lowlands | FAO yields 1970–2016, industry 1988–2010; correlation, regression | **Preceding Dec–May** strongest | Rain, air T, drought index | Lower yields below about 1000 mm a year | Rain r > +0.5, T r < −0.5 | Abstract |
| Sogoni 2020 | Kenya, Mumias | Company yields 1982–2012 | Seasonal vs annual rain | Rain | — | Seasonal rain R² 0.55 (cane), annual R² 0.61 (sugar) | Abstract |
| Pignède et al. 2021 | Côte d'Ivoire, irrigated estate | About 12 years | Annual vs Jan–Aug climate and vegetation index | Tmin, EVI | — | Annual Tmin selected (R² 0.38); whole-year EVI (0.41) beat the Jan–Aug window (0.38) | Full |
| Kohila and Gomathi 2018 | India (controlled) | Heat stress at two stages | — | Day/night T | 37/28 °C used as the no-stress control | At 45/32 °C for 15 days photosynthesis fell 53 % at the formative stage and 37 % at grand growth | Full |
| Dengia et al. 2023 | Ethiopia, irrigated estate | Yields 1954–2022 | No climate window | — | — | Decline put down to variety, soil, waterlogging | Full |

### Thresholds

- **Base temperature** 10 °C for emergence, tillering and leaves (Canegro; Singels et al. 2008).
- **Water stress:** expansion growth reacts to drought before photosynthesis, so tillering and stalk elongation are hit first (Singels et al. 2008).
- **Heat:** APSIM-Sugar has no penalty up to a 35 °C daily mean and Canegro has no heat function; photosynthesis is markedly inhibited only above about 40 °C (Ngomane 2005); the controlled study above used 37/28 °C as its no-stress control. The South African industry's 38 °C count is grey literature without a controlled basis. **Threshold raised to 40 °C.** Heat near harvest lowers sucrose (quality), not cane mass (Bonnett et al. 2006, abstract).

### Recommended windows (Pending expert review)

| | Window | Pipeline mapping | Index | Confidence |
|---|---|---|---|---|
| **Drought, rain-fed south-east (KwaZulu-Natal and similar)** | Summer wet season before the crush, about Oct/Nov–May | Onset S1 to cessation S1 | Rain or drought index | Medium |
| **Drought, rain-fed bimodal and equatorial (western Kenya, Uganda, Cameroon)** | 12-month crop year, long rains as sub-window | Onset S1 + 365 d; sub-window onset S1 to cessation S1 | Rain | Low |
| **Drought, irrigated** | Not applicable where the irrigated fraction is 0.8 or more; otherwise scored on the rain-fed share | MapSPAM 2020 irrigated fraction ([Irrigation layer](#irrigation-layer)); flag (decision 0004, point 8) | — | Medium for the layer |
| **Heat, irrigated cane** | Young cane in the hot season | Fixed months: Oct–Mar south of the equator; Mar–Jun for the northern irrigated estates (Sudan, Ethiopia, Senegal, Côte d'Ivoire) | Days Tmax ≥ 40 °C; 38 °C as sensitivity | Low–medium |
| **Heat, rain-fed cane** | Not scored (heat and drought confounded) | — | — | — |

### Gaps

- No open peer-reviewed field heat threshold from Africa.
- Crush months for Sudan, Uganda, Nigeria and Madagascar not verified.
- Reservoir drought on irrigated estates falls outside any rainfall window.

## Other tree crops

These crops are on the project crop list and currently get only a crop year, flagged `perennial_default`.

| Crop | Evidence | Proposed window (Pending expert review) | Confidence |
|---|---|---|---|
| Oil palm | Drought hits yield with long lags: sex determination about 24–32 months and inflorescence abortion about 8–13 months before harvest (Monzon et al. 2022, Indonesia, full; Oettli et al. 2018, Malaysia, full; Adam et al. 2011, abstract). A soil water deficit predicts yield where annual rain totals do not (Monzon et al. 2022). Ghana suitability needs an annual deficit under about 400 mm (Rhebergen et al. 2016, abstract); about 10 % yield loss per 100 mm of extra deficit (Carr 2011, abstract). | Dry-season water deficit (cessation to next onset S1) applied to yield one and two years later, flagged `perennial_lagged`. Within-year windows cannot hold it. No heat index. | High for the lags; medium for the index; low for the African coefficient |
| Coconut | Dry-season dry spells in year t lower yield in t + 1, with a rebound later (Mathew et al. 1988, India, full); inflorescence initiation to harvest about 44 months (Carr 2011b, abstract); in coastal Côte d'Ivoire the lowest yields followed the drought years 2012–13 and 2015–16, worst after two dry years in a row (Agoh et al. 2023, abstract). | Dry-season deficit or dry-spell length, lag one year, flagged `perennial_lagged`. No heat index. | Medium |
| Rubber | In south-eastern Côte d'Ivoire monthly yield is lowest in March–April (dry-season leaf shed) and May–June (tapping cut in the heaviest rain), highest in August (Lath 2023, thesis); latex follows soil water with a 0–4 month lag in Sumatra and north-east India (Sahuri 2024, full; Raj et al. 2005, abstract). Nigeria's national series shows the opposite sign: more rain, fewer tapping days (Mesike and Esekhade 2014, abstract). | Same-year dry-season deficit, cessation to onset S1 + 60 d. Excess rain also cuts tapping. No heat index. | Low |
| Cashew | Flowers at the end of the rains and through the dry season (Benin buds Aug–Nov; West African harvest Feb–May; Tanzania flowering Jun–Oct). Late-season (Sep–Oct) rain raised yield in Benin (Balogoun et al. 2016, about 11 years). The 34.4 °C with RH < 20 % threshold in circulation has no primary source; a secondary Indian report puts fruit drop at 39–42 °C at the young-nut stage (Roe 1994, thesis). In Tanzania the flowering-season hazard is humid, misty nights (disease), not drought (Mbasa et al. 2025). | Two windows in one crop year: drought, last 6 weeks before cessation; heat, cessation + 60 d to cessation + 150 d, days Tmax ≥ 39 °C. | Low |
| Mango and other tropical fruit | Flowering is set by shoot age plus a mild dry-season deficit or cool spell; drought helps flowering and rain at flowering raises disease (Davenport 2007, full). In West Africa the whole cycle from flowering to harvest falls in the dry season (northern Côte d'Ivoire flowers Dec–Jan, harvest Mar–May; Konan Koffi et al. 2021). No African yield–weather study. The MapSPAM class pools crops with different biology. | None supported: default crop year. | — |
| Citrus | South African commercial citrus is irrigated (Khumalo and Ngcamphalala 2024). Sunburn thresholds are fruit-surface temperatures (browning 46–49 °C, cell death about 52 °C; Schrader et al. 2001, abstract). | Default crop year; irrigated flag. | — |
| Temperate fruit | Western Cape winter-rainfall, mostly irrigated; hazards are winter chill shortfall and summer heat (Fujisawa et al. 2015). | Default crop year; irrigated flag. Chill is outside a drought or heat window. | — |

## Irrigation layer

**Recommendation (Pending expert review): the irrigated technology (I) of the MapSPAM 2020 release the project already uses.** For each pixel and crop, irrigated fraction = physical area I / physical area A. Both releases carry the split and are CC BY 4.0 on Harvard Dataverse: the global SPAM 2020 V2r2 (technologies A, I, R) and the sub-Saharan Africa Adaptation Atlas version (irrigated, high-input rain-fed, low-input rain-fed, subsistence). Sugarcane, coffee (arabica and robusta), cocoa, tea and banana are separate crops in both.

| Layer | Crop-specific | Resolution, year | Licence | How built | Use |
|---|---|---|---|---|---|
| MapSPAM 2020 (I/A) | Yes | 5 arcmin, 2020 | CC BY 4.0 | National (sometimes provincial) irrigated share per crop from AQUASTAT, MIRCA, national data or expert judgement, placed in cells with irrigation equipment (GMIA, or the larger of GMIA and GIA) (Yu et al. 2020 for the method) | **Recommended** |
| MIRCA-OS v2 (Kebede et al. 2025) | Sugarcane, coffee, cocoa yes; tea, banana pooled as "other perennials" | 5 arcmin, 2000–2020 | Data CC BY 4.0 (article CC BY-NC-ND) | Irrigated and rain-fed harvested area within irrigation-equipped cells (Mehta et al. 2024 maps) | Cross-check |
| AQUASTAT | Country tables | National | CC BY 4.0 (FAO database terms) | Full-control irrigation; gaps modelled | Country check |
| Hess et al. 2016 | Sugarcane | Country | CC BY | From SPAM 2005; not independent | Context |
| GMIA v5 | No | 5 arcmin, about 2005 | Not clear on the FAO page | Area equipped for irrigation | Input to SPAM |
| GIA (Meier et al. 2018) | No; yes/no only | 30 arcsec | CC BY-NC 3.0 | NDVI-based | Avoid (non-commercial) |
| MIRCA2000 | Yes | 5 arcmin, about 2000 | — | — | Too old |

- **Main error:** irrigated area placed in the wrong part of a country where the national share is modelled or expert-set; schemes newer than about 2005 (Ethiopia, Tanzania) may be missed.
- **Irrigated is not drought-proof:** irrigated cane lost yield when water allocations were cut in the 2015–16 drought in Eswatini and South Africa. Where the irrigated fraction is below about 0.8, drought should be reduced, not removed.
- The SPAM pixel values for the named countries were not checked in this pass; the exact variable names inside the files were not confirmed.

## Humidity and water balance options

Two indices recommended above need inputs the pipeline does not have: VPD (coffee, tea) and soil water deficit (tea, and any water-balance drought index). The pipeline's temperature is CHIRTS-ERA5 only and its rainfall CHIRPS. The options are set out here without a choice.

**A check on each threshold first:** coffee's 0.82 kPa is a growing-season **mean** VPD (Kath et al. 2022); tea's 2.3 kPa is a **daily maximum** VPD (Tanton 1982b). Daily-mean and daily-maximum VPD can differ about two-fold.

### Humidity and VPD

| Source | Variable | Space, time | Years | Licence (as shown) | How derived | Consistent with CHIRTS-ERA5 temperature? | Africa notes |
|---|---|---|---|---|---|---|---|
| CHC CHIRTS-ERA5 VPD (experimental folder) | daily VPD from saturation at the mean of Tmax and Tmin | 0.05°; daily, pentad, monthly | 1980– | CC BY 4.0 | CHIRTS-ERA5 temperature + raw ERA5 dewpoint (0.25°, interpolated) | Yes (same temperature) | Dewpoint not station-adjusted; units and latency not stated in the readme. Gives a daily-mean-type VPD, suits coffee's index |
| Own computation: CHIRTS-ERA5 Tmax + ERA5 or ERA5-Land dewpoint | daily maximum VPD | 0.05° (dewpoint 0.25° or 0.1°) | 1983– | CC BY (Copernicus) | as CHC does internally for its heat index | Yes | Needed for tea's daily-maximum index |
| ERA5-Land | hourly 2 m dewpoint | 0.1°; hourly | 1950– | CC BY (Copernicus) | offline land reanalysis | Usable with CHIRTS temperature | Closer to stations than TerraClimate at 15 of 20 East African sites (monthly VPD; Ssembajwe et al. 2025); underestimates VPD at Kilimanjaro, Iringa, Kampala |
| AgERA5 v2.0 | vapour pressure; VPD at daily Tmax | 0.1°; daily | 1979– | CC BY (Copernicus) | ERA5 aggregated and downscaled | VPD-at-Tmax uses AgERA5's own Tmax; its vapour pressure can be combined with CHIRTS | Ready-made daily-maximum VPD, inconsistent temperature |
| TerraClimate | monthly VPD | about 4 km; monthly | 1958– | CC0 | ERA5 anomalies on a climatology; vapour pressure corrected to CRU | No | Overestimates VPD at Nairobi, Kisumu, Mombasa and Kilimanjaro (Ssembajwe et al. 2025); monthly only |
| CRU TS | vapour pressure | 0.5°; monthly | 1901– | ODbL (share-alike) | station interpolation, synthetic where stations are sparse | No | Sparse African humidity stations |
| NASA POWER, MERRA-2 | RH, dewpoint | 0.5°; daily | 1981– | NASA open | reanalysis | No | Coarse |

- No station check of dewpoint or daily-maximum VPD was found for the Sahel, the Harmattan or the East African highlands, where tea and coffee grow.

### Water balance

No ready-made daily or dekadal product combines CHIRPS, CHIRTS-ERA5 and perennial-crop settings.

| Option | What it gives | Space, time | Licence | Consistent with the CHIRPS/CHIRTS ruling? | Notes |
|---|---|---|---|---|---|
| Own bucket: CHIRPS + Hargreaves PET from CHIRTS-ERA5 + soil water capacity + FAO-56 root depth and depletion | daily soil water deficit (mm), stress days | 0.05°; daily or dekadal | inherits inputs (CHIRTS-ERA5 CC BY 4.0) | **Fully** (Hargreaves needs only Tmax, Tmin and extraterrestrial radiation) | Hargreaves may overestimate PET in humid highlands; soil capacity is uncertain |
| Own bucket with FAO-56 Penman-Monteith PET | as above | 0.05–0.1°; daily | mixed | Partly (needs ERA5 or AgERA5 humidity, radiation, wind) | More physical; mixes sources |
| AgERA5 reference ET | daily ET0 | 0.1° | CC BY | Temperature not CHIRTS | Ready-made PET |
| FLDAS Noah | soil moisture in 4 layers | 0.1°; **monthly** | NASA open | Rain yes (CHIRPS), temperature no | African daily runs retired in 2019 |
| TerraClimate | soil water, climatic water deficit | about 4 km; monthly | CC0 | No | Monthly only |
| FEWS NET crop WRSI | seasonal WRSI | about 0.1°; dekadal | US government | Rain yes, temperature no | Cereals only |
| FEWS NET landscape WRSI | rolling 3-month ETa/ETc | 1 km; dekadal | US government | Rain yes, temperature no | Not crop-specific |
| ERA5-Land, GLEAM | root-zone soil moisture | 0.1°; daily | CC BY; GLEAM free with registration | No | Rainfall not CHIRPS |

**What a simple bucket would need:** daily CHIRPS rain; Hargreaves PET from CHIRTS-ERA5 Tmax and Tmin; soil water capacity from SoilGrids 2.0 (250 m, CC BY 4.0) or HWSD v2 (about 1 km; v2.0 is CC BY-NC-SA, v2.2 states no licence); and FAO-56 crop settings: root depth 0.9–1.5 m, depletion fraction about 0.40 (0.45 for shaded tea), crop coefficient 0.90–1.15. The ERA5-Land Penman-Monteith dataset known as hPET (Singer et al. 2021) is not a CHC product and its data record states no licence.

## Whole year or sub-season

Only three African studies compared windows in the first pass (Craparo et al. 2015; Fermont et al. 2009; Albright et al. 2026). The second pass searched for analogues that compared a whole-year predictor with sub-season windows.

| Study | Crop, country | Data | Windows compared | Result | Read |
|---|---|---|---|---|---|
| Rigden et al. 2020 | Tea, Kenya | National yields, 9 years | All runs of consecutive months, and annual | Jan–Apr r 0.93 against annual r 0.56; window chosen on the same data | Full |
| Craparo et al. 2015 | Arabica, Tanzania | National yields, 52 years | Crop year and three sub-seasons | Crop-year Tmin best; sub-seasons no better | Thesis |
| Albright et al. 2026 | Cocoa, Ghana | 66 districts, 23 seasons | All 2-month windows | Two sub-season terms, cross-validated R² 0.57; no whole-year baseline reported | Full |
| van Asten et al. 2011 | Banana, Uganda | Per-plant records | 6, 9, 12, 15 months before harvest | 12 months best | Thesis |
| Skocaj and Everingham 2014 | Sugarcane, Queensland | 80-year mill series | 245 candidates including the annual total | Annual total never selected; a sub-season rain total entered first (adjusted R² 0.24–0.30 over long records). With 10 years the adjusted R² reached 0.94 against 0.37 with 80 years, and the winning window changed with record length | Full (thesis chapter) |
| Pignède et al. 2021 | Sugarcane, Côte d'Ivoire | About 12 years | Annual and Jan–Aug | Whole-year as good or better | Full |
| Zuidema et al. 2005 | Cocoa, model sites | Simulated yields | Rain in the 2 driest months vs annual | 2 driest months R² 0.58 against 0.34 annual | Full |
| Venancio et al. 2020 | Robusta, Brazil | 9 municipalities | Annual and two sub-seasons | Annual rain significant, like Sep–Dec and Apr–Aug | Full |
| Phanthanong et al. 2025 | Cassava, Thailand | 41 trials | Whole season and 5 sub-periods | Months 6–10 stronger than whole season | Full |
| Luong and Bui 2025 | Robusta, Vietnam | Local yields | Drought-index time scales | 12-month index showed the largest wet–dry contrast; only 4–6 month scales modelled | Full |
| Jayakumar and Rajavel 2017 | Coffee, India | One station, 22 seasons | Month-weighted vs annual sums | Weighted indices better in sample but weights fitted on the same data; validation failed for arabica | Full |
| Dinh et al. 2022; Boehm et al. 2016 | Robusta, Vietnam; tea, China | Provincial yields | Windows only, no whole-year model | Previous-season effects (12–17 months before harvest in Vietnam; previous monsoon in China) | Full |

**Conclusion (Pending expert review).** Outside Kenyan tea, no study shows sub-season windows beating the crop year out of sample. Searches over many windows with short records overfit badly (the Queensland series shows it directly), and two studies of the same Vietnamese region picked different months. Recurring signals are dry-season water status, bean-filling or bulking periods, excess rain at flowering, and effects from the previous season. **Design implication:** keep a whole-year baseline in every crop, test each window against it on project yields, and include a previous-season term for the tree crops.

## Verification in the second pass

A fresh reader checked fifteen load-bearing claims against the sources without being told this note's conclusions. Fourteen sources were reached; one (Cheserek 2013 slides) was not re-reached.

| Claim | What the source says | Outcome |
|---|---|---|
| Albright et al. 2026: sample | 66 districts, 2000/01–2022/23 (national series to 2023/24) | **Corrected:** district series is 23 seasons, not 24 |
| Albright: crop year, windows, fit | Mar–Feb; Apr–Jun heavy rain and Nov–Feb mean rain; R² 0.68, cross-validated 0.57 | Confirmed |
| Albright: heat | Tmax > 32 °C exposure left adjusted R² unchanged | Confirmed |
| Albright: rainfall products | Heavy-rain term significant only with TAMSAT; dry-season term with all three | **Changed a window:** heavy-rain flag withdrawn |
| Albright: main crop share | 70–80 % | Confirmed |
| Craparo et al. 2015 | Crop-year Tmin, −137 kg/ha per °C, R² 0.57; no hard threshold, inflection near 16.2 °C; rain days not significant alone | **Corrected:** threshold wording and rain-days effect |
| FAO MAFAP 2013 | Two flowerings; main crop Oct–Dec; second crop from May | Confirmed |
| Richardson et al. 2023 | Table 1 thresholds as cited; values are season means | Confirmed; "season means" added |
| Kath et al. 2022 | 0.82 kPa during fruit development; preprint adds Tmax 29.2 °C | Confirmed (abstract; preprint read later) |
| Fermont et al. 2009 | Boundary lines for rain 0–6 months and rain days; none for 0–3 months or total rain; gap 5.4 ± 5.5 t/ha | Confirmed; rain-days line added |
| van Asten et al. 2011 | 12 months before harvest; < 693, 693–905, 905–1365 mm; 1.5–3.1 kg (8–10 %) per 100 mm | Confirmed |
| Rigden et al. 2020 | Jan–Apr best; SIF, soil moisture and Tmax, not rain; no Tmax threshold | **Corrected:** variables |
| Mittal et al. 2021 | Thresholds and seasons as cited | Confirmed |
| Stephens and Carr 1991; Tanton 1982 | 60 mm, 2.9 kg/ha per mm; 12.5 °C, 2.3 kPa | Confirmed (abstracts) |
| USDA GAIN SF2024-0008 | KwaZulu-Natal 95 % rain-fed, Mpumalanga irrigated; crush months **not stated** | **Corrected:** crush months now cited from SF2025-0033 |
| SASRI 2025 | Optimum 30–35 °C; tracks days ≥ 38 °C | Confirmed (threshold changed for other reasons) |
| Varma and Bebber 2019 | Optimum mean annual T 26.7 °C globally, 30.4 °C Africa | Confirmed; reinterpreted |
| Santanoo et al. 2022 | 25–29 °C optimum, 16–38 °C tolerated, sprouting limits cited from other papers | Confirmed; provenance traced |

## Changes in the second pass

Every row is Pending expert review.

| Crop | What changed | From | To | Why |
|---|---|---|---|---|
| Arabica | Triggering season | Set by a short zone list (central Kenya S1 and S2, northern Tanzania S2, unimodal S1) | Main season = onset ending the longest dry spell, with a larger-rains exception; zone table for 19 zones | Zone calendars collected; rule picked the right season in 23 of 26 testable zones |
| Arabica | S2-triggered zones added | — | Rwanda, Burundi, South Kivu, western Uganda, Meru–Machakos | National boards and Kenyan manual |
| Arabica | Heat window length | Onset + 240 d | + 240 d below about 1600 m; + 270 d higher | Flowering to harvest 8–10 months at cool sites |
| Arabica | Crop-year Tmin | Above about 16 °C | Continuous index; inflection near 16.2 °C | Verification: no hard threshold in the source |
| Arabica | VPD and Tmax | VPD > 0.82 kPa; Tmax > 29.5 °C | Same values, stated as growing-season means; VPD awaits a humidity source | Verification; Kath et al. 2022 Supplementary Information |
| Arabica | Dry-spell break flag | Flag | Sensitivity only | Rain days not significant alone |
| Arabica | Kenya weights | Placeholder | Main 0.6, early 0.4 | Auction sales 2021/22 |
| Arabica | Irrigated estates | — | Drought not applicable (Zimbabwe, Zambia, southern Malawi estates) | Irrigation flowers estates |
| Robusta | Weights | Main cycle by side of the equator, no value | Uganda national 0.5/0.5; regional 0.6/0.4 placeholder | UCDA exports, five years |
| Robusta | Tmin > 18.6 °C | Scored | Sensitivity only | No independent support |
| Cocoa | Heat | Days Tmax > 32 °C (33 °C sensitivity) | Not scored; days > 35 °C as sensitivity | 32 °C is the ordinary maximum; no skill in Ghana; no leaf damage to 36 °C |
| Cocoa | Heavy-rain flag | Onset S1 + 90 d | Withdrawn from defaults | Effect only with TAMSAT, not CHIRPS |
| Cocoa | Secondary heat window (flowering) | Onset S1 + 90 d | Removed | Heat not scored |
| Tea | Kenya drought window | Cessation S2 to onset S1 | Cessation S2 to onset S1 + 30 d | Best window Jan–Apr; trough continues into March |
| Tea | Unimodal drought window end | Onset S1 | Onset S1 + 30 d | Late rains depress Malawi's output |
| Tea | Kenya heat | Heatwaves Tmax > 27–30 °C | Not scored | Grower threshold inside the growth optimum; warmth raises highland yield; CHIRTS warm offset |
| Tea | Malawi heat | Heatwaves Tmax > 35 °C | Kept as a labelled flag | Fits physiology; not yield-tested |
| Tea | VPD | Days with VPD > 2.3 kPa (heat) | Separate dry-air index, daily maximum, awaiting humidity | Threshold is a daily maximum |
| Banana, plantain | Heat | Mean T against 30 °C | Not scored | Annual-mean fit at the edge of the data |
| Cassava | Heat | Days Tmax > 37 °C over 12 months | Not scored; optional establishment flag | 37 °C is a soil-temperature sprouting limit |
| Cassava | Sensitivity runs | Onset + 150 d | Also a later window, months 6–10 | Thai trials; no stage consistently worst in the Colombian trial |
| Sugarcane | Heat threshold | Tmax ≥ 38 °C | Tmax ≥ 40 °C (38 °C sensitivity) | Controlled studies and crop models |
| Sugarcane | Heat applies to | All cane | Irrigated cane only | Heat and drought confounded in rain-fed cane |
| Sugarcane | Heat window | Dec–Mar or onset S1 + 120 d | Hot season by hemisphere (Oct–Mar south; Mar–Jun northern estates) | Northern irrigated estates added |
| Sugarcane | Irrigated drought | Not applicable | Not applicable at irrigated fraction ≥ 0.8; else scored on rain-fed share | MapSPAM 2020 irrigated fraction; irrigated cane still lost yield in 2015–16 |
| Sugarcane | Rain-fed areas | South-east and western Kenya | Also Cameroon (Sosucam), Uganda, Kilombero outgrowers, Mauritius | Crush and water table |
| Oil palm, coconut | Window | Default crop year | Lagged dry-season deficit (t + 1, t + 2), `perennial_lagged` | Long lags in several studies |
| Rubber | Window | Default crop year | Same-year dry season to onset S1 + 60 d | Côte d'Ivoire thesis; Asian analogues |
| Cashew | Window | Default crop year | Late-season drought and young-nut heat (Tmax ≥ 39 °C) | Benin regression; 34.4 °C unsourced |
| Citrus, temperate fruit | Flag | Default crop year | Default crop year with irrigated flag | Irrigated in South Africa |

**What decision 0012 should change** (for the main session to decide; 0012 is not edited here):

1. Arabica row: replace the three-zone rule with the main-season rule and its exception, and the zone table as override; add the Kenya 0.6/0.4 weights and the irrigated-estate flag; state VPD and Tmax as season means and Tmin as continuous.
2. Robusta row: weights 0.5/0.5 for Uganda; Tmin > 18.6 °C as sensitivity.
3. Cocoa row: drop the Tmax > 32 °C heat index and the heavy-rain flag; carry drought only.
4. Tea row: extend the drought window to onset S1 + 30 d; drop Kenyan heat; keep Malawi's 35 °C as a flag; move VPD to a separate dry-air index.
5. Banana and cassava rows: drought only; cassava gains a months 6–10 sensitivity run.
6. Sugarcane row: heat at Tmax ≥ 40 °C on irrigated cane only, hot season by hemisphere; irrigated layer = MapSPAM 2020 irrigated fraction with a 0.8 cut-off.
7. Sensitivity list: cocoa heat at 33 °C becomes days above 35 °C; sugarcane heat at 35 °C becomes 38 °C.
8. "Coconut, rubber, oil palm…" sentence: oil palm and coconut get a lagged index; rubber and cashew get low-confidence windows; mango, citrus and temperate fruit stay on the default, citrus and temperate fruit with an irrigated flag.
9. "Not decided" item 3 (irrigation layer) can close with the MapSPAM recommendation, if accepted; items 1 and 2 narrow (zone rule tested; shares found for Kenya, Uganda and West African cocoa).

## Summary across crops

All rows Pending expert review.

| Crop | Drought window | Pipeline mapping | Heat window and index | Weights | Confidence (drought / heat) |
|---|---|---|---|---|---|
| Arabica | Flowering to bean filling, about 200 d | Main-season onset + 200 d (main season ends the longest dry spell; larger-rains exception; zone table as override) | Onset + 240 d (+ 270 d high): season mean Tmax > 29.5 °C; mean VPD > 0.82 kPa when available; crop-year Tmin continuous | Kenya main 0.6, early 0.4 | Medium / medium |
| Robusta | Each cycle, about 240 d | Onset S1 + 240 d and onset S2 + 240 d | Same windows: mean T > 28 °C | Uganda 0.5/0.5 | Low–medium / low–medium |
| Cocoa | Main dry season, current crop year | Cessation S2 to onset S1 | Not scored (sensitivity: days Tmax > 35 °C) | — | Medium–high (Ghana) / — |
| Tea | Bimodal: dry season into early long rains. Unimodal: late dry season and early rains | Cessation S2 to onset S1 + 30 d; unimodal from T > 13 °C to onset S1 + 30 d | Kenya: not scored. Malawi: heatwave flag > 35 °C. Dry-air index VPD > 2.3 kPa (daily max) when available; cold index | — | Medium–high (Kenya) / low |
| Banana, plantain | Trailing 12 months; optional 6-month minimum | Crop year from onset S1, or calendar year | Not scored | — | Medium / — |
| Cassava | Months 1–8 after planting | Onset + 30 d to onset + 240 d | Not scored (optional establishment flag) | — | Low–medium / — |
| Sugarcane | Rain-fed: wet season before crush (south-east) or crop year (equatorial); irrigated: not applicable at fraction ≥ 0.8 | Onset S1 to cessation S1; onset S1 + 365 d | Irrigated cane only: hot season, days Tmax ≥ 40 °C | — | Medium (south-east) / low–medium |
| Oil palm, coconut | Dry-season deficit, lagged 1–2 years | Cessation to onset S1, applied to t + 1, t + 2 | None | — | Medium / — |
| Rubber | Same-year dry season | Cessation to onset S1 + 60 d | None | — | Low / — |
| Cashew | Last 6 weeks of the rains | Cessation − 42 d to cessation | Cessation + 60 d to + 150 d: days Tmax ≥ 39 °C | — | Low / low |
| Mango, citrus, temperate fruit | Default crop year | — | None | — | — |

## Open questions

1. **Arabica rule.** Does the main-season rule with the larger-rains exception hold per pixel on CHIRPS, and does northern Tanzania need a zone override? Pending expert review.
2. **Harvest shares.** Regional shares for the Ugandan robusta cycles and Ugandan arabica; a second year of Kenyan auction data; year-by-year cocoa mid-crop shares.
3. **Heavy rain.** Should the hazard set have a wet-extreme index for cocoa, and if so, is TAMSAT acceptable alongside CHIRPS for it?
4. **Humidity and water balance.** Which source for VPD (mean and daily maximum), and whether a CHIRPS–Hargreaves bucket is acceptable for soil water deficit.
5. **Heat for drought-only crops.** Is it acceptable that cocoa, Kenyan tea, banana and cassava carry no heat index until controlled or African field evidence appears?
6. **Irrigation cut-off.** Is 0.8 the right irrigated fraction for "not applicable", and how should reservoir drought on irrigated estates be handled?
7. **Lagged tree crops.** Can the pipeline carry a lagged hazard (`perennial_lagged`) for oil palm and coconut, or should they stay on the default?
8. **Whole year or sub-season.** A test on project yields, crop by crop, of each window against a whole-year baseline and a previous-season term, with cross-validation by year.

## Papers still closed

These were searched for lawful open copies (publisher, repositories, theses, preprints) with the project's PDF finder and by hand, and remain closed or blocked. Eight others were found and read in this pass (Kath et al. 2022 preprint; Burgess and Carr 1996 preprint; Schroth et al. 2016; Zuidema et al. 2005; Wibaux et al. 2024; Ndagijimana and Hafashimana 2024; El-Sharkawy 2007; Wessel and Quist-Wessel 2015). Each is cited above at the level read. A library copy would settle the item named.

| Paper | What it would settle | Search |
|---|---|---|
| Kath et al. 2020, *Global Change Biology* | Robusta windows tested (repository copy blocks scripts; a person can save it) | [Scholar](https://scholar.google.com/scholar?q=Not+so+robust%3A+robusta+coffee+production+is+highly+sensitive+to+temperature) |
| Lwiza and Barkley 2025, *Regional Environmental Change* | Uganda robusta temperature metric and season | [Scholar](https://scholar.google.com/scholar?q=Climate+variation+effect+on+Robusta+coffee+%28Coffea+canephora%29+yield+in+Uganda) |
| Stephens and Carr 1991a, b; Carr 2010 (parts 1 and 2); Squire 1979; Tanton 1982a, b; Odhiambo et al. 1993; Squire et al. 1993, *Experimental Agriculture* | Tea soil water deficit, VPD and base temperature numbers in full | [Scholar](https://scholar.google.com/scholar?q=The+role+of+water+in+the+growth+of+the+tea+%28Camellia+sinensis%29+crop%3A+a+synthesis+of+research+in+eastern+Africa) |
| El-Sharkawy and Cadavid 2002, *Experimental Agriculture* | Cassava stress trial in full (limited access on the CIAT repository) | [Scholar](https://scholar.google.com/scholar?q=Response+of+cassava+to+prolonged+water+stress+imposed+at+different+stages+of+growth) |
| Mbhamali and Jury 2021, *International Journal of Climatology* | Sugarcane windows compared | [Scholar](https://scholar.google.com/scholar?q=Climate-sensitivity+of+sugarcane+yield+in+the+southeastern+Africa+lowlands) |
| Masarirambi et al. 2009, *Physics and Chemistry of the Earth* | Irrigation and flowering in Chipinge | [Scholar](https://scholar.google.com/scholar?q=The+effect+of+irrigation+on+synchronization+of+coffee+flowering+and+berry+ripening+at+Chipinge%2C+Zimbabwe) |
| Keating and Evenson 1979, *Field Crops Research* | Cassava sprouting temperature | [Scholar](https://scholar.google.com/scholar?q=Effect+of+soil+temperature+on+sprouting+and+sprout+elongation+of+stem+cuttings+of+cassava) |
| Zhao and Li 2015, *International Journal of Agronomy* | Open access but the publisher blocks automated fetch; a person can save it | [Scholar](https://scholar.google.com/scholar?q=Climate+change+and+sugarcane+production%3A+potential+impact+and+mitigation+strategies) |

## References

Each DOI was checked on Crossref on 8 Dec 2026 (six on DataCite, as marked): it resolves and the title and first author match. "Read" says what was read; "licence" is as shown on the publisher's or repository's record. Works without a DOI are marked "no DOI".

**Pipeline**

- Dunning CM, Black ECL, Allan RP (2016). The onset and cessation of seasonal rainfall over Africa. *Journal of Geophysical Research: Atmospheres* 121: 11405–11424. <https://doi.org/10.1002/2016JD025428> Read: see [decision 0011](../decisions/0011-season-starts.md).

**Coffee**

- Bunn C, Läderach P, Ovalle Rivera O, Kirschke D (2015; online 2014). A bitter cup: climate change profile of global production of Arabica and Robusta coffee. *Climatic Change* 129: 89–101. <https://doi.org/10.1007/s10584-014-1306-x> Licence CC BY. Read: full text.
- Burundi, Ministère de l'Agriculture et de l'Élevage (2017). *Guide sur la gestion durable d'une exploitation caféicole au Burundi.* Bujumbura. No DOI. Read: sections I.4, I.5, VIII.2.
- Chirwa E, Dorward A, Kydd J (2008). *Smallholder coffee commercialisation in Malawi.* Future Agricultures Consortium briefing. No DOI. Read: full text.
- Craparo ACW (2017). *Influence of climate change and variability on* Coffea arabica *in the East African highlands.* PhD thesis, University of the Witwatersrand. <http://hdl.handle.net/10539/23558> No DOI. Read: full text of chapters 2–4.
- Craparo ACW, Van Asten PJA, Läderach P, Jassogne LTP, Grab SW (2015). *Coffea arabica* yields decline in Tanzania due to climate change: global implications. *Agricultural and Forest Meteorology* 207: 1–10. <https://doi.org/10.1016/j.agrformet.2015.03.005> Licence CC BY-NC-ND 4.0. Read: abstract; content as thesis chapter 2.
- Craparo ACW, Van Asten PJA, Läderach P, Jassogne LTP, Grab SW (2021). Warm nights drive *Coffea arabica* ripening in Tanzania. *International Journal of Biometeorology* 65: 181–192. <https://doi.org/10.1007/s00484-020-02016-6> Read: abstract; content as thesis chapter 4.
- DaMatta FM, Ramalho JDC (2006). Impacts of drought and temperature stress on coffee physiology and production: a review. *Brazilian Journal of Plant Physiology* 18: 55–81. <https://doi.org/10.1590/S1677-04202006000100006> Read: full text.
- DaMatta FM, Ronchi CP, Maestri M, Barros RS (2007). Ecophysiology of coffee growth and production. *Brazilian Journal of Plant Physiology* 19: 485–510. <https://doi.org/10.1590/S1677-04202007000400014> Read: full text.
- FAO (1987). *Coffee production in the Northern and North-Western Provinces, Zambia.* Project findings and recommendations, AG:DP/ZAM/79/002. FAO, Rome. No DOI. Read: full text.
- FAO MAFAP (2013). *Analysis of incentives and disincentives for coffee in Kenya.* Technical note. FAO, Rome. <https://www.fao.org/fileadmin/templates/mafap/documents/technical_notes/KENYA/KENYA_Technical_Note_COFFEE_EN_Jul2013.pdf> No DOI. Read: pp. 5–6.
- International Coffee Organization (2017). *Perfil cafeeiro: Camarões.* ICC-120-5. No DOI. Read: sections 1–2.4.
- International Coffee Organization (2019). *Country coffee profile: Uganda.* ICC-124-8. <https://www.ico.org/documents/cy2018-19/icc-124-8e-profile-uganda.pdf> No DOI. Read: full text and Table 2.
- Kath J, Byrareddy VM, Craparo A, Nguyen-Huy T, Mushtaq S, Cao L, Bossolasco L (2020). Not so robust: robusta coffee production is highly sensitive to temperature. *Global Change Biology* 26: 3677–3688. <https://doi.org/10.1111/gcb.15097> Read: abstract.
- Kath J, Craparo A, Fong Y, Byrareddy V, Davis AP, King R and others (2022). Vapour pressure deficit determines critical thresholds for global coffee production under climate change. *Nature Food* 3: 871–880. <https://doi.org/10.1038/s43016-022-00614-8> Read: abstract, Supplementary Information, and the authors' preprint (restricted reading copy).
- Kenya Coffee Platform, KALRO Coffee Research Institute (2020). *Kenya coffee sustainability manual* (review version, 3 Nov 2020). Global Coffee Platform. No DOI. Read: sections 3.2 and 4.4.3.
- Lwiza F (2020). PhD dissertation, Kansas State University (K-REx handle 2097/40537). No DOI. Read: chapter 2.
- Lwiza F, Barkley A (2025). Climate variation effect on Robusta coffee (*Coffea canephora*) yield in Uganda. *Regional Environmental Change* 25: 50. <https://doi.org/10.1007/s10113-025-02370-4> Read: abstract.
- Martins MQ, Rodrigues WP, Fortunato AS and others (2016). Protective response mechanisms to heat stress in interaction with high [CO2] conditions in *Coffea* spp. *Frontiers in Plant Science* 7: 947. <https://doi.org/10.3389/fpls.2016.00947> Licence CC BY. Read: full text.
- NAEB (National Agricultural Export Development Board, Rwanda). About Rwanda coffee (web page, accessed 8 Dec 2026). <https://www.naeb.gov.rw/rwanda-coffee/about-rwanda-coffee> No DOI. Read: page text.
- Richardson D, Kath J, Byrareddy VM, Monselesan DP, Risbey JS, Squire DT, Tozer CR (2023). Synchronous climate hazards pose an increasing challenge to global coffee production. *PLOS Climate* 2: e0000134. <https://doi.org/10.1371/journal.pclm.0000134> Licence CC BY 4.0. Read: full text, Table 1 and Fig. 1.
- Tabares Franco LM, Jaramillo Ospina JA, Velásquez Franco JC (2026). 60% main crop and 40% fly crop: Kenya's only printed partition is from a single farm, Eaagads–Tatu. Zenodo. <https://doi.org/10.5281/zenodo.24798860> (DataCite DOI, checked on DataCite). Licence CC BY 4.0. Read: record description.
- Tanzania Coffee Board. Coffee calendar and coffee production (web pages, accessed 8 Dec 2026). <https://www.coffee.go.tz/> No DOI. Read: page text.
- Uganda Coffee Development Authority (2022–2025). *Monthly reports,* September 2022, June and September 2024, September 2025 (Annex 1, monthly exports by type). <https://ugandacoffee.go.ug/> No DOI. Read: full text and annex tables.
- Unigarro CA, Cayón Salinas DG, León-Burgos AF, Flórez-Ramos CP (2025). Flowering and fruiting of *Coffea arabica* L.: a comprehensive perspective from phenology. *Plants* 14: 3396. <https://doi.org/10.3390/plants14213396> Licence CC BY 4.0. Read: first half of full text.
- UNCTAD (2016). Madagascar coffee sector presentation, UNCTAD meeting, 4 Nov 2016. No DOI. Read: slides.
- USDA Foreign Agricultural Service (2024). *Kenya: Coffee annual* (GAIN KE2024-0003). No DOI. US government work. Read: full text and Graph 1.
- Venancio LP, Filgueiras R, Mantovani EC and others (2020). Impact of drought associated with high temperatures on *Coffea canephora* plantations: a case study in Espírito Santo State, Brazil. *Scientific Reports* 10: 19719. <https://doi.org/10.1038/s41598-020-76713-y> Licence CC BY. Read: full text.
- Wagner S, Jassogne L, Price E, Jones M, Preziosi R (2021). Impact of climate change on the production of *Coffea arabica* at Mt. Kilimanjaro, Tanzania. *Agriculture* 11: 53. <https://doi.org/10.3390/agriculture11010053> Licence CC BY 4.0. Read: full text.
- Wormer TM, Gituanja J (1970). Floral initiation and flowering of *Coffea arabica* L. in Kenya. *Experimental Agriculture* 6: 157–170. <https://doi.org/10.1017/S0014479700000211> Read: abstract.
- Not read, found in the search: Masarirambi MT, Chingwara V, Shongwe VD (2009). The effect of irrigation on synchronization of coffee (*Coffea arabica* L.) flowering and berry ripening at Chipinge, Zimbabwe. *Physics and Chemistry of the Earth* 34: 786–789. <https://doi.org/10.1016/j.pce.2009.06.013>

**Cocoa**

- Albright AL, Berkoh-Oforiwaa R, Huybers P (2026). Rainfall extremes drive cocoa yield losses across the tropics. *Proceedings of the National Academy of Sciences* 123: e2606123123. <https://doi.org/10.1073/pnas.2606123123> Licence CC BY 4.0. Read: full text (main text; supplementary tables not read).
- Asante PA, Rahn E, Zuidema PA, Rozendaal DMA, van der Baan MEG, Läderach P and others (2022). The cocoa yield gap in Ghana: a quantification and an analysis of factors that could narrow the gap. *Agricultural Systems* 201: 103473. <https://doi.org/10.1016/j.agsy.2022.103473> Licence CC BY. Read: full text.
- Adejuwon JO and others (2023). Comparing farmers' perception of climate effect on cocoa yield with climate data in the humid zone of Nigeria. *Heliyon* 9: e23155. <https://doi.org/10.1016/j.heliyon.2023.e23155> Licence CC BY 4.0. Read: full text (annual model only; not used for a window).
- Coulibaly SK, McNamara P (2026). Climate anomalies, seasonal interactions, and input responses in cocoa production: evidence from Côte d'Ivoire. Conference paper, AgEcon Search. <https://doi.org/10.22004/ag.econ.404652> (DataCite DOI, checked on DataCite). Read: abstract.
- Daymond A, Giraldo Mendez D, Hadley P, Bastide P (eds) (2022). *A global review of cocoa farming systems.* University of Reading and ICCO. No DOI. Read: section 6.2 and Table 10.
- International Cocoa Organization. Frequently asked questions: growing seasons. <https://icco.org/faq/> No DOI. Read: web page.
- International Cocoa Organization (2023). *Feasibility study on an Africa cocoa exchange,* country annexes for Côte d'Ivoire, Ghana, Nigeria and Cameroon (prepared by Darhei Noam Ltd). No DOI. Read: full text.
- Lahive F, Hadley P, Daymond AJ (2019). The physiological responses of cacao to the environment and the implications for climate change resilience. A review. *Agronomy for Sustainable Development* 39: 5. <https://doi.org/10.1007/s13593-018-0552-0> Read: full text.
- Mateus-Rodríguez JF, Lahive F, Hadley P, Daymond AJ (2023). Effects of simulated climate change conditions of increased temperature and [CO2] on the early growth and physiology of the tropical tree crop, *Theobroma cacao* L. *Tree Physiology* 43: 2050–2063. <https://doi.org/10.1093/treephys/tpad116> Licence CC BY. Read: full text.
- Montero-Sánchez EA, Rozendaal DMA, Tosto A, Anten NPR, Zuidema PA (2025). Effects of climate and within-tree competition on cocoa pod production in Ghana. *Experimental Agriculture* 61: e25. <https://doi.org/10.1017/S001447972510015X> Licence CC BY 4.0. Read: full text.
- Ofori-Boateng K, Insah B (2014). The impact of climate change on cocoa production in West Africa. *International Journal of Climate Change Strategies and Management* 6: 296–314. <https://doi.org/10.1108/IJCCSM-01-2013-0007> Read: abstract (annual resolution; not used for a window).
- Schroth G, Läderach P, Martinez-Valle AI, Bunn C, Jassogne L (2016). Vulnerability to climate change of cocoa in West Africa: patterns, opportunities and limits to adaptation. *Science of the Total Environment* 556: 231–241. <https://doi.org/10.1016/j.scitotenv.2016.03.024> Licence CC BY-NC-ND 4.0. Read: full text (paraphrased only).
- USDA Foreign Agricultural Service (2025, 2026). *Côte d'Ivoire: Cocoa sector overview 2025* (GAIN IV2025-0001); *Côte d'Ivoire cocoa semi-annual, mid-crop update* (IV2025-0015); *Ghana: Cocoa sector overview 2025* (GH2025-0008); *Ghana cocoa semi-annual, mid-crop update* (GH2025-0048). No DOI. US government work. Read: full text.
- Wilson LRM, Cryer NC, Haughey E (2019). Simulation of the effect of rainfall on farm-level cocoa yield using a delayed differential equation model. *Scientia Horticulturae* 253: 371–375. <https://doi.org/10.1016/j.scienta.2019.04.016> Read: abstract.
- Yoroba F and others (2019). Evaluation of rainfall and temperature conditions for a perennial crop in tropical wetland: a case study of cocoa in Côte d'Ivoire. *Advances in Meteorology* 2019: 9405939. <https://doi.org/10.1155/2019/9405939> Licence CC BY 4.0. Read: abstract.
- Zuidema PA, Leffelaar PA (2002). *A physiological production model for cacao: results of model simulations.* Wageningen University. <https://edepot.wur.nl/19011> No DOI. Read: executive summary.
- Zuidema PA, Leffelaar PA, Gerritsma W, Mommer L, Anten NPR (2005). A physiological production model for cocoa (*Theobroma cacao*): model presentation, validation and application. *Agricultural Systems* 84: 195–225. <https://doi.org/10.1016/j.agsy.2004.06.015> Read: full text (repository copy, restricted).
- First-pass works used: Asante et al. (2021); Black et al. (2021). Citations in [Crop calendars for sub-Saharan Africa](crop-calendars-africa.md#references).
- Wessel M, Quist-Wessel PMF (2015). Cocoa production in West Africa, a review and analysis of recent developments. *NJAS – Wageningen Journal of Life Sciences* 74–75: 1–7. <https://doi.org/10.1016/j.njas.2015.09.001> Read: full text (little climate content; not used).
- Wibaux T and others (2024). Does seasonal flowering and fruiting patterns of cacao only depend on climatic factors? The case study of mixed genotype populations in Côte d'Ivoire. *Scientia Horticulturae* 337: 113529. <https://doi.org/10.1016/j.scienta.2024.113529> Licence CC BY. Read: full text.

**Tea**

- Burgess PJ, Carr MKV (1996). Responses of young tea (*Camellia sinensis*) clones to drought and temperature. I. Yield and yield distribution. *Experimental Agriculture* 32: 357–372. <https://doi.org/10.1017/S0014479700026296> Read: full text (repository preprint, restricted).
- Cheserek BC (2013). Analysis of links between climate variables and tea production in the recent past, and GIS analysis of tea suitability under future climate. FAO and Tea Research Foundation of Kenya workshop slides, Naivasha. No DOI. Read: all slides (first pass; not re-reached in the second pass).
- De Costa WAJM, Mohotti AJ, Wijeratne MA (2007). Ecophysiology of tea. *Brazilian Journal of Plant Physiology* 19: 299–332. <https://doi.org/10.1590/S1677-04202007000400005> Licence CC BY-NC. Read: full text.
- Matthews RB, Stephens W (1998). The role of photoperiod in determining seasonal yield variation in tea. *Experimental Agriculture* 34: 323–340. <https://doi.org/10.1017/S0014479798343070> Read: abstract.
- Mittal N, Rowell DP, Dougill AJ, Becker B, Marsham JH, Bore J, Tallontire A, Vincent K, Mkwambisi D, Sang J (2021). Tailored climate projections to assess site-specific vulnerability of tea production. *Climate Risk Management* 34: 100367. <https://doi.org/10.1016/j.crm.2021.100367> Licence CC BY 4.0. Read: full text.
- Ndagijimana J, Hafashimana A (2024). Tea production response to seasonal rainfall variability: evidence from Rwanda. *Agricultural Sciences* 15: 909–938. <https://doi.org/10.4236/as.2024.158050> Licence CC BY. Read: full text.
- Odhiambo HO, Nyabundi JO, Chweya J (1993). Effects of soil moisture and vapour pressure deficits on shoot growth and the yield of tea in the Kenya highlands. *Experimental Agriculture* 29: 341–350. <https://doi.org/10.1017/S0014479700020901> Read: abstract.
- Squire GR (1979). Weather, physiology and seasonality of tea (*Camellia sinensis*) yields in Malawi. *Experimental Agriculture* 15: 321–330. <https://doi.org/10.1017/S0014479700012953> Read: abstract.
- Squire GR, Obaga SMO, Othieno CO (1993). Altitude, temperature and shoot production of tea in the Kenyan highlands. *Experimental Agriculture* 29: 107–120. <https://doi.org/10.1017/S0014479700020457> Read: abstract.
- Stephens W, Carr MKV (1991). Responses of tea (*Camellia sinensis*) to irrigation and fertilizer. I. Yield. *Experimental Agriculture* 27: 177–191. <https://doi.org/10.1017/S0014479700018822> Read: abstract.
- Stephens W, Carr MKV (1991). Responses of tea (*Camellia sinensis*) to irrigation and fertilizer. II. Water use. *Experimental Agriculture* 27: 193–210. <https://doi.org/10.1017/S0014479700018834> Read: abstract.
- Tanton TW (1982). Environmental factors affecting the yield of tea (*Camellia sinensis*). I. Effects of air temperature. *Experimental Agriculture* 18: 47–52. <https://doi.org/10.1017/S0014479700013417> Read: abstract.
- Tanton TW (1982). Environmental factors affecting the yield of tea (*Camellia sinensis*). II. Effects of soil temperature, day length, and dry air. *Experimental Agriculture* 18: 53–63. <https://doi.org/10.1017/S0014479700013429> Read: abstract.
- Tea Board of Kenya (2022–2024). *Kenya tea industry performance reports,* monthly, 2022–2023, and annual highlights 2023. <https://www.teaboard.or.ke/> No DOI. Read: monthly reports and data.
- Uganda Bureau of Statistics (2021–2023). *External trade statistics bulletins* (monthly exports by commodity). <https://www.ubos.org/> No DOI. Read: data tables.
- First-pass works used: Rigden et al. (2020); Rwigi and Oteng'i (2009). Citations in [Crop calendars for sub-Saharan Africa](crop-calendars-africa.md#references). Rigden et al. (2020) was re-read in full in the second pass.
- Not read, found in the search: Carr MKV (2010). The role of water in the growth of the tea (*Camellia sinensis*) crop: a synthesis of research in eastern Africa. 1. Water relations. *Experimental Agriculture* 46: 327–349. <https://doi.org/10.1017/S0014479710000293>. Carr MKV (2010). The role of water in the growth of the tea (*Camellia sinensis*) crop: a synthesis of research in eastern Africa. 2. Water productivity. *Experimental Agriculture* 46: 351–379. <https://doi.org/10.1017/S0014479710000281>.

**Banana and plantain**

- Cauthen J, Jones D, Gugerty MK, Anderson CL (2013). *Banana and plantain value chain: West Africa.* EPAR Brief 239, Evans School, University of Washington. No DOI. Read: production section.
- Taulya G (2015). *Ky'osimba Onaanya: understanding productivity of East African highland banana.* PhD thesis, Wageningen University. <https://edepot.wur.nl/361187> No DOI seen. Read: full text of chapters 1–4.
- Turner DW, Lahav E (1983). The growth of banana plants in relation to temperature. *Australian Journal of Plant Physiology* 10: 43–53. <https://doi.org/10.1071/PP9830043> Read: abstract.
- van Asten PJA, Fermont AM, Taulya G (2011). Drought is a major yield loss factor for rainfed East African highland banana. *Agricultural Water Management* 98: 541–552. <https://doi.org/10.1016/j.agwat.2010.10.005> Read: full text as thesis chapter 2 (Taulya 2015).
- Varma V, Bebber DP (2019). Climate change impacts on banana yields around the world. *Nature Climate Change* 9: 752–757. <https://doi.org/10.1038/s41558-019-0559-9> Read: full text (author manuscript).

**Cassava**

- Biratu GK, Elias E, Ntawuruhunga P, Sileshi GW (2018). Cassava response to the integrated use of manure and NPK fertilizer in Zambia. *Heliyon* 4: e00759. <https://doi.org/10.1016/j.heliyon.2018.e00759> Licence CC BY-NC-ND 4.0. Read: planting dates only.
- El-Sharkawy MA, Cadavid LF (2002). Response of cassava to prolonged water stress imposed at different stages of growth. *Experimental Agriculture* 38: 333–350. <https://doi.org/10.1017/S001447970200306X> Read: abstract; results as tabulated in El-Sharkawy (2007).
- El-Sharkawy MA (2007). Physiological characteristics of cassava tolerance to prolonged drought in the tropics: implications for breeding cultivars adapted to seasonally dry and semiarid environments. *Brazilian Journal of Plant Physiology* 19: 257–286. <https://doi.org/10.1590/S1677-04202007000400003> Licence CC BY-NC. Read: full text, Table 4.
- Enesi RO, Pypers P, Kreye C, Tariku M, Six J, Hauser S (2022). Effects of expanding cassava planting and harvesting windows on root yield, starch content and revenue in southwestern Nigeria. *Field Crops Research* 286: 108639. <https://doi.org/10.1016/j.fcr.2022.108639> Licence CC BY 4.0. Read: full text.
- Fermont AM (2009). *Cassava and soil fertility in intensifying smallholder farming systems of East Africa.* PhD thesis, Wageningen University. <https://doi.org/10.18174/7784> Read: chapters 1 and 4.
- Fermont AM, van Asten PJA, Tittonell P, van Wijk MT, Giller KE (2009). Closing the cassava yield gap: an analysis from smallholder farms in East Africa. *Field Crops Research* 112: 24–36. <https://doi.org/10.1016/j.fcr.2009.01.009> Read: full text as thesis chapter 4.
- Keating BA, Evenson JP (1979). Effect of soil temperature on sprouting and sprout elongation of stem cuttings of cassava (*Manihot esculenta* Crantz.). *Field Crops Research* 2: 241–251. <https://doi.org/10.1016/0378-4290(79)90026-1> Read: not read (source of the 37 °C value, traced through Santanoo et al. 2022).
- Moreno-Cadena P, Hoogenboom G, Cock JH, Ramirez-Villegas J and others (2021). Modeling growth, development and yield of cassava: a review. *Field Crops Research* 267: 108140. <https://doi.org/10.1016/j.fcr.2021.108140> Read: full text.
- Okogbenin E, Setter TL, Ferguson M, Mutegi R, Ceballos H and others (2013). Phenotypic approaches to drought in cassava: review. *Frontiers in Physiology* 4: 93. <https://doi.org/10.3389/fphys.2013.00093> Read: full text (first pass).
- Phanthanong P, Promnikorn K, Kongsil P, Kraichak E and others (2025). Variety-specific responses to climatic and edaphic factors in cassava productivity. *Frontiers in Agronomy* 7: 1476033. <https://doi.org/10.3389/fagro.2025.1476033> Licence CC BY 4.0. Read: full text.
- Santanoo S, Vongcharoen K, Banterng P, Vorasoot N and others (2019). Seasonal variation in diurnal photosynthesis and chlorophyll fluorescence of four genotypes of cassava under irrigation conditions in a tropical savanna climate. *Agronomy* 9: 206. <https://doi.org/10.3390/agronomy9040206> Licence CC BY 4.0. Read: full text.
- Santanoo S, Vongcharoen K, Banterng P, Vorasoot N and others (2022). Physiological and proteomic responses of cassava to short-term extreme cool and hot temperature. *Plants* 11: 2307. <https://doi.org/10.3390/plants11172307> Licence CC BY 4.0. Read: full text.
- Not read, cited by works above: Alves AAC (2001). Cassava botany and physiology. In *Cassava: biology, production and utilization*, CABI. <https://doi.org/10.1079/9780851995243.0067>. Adiele JG and others (2021). A recalibrated and tested LINTUL-Cassava simulation model. *European Journal of Agronomy* 124: 126242. <https://doi.org/10.1016/j.eja.2021.126242> (model code read).

**Sugarcane**

- Bonnett GD, Hewitt ML, Glassop D (2006). Effects of high temperature on the growth and composition of sugarcane internodes. *Australian Journal of Agricultural Research* 57: 1087–1095. <https://doi.org/10.1071/AR06042> Read: abstract.
- Dengia A, Dechassa N, Wogi L, Amsalu B (2023). Analysis of declining trends in sugarcane yield at Wonji-Shoa Sugar Estate, Central Ethiopia. *Experimental Results* 4: e13. <https://doi.org/10.1017/exp.2023.13> Licence CC BY 4.0. Read: most of the full text.
- Erasmus J, Rhodes R, Van Heerden R (2025). Heat stress in sugarcane. South African Sugarcane Research Institute, web article. <https://sasri.org.za/article/heat-stress-in-sugarcane/> No DOI. Read: full text.
- Hess TM, Sumberg J, Biggs T, Georgescu M, Haro-Monteagudo D, Jewitt G and others (2016). A sweet deal? Sugarcane, water and agricultural transformation in Sub-Saharan Africa. *Global Environmental Change* 39: 181–194. <https://doi.org/10.1016/j.gloenvcha.2016.05.003> Licence CC BY 4.0. Read: full text.
- Kohila S, Gomathi R (2018). Adaptive physiological and biochemical response of sugarcane genotypes to high-temperature stress. *Indian Journal of Plant Physiology* 23: 245–260. <https://doi.org/10.1007/s40502-018-0363-y> Licence CC BY. Read: full text.
- Mbhamali TW (2020). *Statistical analysis and prediction of climate impacts on sugarcane yield in southeastern Africa.* MSc dissertation, University of Zululand. <https://hdl.handle.net/10530/2284> No DOI. Read: abstract.
- Ngomane DT (2005). MSc thesis on sugarcane growth and temperature, University of KwaZulu-Natal. No DOI. Read: full text (as cited by the heat thread).
- Pignède E, Roudier P, Diedhiou A, N'Guessan Bi VH, Kobea AT, Konaté D, Bi Pene C (2021). Sugarcane yield forecast in Ivory Coast (West Africa) based on weather and vegetation index data. *Atmosphere* 12: 1459. <https://doi.org/10.3390/atmos12111459> Licence CC BY. Read: full text.
- Singels A, Jones M, van den Berg M (2008). *DSSAT v4.5 Canegro sugarcane plant module: scientific documentation.* South African Sugarcane Research Institute. No DOI. Read: full text (parameters).
- Sogoni EK (2020). *Effects of rainfall variability on sugarcane production in Mumias sub county, Kakamega county, Kenya.* MA thesis, Maseno University. No DOI. Read: abstract.
- Company and industry reports read for crush seasons and water: Illovo Sugar (Malawi) interim results 2018; Zambia Sugar Plc annual report 2024; Hippo Valley Estates annual report 2021; Tongaat Hulett integrated annual report 2018; Ethiopian Sugar Corporation profile 2019; Pignède et al. (2020) Agence Française de Développement report on Côte d'Ivoire sugar; Locke A (2003) The Mozambique sugar industry, in FAO conference proceedings. No DOIs. Read: pages on crush and water.
- IRENA (2019). *Sugarcane bioenergy in southern Africa: economic potential for sustainable scale-up.* International Renewable Energy Agency, Abu Dhabi. No DOI. Read: Tables 2.1, 2.2 and 4.3.
- USDA Foreign Agricultural Service (2024–2026). *South Africa: Sugar annual* (GAIN SF2024-0008) and *Sugar semi-annual* (SF2025-0033); *Eswatini: Sugar annual* (SZ2026-0001); *Kenya: Sugar annual* (KE2026-0009). No DOI. US government work. Read: full text.
- First-pass works used: Jones et al. (2015); Ngcobo et al. (2023); Steduto et al. (2012). Citations in [Crop calendars for sub-Saharan Africa](crop-calendars-africa.md#references).
- Not read, found in the search: Mbhamali TW, Jury MR (2021). Climate-sensitivity of sugarcane yield in the southeastern Africa lowlands. *International Journal of Climatology* 41: 4187–4200. <https://doi.org/10.1002/joc.7066>. Zhao D, Li YR (2015). Climate change and sugarcane production: potential impact and mitigation strategies. *International Journal of Agronomy* 2015: 547386. <https://doi.org/10.1155/2015/547386>.

**Other tree crops**

- Adam H, Collin M, Richaud F and others (2011). Environmental regulation of sex determination in oil palm: current knowledge and insights from other species. *Annals of Botany* 108: 1529–1537. <https://doi.org/10.1093/aob/mcr151> Read: abstract.
- Agoh CF, Saley MB, Lekadou TT and others (2023). Impacts of climate variability on the production of Dwarf × Tall and Tall × Tall coconut palm hybrids planted on the coast in Côte d'Ivoire. *International Journal of Biological and Chemical Sciences* 17. <https://doi.org/10.4314/ijbcs.v17i2.14> Licence CC BY-NC-SA. Read: abstract.
- Balogoun I, Ahoton EL, Saïdou A, Bello OD, Ezin V and others (2016; Crossref date 2015). Effect of climatic factors on cashew (*Anacardium occidentale* L.) productivity in Benin (West Africa). *Journal of Earth Science & Climatic Change* 7: 329. <https://doi.org/10.4172/2157-7617.1000329> Licence CC BY. Read: full text.
- Carr MKV (2011). The water relations and irrigation requirements of oil palm (*Elaeis guineensis*): a review. *Experimental Agriculture* 47: 629–652. <https://doi.org/10.1017/S0014479711000494> Read: abstract.
- Carr MKV (2011b). The water relations and irrigation requirements of coconut (*Cocos nucifera*): a review. *Experimental Agriculture* 47: 27–51. <https://doi.org/10.1017/S0014479710000931> Read: abstract.
- Davenport TL (2007). Reproductive physiology of mango. *Brazilian Journal of Plant Physiology* 19: 363–376. <https://doi.org/10.1590/S1677-04202007000400007> Read: full text.
- Fujisawa M, Kobayashi K, Johnston P, New M (2015). What drives farmers to make top-down or bottom-up adaptation to climate change and fluctuations? A comparative study on 3 cases of apple farming in Japan and South Africa. *PLoS ONE* 10: e0120563. <https://doi.org/10.1371/journal.pone.0120563> Licence CC BY. Read: as cited by the tree-crop thread.
- Khumalo NP, Ngcamphalala W (2024). Effect of climate change on the quality of citrus fruit produced in South Africa. *African Phytosanitary Journal* 4. <https://doi.org/10.52855/RJYX6177> Read: full text.
- Konan Koffi JM, Soro D, Fondio L, N'da Adopo A, Malézieux E, Faye E (2021). Effect of the length of the flowering-harvest interval on the ripening and quality of the 'Kent' mango in Côte d'Ivoire. *Journal of Experimental Biology and Agricultural Sciences* 9: 138–146. <https://doi.org/10.18006/2021.9(2).138.146> Licence CC BY-NC. Read: full text.
- Lath CM (2023). *Variabilité climatique et hévéaculture dans la région des Grands-Ponts dans le sud de la Côte d'Ivoire.* PhD thesis, Université Alassane Ouattara. <https://doi.org/10.71655/uvcibv.xwxcb-2e465> (DataCite DOI, checked on DataCite). Read: full text.
- Mathew J, Amarnath CH, Vijaya Kumar K, Mohamed Yusuf, Balakrishnan TK (1988). Variations in the yield of coconuts, as influenced by the pattern of rainfall and duration of dryspell. *CORD* 4: 34. <https://doi.org/10.37833/cord.v4i02.219> Licence CC BY-SA. Read: full text.
- Mbasa WV, Nene WA, Kapinga FA, Hussein JM, Temu SG, Tibuhwa DD (2025). Major diseases of cashew: a perspective on etiology, epidemiology and management for sustainable crop production in Tanzania. *African Journal of Agricultural Research* 21: 240–253. <https://doi.org/10.5897/AJAR2025.16873> Licence CC BY. Read: full text.
- Mesike CS, Esekhade TU (2014). Rainfall variability and rubber production in Nigeria. *African Journal of Environmental Science and Technology* 8: 54–57. <https://doi.org/10.5897/AJEST2013.1593> Licence CC BY. Read: abstract.
- Monzon JP, Jabloun M, Cock J, Caliman J-P and others (2022). Influence of weather and endogenous cycles on spatiotemporal yield variation in oil palm. *Agricultural and Forest Meteorology* 314: 108789. <https://doi.org/10.1016/j.agrformet.2021.108789> Licence CC BY-NC-ND. Read: full text.
- Oettli P, Behera SK, Yamagata T (2018). Climate based predictability of oil palm tree yield in Malaysia. *Scientific Reports* 8: 2271. <https://doi.org/10.1038/s41598-018-20298-0> Licence CC BY. Read: full text.
- Raj S, Das G, Pothen J, Dey SK (2005). Relationship between latex yield of *Hevea brasiliensis* and antecedent environmental parameters. *International Journal of Biometeorology* 49: 189–196. <https://doi.org/10.1007/s00484-004-0222-6> Read: abstract.
- Rhebergen T, Fairhurst T, Zingore S, Fisher M, Oberthür T, Whitbread A (2016). Climate, soil and land-use based land suitability evaluation for oil palm production in Ghana. *European Journal of Agronomy* 81: 1–14. <https://doi.org/10.1016/j.eja.2016.08.004> Read: abstract.
- Roe DJ (1994). MSc thesis on cashew irrigation and phenology, KwaZulu-Natal. No DOI. Read: full text (as cited by the tree-crop thread).
- Sahuri (2024). Climate influences on latex yield in South Sumatra, Indonesia. *Agromet* 38: 13–18. <https://doi.org/10.29244/j.agromet.38.1.13-18> Licence CC BY. Read: full text.
- Schrader LE, Zhang J, Duplaga WK (2001). Two types of sunburn in apple caused by high fruit surface (peel) temperature. *Plant Health Progress.* <https://doi.org/10.1094/PHP-2001-1004-01-RS> Read: abstract.

**Irrigation, humidity and water balance**

- IFPRI (2024). Global spatially-disaggregated crop production statistics data for 2020, version 2.0 release 2 (SPAM2020 V2r2). Harvard Dataverse. <https://doi.org/10.7910/DVN/SWPENT> (DataCite DOI, checked on DataCite). Licence CC BY 4.0. Read: dataset metadata and file list.
- Wood-Sichra U and others (2026). MapSPAM2020_AdaptationAtlas_SSA, v1.0. Harvard Dataverse. <https://doi.org/10.7910/DVN/Z0HK7R> (DataCite DOI, checked on DataCite). Licence CC BY 4.0. Read: dataset metadata.
- Kebede EA, Oluoch KO, Siebert S, Mehta P and others (2025). A global open-source dataset of monthly irrigated and rainfed cropped areas (MIRCA-OS) for the 21st century. *Scientific Data.* Dataset on HydroShare, licence CC BY 4.0; article CC BY-NC-ND. Read: dataset page and article.
- Mehta P, Siebert S, Kummu M, Deng Q, Ali T, Marston L, Xie W, Davis KF (2024). Half of twenty-first century global irrigation expansion has been in water-stressed regions. *Nature Water* 2: 254–261. <https://doi.org/10.1038/s44221-024-00206-9> Read: dataset record only.
- Meier J, Zabel F, Mauser W (2018). A global approach to estimate irrigated areas – a comparison between different data and statistics. *Hydrology and Earth System Sciences* 22: 1119–1133. <https://doi.org/10.5194/hess-22-1119-2018> Licence CC BY 3.0 (data CC BY-NC 3.0). Read: abstract and data page.
- Poggio L, de Sousa LM, Batjes NH and others (2021). SoilGrids 2.0: producing soil information for the globe with quantified spatial uncertainty. *SOIL* 7: 217–240. <https://doi.org/10.5194/soil-7-217-2021> Licence CC BY 4.0. Read: not read (dataset terms only).
- Ssembajwe R and others (2025). Evaluation of gridded and reanalysis vapour pressure deficit datasets over East Africa. *Journal of Southern Hemisphere Earth Systems Science.* <https://doi.org/10.1071/ES25004> Licence CC BY-NC-ND 4.0. Read: most of the full text.
- Abatzoglou JT, Dobrowski SZ, Parks SA, Hegewisch KC (2018). TerraClimate, a high-resolution global dataset of monthly climate and climatic water balance from 1958–2015. *Scientific Data* 5: 170191. <https://doi.org/10.1038/sdata.2017.191> Read: dataset terms only.
- Yu Q, You L, Wood-Sichra U and others (2020). A cultivated planet in 2010 – Part 2: The global gridded agricultural-production maps. *Earth System Science Data* 12: 3545–3572. <https://doi.org/10.5194/essd-12-3545-2020> Licence CC BY 4.0. Read: most of the full text.
- Climate Hazards Center. CHIRTS-ERA5 experimental VPD readme (data.chc.ucsb.edu). No DOI. Licence CC BY 4.0. Read: full readme.
- Copernicus Climate Change Service. ERA5-Land and AgERA5 dataset pages. No DOI used. Licence CC BY. Read: dataset pages.

**Whole year or sub-season**

- Boehm R, Cash SB, Anderson BT, Ahmed S and others (2016). Association between empirically estimated monsoon dynamics and other weather factors and historical tea yields in China: results from a yield response model. *Climate* 4: 20. <https://doi.org/10.3390/cli4020020> Licence CC BY. Read: full text.
- Dinh TLA, Aires F, Rahn E (2022). Statistical analysis of the weather impact on robusta coffee yield in Vietnam. *Frontiers in Environmental Science* 10: 820916. <https://doi.org/10.3389/fenvs.2022.820916> Licence CC BY. Read: full text.
- Jayakumar M, Rajavel M (2017). Coffee yield forecasting using climate indices based agrometeorological model in Kerala. *MAUSAM* 68: 309–316. <https://doi.org/10.54302/mausam.v68i2.633> Read: full text.
- Luong VV, Bui DH (2025). Determining an appropriate time scale and lag time to predict coffee yield at the local scale based on vegetation health index and meteorological drought indices. *Journal of Agricultural Meteorology* 81: 171–183. <https://doi.org/10.2480/agrmet.D-24-00055> Read: full text.
- Rigden AJ, Ongoma V, Huybers P (2020). Kenyan tea is made with heat and water: how will climate change influence its yield? *Environmental Research Letters* 15: 044003. <https://doi.org/10.1088/1748-9326/ab70be> Licence CC BY. Read: full text.
- Skocaj DM (2015). *Improving sugarcane nitrogen management in the Wet Tropics using seasonal climate forecasting.* PhD thesis, James Cook University; chapter 2 is Skocaj DM, Everingham YL (2014), Identifying climate variables having the greatest influence on sugarcane yields in the Tully mill area, *Proceedings of the Australian Society of Sugar Cane Technologists* 36. <https://doi.org/10.25903/785t-qt73> (DataCite DOI, checked on DataCite). Read: chapter 2.
