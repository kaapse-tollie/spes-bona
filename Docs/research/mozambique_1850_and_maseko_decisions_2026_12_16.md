# Mozambique in 1836 · Choosing a population benchmark and modelling the Maseko crossing

16 December 2026 · Spes Bona · Follow-up decision record

## Executive summary

**I give the African Economic History Network (AEHN) reconstruction greater weight for the national historical scale than our constant-rate projection.** Its 1850 value comes from a 1950 estimate and assumed growth in ten decades [1, EAST AFRICA, C4:N6], [2, annual rates and replicated column]. Using it shortens the additional extrapolation to 14 years. The 1836 population and its regional allocation still require assumptions.

The most informative check is the same place in the same year. In **1860**, AEHN gives 4.44 million nationally [1, EAST AFRICA, D4]. The southern share of the 1960 counts would put **1.14 million** south of the Save [3, Appendix Table A, 1960]. Liesegang puts that area at roughly **500,000**, possibly 300,000, with an explicit warning about uncertainty [4, pp. 180, 202, n. 12]. I would use AEHN as a national comparison and keep the regional shares open.

**41 was the lowest LM cap that cleared the 770,000 trial in the earlier job calculation.** At 42 the additional level goes to Portugal in the model. The same calculation gives very different answers with the 1850 estimates [5, LM_41_balance and LM_42_balance]. No land change is agreed.

## Introduction

There are three separate decisions. How many people lived in the country, where did they live, and how many in-game jobs are available to each owner? I treat the first two as historical questions. The job check quantifies a consequence of a proposed start. The earlier uniform-rate trials remain useful comparisons [6, “Updated tables for each owner”].

## Research approach

On 16 December I inspected the AEHN release record, spreadsheet formulae and cached results, the authors’ working paper, Gaspar’s census tables and Liesegang’s regional estimate. I reconstructed each decade, varied the 14-year assumption separately from regional weights, and tested the resulting owner populations against the January 1836 save extract [1, NOTES, A10–A18], [2, all rows], [7, pp. 24–25], [8, 1836.1.1, states 411–412 and 417–421]. The separate [demographic evidence review](mozambique_anchor_evidence_2026_12_16.md) assesses alternative estimates and shared assumptions. This is a targeted comparison. No game data were changed.

## Findings

### Why 1850 is useful, and where the estimate comes from

The AEHN workbook uses the UN 2024 revision in its later years [1, COUNTRY SERIES 1850–2020, A2:A3]. The Mozambique sheet starts from 5,910,225 in 1950 and assigns 64.7% to a southern division and 35.3% to a northern division [1, EAST AFRICA, M4:P6]. Both have identical adjusted growth rows [1, Default & Adjusted Growth Rates, N31:W32]. That structure cannot identify the shares of SB’s **three** regions.

For each decade, divide the later population by (1 + annual rate per thousand ÷ 1,000)¹⁰. The adjusted rates, in chronological order, are 0, −1, −2, +1, −4, −8, −4, +15, +14 and +18 per thousand [1, N31:W32]. The stored values and recalculation agree to the nearest person at every decade [2, published and replicated]. The authors discuss prolonged disruptions in East and Central Africa and explicitly model a loss of roughly 15% between 1890 and 1920 [7, pp. 24–25]. The Mozambique series falls from 4.353 to 3.708 million over those years, a 14.8% decline [2, 1890 and 1920].

As a sensitivity check, substituting the **unadjusted** rate columns from the same workbook and keeping the same 1950 population produces **2.344 million** in 1850 [1, C31:L32], [2, defaults_only]. This is my counterfactual. The published estimate remains 4.441 million. The difference demonstrates how much the historical adjustments matter. Counting 1850 as an additional independent census would give the model too much weight.

### Applying the proposed 1960 proportions

I retain the earlier district division for this calculation. The denominators are LM 2,067,962 including 366,234 north of the Save, Zambezia 1,504,418 and the northern remainder 3,031,273 [3, Appendix Table A, 1960], [9, “The northern addition”], [10, “Numerical tests by zone and owner”]. They sum to 6,603,653. The national shares are **31.315%, 22.782% and 45.903%**. I use the table sum, which differs by one person from Gaspar’s prose [3, text following Table 1 and Appendix Table A].

