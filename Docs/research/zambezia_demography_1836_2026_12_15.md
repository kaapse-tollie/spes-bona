# Who lived in the game’s Zambezia in 1836?

Spes Bona population and culture audit · 15 December 2026

## Executive summary

**Test 810,000 residents across five owners. Keep 1,150,000 as a high case.** Spes Bona (SB) scripts 1,150,000 and Vanilla 1,285,196 [1, pops, lines 2807–2870], [2, pops, lines 2837–2935]. The closest district reconstruction I could make from the 1960 returns covers 1,504,418 people [3, Appendix Table A, 1960, Zambézia, Tete and Manica e Sofala]. At assumed annual net growth of 0.8%, 0.5% and 0.2%, this implies roughly **560,000, 811,000 and 1,174,000** in 1836. Those are tests of assumptions. The district boundaries, undercount and intervening migration make a single historical total impossible to establish from these returns [3, “Heterogeneity Between Provinces”, opening two paragraphs].

Three allocation problems matter more than the precise regional total.

* **Mutapa** has 280,000 here and another 160,000 in the neighbouring game region [1, pops, lines 2848–2862, 2883–2893]. Even the whole 1960 Mágoe and Tete units together contained only 90,108 [3, Appendix Table A, Tete]. I would reduce the eastern allocation first.
* **Portugal** can represent many African residents along the river. Its 60,000 people coded `portuguese` are much harder to explain [1, pops, lines 2808–2819]. An earlier reconstruction for the wider Portuguese sphere counted only 1,500–3,000 people of Portuguese and Indian origin and their descendants, under an inclusive definition [4, pp. 844–845, Table 1].
* **Maseko** has an Ngoni majority in SB [1, pops, lines 2836–2847]. One major synthesis places the Maseko crossing in 1839 and the separate Jere crossing in 1835 [5, p. 119]. Do not use the latter to date a settled Maseko majority in January 1836.

## Introduction

The unit is everyone ordinarily resident inside `STATE_ZAMBEZIA`, including enslaved people, irrespective of sovereignty. I hold the game borders fixed to ask what a population revision alone could do. `POR`, `GZA`, `MSK`, `MTP` and `MNC` mean the game’s Portugal, Gaza, Maseko, Mutapa and Manica allocations [1, states, lines 3463–3492, country overrides, lines 113–125, 162–170], [2, country names, entries MNC, MSK and MTP]. I abbreviate `STATE_LOURENCO_MARQUES` to LM. A country can have residents in several regions. A household enters this account once.

## Research approach

Targeted review on 15 December 2026. I compared the installed histories, province colours and hub keys offline, summed the population blocks and used older project research to identify propositions to check. I searched in English and Portuguese for *Rios de Sena*, *prazos*, *mapas da população*, *recenseamento*, Quelimane, Sena, Tete, Sofala, Ngoni, Maseko, Musapa, Tonga, Nyungwe and Cuwabo. I followed citations into the Universidade Eduardo Mondlane archive, CEAUP, KNAW, IIASA, the University of Zimbabwe, SOAS and Ghent repositories and checked a traveller’s account in Project Gutenberg. I used the archival returns as reproduced by scholars. I did not see the original manuscripts. The full 1920 British manual cited in the earlier notes was inaccessible, so none of my calculations relies on its unverified figures. No game or save was run.

## Findings

### The two starts

These are the sums of explicit `create_pop` sizes. SB precedes each allocation with a population removal instruction [1, pops, lines 2807–2870]. No claim about the simulated population follows from these sums alone.

| Owner | Vanilla by culture, including enslaved people [2, pops, lines 2837–2935] | SB by culture [1, pops, lines 2807–2870] | Vanilla → SB | Change |
|---|---|---|---:|---:|
| POR | Sena 183,996, Portuguese 8,396, Shona 96,004, Lacustrine Bantu 88,000, Swahili 12,004 | Sena 340,000, Portuguese 60,000 | 388,400 → 400,000 | +11,600 |
| GZA | Identical to POR in all five rows | Shangaan 20,000, Shona 45,000, Tonga 15,000 | 388,400 → 80,000 | −308,400 |
| MSK | Nguni 23,500, Shona 109,900, Sena 10,000, Lacustrine Bantu 63,996 | Ngoni 50,000, Chewa 40,000 | 207,396 → 90,000 | −117,396 |
| MTP | Shona 63,000 | Shona 150,000, Chewa 90,000, Tonga 40,000 | 63,000 → 280,000 | +217,000 |
| MNC | Shona 200,000, Sena 30,000, Lacustrine Bantu 8,000 | Shona 300,000 | 238,000 → 300,000 | +62,000 |
| **Total** | | | **1,285,196 → 1,150,000** | **−135,196** |

