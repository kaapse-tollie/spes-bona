# Why Gaza loses population in Lourenço Marques

15 December 2026 · Playtest SB 0.22.5.6 · Victoria 3 1.15.3

## Executive summary

**Test 48 regional arable levels first, with population held fixed.** Gaza's part of Lourenço Marques (LM) opens with all 140,000 subsistence jobs occupied, 69,150 unemployed workers and a recorded famine [1, 1836-01-01, state 412]. By May 1842 unemployment remains at 42,162 even though every sampled pop is above the starvation threshold [1, 1842-05-01, state 412], [2, lines 1678–1686]. The clearest persistent problem is too few jobs for the opening workforce. Land allocation is a plausible way to address it. The saves cannot tell us exactly how many losses were deaths, foregone births or migration.

## Introduction

The decision is whether to change arable land, the population assigned to Gaza or both. The state region is split between Portugal's port and Gaza's hinterland [3, lines 3405–3421]. Treating them as one economy obscures the problem. I use Gaza's share of Zambezia as a comparison under the same government.

## Research approach

I examined eight existing local saves offline on 15 December, matching country, state, pop, culture, building, decree and famine records. The [dated extract](lm_gaza_save_diagnostics_2026_12_15.csv) records the source filename, SHA-256 and one row per owner and state for each date [1]. The named 1836 and 1838 files carry the 0.22.5 label. The January 1839 checkpoint carries 0.22.6. The saved seed changes between the two groups [1, snapshot and seed columns]. The 1839 checkpoint and the five 1842 autosaves all have seed 4 [1]. These are observations from playtesting, not a controlled experiment.

I used state population by stratum for resident counts and cross-checked totals against the state culture breakdown [1, residents and culture_counts]. For food security I summed each pop's workforce and dependants by location. A pop without a workplace is a household-level proxy. The unemployment column counts workers only. Pop and state totals can differ slightly, by 348 people in the January 1839 LM record, so I keep both series [1, state 412, residents and pop_record_residents].

## Findings

### Opening capacity

SB assigns 32 arable levels to LM [4, lines 1443–1455]. In `start-sb-22-5_1836_01_01.v3` on 1 January 1836, Portugal holds three levels for 10,000 people. Gaza has 29 for 890,000 [1, states 411–412]. One maize farm leaves 28 subsistence levels [1, state 412, buildings]. Each level employs 5,000 peasants [5, lines 1–14]. The opening workforce consists of 140,000 subsistence workers, 13,350 salaried workers and 69,150 unemployed, **31.1% unemployed** [1, state 412]. All 276,600 people in households without a workplace have a recorded previous standard of living of 1 [1, state 412, no_workplace columns].

Opening famine record 2 identifies state 412 [1, 1836-01-01]. Early hardship also reaches employed people. Even in Zambezia, 77,600 of Gaza's 80,000 residents start below 0.40 food security with zero recorded unemployment [1, 1836-01-01, state 420], [2, lines 1678–1686]. Day-one food figures alone therefore give a poor diagnosis.

### After the opening shock

All rows refer to Gaza's LM state. Food columns count people across all households and within the subset lacking a workplace. The game uses food security below 0.40 for starvation and below 0.20 for severe starvation [2, lines 1678–1686].

| Date [1, state 412] | Residents | Subsistence workers | Unemployed workers | People below 0.40 | Of whom without a workplace |
|---|---:|---:|---:|---:|---:|
| 1 Jan 1836 | 890,000 | 140,000 | 69,150 | 868,120 | 276,600 |
| 1 Feb 1838 | 851,780 | 135,000 | 59,733 | 237,903 | 237,863 |
| 1 Jan 1839 | 838,223 | 135,000 | 55,237 | 220,953 | 220,819 |
| 1 Jan 1842 | 804,439 | 135,000 | 43,120 | 0 | 0 |
| 1 May 1842 | 801,131 | 135,000 | 42,162 | 0 | 0 |

By February 1838 all but 40 residents below the threshold belong to workplace-less pops [1, 1838-02-01, state 412]. The state has no active famine record then [1, famine_id]. Starvation depresses births and raises mortality at pop level even outside a declared famine [6, lines 165–178].

From January to May 1842 the state loses another 3,308 residents. At all five monthly checkpoints zero residents are below 0.40 [1, 1842, state 412]. In May 168,262 people in workplace-less pops still have a recorded previous standard of living of 1 [1, 1842-05-01, state 412]. The base growth calculation breaks even at 5 before modifiers [2, lines 1734–1748, 1781–1809]. Low living standards can therefore sustain decline after acute food scarcity subsides.

