# How many arable levels belong in Lourenço Marques and Zambezia?

15 December 2026 · Spes Bona · Research calculation for the 1836 start

## Executive summary

**Keep Lourenço Marques (LM) at 32 for the first population test. Include Zambezia in the arable comparison, but decide the distribution of its land before reducing its 70 levels.** Those are the two present caps [1, lines 1107–1119, 1443–1455]. Using the August method on consistent boundaries gives **29 and 27** respectively [2, August, LM and ZAM]. My revised method gives **39 and 43** on its own scale, or **29 and 32** if the other 16 SB regions keep their current combined weight [2, revised, LM and ZAM]. The second pair answers the question of comparability with existing SB.

The most serious problem is the treatment of unobserved crops. In the middle blended run, removing the assumed extra crop output cuts the old crop index by **74% in LM and 69% in Zambezia** before recalibration [3, LM and ZAM], [4, August, median, blended]. I would retire that adjustment. A separate [owner check](mozambique_1836_decisions_2026_12_15.md) shows why the research results alone cannot set playable caps [5, ZAM, working, 32 and 43].

## Introduction

The population scope already covered `STATE_ZAMBEZIA`, `STATE_ZAMBEZI` and `STATE_MOCAMBIQUE` [6, lines 71–82]. The 17-region resource guide included LM and `STATE_ZAMBEZI`, the Zimbabwe proxy [7, lines 12, 50–63], [8, lines 374–384]. Zambezia in Mozambique is the proposed eighteenth resource region. This review concerns arable levels alone.

SB previously moved from 48 in LM through a research estimate of 24 (16–33) to a gameplay choice of 32 for the territory south of the Pungwe [9, line 345], [10, line 69]. The population brief placed parts of Manica and Sofala here [11, lines 38, 58]. The actual resource geometry stopped at Maputo city, Maputo province, Gaza and Inhambane [8, lines 374–381]. Correcting that omission is independent of the choice of formula.

## Research approach

On 15 December I compared the archived extraction and calibration notebooks with the derived files, current game definitions and installed Vanilla caps [12, lines 99–193, 261–305, 320–410], [13, lines 150–182, 221–348, 350–484, 557–586], [14, comparator and source columns]. I checked the MapSPAM distribution, GADM boundaries, HYDE data and paper, Global Pasture Watch records, the PLOS methods study and Mozambican agricultural tables. This was a targeted replication. For regions outside Mozambique I reused the archived crop and grazing measurements, then recalculated scores, denominators and caps.

**Replication check.** All 44 comparator caps matched the installed map [14, installed_vanilla_arable_cap and source locations], [15, state definitions]. The 17 × 3 × 3 output runs reproduced all 153 rounded values and differed by less than 0.00000001 before rounding [16, all rows except gross_feed_support_diagnostic]. The additional 51 feed diagnostics have no vote in the median [13, lines 557–582]. The sum of the 17 raw recommendations was 371 [3, August SB, original_median]. The earlier proposal after adjustments was 379 and the implemented total 383 [10, line 116].

### Comparable geography

I used GADM 4.1 polygons and modern district names as approximations [17, MOZ, ADM1–2]. The same Pungwe convention guides the population estimates, whose historic units cannot match those polygons exactly [11, lines 38, 58]. All areas and agricultural quantities come from geographical data. Game map pixel counts play no part.

| Group | Included once in the main calculation | Land, million ha [18, ha] |
|---|---|---:|
| S | Maputo city and province, Gaza, Inhambane | 16.78 |
| L | Gondola, Machaze, Manica, Mossurize, Sussundenga, Búzi, Chibabava, Machanga | 5.58 |
| N | Remaining Manica and Sofala, including Beira, Dondo and Nhamatanda | 7.48 |
| T | All Tete | 10.10 |
| Z | Chinde, Inhassunge, Mopeia, Morrumbala, Nicoadala, Namacurra and Maganja da Costa, including the Quelimane area | 3.86 |
| **LM = S + L** | Southern districts and the Save–Pungwe corridor | **22.36** |
| **ZAM = N + T + Z** | Northern corridor, Tete and the lower Zambezi | **21.43** |

