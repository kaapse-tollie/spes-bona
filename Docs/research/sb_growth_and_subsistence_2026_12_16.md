# How fast does the rest of Spes Bona grow?

16 December 2026 · Population assumptions and subsistence capacity · Victoria 3 v1.15.3

## Executive summary

**There is no common annual rate in the SB population policy I could recover.** The v0.12 process chose regional estimates, then raised selected totals to the upper ends of their ranges for balance [1, lines 15–27, 42–48, 67–73]. In the available playtest, the 17 regions outside Lourenço Marques (LM) and Zambezia grew **1.17% a year from January 1836 to January 1842**. The later January 1839–January 1842 segment gives **1.01%** [2, All except LM and Zambezia]. Those numbers measure changes in residents, including migration and scripted effects.

**Both subsistence crops and grazing enter the land calculation. The result can still leave owners without enough jobs.** The revised formula gives less than one level before rounding for both Bechuanaland and Namaqualand. Existing SB gives four and five respectively [3, respective rows]. I recommend preserving those allocations. The first places to revisit are the Bechuanaland boundary, the cross-border Ovambo count and employment in northern Mozambique [4, “Historical checks and growth” and “Where productive land can be miscounted”], [5, state 415].

For the proposed Mozambique tables and the consequences of a uniform growth assumption, see [LM and Zambezia options](mozambique_population_options_2026_12_16.md).

## Introduction

The audit covers the union of the 17-region SB resource area and the v0.12 demographic scope, including the later subdivisions. That gives 19 regions and 50 owner shares in the opening save [6, lines 12, 50–63], [7, lines 60–86], [8, all owner rows]. The narrower western, Cape and eastern briefs independently review the historical sources [4], [9], [10]. This synthesis checks the numbers against the files, one another and the saves. It does not attempt a new census for every community.

## Research approach

On 16 December I searched the v0.12 research notes, both audit workbooks and the implementation decisions for a universal growth assumption [1, lines 67–73], [11, Overview and regional worksheets]. I compared the installed histories and defines, the August resource calculations and the 15 December re-estimation [12, regional blocks identified in the ledger], [13, lines 1678–1686, 1735–1816], [14, “What August calculated” and “A revised calculation on the same panel”]. I checked the African Economic History Network (AEHN) workbook, the Economic History Society’s article record, World Development Indicators through FRED, IIASA, the FAO archive and Portuguese-language historical work. This was a targeted audit.

I summed the scripted culture entries under every owner and matched **all 50** to the state populations in the 1836 save. Their total is **5,644,205** [8, history_line and people], [5, 1836.1.1]. The earlier implementation total was 5,639,450 [1, line 71]. The 4,755 difference spans subsequent adjustments and subdivision. Comparing a single old parent to a surviving child can give a much larger false discrepancy [4, “How the figures changed”], [9, “Reconstructing the opening population”].

For rates I use **100 × ((later residents ÷ earlier residents)^(1 ÷ elapsed years) − 1)**. I sum residents before computing each group rate. This avoids giving a tiny coastal share the same influence as a populous interior. Percentages are annualised. The 1838 interval lasts 25 months. January snapshots use whole calendar years, ignoring the fractional day in the 1839 entry [5, date].

## Findings

### What SB sets and what the saves show

The old policy explicitly exempted LM, northern Mozambique, Zimbabwe and Hereroland from a selective move to upper values [1, line 69]. For example, Botswana was raised from 38,000 to 52,000, while Zimbabwe stayed at 875,000 [1, lines 21, 25, 69], [8, BOTSWANA and ZAMBEZI]. Neither choice identifies a growth rate. The installed game defines separate birth and mortality curves that vary with living standards [13, lines 1735–1816].

The five snapshots share a playthrough identifier. The seed field changes from 2580154780 in 1836 and February 1838 to 4 from January 1839 [5, playthrough, seed and sha256]. I cannot establish an uninterrupted sequence from the common identifier. I report the two segments separately alongside the overall comparison. The following totals use the same geographical regions across changes of owner [2, corresponding rows].