Vanilla explicitly marks 5,000 people in MSK and 10,000 in MNC as enslaved [2, pops, lines 2895–2904, 2915–2933]. SB has no explicit slave rows here [1, pops, lines 2807–2870]. The repeated POR and GZA allocations make Vanilla a poor independent benchmark for historical ownership [2, pops, lines 2837–2881].

### Geography and duplicate risks

Both maps use region 253, the same 44 distinct province identifiers and the same five hub provinces [1, region, lines 1107–1118], [2, region, lines 1107–1117]. The ownership lists cover all 44 once, with POR and GZA explicitly unincorporated [1, states, lines 3463–3492], [2, states, lines 3463–3492]. I matched each RGB identifier to its mean pixel position in SB’s map, measured from the top left. The coordinates below support **relative position only** [1, province map, colours in states, lines 3466–3487].

| Owner | Provinces | Map evidence and working interpretation [1, province map and region, lines 1113–1117], [2, hubs, lines 3002–3006, 3019–3023], [6, central Mozambique] |
|---|---:|---|
| POR | 16 | River and coastal strip. Wood `xA530D0` (4865, 2475) is Vanilla Tete, farm `x6EDE1E` (4911, 2519) Mopeia, city `xF0ABE1` (4929, 2519) Quelimane and port `x65E3CE` (4887, 2564) Sofala. Sena lies within the river proxy, with no separate hub. |
| MSK | 10 | Northern and western Tete. Mine `xD40AFF` (4844, 2444) is Vanilla Manje. |
| MTP | 3 | `x2AB129`, `x357FEE` and `x30D099` run west to east just south of the upper river strip. Test a southern Tete allocation. |
| MNC | 10 | Interior centroids between rows 2492 and 2551. Use the Báruè and Gorongosa hinterland and test the Chemba edge. |
| GZA | 5 | Centroids between rows 2550 and 2592, east of LM’s Chimoio mine `x89F9FC` (4858, 2565). Use the lower Pungwe area. The river is an approximate divider. |

SB’s Portuguese strings call **both** city and port Quelimane and label the farm Mocuba, mine Tete and wood Gurúè [1, hub overrides, lines 198–202]. Using all those names as geographical evidence would move the inferred catchment north and count Quelimane twice. I use the inherited positions and geographic names as guides, treating Mocuba as a sensitivity and excluding Gurué [2, hubs, lines 3002–3006], [6, Zambézia and Sofala].

* **LM boundary.** I put the 1960 districts of Búzi, Chimoio, Manica, Mossurize and Sofala in LM, totalling 366,234 [3, Appendix Table A, Manica e Sofala]. The old Sofala settlement is a comparator for the coast even though its namesake game port lies in Zambezia. Moving the 39,625-person Sofala unit across the line would shift about 21,350 in the 0.5% test [3, Appendix Table A, Sofala]. Debit LM for the same amount. Liesegang locates the Gaza centre of 1836–38 at Mussurize or Musapa north of the Save [7, p. 182]. It falls in the LM allowance here.
* **Northern boundary.** The 1960 Quelimane unit stands in for the city and adjacent countryside. Later divisions separated the city and reorganised Quelimane district into Inhassunge and Nicoadala [3, administrative appendix, 1980 and 1997, “Província da Zambézia”]. Do not add these districts again. SB already places Makua, Lomwe, Chewa and Swahili populations in `STATE_MOCAMBIQUE` [1, pops, lines 2039–2086].
* **Western boundary.** `STATE_ZAMBEZI` is region 254 [1, region, lines 1137–1141]. MTP has 14 provinces there and MNC six [1, states, lines 5161–5175]. Their respective 160,000 and 160,000 residents there, and 55,000 Tonga in MSH, stay outside this reconstruction [1, pops, lines 2871–2900]. A sphere of influence spanning the frontier cannot be assigned in full to both regions.