X is Mocuba. R is the remainder of modern Zambézia Province outside Z and X. Keep both out of the main calculation to avoid encroaching on the neighbouring Mozambique region. G, U and B are subsets used to move Gondola and Manica, Nhamatanda and Dondo, or Búzi across the boundary [18, components]. The two “plus” cases include all Manica and Sofala on one side at a time. Never combine them.

### Repeating the extraction

* Use the three 2005 v3.2 MapSPAM global archives for physical area, production and aggregate value [19, global CSV files, systems I, H, L, S]. Join the 7,599 Mozambique cells per system by `cell5m`. For quotient r and remainder c on division by 4,320, assign the centre at longitude −180 + (c + ½)/12 and latitude 90 − (r + ½)/12 [20, lines 496–501]. Sum the 42 crop fields and use aggregate crop value once per system. Exclude combined systems to prevent duplication [12, lines 99–193, 261–305].
* Use HYDE cropland in 2016, and cropland and pasture for 1840, 1900 and 1930 [21, p. 927], [22, seven HYDE files]. Use the 2022 grassland class and grassland gross primary productivity (GPP) layers [23, dominant class, 2022], [24, annual GPP, 2022]. I matched SHA-256 values for the three crop archives, seven HYDE rasters and GADM package against the archive [22, all 11 rows], [25, source hashes]. I sampled regional windows of the two pasture products without hashing their full global files.
* I used a 0.05° grid from 29°E to 40°E and 27.5°S to 13.5°S. Select cell centres within polygons, use bilinear HYDE percentages divided by 100, nearest grass class and average raw GPP multiplied by 0.86 [12, lines 320–372]. Treat HYDE ≥255 and GPP ≥65,000 as missing, with no HYDE contribution from missing cells. Weight each strip by R² × longitude width in radians × absolute difference in sine of its bounding latitudes, R = 6,371,008.8 m. The polygon totals use WGS84 geodesic area.
* The re-extraction recovered 663,434 ha of MapSPAM crops in S and 1,050,722 ha of HYDE crops against 1,050,245 ha archived, a 0.045% difference in the latter [3, south_legacy and Lourenço Marques]. Both give 24 (16–33) [2, August, same rows]. The full-state rows labelled “Lourenço Marques” in the old panel retain the narrower geometry for replication only.

## Findings and evidence synthesis

### What August calculated

The following reconstruction uses the original coefficients [26, crop, coverage, pasture and equivalence rows], [27, commercial energy and value columns]. All crop and grazing scores use tonnes of wheat equivalent, abbreviated WET. They measure relative production capacity for the game.