### A second pressure on mortality

LM's `decree_put_the_riot_down` runs from 22 April 1837 to 22 April 1847 [1, state 412, modifiers]. It applies **+10% mortality** [7, lines 106–113]. It starts too late to explain the opening famine. It can amplify subsequent losses. Both Gaza states also have Violent Suppression in May 1842, a separate decree with a turmoil-related mortality effect [1, states 412 and 420, decrees], [8, lines 132–150].

Gaza's Zambezia share grows from 80,000 to 84,834 with zero recorded unemployment at both endpoints. Portugal's LM share grows from 10,000 to 56,365, all recorded as Portuguese at both endpoints [1, states 420 and 411]. There is no basis for counting Portugal's gain as an equivalent flow out of Gaza. Gaza's LM share falls by 88,869, or 9.99%, between the opening and final observations [1, state 412].

## Discussion and implications

The independent land audit places the region near 48 levels by pooling adjacent regions, with substantial variation [9, “Geographic and regional comparison”]. The independent population audit finds Gaza's 890,000 a high scenario, but no reliable matching census. The historical estimates south of the Save exclude part of this game's region [10, “The Save divides the study area”]. Neither audit supplies an exact historical replacement.

At the opening workforce, 209,150 workers need subsistence income if other jobs stay fixed [1, 1836-01-01, state 412]. That takes 42 levels, plus the maize farm. A regional total of 48 projects to 43 levels for Gaza, leaving about **850 spare jobs** [5, line 13], [9, “Discussion and implications”]. This is a useful diagnostic comparison with little headroom. It cannot guarantee adequate food or long-term growth.

## Limitations and evidence gaps

The snapshots do not isolate net migration, births, deaths, recruitment or changes of employer. The two comparison states differ in their markets or buildings and settlement histories [1, states 411, 412 and 420]. No fresh-start intervention was run. The land split at alternative values is estimated and the 1836 famine may include initial price and hiring effects.

## Recommendations

1. **Pending DP replay.** Use fresh starts, hold ownership and buildings constant, and compare the current 32 levels with 48 at Gaza's existing 890,000. Confirm the observed split and actual staffing in each. Test whether the initial job deficit and sustained starvation shrink [9, “Discussion and implications”].
2. Separately test roughly 750,000 at 32 levels as a population sensitivity check [10, “Recommendations”]. If both changes look justified, test 750,000 at 40 as a combined comparison. With a quarter of residents working, 13,350 other jobs and 35 subsistence levels, that would leave about 850 spare jobs [1, opening workforce], [5, line 13], [9, “Discussion and implications”]. These are diagnostic scenarios.
3. Record employment, food security, living standards, births, deaths and net migration at the start, after three and twelve months, and annually through 1842. Compare the same dates with and without the riot modifier. Check both owners and Gaza's Zambezia share. Early unemployment should fall if land is the binding constraint. Persistent losses at full employment would redirect attention to food prices, wages and mortality.

## References

[1] Spes Bona playtest, [LM and Zambezia state observations, 1836–1842](lm_gaza_save_diagnostics_2026_12_15.csv), local save extract, 15 Dec. 2026. Each date and state identifies a single row. The three state rows follow the order 412, 420, 411 for each snapshot.

[2] Paradox Development Studio, *Victoria 3*, v1.15.3, [Population and food security defines](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/defines/00_defines.txt>).

[3] Spes Bona, [Sub-Saharan African ownership](../../common/history/states/00_states.txt), rev. `4448dd4`.

[4] Spes Bona, [Sub-Saharan African state regions](../../map_data/state_regions/04_subsaharan_africa.txt), rev. `4448dd4`.

[5] Paradox Development Studio, *Victoria 3*, v1.15.3, [Subsistence production methods](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/production_methods/12_subsistence.txt>).

[6] Paradox Development Studio, *Victoria 3*, v1.15.3, [Starvation penalties](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/static_modifiers/00_code_static_modifiers.txt>).

[7] Paradox Development Studio, *Victoria 3*, v1.15.3, [Decree event modifiers](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/static_modifiers/content_4_modifiers.txt>).

[8] Paradox Development Studio, *Victoria 3*, v1.15.3, [Decrees](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/decrees/00_decree.txt>).

[9] Spes Bona, [Arable land in Lourenço Marques and Gaza’s share in 1836](lm_arable_audit_2026_12_15.md), 15 Dec. 2026.

[10] Spes Bona, [Who lived in Lourenço Marques in 1836?](lm_population_audit_2026_12_15.md), 15 Dec. 2026.