### What the nearer evidence counts

| Place and date | Evidence and its limits |
|---|---|
| Wider Portuguese sphere, c. 1750–1800 | Ribeiro da Silva estimates 75,000–80,000 free African couples and 375,000–400,000 people in those families [4, p. 844]. The printed totals imply five people per couple, while the prose assumes two adults and six children [4, p. 844]. This is evidence for substantial African settlement and dependence around estates. I do not convert the households into a regional count. |
| Three river districts, 1806 | The enslaved population rows give Quelimane 4,662, Sena 4,730 and Tete 1,244 [4, p. 846, Table 3]. Their sum is 10,636. The displayed total is 21,836 with no Zumbo value shown [4, p. 846, Table 3]. I use neither as a complete return. The author also records movement following drought and changing demand for enslaved labour [4, p. 847]. |
| Zambézia, 1819, and Tete, 1821 | In the reported Christian population of Zambézia, 12.9% were classified European, 25.5% Goan and 61.6% of mixed descent [8, pp. 16–17]. The Isaacmans give an estimated 50,000 for the then province of Tete, with 259 Africans and people of mixed descent registered as Christians [8, p. 34, n. 142]. The register is selective and its geographic scope cannot stand for all modern Tete. Neither Christianity nor descent determines a game culture. |
| Sofala and Quelimane, 1844–45 | Capela reports 187 free and 621 enslaved people at Sofala, 808 combined, and 299 free and 4,330 enslaved at Quelimane, 4,629 combined [9, p. 36, nn. 25–27]. The governor warned that owners in Sena and Tete concealed numbers, and described abandoned estates amid sales and flight [9, pp. 35–36, nn. 21, 27]. Treat these as settlement returns with serious omissions. |
| Tete, mid-century | Livingstone inferred about 4,500 people from huts and households, usually no more than 2,000 present, with fewer than twenty Portuguese excluding soldiers [10, ch. 31, paragraphs beginning “A wall about ten feet” and “Generally there are”]. Seasonal absence explains part of the gap in his account. Do not count people at home and in their fields separately. |

The nineteenth-century evidence points to overlapping authority. The Pereira family’s Makanga connections ran through Chewa kingship. The Cruz or Bonga family gained influence among Tonga chiefs near the Luenha confluence, where both Mutapa and Báruè made claims [8, pp. 20–23]. Treat `POR` as a convenient location for residents of game-held territory. The historical *prazos* were privately administered estates linked to the Crown [11, pp. 4–5]. Chikunda communities drew people from diverse backgrounds [12, p. 150]. Neither estate residence nor service supplies a second population to add.

### Revisiting the previous estimate

The earlier project memo proposed 950,000, bounded at 800,000–1,150,000, by comparing all Tete, Quelimane and Mozambique Company figures, about 977,000 in aggregate [13, lines 341–353]. It assigned 370,000 to a broad inland Mutapa and Báruè remainder and used a combined town and trading group of 15,000–60,000 [13, lines 399–408, 489–502]. The earlier review already flagged the geographic aggregation and Ngoni timing [14, line 24]. That geographical remainder is much larger in concept than the three MTP provinces. The top of a combined urban range cannot justify 60,000 `portuguese`.

Direito independently reproduces a 1915 count of 290,124 Africans for the Company territory, against 104,914 in 1900, and describes administrative coverage problems and migration [15, pp. 115–116, Table 1]. Its reach included territory south of the Save [15, p. 36, Map 1]. A shared illustrative allowance of 100,000 for LM north of the Save and 10,000 already covered in the south leaves 180,124 for Zambezia. At 0.5% over 79 years that implies about 121,500 here, well below the 1960-based 222,800 for this zone. As a countercheck, the listed districts of Gorongosa, Neves Ferreira, Sena and Beira comprise 49,182 of 134,818 km² [15, p. 146, Table 3]. Equal density would give them only about 105,800 of the 1915 count. Neither division measures actual settlement. The discrepancy argues for testing a smaller southern component.