1. For each of irrigated, high-input rainfed, low-input rainfed and subsistence crops, calculate **E** as the sum of crop tonnes × crop kcal/kg ÷ 3,320 [28, 42 crop rows]. Calculate **V** as crop value in 2004–06 international dollars ÷ 157.78 [12, lines 261–305], [26, equivalence constants]. Let A be summed physical crop hectares and H the larger of A and HYDE 2016 cropland, evaluated after aggregating each footprint [13, lines 150–182].
2. Apply weights 1 and 1 to the first two systems. In lower, middle and upper scenarios use 0.70/0.85/0.95 for low-input and 0.50/0.70/0.90 for subsistence [26, crop_productivity_weight]. Add **max(0, qH − A) × f × r** to each weighted sum [13, lines 266–312]. The three q values are 1.41876003, 1.79244659 and 2.08398693. The matching f values are 0.25, 0.50 and 0.75 [26, coverage and fallow]. Commercial reference rates r are 3.48843703 for energy and 8.77073941 for value, using all crops where commercial coverage falls below 5,000 ha [27, reference_method].
3. At each grid cell, take the larger of the maximum historical pasture share and presence of grass classes 1–3 [12, lines 337–356]. Within usable GPP, class 1 is managed. Class 2 at raw GPP ≥1,120 is productive natural grazing. Treat the rest as marginal [12, lines 345–361]. Sum **hectares × mean GPP × 0.01 × n × b × utilisation ÷ (0.47 × d)** across classes to obtain tropical livestock units (TLU) [13, lines 350–383]. GPP is in g carbon/m²/year. Net-to-gross fractions n are 0.49/0.56/0.63, above-ground shares b are 0.40/0.46/0.52 and annual feed d is 2.70/2.555/2.40 dry tonnes per unit [26, pasture_biology]. Utilisation is 0.080/0.124/0.225 for managed, 0.040/0.075/0.1575 for productive and 0.007/0.018/0.045 for marginal [26, pasture_sustainable_fraction].
4. Multiply TLU by 100 × 0.8225 ÷ 3,320 for energy or 100 × 0.47 × 2.70138 ÷ 157.78 for value [13, lines 384–406]. Use crop plus grazing for each axis. The blended score adds **√(crop E × crop V) + √(grazing E × grazing V)** [13, lines 407–447].
5. In each of nine runs divide the target score by the weighted median of comparator score per Vanilla level [13, lines 448–484]. Sort ascending and take the first value reaching half the total mapping-quality weight. The final denominator uses 44 unique external states and excludes local anchors [13, lines 90–103, 448–484]. Round half up, minimum one, then take the median across nine runs [13, lines 528–586]. Ranges below are scenario extrema.

For example, the middle blended LM result is (5,143,617 + 4,144) ÷ 177,682 = 28.97. Zambezia gives (4,703,929 + 7,793) ÷ 177,682 = 26.52 [4, August, median, blended].


### Where the model breaks down

**Crop coverage.** The three multipliers came from seven South African province comparisons [29, official_to_common_ratio]. I pooled the district inputs to match Mozambique’s census geography, then took the larger cropland measure once per row [18, S, L, N, T, Z, X and R]. The last column applies q = 1.79244659 before the partial fallow discount [26, median coverage].

| Census geography | H, ha [18, area and hyde] | 2009/10 cultivated ha [30, Table 1.2] | qH ÷ census, my calculation |
|---|---:|---:|---:|
| Four southern units | 1,050,722 | 971,846 | 1.94 |
| Manica + Sofala | 900,196 | 1,029,448 | 1.57 |
| Tete | 635,824 | 623,014 | 1.83 |
| Whole Zambézia Province | 1,244,091 | 1,071,170 | 2.08 |

The census year and treatment of fallow differ from the model [30, Table 1.2], [13, lines 266–348]. It is a check on scale. The broad discrepancy gives little support for transferring the multiplier. Further, the model discounts output already differentiated by production system, then prices unobserved residual land at a proportion of commercial productivity [13, lines 266–312]. At fixed weights, measuring 1 − blended crop score without residual ÷ blended score with residual gives **77.9%** for archived LM, **74.2%** for full LM and **68.8%** for Zambezia [3, respective system columns], [4, August, median, blended]. These are the effects of the assumption on the numerator. The denominator must also be recalculated.

**Patchy pasture observations.** The extraction retains usable GPP on 445,765 of 5,732,125 candidate hectares in LM and 711,760 of 5,306,986 in Zambezia [3, pasture_proxy_ha and GPP_retained_ha]. N and Z returned no usable overlap and three comparators also have zero retained area [18, N and Z], [3, external rows]. This is a property of the sampled layers and masks. It cannot establish an absence of grazing.

**Geographic uncertainty.** The source administrative resolution matters to MapSPAM allocations [31, abstract]. The 2019/20 district comparison puts Zambezia ahead 2.70 to one in small and medium farm maize and LM ahead 2.85 to one in cattle [32, “District assignments and quantities”]. The 2005 model gives only 378,269 versus 276,151 tonnes of maize, about 1.37 to one [18, maize]. Years and farm coverage differ. I use the evidence to check direction and retain both crop and grazing components. Applying the modern maize ratio to all farm output would give one crop too much influence.