| Regions | Jan 1836 | Jan 1842 | 1836–Feb 1838 | 1839–42 | 1836–42 |
|---|---:|---:|---:|---:|---:|
| **All except LM and Zambezia** | **3,594,205** | **3,853,044** | **1.44%** | **1.01%** | **1.17%** |
| All outside Mozambique | 2,314,205 | 2,543,640 | 1.87% | 1.38% | 1.59% |
| South Africa, Lesotho and Eswatini proxies | 1,153,683 | 1,265,733 | 1.14% | 1.73% | 1.56% |
| Botswana | 52,000 | 57,078 | 1.54% | 1.59% | 1.57% |
| Namibia proxies | 233,522 | 261,741 | 1.91% | 1.98% | 1.92% |
| Zimbabwe | 875,000 | 959,088 | 2.83% | 0.75% | 1.54% |
| Northern Mozambique | 1,280,000 | 1,309,404 | 0.66% | 0.33% | 0.38% |
| LM | 900,000 | 859,343 | −1.29% | −0.25% | −0.77% |
| Zambezia | 1,150,000 | 1,159,506 | 0.73% | −0.33% | 0.14% |
| **All 19** | **5,644,205** | **5,871,893** | **0.87%** | **0.56%** | **0.66%** |

The first two rows overlap. The seven geographic rows below them form the full set. Regional totals can hide opposite movements. Between January 1836 and January 1842, Gaza’s LM share fell from 890,000 to 804,439, while Portugal’s rose from 10,000 to 54,904 [5, states 411–412]. The data do not establish movements between those particular owners.

### What rate would get the starting values to later historical benchmarks?

I used the archived geographic crosswalk to approximate modern country areas, including Eswatini in East Transvaal and Lesotho in the Drakensberg [15, lines 288–411]. The comparison uses the Frankema–Jerven country worksheet, whose authors caution that it largely follows 1960s borders [16, country rows 2–3, 12–17, 35]. I checked its seven 1960 values against the World Bank series [17, 1960 entries]. These series share demographic inputs [16, country row 3], [17, sources]. Their agreement checks transcription.

| Matching group | SB 1836 | Reconstructed 1936 | Rate needed to 1936 | 1960 | Rate needed to 1960 |
|---|---:|---:|---:|---:|---:|
| South Africa + Lesotho + Eswatini | 1,153,683 | 10,091,977 | 2.19% | 17,522,009 | 2.22% |
| Botswana | 52,000 | 300,584 | 1.77% | 516,165 | 1.87% |
| Namibia | 233,522 | 373,737 | 0.47% | 634,138 | 0.81% |
| Zimbabwe | 875,000 | 2,027,816 | 0.84% | 3,809,389 | 1.19% |
| **Outside Mozambique** | **2,314,205** | **12,794,113** | **1.72%** | **22,481,701** | **1.85%** |
| Mozambique | 3,330,000 | 4,677,076 | 0.34% | 6,713,695 | 0.57% |
| **All** | **5,644,205** | **17,471,189** | **1.14%** | **29,195,396** | **1.33%** |

Table inputs and derived rates are in the [historical comparison](sb_population_review_2026_12_16/historical_comparison.csv) [18, all rows], [16, country rows 12–17, 35]. The 17-region remainder has no directly published national match. Adding the northern Mozambican share of the 1960 register to the six other countries gives roughly **1.59%** to 1960 for that remainder [18, Outside Mozambique], [19, Appendix Table A, 1960], [8, MOCAMBIQUE]. This is a rough comparison across datasets. It should not be carried into individual districts.

The alternatives span a much wider range than a single rate suggests. The AEHN reconstruction places Mozambique at 4.44 million in 1850, 3.71 million in 1920 and 4.68 million in 1936 [16, country row 35]. Its north and south Mozambique assumptions are identical by decade and change sign over time [16, Default & Adjusted Growth Rates, N31:W32]. Its southern African countries share assumptions as well [16, SOUTHERN AFRICA, C4:H9]. The methods paper discusses the problem of selecting backward projections [20, abstract]. The workbook cannot independently validate the two regional totals. Treat the 1936 column as a challenge to the start, particularly to low estimates for South Africa and large reductions in Mozambique.