### Numerical tests by zone and owner

I sum nominal 1960 populations within the selected administrative units, then divide each by `(1 + g)^124`. The chosen rates span slow net change to sustained growth. Each bundles births, deaths and migration into one assumption. They have no estimated probability. Higher growth implies fewer people at the start. All input rows are from the same census series [3, Appendix Table A, 1960, named units]. No weights come from province counts, arable units or pixel areas.

| Zone and assigned owner | 1960 units used [3, Appendix Table A, 1960] | 1960 subtotal | 1836 at 0.8% | At 0.5% | At 0.2% |
|---|---|---:|---:|---:|---:|
| Lower Zambezi and coast · POR | Chinde, Maganja da Costa, Mopeia, Morrumbala, Namacurra, Quelimane | 619,533 | 231k | 334k | 484k |
| Tete north and west · MSK | Angónia, Macanga, Marávia, Zumbo | 224,044 | 83k | 121k | 175k |
| Tete south-west · MTP | Mágoe and half Tete | 56,332 | 21k | 30k | 44k |
| Tete river · POR | Moatize, Mutarara and half Tete | 190,976 | 71k | 103k | 149k |
| Lower river and coast · POR | Cheringoma, Marromeu, Sena | 119,023 | 44k | 64k | 93k |
| Interior · MNC | Báruè, Chemba, Gorongosa | 205,623 | 77k | 111k | 160k |
| Pungwe · GZA | Beira, Dondo | 88,887 | 33k | 48k | 69k |
| **Total** | **Three non-overlapping catchments** | **1,504,418** | **560k** | **811k** | **1,174k** |

Totals precede rounding. The odd Tete resident goes to MTP in the displayed split. The model puts all 471,352 of Tete, 45.3% of 1,368,731 in Zambézia and 53.0% of 779,767 in Manica e Sofala on this side [3, Appendix Table A, 1960]. POR’s three rows sum to about 346k, 501k and 726k respectively. The current SB total implies 0.217% net growth and the earlier 950,000 implies 0.371% under these same assumptions [1, pops, lines 2807–2870], [13, lines 341–353], [3, Appendix Table A, 1960].

**How far could the boundary move?** These are independent tests against the middle column.

* Giving MTP none or all of the 67,553-person Tete unit changes its middle test to 12k or 49k. POR absorbs the difference [3, Appendix Table A, Tete, Mágoe]. Putting Chemba with the lower river instead shifts about 43k from MNC to POR [3, Appendix Table A, Chemba]. Neither changes the total.
* Excluding Maganja da Costa reduces this region by 68k. Adding Mocuba instead of leaving it outside raises it by 41k [3, Appendix Table A, Maganja da Costa and Mocuba]. Any such shift belongs in the northern region’s account too.
* An independent geographic check uses the 2007 district rows. Quelimane city, Chinde, Inhassunge, Maganja da Costa, Mopeia, Morrumbala, Namacurra and Nicoadala sum to 1,590,970 of 3,890,457 (40.9%) [16, p. 135, Table A3]. Báruè, Guro, Macossa and Tambara plus Sofala excluding Búzi, Chibabava and Machanga give 1,643,540 of 3,124,047 (52.6%), or 49.2% when Beira and Chimoio cities are removed from both sides of the comparison as applicable [16, pp. 133–134, Tables A1–A2]. Using rounded **40% and 50%** instead, with all Tete, gives **524k, 759k and 1,100k** from the 1960 totals [3, Appendix Table A, 1960]. I use modern data only to challenge the boundaries.

### What the culture keys mean

**Tonga is the main ambiguity.** Vanilla defines `tonga` with southern Bantu heritage and `language_tonga`, whose only group specification is Bantu [2, cultures, lines 20217–20222, languages, lines 888–891]. Its only homeland in the inspected Vanilla states is LM, where 57,000 POR and 323,000 GZA residents use that key [2, states, lines 3405–3426, pops, lines 3350–3379]. The definition alone cannot distinguish the various peoples called Tonga.