### A revised calculation on the same panel

I applied these changes to **every** comparator, established SB region and test footprint.

1. Sum the four system outputs without an additional productivity reduction. Remove q and the priced residual. For either energy or value, use **output^(1 − α) × (H × reference rate)^α**. I use α = ½, the geometric mean of modelled output and a common yield applied to cropland. This is a judgement about how strongly modern investment should influence potential. It is explicitly variable in the sensitivity file [2, area exponent rows].
2. Retain the observed TLU calculation. Cap its sampled area at land minus H, reducing observed TLU proportionally if necessary. Only Bechuanaland needs that small correction [33, retained_fraction]. Define the missing area as **max(0, min(pasture proxy, land − H) − observed hectares)**. For Mozambique use missing class 1 hectares for the managed part, bounded by the gap. Elsewhere use the positive difference between archived managed area and sampled managed area, also bounded by the gap [34, managed category], [33, managed hectares]. Assign the remainder to marginal grazing. Use median positive comparator mean GPP for the respective categories, 1,317.676916 and 677.075908 [33, external rows]. The broader archived footprint and GPP samples use different resolutions, so part of the gap can be sampling error [34, pasture areas], [12, lines 320–372]. I also tested no filling and no pasture at all.
3. This changes middle TLU from 29,350 to 398,523 for LM and from 55,197 to 222,567 for Zambezia [3, old_tlu_median and adjusted_tlu_median]. These are feed-based equivalents. The middle blended denominator falls from 177,682 to 91,825 WET per level after all changes [4, both median blended rows]. Reuse the same nine-run aggregation.
4. For a comparison with SB’s existing balance, exclude both targets. The other 16 live caps sum to **351** and their revised median caps sum to **476** [3, anchor_SB_levels and adjusted_median], [10, lines 69, 116]. Multiply the revised medians by **351/476**. This optional step holds the other regions’ aggregate weight constant. It neither validates their individual caps nor proposes edits to them.

| Calculation | LM | Zambezia | Evidence |
|---|---:|---:|---|
| August formula, consistent boundaries | 29 (19–41) | 27 (16–39) | [2, August] |
| Revised formula, own scale | 39 (29–45) | 43 (31–50) | [2, revised] |
| **Revised, on existing SB scale** | **28.76** | **31.71** | [2, revised, scaled_median] |
| Same scale, observed GPP only | 29.00 | 31.98 | [2, observed GPP only] |
| Same scale, remove pasture | 29.63 | 32.67 | [2, no pasture] |
| Same scale, MapSPAM area alone | 28.06 | 34.62 | [2, SPAM area only] |
| Same scale, α = ¼ to ¾ | 22.24–34.65 | 25.41–37.66 | [2, area exponent] |
| Same scale, omit one country at a time | 27.77–29.38 | 30.20–31.97 | [2, omit rows] |

## Discussion and implications

**The balance constraint matters.** Thirteen comparators are in the USA, eight in Brazil and none in Africa [3, external, country]. Dropping the USA alone changes the raw medians to 21 and 23 [2, omit USA]. The smaller variation after normalisation reflects sensitivity shared with the 16 reference regions. Confidence is greater in the relative ordering under most boundaries than in the absolute caps.

| Alternative boundary on the same SB scale | LM | Zambezia | Evidence |
|---|---:|---:|---|
| Give Gondola and Manica to Zambezia | 25.81 | 35.39 | [2, revised, Gnorth] |
| Give Nhamatanda and Dondo to LM | 30.23 | 29.50 | [2, revised, Unorth_to_south] |
| Give Búzi to Zambezia | 28.02 | 32.45 | [2, revised, Bnorth] |
| Add Mocuba to Zambezia | unchanged | 33.92 | [2, revised, ZAM_Mocuba] |
| Omit the lower Zambézia Province districts | unchanged | 20.65 | [2, revised, ZAM_west] |
| Include the whole modern province | unchanged | 53.09 | [2, revised, ZAM_all] |