### Why the pastoral states need a second check

The August calculation discounted rainfed subsistence crops to 50%, 70% or 90% by scenario. It calculated managed, productive natural and marginal grazing separately [21, rows 2–16, 20–40]. The December revision drops the second crop discount and estimates missing grazing productivity, while retaining the livestock gain conversion [14, “A revised calculation on the same panel”]. That conversion omits separate milk and draught outputs even though both are relevant to pastoral livelihoods [21, equivalence constants], [22, module 5, “Outputs”].

| Region | August median | Revised on existing SB scale | Live | Subsistence crop share¹ | Grazing share² |
|---|---:|---:|---:|---:|---:|
| Bechuanaland | 1 | 0.74 | 4 | 43% | 40% |
| Botswana | 8 | 6.64 | 8 | 38% | 43% |
| Hereroland | 17 | 11.80 | 18 | 68% | 15% |
| Namaqualand | 1 | 0.74 | 5 | undefined | 100% |
| LM | 29 | 28.76 | 32 | 59% | 1.6% |
| Zambezia | 27 | 31.71 | 70 | 74% | 0.8% |

¹ Share of original crop energy before weighting. ² Share of the revised middle blended score including the estimated grazing gap. These denominators differ. The columns do not add to 100%. Values use the corrected LM footprint [3, named rows], [14, “Comparable geography”]. Namaqualand has zero modelled crop output despite a positive alternative cropland estimate. The geometric mean gives that crop component zero [23, Namaqualand]. A 100% grazing share of a tiny score can still understate livelihoods.

The earlier four-level floor caught Bechuanaland, Namaqualand and Griqualand West [24, lines 77, 611–656]. SB subsequently raised Namaqualand to five and Drakensberg to eight after an earlier six-level trial there went badly [25, lines 66, 77]. Reapplying any revised agricultural score without preserving these separate decisions would recreate the risk.

At the four western regions’ current levels, no owner showed recorded unemployment in January 1842. The only sampled western residents below 0.40 food security then were 23 in Cape-controlled Namaqualand [5, 1842.1.1, states 244–246, 650–656 and 1152–1153], [13, lines 1678–1686]. The Botswana San had about 1,196 spare subsistence positions on a single level [5, state 246], [26, line 13]. That whole level could be displaced by one farm. The checks cannot reconstruct the earlier starvation episodes.


### Independent checks and where to reopen the history

| Area | Finding | Action I recommend |
|---|---|---|
| West | 95,000 Ovambo in Hereroland plus 28,100 in South Angola may use a roughly 100,000 cross-border estimate twice in part. Vryburg and Taung are absent from Bechuanaland’s land proxy [4, “Historical checks and growth” and “Where productive land can be miscounted”]. | Reconcile both sides before changing the total. Move the disputed districts in both land accounts together. |
| Cape and interior | The Cape’s three mainland shares total 166,600 against an approximate return of 152,240. The result changes sign if 18,000 frontier residents fall outside it. Philippolis has 12,150 against roughly 6,000 claimed by Kok in 1845 [9, “What the Cape returns can establish” and “Northern Cape and the two Griqua centres”]. | Check frontier residence, Griqua followings and the early Boer groups before cutting a provincial total. |
| East and Zimbabwe | The two Transvaal regions’ Tsonga allocation rose from 3,000 to 51,000. Zimbabwe’s 875,000 leans on a 1920 rural estimate with a consequential 20% correction [10, “Transvaal” and “Zambezi or Zimbabwe”]. | Trace the Tsonga households in both Mozambique and Transvaal. Reconstruct the Zimbabwe denominator separately. |
| Northern Mozambique | The earlier note recognised a mixed population under Portugal and grouped Koti, Swahili-speaking and mainland communities together [27, lines 169–177, 291–307]. SB now codes all 20,000 in Portugal’s share as Portuguese and all 105,000 in Angoche as Swahili [12, lines 2039–2085]. | Prioritise composition and the small Tungi share before applying any blanket scale factor. |