SB replaces that homeland in LM with `tsonga` and `shangaan` alongside `shona`, then puts `tonga` in region 254 [1, states, lines 3423–3425, 5172–5174]. It adds a distinct Tsonga language assignment and gives both Shangaan and Ngoni the Nguni language [1, cultures, lines 442–503]. The most consistent SB reading is **a Zambezi valley proxy**. The record supports Tonga communities near the Luenha and later in Changara, Guro and Báruè [8, p. 22], [17, pp. 169–170]. Earlier sources also used the name near Sofala and sometimes for tributary populations of varied origin [18, p. 127]. Even some later self-identified Tonga in Changara spoke Shona [19, p. 186]. I would retain a modest valley allowance, avoiding a direct equivalence to Tsonga, Inhambane’s Bitonga or every historical use of the name.

**Homelands and other available choices.** Both starts assign region 253 only `sena`, `shona` and `lacustrine_bantu` homelands [1, states, lines 3489–3491], [2, states, lines 3489–3491]. SB places no `lacustrine_bantu` residents here [1, pops, lines 2807–2870]. Vanilla describes that key with reference to the Great Lakes and gives `chewa` and `sena` the same Nyasa language but different heritages [2, cultures, lines 19482–19486, 19526–19530, 20013–20017]. The first homeland question I would revisit is Chewa in the north, given the Makanga evidence [8, pp. 20–21]. I would keep homeland changes separate from the population test.

| Historical distinction | How the test represents it |
|---|---|
| Tete and the middle valley | Nyungwe and Shona speech overlapped across the frontier. The labels can hide Korekore, Tavara, Barwe, Tonga and Nsenga communities [20, pp. 13, 144]. I group river communities under `sena`, upland communities under `shona`, and much of the northern plateau under `chewa`. All three compress local distinctions. |
| Sena, Manica and the Pungwe | Later language geography places Sena from Tambara and Chemba towards Chinde, Ndau communities around Dondo, Beira, Gorongosa and further south, and Tewe around Chimoio [12, pp. 144–146]. Use `shona` for the Manyika, Báruè, Tewe and Ndau allowance, with `sena` in the river districts. Their actual shares in 1836 remain unknown. |
| Quelimane and the delta | Cuwabo or Chuabo around Quelimane is classified with Makhuwa and Lomwe, separately from Sena. Chinde and Inhassunge varieties show Sena contact [11, secs. 1.3.1 and 1.4]. The game offers `makua` and `lomwe`, both using the Makua language [2, cultures, lines 19735–19739, 19808–19812]. Use `makua` only if a current key must cover the eastern coastal allowance. It misnames people whose local identity warrants distinction [12, pp. 150–151]. |
| Town, trade and estate households | `portuguese` carries Iberian heritage, Catholic religion and Lusophone language [2, cultures, lines 3057–3061]. Goan, mixed, African Christian and Muslim trading households cannot be inferred from that key [8, pp. 16–17, 19–21], [18, p. 126]. Preserve them within the local allowances. I could not derive separate defensible numbers for `swahili`, `gujarati` or `marathi` [2, cultures, lines 19218–19222, 21618, 21813]. |

## Discussion and implications

**One rounded test, in thousands of residents.** The owner totals come from the middle district scenario above [3, Appendix Table A, 1960]. The cultural divisions are my modelling choices within those budgets. They are deliberately coarse and carry much lower confidence than the geographical groupings.

| Owner | Sena | Shona | Chewa | Tonga | Cuwabo coastal proxy | Portuguese | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| POR | 270 | 10 | 15 | 5 | 199 | 1 | 500 |
| MSK | 20 | 0 | 100 | 0 | 0 | 0 | 120 |
| MTP | 0 | 20 | 0 | 10 | 0 | 0 | 30 |
| MNC | 45 | 65 | 0 | 0 | 0 | 0 | 110 |
| GZA | 20 | 30 | 0 | 0 | 0 | 0 | 50 |
| **Total** | **355** | **125** | **115** | **15** | **199** | **1** | **810** |

For comparison, these are **whole-region culture totals in people**. The Cuwabo allowance stays separate here to show the cost of choosing a proxy. The first two columns sum the scripted rows [2, pops, lines 2837–2935], [1, pops, lines 2807–2870]. The last column sums the test above.

