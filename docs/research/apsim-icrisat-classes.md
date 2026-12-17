# Maturity classes for sorghum, pearl millet and common bean: APSIM cultivar files and ICRISAT day classes

Research note, 13 Dec 2026, made for item 4 of "Not decided" in [decision 0018](../decisions/0018-maturity-classes.md) after Pete's ruling "Keep fixed, search": the single lengths stay until a class rule is chosen. It follows [Maturity classes](maturity-classes.md), sections 2 to 4. Nothing here is built.

**Status:** Research note, 13 Dec 2026. Read only; nothing in the repository was changed. Pending expert review. It follows `docs/research/maturity-classes.md` (sections 2 to 4 and the not-found list) and does not repeat what that note found.

## Summary

- **APSIM Next Gen (ApsimX) has a sorghum model but no pearl millet and no common bean model.** The only millet and bean items in the repository are toolbar icons.
- **ApsimX sorghum has no African cultivars.** Its 27 cultivars are all in a folder called "Australia". Three of them are generic classes named `early`, `medium` and `late`.
- **APSIM Classic (repository APSIM710) has millet, navy bean and French bean.** The millet cultivars come from ICRISAT Patancheru, India. The navy bean cultivars are Australian and American, plus one Colombian entry tuned at CIAT.
- **ICRISAT-sourced day classes were found for sorghum and pearl millet in eastern and southern Africa** (Orr et al. 2020, Table 5 notes), and a three-way West African millet class in days (Bezançon et al. 2009, as cited by Faye et al. 2022).
- **No formal class definition for common bean was found in a readable source.** PABRA says only that its improved varieties mature in 65 to 90 days.
- All thermal times below are worked out by this note from the model files (*computed*). They assume a constant daily mean temperature. The method is in section 4.

## 1. Sorghum

### 1.1 Table

| Cultivar or class | Days or thermal time | Region | Source | Read |
|---|---|---|---|---|
| APSIM `early` | TTEndJuvToInit 114. *Computed*: sowing to flowering 688 (base 11, optimum 30), flowering to maturity 761 (base 5.7, flat above 23.5). Flowering 47 days, maturity 90 days at 26 °C; 64 and 110 days at 22 °C. *Base-10 equivalent* 1,430 at 26 °C, 1,320 at 22 °C | Australia (generic class) | ApsimX `Models/Resources/Sorghum.json`; same values in APSIM Classic `Model/Sorghum.xml` | Whole cultivar list and phenology section |
| APSIM `medium` | TTEndJuvToInit 157. *Computed*: 770 + 761. 52 and 95 days at 26 °C; 71 and 118 at 22 °C. Base-10 1,520 (26 °C), 1,410 (22 °C) | Australia (generic) | Same | Same |
| APSIM `late` | TTEndJuvToInit 201. *Computed*: 853 + 761. 58 and 101 days at 26 °C; 79 and 125 at 22 °C. Base-10 1,610 (26 °C), 1,500 (22 °C) | Australia (generic) | Same | Same |
| Buster (default hybrid) | TTEndJuvToInit 160 (Classic), so the same as `medium` within 5 °Cd | Australia | Same | Same |
| CSH13R | TTEndJuvToInit 228, leaf initiation 23.2. *Computed*: 105 days at 26 °C, 131 at 22 °C | India (hybrid; origin from the name, not stated in the file) | Same | Same |
| M35-1 | TTEndJuvToInit 252, leaf initiation 26.1. *Computed*: 112 days at 26 °C, 141 at 22 °C | India (post-rainy variety; origin from the name, not stated in the file) | Same | Same |
| Other 21 cultivars | Australian and US hybrids (Pioneer, Dekalb, Texas lines, NUS lines). Flowering to maturity 695 to 810 | Australia, USA | Same | Same |
| Early, ESA lowlands | 90 to 110 days field duration | Ethiopia, Tanzania, Uganda, Kenya: improved varieties | Orr et al. 2020, Table 5 note a | Full text, Table 5 and notes |
| Medium, ESA lowlands | 111 to 125 days | Same | Orr et al. 2020, note b | Same |
| Late, ESA lowlands | more than 125 days | Same | Orr et al. 2020, note c | Same |
| Early / medium / late, Ethiopian highlands | 120 to 130; 131 to 150; more than 150 days | Ethiopian highlands | Orr et al. 2020, notes a to c | Same |
| Shares of improved varieties | Early 46 of 70 (66 %), medium 11 (16 %), late 13 (19 %) | Four ESA countries | Orr et al. 2020, Table 5 | Same |
| Early / intermediate / late (no region) | 90 to 110; 111 to 140; more than 140 days | General; cited from an FAO chapter | Zabuloni et al. 2026, citing Wani 2012 and Kulkarni and Patil 2015 | Introduction sentence only (via the web page). Wani 2012 itself is a PDF and was not read |