**1836 regional residents = national benchmark × regional share ÷ (1 + assumed annual growth)^(benchmark year − 1836).**

All figures below are **thousands of people**, independently rounded. Each row applies the same assumptions to the entire country, including northern Mozambique [5, basis and rate_pct]. AEHN supplies no rate for 1836–50. The flat case simply extends its zero rate for 1850–60 [1, N31:N32].

| Starting evidence | Assumed growth to that year | All Mozambique | LM | Zambezia | North |
|---|---:|---:|---:|---:|---:|
| AEHN 1850 | Flat | 4,441 | 1,391 | 1,012 | 2,039 |
| AEHN 1850 | 0.5% | 4,141 | 1,297 | 943 | 1,901 |
| **AEHN 1850** | **0.8%** | **3,972** | **1,244** | **905** | **1,823** |
| **AEHN 1850** | **1.0%** | **3,864** | **1,210** | **880** | **1,773** |
| Nominal census 1960 | 0.8% | 2,459 | 770 | 560 | 1,129 |
| Nominal census 1960 | 1.0% | 1,923 | 602 | 438 | 883 |
| Adjusted national estimate 1960 | 0.8% | 2,828 | 886 | 644 | 1,298 |
| Adjusted national estimate 1960 | 1.0% | 2,212 | 693 | 504 | 1,015 |

**Correction to the earlier comparison.** Gaspar explicitly recommends correcting for undercount. His national adjustment is approximately 7.595 million for 1960. The reported district figures are nominal [3, Table 1 and discussion]. Applying the same shares to the corrected total is a sensitivity test. District-specific omissions could change the shares. AEHN’s own 1960 value is 6.714 million [1, EAST AFRICA, N4]. I report its alternative results in the [scenario file](sb_population_review_2026_12_16/anchor_scenarios.csv) [5, AEHN_WPP_1960].

The earlier playtest kept the northern region at **1.28 million** [11, MOCAMBIQUE]. That isolates two map changes but breaks the national allocation. For example, taking only LM and Zambezia from the 1850 + 1% row and freezing the north yields 3.370 million. That leaves approximately 493,000 people outside the proposed national accounting [5, north_gap_vs_live and national_if_north_unchanged]. I would neither discard them nor move them into the other regions without a reason.

### Comparing the same year and place

The 1960 southern subtotal is 1,701,728, or 25.77% of the country. It excludes the five districts north of the Save in LM [3, Appendix Table A], [9, “How strongly does 1960 challenge the working case?”]. Holding this share constant gives the following 1860 quantities.

| Route to 1860 | South of the Save | How to read it |
|---|---:|---|
| AEHN 1860 × 1960 share | 1,144,426 | Calculated from [1, D4] and [3, Appendix Table A] |
| Nominal southern census ÷ 1.008¹⁰⁰ | 767,073 | Constant-growth test [3, Appendix Table A] |
| Nominal southern census ÷ 1.01¹⁰⁰ | 629,148 | Constant-growth test [3, Appendix Table A] |
| Liesegang’s regional estimate | About 500,000, possibly 300,000 | Approximate and conditional [4, pp. 180, 202, n. 12] |

My earlier comparison put an **1836** figure of roughly 495,500 alongside a **c. 1860** estimate [6, “Why I changed the recommendation”]. That apparent agreement was overstated. At 1% the corresponding 1860 number is 629,148. The local estimate also relies on demographic assumptions [4, p. 202, n. 12]. The discrepancy cannot, on its own, identify which series is wrong.

If the AEHN national figure and the 500,000 regional estimate were both accurate, the south’s 1860 share would be **11.3%**, well below 25.8%. This is the strongest reason to test changing regional shares. Keeping only the LM to Zambezia ratio also leaves the northern share undetermined.