| Key or allowance | Vanilla | SB | Rounded test |
|---|---:|---:|---:|
| `sena` | 407,992 | 340,000 | 355,000 |
| `shona` | 564,908 | 495,000 | 125,000 |
| `chewa` | 0 | 130,000 | 115,000 |
| `tonga` | 0 | 55,000 | 15,000 |
| Cuwabo zone, provisionally `makua` | 0 | 0 | 199,000 |
| `portuguese` | 16,792 | 60,000 | 1,000 |
| `lacustrine_bantu` | 247,996 | 0 | 0 |
| `swahili` | 24,008 | 0 | 0 |
| `nguni` | 23,500 | 0 | 0 |
| `ngoni` | 0 | 50,000 | 0 |
| `shangaan` | 0 | 20,000 | 0 |
| **Total** | **1,285,196** | **1,150,000** | **810,000** |

### How the test divides the district budgets

* **POR.** Maganja da Costa, Namacurra and Quelimane together yield about 202k in the middle test [3, Appendix Table A, 1960, those rows]. Round to 200k and reserve 1k of that for the narrow Portuguese key, leaving 199k in the coastal proxy. The other three Zambézia units and the lower-river group supply roughly 200k under Sena [3, Appendix Table A, 1960, Chinde, Mopeia, Morrumbala, Cheringoma, Marromeu and Sena]. Split the remaining 100k in Tete across Sena 70, Chewa 15, Shona 10 and Tonga 5. For sensitivity, move up to 50k of the coastal proxy to Sena, and vary Portuguese from 0.5k to 3k against that proxy. Even the latter uses the scale of the earlier *whole* sphere’s inclusive upper figure [4, pp. 844–845].
* **MSK and MTP.** Angónia and Macanga yield 92k together, Marávia and Zumbo 29k [3, Appendix Table A, 1960, Tete]. Round to a 100k northern Chewa and 20k river allowance. The strict chronology test leaves zero separately coded Ngoni. If retaining a visible MSK primary group is essential, test 5k or 10k `ngoni` out of the 100k, explicitly a design concession [1, country overrides, lines 162–170], [5, p. 119]. MTP’s 10k Tonga tests a minority in the southern valley. Vary it from zero to 20k against Shona, given the classification ambiguity [17, pp. 169–170], [19, p. 186].
* **MNC and GZA.** Chemba yields about 43k in the middle test, which supplies the rounded 45k Sena allowance [3, Appendix Table A, Chemba]. GZA’s 30k Shona and 20k Sena test an Ndau and river contact zone. Reverse the proportions as an alternative [12, pp. 144–145]. I assign no second `shangaan` court here. A 5k detachment, if desired, should exchange places with 5k Shona in LM to preserve both region and country totals [7, p. 182]. SB already has 25k Shangaan in LM [1, pops, lines 3238–3253].

At fixed neighbouring populations this test would put GZA at 940k, MTP at 190k and MNC at 270k across the relevant two-region pairs [1, pops, lines 2871–2900, 3230–3254]. With a separate LM revision, use **revised LM Gaza + 50k**. The SB Gaza helper explicitly targets Sena, Shona and Tonga in Zambezia [1, Gaza effects, lines 22–44, 56–64]. A culture shift could therefore change the exposed population even if the owner total is unchanged.

## Limitations and evidence gaps

The 124-year calculation cannot recover periods of decline, recoveries or net migration. Even the 1960 baseline has omissions [3, “Heterogeneity Between Provinces”]. Applying a uniform rate to Beira and rural districts is particularly uncertain. The 1915 comparison uses different boundaries and an administrative racial category [15, pp. 115–116]. The 1821 Tete estimate is too geographically uncertain to validate the larger area. Historical evidence is strongest for settlement scale, social distinctions and chronology, weakest for the share of any one language or political allegiance. Zero in a test means no separately allocated population.

## Recommendations