**Northern cross-check.** Nampula, Niassa, Cabo Delgado and the residual of Zambézia Province give 1,452,395 + 281,083 + 548,597 + (1,368,731 − 619,533) = **3,031,273** in 1960 [19, Appendix Table A, 1960], [28, “Numerical tests by zone and owner”]. With the LM and Zambezia catchments, that accounts for all 6,603,653 in the nominal national register. The northern 1.28 million implies about 0.70% per year. An identical 1% or 0.8% backcast would give about 883,000 or 1,129,000. I would keep the northern total fixed for this two-region experiment. The arithmetic complement does not independently establish the borders of the northern game region.

Rodrigues reports 2,450 free and 5,000–6,000 enslaved inhabitants on Mozambique Island and its adjacent mainland in 1819, with fluctuating visitors [29, paragraph beginning “Em 1819”]. That is only part of the current Portuguese share. Bonate describes the expansion of Angoche’s inland reach during the nineteenth century [30, p. 577]. Neither supports assigning a whole polity to a single culture. The earlier tallies of Portuguese control also missed large parts of the country [31, pp. 203–204]. I found no sound exact replacement split for the north.

Tungi starts with 85,000 residents, one millet level and two remaining subsistence levels [5, state 415, 1836], [32, lines 1966–1979], [33, line 1379]. At opening, 10,000 subsistence workers fill both levels and 4,800 people are unemployed. In January 1842 unemployment is 3,978 with 8,490 subsistence workers and zero people below 0.40 food security [5, state 415, 1842.1.1]. In Manica’s Zambezia share, 4,530 workers are unemployed and 14,123 residents are below 0.40 despite 60,718 subsistence workers on 14 levels that nominally accommodate 70,000 [5, state 419, 1842.1.1], [26, line 161]. The later observations point to additional hiring or household problems. Adding land alone may leave them unresolved.

## Discussion and implications

**Use two checks for every region.** First compare output potential on consistent geographical units. Then test every owner with the actual buildings and available workers. For the latter, retain the levels already occupied by agriculture and add the ceiling of (subsisting + unemployed) ÷ 5,000 per owner for the observed farm, orchard and pasture methods [26, lines 13, 161, 225]. This is a fixed-job scenario. Aggregate minima assume levels can be placed freely. Check actual ownership weights separately and test the loss of one subsistence level. A vacant position does not guarantee hiring or adequate food [5, states 415 and 419 in January 1842].

The most fragile cases in the land estimate are where zero recorded crops suppress the crop term, where an owner has only one level or where assigning the same districts to different states changes the comparison [3, Namaqualand and Bechuanaland], [8, SAN and ORL rows], [4, “Where productive land can be miscounted”]. Avoid using a national rate to erase those local problems.

## Limitations and evidence gaps

The save observations span one playthrough identifier, five dates and two seeds. There is no controlled comparison with the old western configuration [5, snapshot and seed]. Residents use state strata totals. The food column counts workers and dependants individually from pop records. Their totals differ slightly on some later dates, so use the food denominator for food shares [5, state 412, 1839]. Famine records and individual hardship are different measures [13, lines 1678–1686]. The historical audits checked material cases and arithmetic. They did not re-estimate every settlement, religion or legal status.

## Recommendations

1. **Keep the four western land totals for now.** Check the disputed boundary and model pastoral outputs beyond cattle weight gain before any downward revision [3, western rows], [4, “Recommendations”].
2. **Use a shared rate as a controlled Mozambique comparison.** Measure the actual LM to Zambezia population ratio through the first years. A common starting assumption cannot force equal realised growth [2, LM and Zambezia].
3. **Audit by household location first.** Give the Ovambo and Tsonga overlaps, Cape frontier coverage, Zimbabwe comparison, Tungi employment and Manica food security priority over a global rescaling [4, “Recommendations”], [9, “Recommendations”], [10, “Recommendations”], [5, states 415 and 419].