**How stable is the ratio even later?** I repeated the allocation with the same district names in the 1970 column. The three southern units sum to 2,304,731 and the five districts, using Nova Sofala, to 482,383. That gives LM 2,787,114. Tete 488,668, the other 597,335 in Manica and Sofala and the six coastal units 759,744 give Zambezia 1,845,747 [3, Appendix Table A, 1970]. The LM to Zambezia ratio rises from **1.375 in 1960 to 1.510 in 1970**. Applying those two sets of shares to the same 4.441 million moves LM from 1.391 to 1.515 million. Boundary changes, urban growth and enumeration could all affect this comparison [3, Table 1, Table 3 and Appendix Table A]. This measures sensitivity to the reference year. It does not justify projecting the ten-year change back to 1836.

### Is 41 or 42 a recommendation for LM?

The opening allocation is 29 levels for Gaza and three for Portugal. Gaza’s maize farm uses one. At 5,000 workers per remaining level and 13,350 salaried positions, that leaves nominal capacity for 153,350 workers [8, 1836.1.1, states 411–412], [12, lines 13, 161]. The model holds Portugal’s 10,000 residents fixed, applies a 25% workforce share and distributes levels by weights 5 for Portugal and 41 for Gaza with largest remainders [6, “What changes when the population falls”], [13, LM, current, 32]. Actual split rounding at different levels is unverified.

| LM cap | Portugal / Gaza | Spare jobs in Gaza at 770,000 total LM residents |
|---:|---:|---:|
| 40 | 4 / 36 | −1,650 |
| **41** | **4 / 37** | **+3,350** |
| 42 | 5 / 37 | +3,350 |
| 43 | 5 / 38 | +8,350 |

These are calculations for the earlier 0.8% nominal-census trial [14, 0.8, LOURENCO_MARQUES, GZA, caps 40–42], [5, Gaspar_1960, 0.8, LM_43_balance]. **If the only goal is one more Gaza level after 41, the next comparison is 43.** At 602,000 residents, keep 32 for the control. At today’s 900,000, 41 and 42 each leave 29,150 workers without a position under these assumptions [8, states 411–412], [13, LM, current].

### If the AEHN scenario were adopted

For a like-for-like test, distribute the Zambezia total using the earlier 1960 owner budgets, rounding by largest remainder to whole thousands [10, “Numerical tests by zone and owner”]. Apply the proposed two prime transfers with owner weights 32, 10, 14, 5 and 7 [6, “Where to put the prime land”]. Keep the same salaries and farm deductions [8, 1836.1.1, states 417–421]. These calculations describe opening capacity only.

| AEHN extrapolation | LM residents | First LM cap covering opening workers | Zambezia residents | First Zambezia cap covering opening workers | Portuguese Zambezia balance at 53 |
|---|---:|---:|---:|---:|---:|
| Flat | 1,391,000 | 76 | 1,012,000 | 65 | −28,300 |
| 0.8% | 1,244,000 | 68 | 905,000 | 59 | −11,800 |
| 1% | 1,210,000 | 66 | 880,000 | 57 | −8,050 |

Source calculations are in [5, AEHN_1850, regional trials and static minima]. These are **diagnostics**. I would not infer land quality from them or automatically raise arable caps. The agricultural evidence and distribution of farms remain separate decisions [15, “Discussion and implications”].

## Discussion and implications

**Historical baseline.** I would carry roughly **4.4 million** as the provisional 1836 national comparison. The independent review’s alternative using the East African trend gives about 4.51 million [16, “How much does the date matter?”]. Both use the AEHN level, so the agreement tells us about sensitivity to the date only. Keep the 0.8% and 1% short backcasts as lower alternatives. Reconcile all three regions before adopting replacement totals.

**Forward growth.** At 1% to 1850 the starting total is 3.864 million. Continuing at that same rate to 1936 would produce 10.45 million. Reaching AEHN’s 4.677 million in 1936 would instead require about **0.19% annualised** over the century [5, AEHN_1850, 1.0], [1, country row 35, 1936]. The 14-year backcast rate does not set the Victoria 3 growth rate. A forward trial should compare both the national total and the regional shares at intermediate dates.

