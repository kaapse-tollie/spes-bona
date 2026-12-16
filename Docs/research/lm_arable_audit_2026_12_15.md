# Arable land in Lourenço Marques and Gaza’s share in 1836

15 December 2026

## Executive Summary

**Test 48 regional levels if the starting workforce is retained.** Spes Bona (SB) sets 32 against Vanilla’s 80 [1, lines 1443–1455], [2, lines 1358–1369]. The opening save gives Gaza 29, of which one is already a maize farm, and Portugal three [3, “Opening capacity”]. Two independent calculations converge near 48 for the whole region. Its five neighbours’ pooled density implies 48.25 [1, regional comparison below], [4, province colours]. Gaza needs an estimated 43 of those 48 to accommodate its opening peasants and unemployed workers [3, “Opening capacity”], [5, line 13], [6, line 28]. This is a balance test. The historical evidence cannot distinguish 40 from 48.

## Introduction

The decision concerns `STATE_LOURENCO_MARQUES` as a whole. In Victoria 3, crops and cattle draw on shared land and subsistence buildings use the remainder [7, lines 717, 849]. I therefore assess long-run capacity for mixed farming, separately from hectares sown, one season’s harvest and the extent of effective historical rule.

## Research Approach

This targeted review on 15 December 2026 used English and Portuguese web searches for Delagoa Bay food production, nineteenth-century rainfall, Limpopo soils and *zoneamento agrário*. I checked the Nottingham manuscript against the Nature record, followed the drought debate through Wiley, and consulted FEWS NET and FAO’s proceedings archive. I independently counted provinces and map pixels in SB and compared the installed Vanilla files. The opening observations come from the separate save audit [3, “Opening capacity”].

## Evidence synthesis

### What the land could support

Hannaford’s synthesis identifies maize as a staple at Maputo Bay by the 1820s and substantial cattle concentrations there [8, “American crops, African agents”, Fig. 4 and “Domestic and wild animals”, Fig. 5]. Evidence is especially dense along the coast [8, “Tracing food systems in the African past”, Fig. 1]. These observations support both activities without quantifying inland acreage.

Nash, Hannaford and Direito reconstruct rainfall from over 5,700 observations across 21 archives [9, abstract]. They dispute the extension of drought through 1836, placing its southern end in 1834–35 [9, Sec. 3.2.1]. Their South series classifies 1835–36 as normal and leaves 1836–37 unclassified [9, Table 5, South]. Later exports through Inhambane and Lourenço Marques after a wet year contrast with scarcity at Inhambane in 1862 [9, Sec. 3.2.2]. I would give little weight to any one season when setting permanent capacity.

Modern evidence helps distinguish landscapes. Central and northern Gaza’s dry interior receives roughly 400–600 mm annually and supports sorghum, millet and livestock, while the mid-elevation Manica zone receives 1,000–1,200 mm [10, p. 12, R3–R4]. Coastal districts and the Limpopo lowlands support a wider crop mix [10, p. 11, R2]. At Chókwè a reconnaissance survey using 89 soil auger observations found fertile river margins despite high dryland risk [11, “Study area” and “Methodology”, “Soil Survey”]. Its large irrigation scheme makes contemporary cropped area a poor proxy for 1836 [11, “Study area”]. The dry interior deserves a discount for unreliable cropping, but counting it as unusable would omit grazing.

### Geographic and regional comparison

Both maps list the same 42 provinces [1, line 1446], [2, line 1361]. SB gives Portugal only `x54CDC5`, the sole prime province, and Gaza the other 41 including the Inhambane pair [1, lines 1446–1451], [12, lines 3405–3421]. The region extends north towards the Vanilla Chimoio mine hub [1, line 1452], [4, colour `x89F9FC`], [13, lines 3019–3023]. Modern Gaza Province alone is too narrow a proxy.

I matched each listed RGB colour to `provinces.png` and counted every land region sharing a horizontal or vertical pixel edge with Lourenço Marques [1, province lists below], [4, map raster]. The last column scales each neighbour’s capacity to the same map footprint. Pixels measure relative map size, with no claim of equal real-world area.

| SB region and definition | Levels | Pixels counted [4] | Levels per 9,660 pixels |
|---|---:|---:|---:|
| Lourenço Marques [1, lines 1443–1455] | 32 | 9,660 | 32.0 |
| Zambezi [1, lines 1137–1148] | 60 | 18,135 | 32.0 |
| Northern Transvaal [1, lines 1514–1524] | 24 | 4,986 | 46.5 |
| Zululand [1, lines 1223–1235] | 12 | 2,266 | 51.2 |
| Zambezia [1, lines 1107–1119] | 70 | 10,207 | 66.2 |
| East Transvaal [1, lines 1492–1503] | 35 | 4,648 | 72.7 |

From the table, pooling all five gives 201 × 9,660 / 40,242 = 48.25 [1], [4]. Excluding the two densest as a sensitivity check gives 96 × 9,660 / 25,387 = 36.53 [1], [4]. Thus 32 matches the sparsest neighbour, while restoring 80 would exceed even the densest. These figures express the mod’s relative scale, without assuming the neighbours are historically correct.

## Discussion and implications