## References

[1] Spes Bona, [Population deltas and applied policy](../../../References/Pop%20rework/pop_rework_v012_vanilla_current_upper_deltas.md), v0.12.

[2] Spes Bona research, [Observed growth by region and comparison group](sb_population_review_2026_12_16/save_growth.csv), 16 Dec. 2026. Rows labelled by geographical totals overlap the individual regions.

[3] Spes Bona research, [Agricultural inputs, output shares and owner requirements](sb_population_review_2026_12_16/arable_review.csv), 16 Dec. 2026.

[4] Spes Bona research, [Western population and subsistence audit](sb_west_audit_2026_12_16.md), 16 Dec. 2026.

[5] Spes Bona playtest, [Extract of all 19 regions at five dates](sb_population_review_2026_12_16/save_observations.csv), Victoria 3 v1.15.3, inspected 16 Dec. 2026. Each row gives the checkpoint hash, date, seed, playthrough, state ID and owner. Blank famine ID means no matching record. State IDs are local to the snapshot.

[6] Spes Bona, [Resource update guide](../resource_update_guide.md), rev. `4448dd4`.

[7] Spes Bona, [Population rework scope](../../../References/Pop%20rework/pop_rework_v012_scope.md), v0.12.

[8] Spes Bona research, [1836 opening ledger by region, owner and culture](sb_population_review_2026_12_16/opening_ledger.csv), 16 Dec. 2026.

[9] Spes Bona research, [The Cape and Transorangia at the 1836 start](sb_cape_audit_2026_12_16.md), 16 Dec. 2026.

[10] Spes Bona research, [Eastern regions and Zimbabwe](sb_east_audit_2026_12_16.md), 16 Dec. 2026.

[11] Spes Bona, [Research workbook](../../../References/Pop%20rework/pop_rework_v012_audit.xlsx) and [audited workbook](../../../References/Pop%20rework/Audit%20results/pop_rework_v012_audited.xlsx), v0.12.

[12] Spes Bona, [Sub-Saharan population history](../../common/history/pops/04_subsaharan_africa.txt), rev. `4448dd4`.

[13] Paradox Development Studio, [Population growth and food security defines](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/defines/00_defines.txt>), *Victoria 3*, v1.15.3.

[14] Spes Bona research, [Arable reconstruction and revision](mozambique_arable_recalculation_2026_12_15.md), 15 Dec. 2026.

[15] Spes Bona, [Categorised land re-audit](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/notebooks/06_categorised_land_reaudit.py), 24 Aug. 2026.