1. **Correct the largest classification problems first.** Separate Portuguese culture from estate control and Maseko leadership from the resident population. Preserve the people reclassified [4, pp. 844–845], [5, p. 119], [8, pp. 16–23].
2. **Compare the present start with 810k under unchanged borders and land.** The most informative separate check is the small eastern Mutapa allocation. Retain the 560k and 1,174k tests to assess dependence on the growth assumption [3, Appendix Table A, 1960].
3. **Keep the coastal proxy visible in the decision.** A single Sena bloc obscures Cuwabo. A Makua label introduces a different simplification [11, secs. 1.3.1 and 1.4]. Keep the 199k allowance separate in working records whatever key is chosen. Review explicit legal status and homelands independently. The 1844–45 settlement ratios cannot determine a state-wide slavery rate [9, pp. 35–36].

## References

[1] Spes Bona, *A Southern Africa Flavour Pack*, local revision `4448dd40a71a`, inspected 15 Dec. 2026. [Pops](../../common/history/pops/04_subsaharan_africa.txt), [states](../../common/history/states/00_states.txt), [region](../../map_data/state_regions/04_subsaharan_africa.txt), [province map](../../map_data/provinces.png), [hub overrides](../../localization/english/replace/dynamic_state_and_hub_names_l_english.yml), [cultures](../../common/cultures/sb_southern_african_cultures.txt), [country overrides](../../common/country_definitions/zz_sb_southern_africa_country_definition_overrides.txt), [Gaza effects](../../common/scripted_effects/sb_eastern_sphere_effects.txt).

[2] Paradox Development Studio, *Victoria 3*, installed revision `95a042d0b25a`, inspected 15 Dec. 2026. [Pops](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/history/pops/04_subsaharan_africa.txt>), [states](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/history/states/00_states.txt>), [region](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/map_data/state_regions/04_subsaharan_africa.txt>), [hubs](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/localization/english/hub_names_l_english.yml>), [country names](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/localization/english/countries_l_english.yml>), [cultures](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/cultures/00_cultures.txt>), [languages](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/discrimination_traits/01_languages.txt>).