## Limitations and evidence gaps

HYDE reconstructs past use partly from population [21, p. 927]. The 1840 cropland totals of roughly 180,000 and 150,000 ha are therefore weak independent checks of the resident estimates [18, hyde1840]. The modern agricultural comparisons cannot capture changes in flooding, irrigation and plantation investment since 1836 [32, “What the period evidence supports”]. The nine runs share errors. In the revised method, only grazing changes across the three profiles. Variation in α and geography deserves more weight than the nine-run spread.

## Recommendations

1. **Keep the corrected geography** and a separate row for Zambezia. Check the eastern catchment against `STATE_MOCAMBIQUE` before extending coverage [2, ZAM_all and ZAM_west].
2. **Use 29 and 32 as comparative reference points.** Keep LM’s current 32 for testing. Record any higher playable Zambezia allocation explicitly as an owner and employment decision [5, working rows].
3. **Keep both scales in future reports.** A wider change to SB’s other 16 states would require a separate balance review [3, August SB rows]. The evidence here does not justify one.

## References

[1] Spes Bona, [Sub-Saharan African state regions](../../map_data/state_regions/04_subsaharan_africa.txt), rev. `4448dd4`.

[2] Spes Bona research, [Geography, formula and comparator sensitivities](mozambique_1836_2026_12_15/sensitivity.csv), 15 Dec. 2026.

[3] Spes Bona research, [Arable inputs and medians for the 75 observations](mozambique_1836_2026_12_15/inputs.csv), 15 Dec. 2026.

[4] Spes Bona research, [Nine runs by target and method](mozambique_1836_2026_12_15/scenarios.csv), 15 Dec. 2026.

[5] Spes Bona research, [Opening workforce checks](mozambique_1836_2026_12_15/owner_checks.csv), 15 Dec. 2026.

[6] Spes Bona, [Population audit scope](../../../References/Pop%20rework/pop_rework_v012_scope.md), v0.12.

[7] Spes Bona, [Resource update guide](../resource_update_guide.md), rev. `4448dd4`.

[8] Spes Bona, [Categorised land re-audit](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/notebooks/06_categorised_land_reaudit.py), 24 Aug. 2026.

[9] Spes Bona, [Full resource audit](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/output/SB_full_resource_audit_2026-08-24.md), 24 Aug. 2026.

[10] Spes Bona, [Resource gameplay overrides](../resource_gameplay_overrides.md), rev. `4448dd4`.

[11] Spes Bona, [Mozambique and Zimbabwe population brief](../../../References/Pop%20rework/pop_rework_v012_briefs/05_mozambique_zimbabwe_pop_brief.md), v0.12.

[12] Spes Bona, [Output-equivalent source extraction](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/notebooks/08_output_equivalent_source_extraction.py), 24 Aug. 2026.

[13] Spes Bona, [Agricultural calibration](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/notebooks/09_agriculture_output_equivalent_calibration.py), 24 Aug. 2026.

[14] Spes Bona, [External Vanilla comparator crosswalk](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/input_snapshots/external_vanilla_comparator_geometry_crosswalk.csv), 24 Aug. 2026.

[15] Paradox Development Studio, [Installed state definitions](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/map_data/state_regions>), *Victoria 3*, v1.15.3.

[16] Spes Bona, [Archived agricultural state scenarios](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/derived/agriculture_output_equivalent_state_scenarios.csv), 24 Aug. 2026.