[16] E. Frankema and M. Jerven, [African Population Database 1850–1960](https://aehnetwork.org/data-research/african-population-database-1850-1960/), African Economic History Network, [v4.1 workbook](https://aehnetwork.org/wp-content/uploads/2016/02/FRANKEMA-JERVEN-African-Population-Database-1850-1960-version-4.1.xlsx), accessed 16 Dec. 2026. The older NOTES!A1 label says 3.0. The release page and filename identify 4.1. The country tab identifies the UN 2024 series. SHA-256 `ec0d828611b03ae81ee10db32137c06a5d31d435e48e4511ff779e8b0b262c8a`.

[17] World Bank, *World Development Indicators*, Population, total, via FRED, Federal Reserve Bank of St. Louis, [South Africa](https://fred.stlouisfed.org/data/POPTOTZAA647NWDB), [Lesotho](https://fred.stlouisfed.org/data/POPTOTLSA647NWDB.txt), [Eswatini](https://fred.stlouisfed.org/data/POPTOTSZA647NWDB), [Botswana](https://fred.stlouisfed.org/data/POPTOTBWA647NWDB), [Namibia](https://fred.stlouisfed.org/data/POPTOTNAA647NWDB), [Zimbabwe](https://fred.stlouisfed.org/data/POPTOTZWA647NWDB) and [Mozambique](https://fred.stlouisfed.org/data/POPTOTMZA647NWDB), 2026 releases, accessed 16 Dec. 2026.

[18] Spes Bona research, [Country groups and implied growth rates](sb_population_review_2026_12_16/historical_comparison.csv), 16 Dec. 2026. FJ refers to the Frankema–Jerven country worksheet.

[19] M. da Costa Gaspar, “[Population size, distribution, and mortality in Mozambique, 1960–1997](https://pure.iiasa.ac.at/6736/1/IR-02-049.pdf#page=38),” in *Population-Development-Environment in Mozambique: Background Readings*, A. Wils, Ed. Laxenburg, Austria, IIASA, Interim Rep. IR-02-049, 2002, pp. 5–34.

[20] E. Frankema and M. Jerven, “[Writing history backwards or sideways: Towards a consensus on African population, 1850–2010](https://doi.org/10.1111/1468-0289.12041),” *Economic History Review*, vol. 67, no. 4, pp. 907–931, 2014. [Abstract consulted](https://ehs.org.uk/article/writing-history-backwards-or-sideways-towards-a-consensus-on-african-population-1850-2010/).

[21] Spes Bona, [Agricultural equivalence parameters](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/input_snapshots/agriculture_output_equivalence_parameters.csv), 24 Aug. 2026.

[22] International Livestock Centre for Africa, [*Livestock Systems Research Manual*](https://www.fao.org/4/x5469e/x5469e00.htm), Working Paper 1, vol. 1. Addis Ababa, Ethiopia, ILCA, 1990. ISBN 92-9053-173-2. [Module 5, Animal production](https://www.fao.org/4/x5469e/x5469e08.htm).

[23] Spes Bona research, [Agricultural input panel](mozambique_1836_2026_12_15/inputs.csv), 15 Dec. 2026.

[24] Spes Bona, [Agricultural calibration and gameplay floors](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/notebooks/09_agriculture_output_equivalent_calibration.py), 24 Aug. 2026.

[25] Spes Bona, [Resource gameplay overrides](../resource_gameplay_overrides.md), rev. `4448dd4`.

[26] Paradox Development Studio, [Subsistence production methods](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/production_methods/12_subsistence.txt>), *Victoria 3*, v1.15.3.

[27] Spes Bona, [Mozambique and Zimbabwe population research](../../../References/Pop%20rework/Research%20results/05%20Mozam%20%26%20Zim%20pop%20research.md), v0.12.

[28] Spes Bona research, [Zambezia demography](zambezia_demography_1836_2026_12_15.md), 15 Dec. 2026.

[29] E. Rodrigues, “[Ilha de Moçambique](https://eve.fcsh.unl.pt/pt/node/5254),” *Enciclopédia Virtual da Expansão Portuguesa*, 2009, accessed 16 Dec. 2026.

[30] L. J. K. Bonate, “[Islam in Northern Mozambique: A historical overview](https://doi.org/10.1111/j.1478-0542.2010.00701.x),” *History Compass*, vol. 8, no. 7, pp. 573–593, 2010. [Repository copy](https://www.cmi.no/publications/file/7899-islam-in-northern-mozambique-a-historical-overview.pdf#page=5).

[31] C. A. da Costa Carvalho and M. Ferreira da Silva, “[Mozambique](https://ireda.ceped.org/inventaire/ressources/gda-population-size-in-african-countries-evaluation_vol1_1986.pdf#page=215),” in *Population Size in African Countries: An Evaluation*, vol. I. Paris, France, Groupe de Démographie Africaine, 1986, pp. 201–208.

[32] Spes Bona, [Building history](../../common/history/buildings/04_subsaharan_africa.txt), rev. `4448dd4`.

[33] Paradox Development Studio, [Country names](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/localization/english/countries_l_english.yml>), *Victoria 3*, v1.15.3.