[3] M. da Costa Gaspar, “[Population size, distribution, and mortality in Mozambique, 1960–1997](https://pure.iiasa.ac.at/id/eprint/6736/1/IR-02-049.pdf#page=39),” in *Population-Development-Environment in Mozambique: Background Readings*, A. Wils, Ed. Laxenburg, Austria, IIASA, Interim Rep. IR-02-049, 2002, pp. 5–34.

[4] F. Ribeiro da Silva, “[Relações laborais em Moçambique, 1800](https://pure.knaw.nl/ws/files/1570128/FRS_Mozambique.pdf),” *Diálogos*, vol. 17, no. 3, pp. 835–868, 2013, [doi 10.4025/dialogos.v17i3.796](https://doi.org/10.4025/dialogos.v17i3.796).

[5] L. D. Ngcongco, “[The Mfecane and the rise of new African states](https://sahistory.org.za/sites/default/files/archive_files/general_history_africa_vi_0.pdf#page=146),” in *General History of Africa*, vol. VI, *Africa in the Nineteenth Century until the 1880s*, J. F. A. Ajayi, Ed. Paris, France, UNESCO, 1989, ch. 5. ISBN 9789231017124.

[6] United Nations, “[Mozambique](https://www.un.org/geospatial/sites/default/files/files/documents/2020/Apr/mozambique_3706_r6_may_16_125.pdf#page=1),” Map 3706, rev. 6, May 2016.

[7] G. Liesegang, “[Notes on the internal structure of the Gaza kingdom of southern Mozambique 1840–1895](https://ir.uz.ac.zw/xmlui/bitstream/handle/10646/3686/Liesegang_Notes_on_the_internal_structure_of_The_Gaza_Kingdom.pdf?isAllowed=y&sequence=1#page=7),” in *Before and After Shaka: Papers in Nguni History*, J. B. Peires, Ed. Grahamstown, South Africa, Institute of Social and Economic Research, Rhodes University, 1981, pp. 178–209. ISBN 9780868100500.

[8] A. Isaacman and B. Isaacman, “[Os prazeiros como trans-raianos: Um estudo sobre transformação social e cultural](https://ahm.ghost.uem.mz/wp-content/uploads/sites/38/2025/10/Boletim-do-Arquivo-Historico-de-Mocambique-No10-Especial-Outurbro-de-1991.pdf#page=7),” J. P. Borges Coelho, trans., *Arquivo, Boletim do Arquivo Histórico de Moçambique*, no. 10, pp. 5–48, Oct. 1991.

[9] J. Capela, [*Moçambique pela sua História*](https://africanos.eu/images/publicacoes/livros_electronicos/EB020.pdf#page=36), 1st ed. Porto, Portugal, Centro de Estudos Africanos da Universidade do Porto, 2010. ISBN 9789898156235.

[10] D. Livingstone, [*Missionary Travels and Researches in South Africa*](https://www.gutenberg.org/files/1039/1039-h/1039-h.htm), [Project Gutenberg eBook 1039](https://www.gutenberg.org/ebooks/1039), electronic release 11 Feb. 2006.

[11] R. Guérois, “[A grammar of Cuwabo (Mozambique, Bantu P34)](https://biblio.ugent.be/publication/8561497),” Ph.D. dissertation, Université Lumière Lyon 2, Lyon, France, 2015.

[12] E. Medeiros, [*Espigueiros, silos e celeiros em Moçambique*](https://africanos.eu/images/publicacoes/livros_electronicos/EB_026.pdf#page=150), 1st ed. Porto, Portugal, Centro de Estudos Africanos da Universidade do Porto, 2025. ISBN 9789898156389.

[13] Spes Bona working papers, “[05 Mozam & Zim pop research](<../../../References/Pop rework/Research results/05 Mozam & Zim pop research.md>),” *Pop rework*, `STATE_ZAMBEZIA`, inspected 15 Dec. 2026.

[14] Spes Bona working papers, “[Pop rework v012 auditor decisions](<../../../References/Pop rework/Audit results/pop_rework_v012_auditor_decisions.md>),” row `STATE_ZAMBEZIA`, inspected 15 Dec. 2026.

[15] B. P. T. Direito, “[Políticas coloniais de terras em Moçambique: O caso de Manica e Sofala sob a Companhia de Moçambique, 1892–1942](https://landsoverseas.wordpress.com/wp-content/uploads/2012/01/direito2013_polc3adticas-coloniais-de-terras-em-moc3a7ambique.pdf),” Ph.D. dissertation, Universidade de Lisboa, Lisbon, Portugal, 2013.

[16] I. Nhantumbo, Ed., A. Maússe, M. Cumbe, L. Chicamisse and D. Ceita, [*Desmatamento na Paisagem do Corredor da Beira: O papel de factores socioeconómicos*](https://www.iied.org/sites/default/files/pdfs/migrate/13601PIIED.pdf#page=137). London, UK, IIED, 2018. ISBN 9781784315726.

[17] A. B. Eliseu and E. Medeiros, “[Formas de cooperação e ajuda-mútua nas comunidades Nyungwe de Tete](https://ahm.ghost.uem.mz/wp-content/uploads/sites/38/2025/10/Boletim-do-Arquivo-Historico-de-Mocambique-No10-Especial-Outurbro-de-1991.pdf#page=171),” *Arquivo, Boletim do Arquivo Histórico de Moçambique*, no. 10, pp. 169–184, Oct. 1991.

[18] G. Farrer, “[Os ‘colonos’ do Vale do Zambeze: Uma introdução](https://periodicos.ufmg.br/index.php/temporalidades/article/view/5453),” *Temporalidades*, vol. 4, no. 2, pp. 122–141, 2012.

[19] Y. Adam, “[Guerra, fome, seca e desenvolvimento: Lições de Changara, Moçambique](https://ahm.ghost.uem.mz/wp-content/uploads/sites/38/2025/10/Boletim-do-Arquivo-Historico-de-Mocambique-No10-Especial-Outurbro-de-1991.pdf#page=187),” *Arquivo, Boletim do Arquivo Histórico de Moçambique*, no. 10, pp. 185–207, Oct. 1991.

[20] A. S. Marizane, “[Religious change in the trans-frontier Nyungwe-speaking region of the middle Zambezi, c.1890–c.1970](https://eprints.soas.ac.uk/23580/1/Marizane_4286.pdf),” Ph.D. dissertation, SOAS, University of London, London, UK, 2016.