**Playability.** The 602,000 and 770,000 LM trials isolate the employment problem at different sizes. I withdraw the stronger claim that agreement with the local 1860 estimate independently validates the lower start. I would not select a historical population because it fits the available jobs.

### How the migration fits the ledger

The [historical review](maseko_migration_evidence_2026_12_16.md) places the likeliest 1836 base in the Báruè–Gorongosa interior and separates the Tete incident from later settlement [17, “What the reports date” and “People along the route and the later return”]. I favour **B** for a demographic rework, subject to the north-bank country working with no resident primary group at the start [18, “B · Households cross”]. The following is a design comparison.

```mermaid
flowchart TD
    S["1836 · Starting ledger"] --> A["A · Existing populations"]
    S --> B["B · Count a mobile group once in Manica"]
    S --> C["C · Same group, local northern polity"]
    A --> E["1838–39 · Portugal responds to losses"]
    B --> E
    B --> R{"Can the northern share receive households?"}
    C --> R
    R -->|No viable destination by expiry| H["People stay where they are"]
    R -->|Full or partial reception| M["Move eligible households once"]
    M -->|B| K["Keep existing political map"]
    M -->|C| P["Onward travel and later return"]
    P --> D{"Local recognition?"}
    D -->|Yes| G["Maseko identity alongside Chewa"]
    D -->|No| L["Local identity continues"]
```

In the flat AEHN example, the 138,000 Manica and 151,000 northern residents are **owner budgets** [5, AEHN_1850, 0%, MNC_ZAM and MSK_ZAM]. If 5,000 of the latter are the mobile group, start at 143,000 and 146,000. Moving half leaves 140,500 and 148,500. A full crossing gives the original pair. All three sums equal 289,000 [18, “B · Households cross”]. The party of about 2,000 men reported in 1838 cannot supply the number of migrating residents [17, “What the reports date”]. Keep Cuwabo outside the transfer.

## Limitations and evidence gaps

The 1960 share test uses later administrative geography, a period of urban growth and uneven census coverage [3, Table 1 and Appendix Table A]. Agreement between modelled series can reflect shared inputs. The employment test cannot represent every hiring restriction, wage, food price or change of occupation. The location and timing of any Maseko group are a separate historical question. No revised campaign has been run.

## Recommendations and decision record

| Item | Status | Current position |
|---|---|---|
| Cuwabo identity | **agreed** | Represent Cuwabo distinctly. Exact numbers and language implementation remain provisional [6, “How to interpret the cultural assignments”]. |
| National scale | provisional | About 4.4 million as a national comparison. Preserve the 1960 calculations for sensitivity. |
| 1960 regional proportions in 1836 | open | Reconcile the southern estimate and northern residual before fixing owner or culture counts. |
| LM arable | open | 32 for the low control. 41 conditional on 770,000. 42 adds no Gaza employment in the model. |
| Zambezia arable | provisional | 53 and the prime transfers remain a playtest preference. Review alongside any higher resident budget. |
| Maseko migration | open | Compare the [historical record](maseko_migration_evidence_2026_12_16.md) with the [design options](maseko_migration_design_2026_12_16.md). Keep the crossing, passage through the north and later settlement distinct. |
| Gameplay edits and release | deferred | No implementation or version change in this review. |

## References