[17] GADM, [Administrative boundaries of Mozambique](https://gadm.org/download_country.html), v4.1, [GeoPackage](https://geodata.ucdavis.edu/gadm/gadm4.1/gpkg/gadm41_MOZ.gpkg), accessed 15 Dec. 2026.

[18] Spes Bona research, [District group estimates and combinations](mozambique_1836_2026_12_15/district_groups.csv), 15 Dec. 2026. Area fields in ha, maize, rice and cassava in tonnes, E and V in WET.

[19] IFPRI and IIASA, [Global Spatially-Disaggregated Crop Production Statistics Data for 2005 Version 3.2](https://doi.org/10.7910/DVN/DHXBJX), Harvard Dataverse, V9, 2016. [Distribution and recommended citation](https://www.mapspam.info/data/).

[20] Spes Bona, [External Vanilla comparator calibration](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/notebooks/07_external_vanilla_comparator_calibration.py), 24 Aug. 2026.

[21] K. Klein Goldewijk, A. Beusen, J. Doelman and E. Stehfest, “[Anthropogenic land use estimates for the Holocene – HYDE 3.2](https://doi.org/10.5194/essd-9-927-2017),” *Earth Syst. Sci. Data*, vol. 9, pp. 927–953, 2017.

[22] Spes Bona research, [Exact download URLs and SHA-256 digests](mozambique_1836_2026_12_15/checksums.csv), 15 Dec. 2026.

[23] L. Parente *et al.*, [Global Pasture Watch – Annual grassland class and extent maps at 30-m spatial resolution (2000–2024)](https://doi.org/10.5281/zenodo.15648751), Zenodo, v2-beta, 2025. [2022 class raster](https://s3.eu-central-1.wasabisys.com/arco/gpw_grassland_rf.med.filt.bthr_c_30m_20220101_20221231_go_epsg.4326_v2.tif).

[24] M. S. Isik *et al.*, “[Light use efficiency (LUE) based bimonthly gross primary productivity (GPP) for global grasslands at 30 m spatial resolution (2000–2022)](https://doi.org/10.7717/peerj.19774),” *PeerJ*, vol. 13, e19774, 2025. [2022 annual raster, v1](https://s3.opengeohub.org/gpw/arco/gpw_gpp.grass_lue.model_m_30m_s_20220101_20221231_go_epsg.4326_v1.tif).

[25] Spes Bona, [Agricultural source validation](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/derived/agriculture_output_source_validation.json) and [land source manifest](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/input_snapshots/land_category_source_manifest.csv), 24 Aug. 2026.

[26] Spes Bona, [Agricultural equivalence parameters](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/input_snapshots/agriculture_output_equivalence_parameters.csv), 24 Aug. 2026.

[27] Spes Bona, [Crop reference density](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/derived/agriculture_output_equivalent_crop_reference_density.csv), 24 Aug. 2026.

[28] Spes Bona, [Crop energy factors](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/input_snapshots/crop_energy_factors.csv), 24 Aug. 2026.

[29] Spes Bona, [Cropland coverage validation](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/derived/agriculture_common_cropland_coverage_validation.csv), 24 Aug. 2026.

[30] Instituto Nacional de Estatística, [*Censo Agro-Pecuário 2009–2010: Resultados Definitivos – Moçambique*](https://bioenfapesp.org/gsb/lacaf/index.php/component/jdownloads/send/9-mozambique/censo_agropecuario_2009.10_definitivo.pdf#page=15), Maputo, Mozambique, Nov. 2011.

[31] A. K. B. Joglekar, U. Wood-Sichra and P. G. Pardey, “[Pixelating crop production: Consequences of methodological choices](https://doi.org/10.1371/journal.pone.0212281),” *PLoS ONE*, vol. 14, no. 2, e0212281, 2019.

[32] Spes Bona research, [Agricultural evidence for the two Mozambican regions](mozambique_agriculture_evidence_2026_12_15.md), 15 Dec. 2026.

[33] Spes Bona research, [Pasture hectares, mean GPP by class and retained fraction](mozambique_1836_2026_12_15/pasture.csv), 15 Dec. 2026.

[34] Spes Bona, [Earlier broad-area comparator measurements](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/derived/external_comparator_agriculture_categories.csv), 24 Aug. 2026. Only the pasture footprint and land fields enter the revised calculation.