The opening save records 140,000 peasants and 69,150 unemployed workers in Gaza [3, “Opening capacity”]. Holding other jobs fixed, 209,150 workers need 42 subsistence levels at 5,000 places each, plus one level for the maize farm [5, lines 1–14], [14, lines 2760–2774]. With the port weighted at five, I model Gaza’s share as 41/46 rounded to the nearest level [6, line 28], [12, lines 3405–3421]. That reproduces the observed initial split [3, “Opening capacity”]. Alternative splits are projections.

| Regional levels | Gaza / Portugal | Gaza subsistence places | Gap against 209,150 workers |
|---:|---:|---:|---:|
| 32 observed [3, “Opening capacity”] | 29 / 3 | 140,000 | 69,150 short |
| 40 modelled | 36 / 4 | 175,000 | 34,150 short |
| 48 modelled | 43 / 5 | 210,000 | 850 spare |
| 80 with SB weights | 71 / 9 | 350,000 | 140,850 spare |

Vanilla does not designate a prime province here [2, lines 1358–1369]. Its actual split is outside the last row’s assumptions. Raising the regional value also increases Portuguese capacity.

## Limitations and evidence gaps

The named opening save is labelled 0.22.5 [3, “Opening capacity”]. SB’s region, province raster, ownership and starting buildings are unchanged between revisions `bf077cc` and `4448dd4` [1], [4], [12], [14]. The save cannot establish how a fresh start would distribute a revised total. Neither a soil survey nor a job ceiling measures sustainable nineteenth-century population. Confidence is high in the current counts, moderate in the direction of change at fixed workforce and low in any unique historical number.

## Recommendations

1. Test **48** with the existing workforce, checking both owners’ actual split, employment and subsistence staffing. A ceiling with only 850 spare places leaves little room for growth.
2. If the population estimate changes, recalculate the labour requirement first. Use **40** as a lower comparison for a drier region. Avoid raising capacity solely to guarantee employment or restoring **80** by default.

## References

[1] Spes Bona, [Sub-Saharan African state regions](../../map_data/state_regions/04_subsaharan_africa.txt), rev. `4448dd4`, v0.22.6.

[2] Paradox Development Studio, *Victoria 3*, v1.15.3, [Sub-Saharan African state regions](file:///Users/depro/Library/Application%20Support/Steam/steamapps/common/Victoria%203/game/map_data/state_regions/04_subsaharan_africa.txt).

[3] Spes Bona, [Gaza save diagnostics](lm_gaza_save_diagnostics_2026_12_15.md), 15 Dec. 2026, named checkpoint `start-sb-22-5_1836_01_01.v3`.

[4] Spes Bona, [Province raster](../../map_data/provinces.png), rev. `4448dd4`.

[5] Paradox Development Studio, *Victoria 3*, v1.15.3, [Subsistence production methods](file:///Users/depro/Library/Application%20Support/Steam/steamapps/common/Victoria%203/game/common/production_methods/12_subsistence.txt).

[6] Paradox Development Studio, *Victoria 3*, v1.15.3, [Defines](file:///Users/depro/Library/Application%20Support/Steam/steamapps/common/Victoria%203/game/common/defines/00_defines.txt), `SPLIT_STATE_PRIME_LAND_WEIGHT`.

[7] Paradox Development Studio, *Victoria 3*, v1.15.3, [English game concepts](file:///Users/depro/Library/Application%20Support/Steam/steamapps/common/Victoria%203/game/localization/english/concepts_l_english.yml).

[8] M. J. Hannaford, “Deep histories of food systems in eastern Africa and current patterns of food insecurity,” *Nature Food*, vol. 4, no. 11, pp. 949–960, 2023, [doi.org/10.1038/s43016-023-00879-7](https://doi.org/10.1038/s43016-023-00879-7). [Accepted manuscript consulted](https://nottingham-repository.worktribe.com/OutputFile/48991817).

[9] D. J. Nash, M. J. Hannaford and B. Direito, “Annual and Seasonal Rainfall Variability in Mozambique During the Nineteenth Century,” *International Journal of Climatology*, vol. 46, no. 14, Art. no. e70578, 2026, [doi.org/10.1002/joc.70578](https://doi.org/10.1002/joc.70578). [Publisher text](https://rmets.onlinelibrary.wiley.com/doi/10.1002/joc.70578).

[10] Famine Early Warning Systems Network, [*Mozambique Staple Food Market Fundamentals*](https://fews.net/southern-africa/mozambique/market-fundamentals/january-2019), Sep. 2018, [report](https://fews.net/sites/default/files/documents/reports/MFR_Mozambique_edited_formatted_20181108_508%20Compliant.pdf).

[11] J. Timberlake, [“Livestock production systems in Chokwe, southern Mozambique,”](https://www.fao.org/4/x5491e/x5491e0r.htm) in [*African Forage Plant Genetic Resources, Evaluation of Forage Germplasm and Extensive Livestock Production Systems*](https://www.fao.org/4/x5491e/x5491e00.htm), B. H. Dzowela, Ed., Addis Ababa, Ethiopia, International Livestock Centre for Africa, 1988, unpaginated FAO edition.

[12] Spes Bona, [State ownership](../../common/history/states/00_states.txt), rev. `4448dd4`.

[13] Paradox Development Studio, *Victoria 3*, v1.15.3, [Hub names](file:///Users/depro/Library/Application%20Support/Steam/steamapps/common/Victoria%203/game/localization/english/hub_names_l_english.yml).

[14] Spes Bona, [Sub-Saharan African starting buildings](../../common/history/buildings/04_subsaharan_africa.txt), rev. `4448dd4`.