[1] E. Frankema and M. Jerven, [African Population Database 1850–1960](https://aehnetwork.org/data-research/african-population-database-1850-1960/), African Economic History Network, [version 4.1 workbook](https://aehnetwork.org/wp-content/uploads/2016/02/FRANKEMA-JERVEN-African-Population-Database-1850-1960-version-4.1.xlsx), accessed 16 Dec. 2026. SHA-256 `ec0d828611b03ae81ee10db32137c06a5d31d435e48e4511ff779e8b0b262c8a`. NOTES!A1 carries an older label. NOTES!A10:A11 identify the 4.0 and 4.1 changes.

[2] Spes Bona research, [Reconstruction of the AEHN decadal calculation](sb_population_review_2026_12_16/aehn_trace.csv), 16 Dec. 2026. Rates apply to the decade beginning in the indicated year.

[3] M. da Costa Gaspar, “[Population size, distribution, and mortality in Mozambique, 1960–1997](https://pure.iiasa.ac.at/6736/1/IR-02-049.pdf),” in *Population-Development-Environment in Mozambique: Background Readings*, A. Wils, Ed. Laxenburg, Austria, IIASA, Interim Rep. IR-02-049, 2002, pp. 5–34. [Appendix Table A](https://pure.iiasa.ac.at/6736/1/IR-02-049.pdf#page=38).

[4] G. Liesegang, “[Notes on the internal structure of the Gaza kingdom of southern Mozambique 1840–1895](https://ir.uz.ac.zw/xmlui/bitstream/handle/10646/3686/Liesegang_Notes_on_the_internal_structure_of_The_Gaza_Kingdom.pdf?isAllowed=y&sequence=1#page=5),” in [*Before and After Shaka: Papers in Nguni History*](https://search.worldcat.org/title/Before-and-after-Shaka-:-papers-in-Nguni-history/oclc/8278322), J. B. Peires, Ed. Grahamstown, South Africa, Institute of Social and Economic Research, Rhodes University, 1981, pp. 178–209. ISBN 9780868100500.

[5] Spes Bona research, [National benchmarks, allocations and owner job calculations](sb_population_review_2026_12_16/anchor_scenarios.csv), 16 Dec. 2026. Scenario inputs and formulas described above. National projections use rounded individual residents. Employment tests use regional totals rounded to thousands.

[6] Spes Bona research, [Lourenço Marques and Zambezia under a common growth assumption](mozambique_population_options_2026_12_16.md), 16 Dec. 2026. Earlier comparison.

[7] E. Frankema and M. Jerven, “[Writing history backwards or sideways: Towards a consensus on African population, 1850–present](https://ewoutfrankema.com/wp-content/uploads/2016/05/AEHN_WP_No.10.2013-1.pdf#page=24),” African Economic History Network, Working Paper 10/2013, 2013. [Publication record](https://www.aehnetwork.org/working-papers/writing-history-backwards-or-sideways-towards-a-consensus-on-african-population-1850-present/). Citations use working paper pagination. The [later journal article](https://doi.org/10.1111/1468-0289.12041) has different pagination.

[8] Spes Bona research, [Playtest save observations](sb_population_review_2026_12_16/save_observations.csv), Victoria 3 v1.15.3, 16 Dec. 2026.

[9] Spes Bona research, [Residents of Lourenço Marques and the Gaza hinterland in 1836](lourenco_marques_demography_1836_2026_12_15.md), 15 Dec. 2026.

[10] Spes Bona research, [Zambezia demography](zambezia_demography_1836_2026_12_15.md), 15 Dec. 2026.

[11] Spes Bona research, [Opening population and culture ledger](sb_population_review_2026_12_16/opening_ledger.csv), 16 Dec. 2026.

[12] Paradox Development Studio, [Subsistence production methods](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/production_methods/12_subsistence.txt>), *Victoria 3*, v1.15.3.

[13] Spes Bona research, [Owner weight checks](mozambique_1836_2026_12_15/owner_checks.csv), 15 Dec. 2026.

[14] Spes Bona research, [Alternative workforce calculations](sb_population_review_2026_12_16/workforce_tests.csv), 16 Dec. 2026.

[15] Spes Bona research, [Arable method and recalculation](mozambique_arable_recalculation_2026_12_15.md), 15 Dec. 2026.

[16] Spes Bona research, [Mozambique’s population in 1836](mozambique_anchor_evidence_2026_12_16.md), 16 Dec. 2026.

[17] Spes Bona research, [The Maseko Ngoni and the Zambezi crossing, c. 1839](maseko_migration_evidence_2026_12_16.md), 16 Dec. 2026.

[18] Spes Bona design research, [The Maseko crossing of the Zambezi](maseko_migration_design_2026_12_16.md), 16 Dec. 2026.