Notes.

- The APSIM classes differ only by when the plant stops being juvenile. The three classes are about 80 °Cd apart before flowering and identical after it. At 26 °C that is about 5 to 6 days per step; at 22 °C about 7 to 8 days.
- **The APSIM classes are much closer together than the ESA day classes.** Early to late spans about 11 days at 26 °C in APSIM, against about 30 days between the class midpoints in Orr et al.
- Day length matters little in these calculations. Moving from 12.3 to 13.0 hours adds about 1 day.
- The Orr et al. classes come from national variety registers and ICRISAT breeders (the paper's section 2.2.7). They define days for improved varieties, not landraces.

### 1.2 Verdict: partly

- **Day classes: yes, for eastern and southern Africa.** Orr et al. 2020 give three classes with ICRISAT input. The numbers that would be used are early 90 to 110 days (midpoint 100), medium 111 to 125 (midpoint 118) and late more than 125 (130 as a working value), with 120 to 130, 131 to 150 and more than 150 for the Ethiopian highlands. The present fixed 95 days sits inside the early class.
- **Thermal classes: no African source.** APSIM's generic early, medium and late classes are Australian. They could serve as a model for the shape of the classes (the same grain-fill length, longer vegetative phase), but not for the size of the steps.
- No extra-early class was found for sorghum in any source read.

## 2. Pearl millet

### 2.1 Table

| Cultivar or class | Days or thermal time | Region | Source | Read |
|---|---|---|---|---|
| ApsimX | No millet model. Only an icon (`ApsimNG/Resources/LargeImages/Millet.png`) | | ApsimX repository tree | Full file list |
| BJ104 | Emergence to end of juvenile 239.4, flag leaf to flowering 66.1, flowering to maturity 457 (base 10, optimum 33). *Computed* sowing to maturity 1,116 °Cd; 71 days at 26 °C, 94 at 22 °C | India (ICRISAT Patancheru data) | APSIM Classic `Model/Millet.xml`; module documentation `Millet.html` | Whole main-stem section, cultivars, phenology code in `Millet.for`, documentation text |
| RCB-IC 911 | Same as BJ104 except flag to flowering 47.4. *Computed* 1,098; 70 and 93 days | India | Same | Same |
| WRajPop | Flag to flowering 61.0. *Computed* 1,111; 71 and 94 days | India | Same | Same |
| HHB 67 | Emergence to end of juvenile 199.4, flag to flowering 77.8. *Computed* 1,075; 68 days at 26 °C, 91 at 22 °C | India (extra-early hybrid; class from general knowledge, not from the file) | Same | Same |
| MH179 | Juvenile 225, photoperiod sensitivity 186, flag to flowering 225, flowering to maturity 608. *Computed* 1,407; 89 and 118 days | India | Same | Same |
| ZATIB | Juvenile 360, flowering to maturity 600. *Computed* 1,455; 92 and 122 days | Not stated in the file; a web search found no variety of this name | Same | Same |
| Early, West Africa | 70 to 90 days sowing to harvest | West Africa (landraces, Niger) | Bezançon et al. 2009, as cited by Faye et al. 2022 | Faye et al.: methods sentence. Bezançon et al. (closed) not read |
| Semi-late, West Africa | 90 to 120 days | Same | Same | Same |
| Late, West Africa | 120 to 180 days | Same | Same | Same |
| Souna (early) and Sanio (late) types | Flowering 50 to 60 days (Souna) and 80 to 110 days (Sanio) after planting | Senegal | Diack et al. 2020 | Background sentence only |
| Early, ESA | 60 to 70 days | Ethiopia, Tanzania, Uganda, Kenya: improved varieties | Orr et al. 2020, Table 5 note d | Full text, Table 5 and notes |
| Medium, ESA | 80 to 90 days | Same | Orr et al. 2020, note e | Same |
| Late, ESA | more than 90 days | Same | Orr et al. 2020, note f | Same |
| Shares of improved varieties | Early 22 of 43 (51 %), medium 2 (5 %), late 19 (44 %). Millets here include finger millet; 16 of the 19 late varieties are in Ethiopia | Same | Orr et al. 2020, Table 5 | Same |

Notes.

- The APSIM millet cultivars are Indian. In the tropics their photoperiod term is zero, because day length (about 12.3 to 12.9 hours with twilight) stays at or below the model's base of 12.9 hours. At 13.2 hours they take about 3 to 4 days longer.
- The Orr et al. classes leave a gap between 70 and 80 days.
- The West African classes describe landraces, many of them sensitive to day length. They are not a class set for the improved, day-neutral millet the pipeline's fixed length is meant for.

### 2.2 Verdict: partly

- **Day classes: yes, two sets, but they do not agree.** ESA improved varieties: early 60 to 70, medium 80 to 90, late more than 90 days (Orr et al. 2020). West African landraces: early 70 to 90, semi-late 90 to 120, late 120 to 180 (Bezançon et al. 2009, not read directly).
- **Numbers that would be used** for improved, day-neutral millet: early 65 days and medium 85 days (ESA midpoints). The present fixed 90 days is at the top of the ESA medium class and the top of the West African early class.
- **Thermal classes from APSIM: partly.** Indian early types need about 1,100 °Cd above 10 °C (optimum 33 °C) from sowing to maturity; MH179 and ZATIB about 1,400 to 1,450. The earlier note's Sahel varieties (72 to 82 days, about 1,350 to 1,500) fall between the two groups. None of the APSIM millet cultivars is African.

## 3. Common bean

### 3.1 Table

| Cultivar or class | Days or thermal time | Region | Source | Read |
|---|---|---|---|---|
| ApsimX | No common bean model. Only an icon (`ApsimNG/Resources/LargeImages/Bean.png`). Mungbean, soybean, chickpea and peanut exist | | ApsimX repository tree | Full file list |
| rainbird (default) | Emergence to end of juvenile 340, then 50, 25, 30, 445 and 25 to maturity (base 9, optimum 25, maximum 37). *Computed* sowing to maturity 962 °Cd; 108 days at 18 °C, 75 at 22 °C | Australia (navy bean) | APSIM Classic `Model/Navybean.xml` (Plant module) | Header comments, phase list, temperature table, all six cultivars |
| rb_long | Juvenile 500. *Computed* 1,122; 126 days at 18 °C, 87 at 22 °C | Australia (a long variant of rainbird) | Same | Same |
| rb_short | Juvenile 250. *Computed* 872; 98 and 68 days | Australia (short variant) | Same | Same |
| sirius | Juvenile 330, flowering to grain fill 100, grain fill 422.5. *Computed* 1,000; 112 and 78 days | Australia | Same | Same |
| othello | Juvenile 125, grain fill 287. *Computed* 614; 69 and 48 days | USA (pinto; origin from general knowledge, not the file) | Same | Same |
| caucaya | Juvenile 300. *Computed* 922; 103 days at 18 °C, 72 at 22 °C. File comment: made at CIAT in April 2004 from rb_short, "tinkering to make crop earlier and increase HI" | Colombia | Same | Same |
| Simba (French bean) | Germination to emergence 100, to flowering 529, to pod growth 185, pod filling 265 (base 5, optimum 25 to 35). *Computed* 1,079; 84 days at 18 °C, 65 at 22 °C | Australia (Gatton trials; a snap bean) | APSIM Classic `Model/FrenchBean.xml` | Phenology section |
| PABRA improved varieties | "mature early in 65 to 90 days" | Africa | PABRA 2022 | CGSpace landing page only |
| *Beyond the two requested sources:* CIAT growth habits in DSSAT | Photothermal days, sowing to physiological maturity: Andean habit 1 56.4; habit 2 61.4; habit 3 64.9; habit 4 71.4; Mesoamerican habit 1 58.4; habits 2 and 3 65.4. *Computed* days at 20 °C: 78, 86, 91, 100, 82, 92; at 18 °C: 91, 99, 105, 116, 95, 106 | Generic (no region) | DSSAT `BNGRO048.CUL`, `.ECO`, `.SPE` | Whole cultivar file, ecotype file, phenology section of the species file |
| DSSAT Canadian Wonder, Redkloud | 56.9 and 56.4 photothermal days; *computed* 79 days at 20 °C | Grown in East Africa (not stated in the file) | Same | Same |

### 3.2 Verdict: no for the requested sources, partly with DSSAT

- **APSIM: no.** There is no common bean model in ApsimX. The Classic navy bean cultivars are Australian, plus one American and one Colombian. They are not a class set.
- **CIAT/PABRA: no class definition found** in anything that could be read. The 65 to 90 days from PABRA is a range for improved varieties, not a class set.
- **If a class set is wanted now, the DSSAT growth-habit entries come closest.** They tie the CIAT growth habits to cycle length: bush determinate (habit 1) about 56 to 58 photothermal days, indeterminate bush and semi-climbing (habits 2 and 3) about 61 to 65, climbing (habit 4) about 71. At 20 °C that is about 80, 90 and 100 days. The file gives no source for these entries, so treat them as weak evidence, like the uncited Kenyan maize entries in the earlier note.

## 4. How the thermal times were worked out

All values marked *computed* use the model's own rules at a constant daily mean temperature (no daily range). The calculation was a one-off script, not kept in this repository.

- **Sorghum (ApsimX and Classic use the same rules).** Final leaf number = (100 + TTEndJuvToInit + photoperiod term) ÷ 21.6 + 4, kept between 10 and 40. Emergence to flag leaf = (leaf number − 4.5) × 41 + 3.5 × 20. Add flag leaf to flowering (170 unless the cultivar says otherwise) and sowing-depth emergence (15 + 0.6 × depth in mm; 50 mm assumed). These run on base 11, optimum 30. Flowering to maturity (761) runs on a second scale: base 5.7, rising to 17.8 per day at 23.5 °C and flat above. Germination taken as 1 day. Photoperiod term: 11.5 °Cd per hour above 11.5 hours; 12.3 hours assumed (near the equator, twilight included).
- **Pearl millet (Classic `Millet.for`, main stem only).** Emergence = 10.7 + 1.17 × depth (30 mm assumed). Final leaf number = (germination to floral initiation thermal time) ÷ 27.2 + 4. Emergence to flag = 1.5 × 62 + (leaf number − 2) × 36.4. Photoperiod adds sensitivity × hours above 12.9. Base 10, optimum 33, for all phases.
- **Navy bean (Classic Plant module).** Germination to emergence 15 + 0.8 × depth (40 mm assumed), then the six phase targets in the file. Base 9, optimum 25, maximum 37. No day-length effect: every photoperiod table in these cultivars is flat.
- **DSSAT bean.** Sowing to physiological maturity = PL-EM (ecotype) + EM-FL + FL-SD + SD-PM. Photothermal days were turned into days with the linear rise from the base to the first optimum in the species file: vegetative 5 to 27 °C, early reproductive 5 to 24 °C, late reproductive 6 to 25 °C. Day-length delays (PPSEN up to 0.05) were ignored; they add a few per cent near 12.5 hours.
- **Base-10 equivalents** = days × (T − 10). They are rough. Each model has its own base (11, 10, 9 or 5 °C), so a base-10 total for one cultivar changes with temperature, by about 8 % for sorghum between 22 and 26 °C.

## 5. Not found

- **African cultivars in any APSIM file.** None in ApsimX sorghum (all Australian) or its validation sets (Australian sites). None in Classic millet or bean, except one Colombian bean tuned at CIAT. ZATIB's origin is unknown.
- **ICRISAT four-class definitions (extra-early, early, medium, late) for Africa.** None found in a readable source. A search-engine extract of the ICRISAT pearl millet manual (Patancheru, India) shows four classes in days, but the manual is a PDF and was not read. Do not cite those numbers.
- **ICRISAT target product profiles for eastern and southern Africa.** A repository record says there are six sorghum and four pearl millet market segments. The profiles are in a Microsoft Teams folder that is not public.
- **HOPE project reports and ICRISAT variety catalogues** (Mgonja et al. 2005 for sorghum in SADC; the West African regional variety catalogue) with days per class. Only titles, or PDFs not opened.
- **Wani 2012** (FAO sorghum chapter): PDF, not read. Known only as cited by Zabuloni et al. 2026.
- **Bezançon et al. 2009:** closed; known only as cited by Faye et al. 2022.
- **Common bean class definitions** from CIAT or PABRA, and the Tanzanian bean variety catalogue (PDF).
- **Seyoum et al. 2017 and Akinseye et al. 2020:** not retried (closed, as the earlier note records).
- **Zabuloni et al. 2025** (*Food and Energy Security*, review of early maturity in sorghum): the publisher's page refused access.

## References

Each DOI was checked on Crossref on 13 Dec 2026: it resolves and the title, journal and first authors match. Open-access papers were read as text from the Europe PMC full-text service or the publisher's web page. No PDFs were downloaded and no repository was cloned.

**Model files** (read as raw text from GitHub on 13 Dec 2026)

- APSIM Initiative. ApsimX (APSIM Next Generation), branch `master`, commit `f424c1a5f1`. Files `Models/Resources/Sorghum.json`, `Models/PMF/Organs/SorghumLeaf.cs` (final leaf number line only), and the repository file list. <https://github.com/APSIMInitiative/ApsimX> No DOI. Read: whole sorghum cultivar list, phenology and leaf parameter sections; the file list for millet and bean.
- APSIM Initiative. APSIM Classic (repository APSIM710), branch `master`, commit `1a5379b970`. Files `Model/Sorghum.xml`, `Model/Millet.xml`, `Model/Millet/Millet.for`, `Model/Navybean.xml`, `Model/FrenchBean.xml`, `Documentation/Model,CropandSoil/CropModuleDocumentation/Millet.html`. <https://github.com/APSIMInitiative/APSIM710> No DOI. Read: all cultivars and the phenology constants in each XML; the leaf-number and photoperiod code in `Millet.for`; the scope, history and phenology sections of the millet documentation.
- DSSAT cropping system model, branch `develop`, commit `25c93b9a2f`. Files `Data/Genotype/BNGRO048.CUL`, `BNGRO048.ECO`, `BNGRO048.SPE`. <https://github.com/DSSAT/dssat-csm-os> No DOI. Read: whole cultivar and ecotype files; the phenology section of the species file.

**Papers and reports**

- Bezançon G, Pham JL, Deu M, Vigouroux Y and others (2009; online 2008). Changes in the diversity and geographic distribution of cultivated millet (*Pennisetum glaucum* (L.) R. Br.) and sorghum (*Sorghum bicolor* (L.) Moench) varieties in Niger between 1976 and 2003. *Genetic Resources and Crop Evolution* 56: 223–236. <https://doi.org/10.1007/s10722-008-9357-3> Closed. Not read; cited through Faye et al. 2022.
- Diack O, Kanfany G, Gueye MC, Sy O and others (2020). GWAS unveils features between early- and late-flowering pearl millets. *BMC Genomics* 21: 777. <https://doi.org/10.1186/s12864-020-07198-2> CC BY 4.0. Read: sentences on flowering classes (Europe PMC full text, searched for day ranges).
- Faye A, Barnaud A, Kane NA, Cubry P and others (2022). Genomic footprints of selection in early- and late-flowering pearl millet landraces. *Frontiers in Plant Science* 13: 880631. <https://doi.org/10.3389/fpls.2022.880631> CC BY 4.0. Read: the plant-material sentence on cycle classes and its reference (Europe PMC full text, searched for day ranges).
- Orr A, Schipmann-Schwarze C, Gierend A, Nedumaran S and others (2020). Why invest in research and development for sorghum and millets? The business case for East and Southern Africa. *Global Food Security* 26: 100458. <https://doi.org/10.1016/j.gfs.2020.100458> Open on Europe PMC (PMC7726312). Read: section 2.2.7, the results on food security, Table 5 and its notes, and the references for the variety data.
- PABRA (2022). *PABRA and the power of beans in Africa: 25 years of transformation*. CIAT, Nairobi. <https://hdl.handle.net/10568/121077> No DOI. CC BY-NC 4.0. Read: CGSpace landing page only.
- Zabuloni BL, Shimelis H, Tesfamariam SA (2026). The effect of maturity period on grain yield, biomass production, and harvest index in sorghum. *Agronomy* 16: 610. <https://doi.org/10.3390/agronomy16060610> CC BY 4.0. Read: the sentence giving maturity classes and its two references (publisher's web page).

**Pages checked that gave no class numbers**

- ICRISAT. Pearl millet overview. <https://icrisat.org/crops/pearl-millet/overview> Names an early-maturing and a medium-to-late segment; no days.
- ICRISAT (2021). Target product profiles of ICRISAT mandate crops in Eastern and Southern Africa (MEL record). <https://mel.cgiar.org/innovation/getinnovationview/id/810> Counts market segments only.
- PABRA (2026). Developing and scaling breakthrough bean varieties across Africa. <https://www.pabra-africa.org/developing-and-scaling-breakthrough-bean-varieties-across-africa/> Target "~20% earlier"; no days.
- Obilana AB (1998). Sorghum improvement. *International Sorghum and Millets Newsletter* 39: 4–17. <https://oar.icrisat.org/1671/> Repository summary only; no days.
