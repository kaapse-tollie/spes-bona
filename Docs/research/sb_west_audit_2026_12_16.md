# Western Spes Bona population and subsistence audit

16 December 2026 · Research only · 1 January 1836 start

## Executive summary

**Reopen the Ovambo count across the Angola border and the land boundary between Bechuanaland and West Transvaal first.** The script assigns 95,000 Ovambo to Hereroland and another 28,100 to South Angola [1, lines 2593–2597, 2945–2954]. The historical estimate of roughly 100,000 covers communities on both sides, including most of Uukwanyama in Angola [2, pp. 21, 42–44]. The August land model assigns the entire modern North West province to West Transvaal [3, rows 5, 7], even though SB places Vryburg and Taung in Bechuanaland [4, lines 451–454], [5, district 3]. Both errors can make local pressure look worse. Neither establishes the cause of a famine.

I found **no explicit annual growth assumption** for the three western state estimates in the May work or for the Tswana component of the old Northern Cape [6, lines 13, 21, 26–27], [7, lines 27–83, 201–245], [8, lines 305–345], [9, lines 201–243, 269–283]. Keep the opening counts and land levels as a comparison case while checking the affected owner shares. Cutting population or equating all grazing hectares with crop land would obscure which correction matters.

## Introduction

The decision is whether the western states warrant a demographic revision, additional productive land or a different division of existing capacity. I count residents once by scripted culture and owner. I treat historical constituencies, cultural groups and occupied territories separately. A rate joining two estimates is a sensitivity calculation unless both observations cover comparable populations.

## Research approach

On 16 December 2026 I compared SB revision `4448dd4` with its earlier population commits, the May decisions and the August resource tables. I added each `create_pop` size, compared owner province sets with the map and checked their colours in the province raster [1, western state blocks], [10, western state blocks], [11, western state blocks], [12, south-western Africa]. I used a targeted English-language search for Owambo or Ovambo demography, Hahn’s Nama list, Niais, Barolong displacement, pre-1904 Tswana estimates, early Botswana censuses and seasonal grazing. I followed citations from the earlier work to OpenUCT, Doria and the reformatted Botswana manuscript, checked later demographic criticism through Project MUSE and Cambridge, and compared Statistics Botswana, OpenBU and FAO records. This was a targeted audit. No simulation was run.

## Findings

### What the scripts actually contain

Each owner cell lists culture and residents. The final column gives the number of provinces with the `prime_land` designation by owner. These are script inputs. The game determines the actual split of land.

| State | Owner and culture counts | Total | Arable and subsistence | Prime provinces | Evidence |
|---|---|---:|---|---|---|
| Hereroland | HRO 76,000 Herero + 25,500 Damara · OVB 95,000 Ovambo + 4,000 Kavango Bantu · SAN 5,000 San · ORL 1,200 Oorlam + 4,500 Damara | 211,200 | 18 pasture | OVB 1 | [1, lines 2933–2976], [10, lines 5120–5152], [11, lines 1196–1214] |
| Namaqualand | CAP 72 Nama · NAM 16,250 Nama + 1,000 San · SAN 1,000 Nama + 4,000 San | 22,322 | 5 pasture | CAP 1, SAN 2 | [1, lines 2902–2932], [10, lines 5095–5119], [11, lines 1166–1184] |
| Botswana | TSW 24,500 Tswana + 500 San · LZO 10,000 Kavango Bantu + 2,000 San · SAN 6,000 Tswana + 9,000 San | 52,000 | 8 farm | LZO 5 | [1, lines 3195–3229], [10, lines 1970–1990], [11, lines 1413–1429] |
| Bechuanaland | TSW 30,250 Tswana + 500 San · SAN 500 Nama + 5,000 San | 36,250 | 4 farm | None | [1, lines 3255–3278], [10, lines 9130–9147], [11, lines 1394–1408] |

My sum is **321,772 people across 35 levels** [1, four blocks above], [11, same states]. The four province sets reconcile with their owners, including the 65 Namaqualand provinces and 129 Botswana provinces [10, lines 1970–1986, 5095–5114, 5120–5144, 9130–9143], [11, lines 1169, 1199, 1397, 1416]. The gross state averages hide marked splits. NAM holds 17,250 of 22,322 residents yet has none of the three prime provinces, and LZO holds 12,000 of 52,000 with all five [1, lines 2902–2932, 3195–3229], [10, lines 1978–1980, 5095–5114], [11, lines 1177, 1423].

### How the figures changed

* **Hereroland.** The May estimate of 211,200 survives [6, line 26], [1, lines 2933–2976]. Its 30,000 Damara appear once, split 25,500 and 4,500. The latter are an allocation to ORL inside that total [7, lines 105–110], [1, lines 2939–2943, 2963–2974]. Adding a further 4,500 would duplicate them.
* **Namaqualand.** The May central figure was 18,000 and the upper figure 22,250, including up to 50 at CAP [7, lines 201–245]. Recounting the same state at commits `aeb54cc`, `f3e9973` and `6327bfc` gives 18,000 → 22,250 → 22,322. The last change added 72 Nama at CAP [1, those revisions, STATE_NAMAQUALAND]. The upper total had already been reached. The 72 are not evidence of a European settlement. If preserving the upper bound, move 72 from NAM’s Nama row to cover the existing CAP row rather than adding them again. This is bookkeeping, with no material regional effect.
* **Botswana.** The script went from 38,000 to the May upper figure of 52,000 at `f3e9973` [1, revisions `aeb54cc` and `f3e9973`, STATE_BOTSWANA], [8, lines 305–345]. The three owner maxima sum to 54,000. The script holds SAN at 15,000, so summing the maxima would add an unwarranted 2,000 [8, lines 318–345], [1, lines 3195–3229].
* **Bechuanaland.** The old Northern Cape’s 78,500 at `9c57fbc` became 29,300 Northern Cape, 13,250 Griqualand West and 35,950 Bechuanaland at `5b35e7a`. Both sides of the split sum to 32,000 Tswana [1, those revisions, three named state blocks]. The current three sum to 82,900, still with 32,000 Tswana across Bechuanaland and Griqualand West [1, lines 3143–3194, 3255–3278, 3341–3357]. The original 62,000 estimate concerns the old parent [6, line 13]. Adding a new Bechuanaland estimate to that intact parent would duplicate people.

### Historical checks and growth

**Northern Namibia.** Siiskonen’s nineteenth-century synthesis gives about 100,000 people across the wider Ovambo communities with slight growth, while acknowledging widely scattered estimates. It quotes Palgrave’s report of 1877 at 98,000 Ovambo and 84,000 Herero [2, pp. 42–44]. The author explicitly defines the territory across the border [2, p. 21]. Holding South Angola’s 28,100 fixed, a **100,000 combined benchmark** would leave 71,900 Ovambo in Hereroland and 188,100 residents there in total, a reduction of 23,100 [1, lines 2593–2597, 2933–2976], [2, pp. 21, 43–44]. This is a useful stress test. It assumes no intervening growth and identical coverage. The separate 116,000 Herero in South Angola also merit a source check before inferring regional growth from the 76,000 in Hereroland [1, lines 2576–2580, 2934–2939]. I could not establish Palgrave’s coverage of Angolan Herero.

The earlier Owambo article citation misidentifies the journal [7, line 36]. The actual article gives 107,861 in 1933 and estimates about 20,000 deaths in the 1915–16 famine [13, pp. 295–296, Tables 1–2]. The same scholar and colleagues explain how 126,800 in a rough 1926 estimate became 107,861 in a revision [14, p. 399]. These accounts share data. Joining 95,000 to 107,861 mechanically gives **+0.13% a year**, with a 97-year gap, different coverage and a major mortality shock [1, lines 2945–2954], [13, pp. 292, 295–296]. I would not use this as a natural increase target.

**Southern Namibia.** Hahn’s 1853 list of 12,300, including Topnaars, appears on printed pp. 39–40 of Dedering, who discusses two omitted groups and cautions about changing affiliations [15, pp. 39–40]. The earlier brief points to pp. 53–57 and combines the list with additional estimates [7, lines 201–213, 247–263]. The list cannot anchor a growth rate for the whole state. Dedering dates Alexander’s observation of mixed Nama and Damara households at Niais to 1837 [15, p. 323]. That passage cannot verify a homogeneous group of 1,200 on 1 January 1836 [7, lines 74–83]. Keep the ORL core provisional.

**Southern Tswana.** The old reconstruction combines estimates for several groups, including Barolong, and separately assigns a Thaba Nchu population [9, lines 234–243, 269–283], [8, lines 142–156]. A history based on mission records places several Barolong chiefdoms at Thaba Nchu before their 1841 departure, while Moroka’s group stayed [16, pp. 60–62, notes 111, 114]. A municipal history places resettlement at Mahikeng later still [17, “Settlement history”]. Check the 3,063 Tswana in Vrystaat against the 30,250 in Bechuanaland and the 42,000 in West Transvaal before adding people [1, lines 3014–3019, 3052–3067, 3255–3265]. The sources establish displacement but cannot quantify a duplicate.

**Botswana.** The manuscript used in May describes fishing and island gardens among the Wayeyi and migration into Shoshong, including displaced people and new arrivals from the Transvaal [18, “Peoples of Ngamiland” and “Shoshong – a major southern African town”]. I would treat LZO’s culture rows as broad proxies. The town’s reported rise from roughly 1,500 in 1841 to 30,000 around 1870 implies 10.88% annually, a warning against treating town growth as fertility [18, “Shoshong – a major southern African town”].

I used `100 × ((end / start)^(1 / years) − 1)` on year labels. The first two comparisons cross a territory boundary. The last three use published Protectorate counts and include enumeration changes.

| Botswana comparison | Annual compound change | Basis |
|---|---:|---|
| May 38,000 in 1836 → 120,776 in 1904 | +1.72% | [8, lines 305–316], [19, 1904 row] |
| Script 52,000 in 1836 → 120,776 in 1904 | +1.25% | [1, lines 3195–3229], [19, 1904 row] |
| 120,776 in 1904 → 124,350 in 1911 | +0.42% | [19, 1904 and 1911 rows] |
| 124,350 in 1911 → 152,983 in 1921 | +2.09% | [19, 1911 and 1921 rows] |
| 152,983 in 1921 → 265,756 in 1936 | +3.75% | [19, 1921 and 1936 rows] |

Statistics Botswana describes voluntary enumeration restricted to reserves in 1904, estimates elsewhere, undercounting in 1921 and a questionable estimate for Ghanzi in 1936 [20, p. 14, §§3.1–3.4]. These recomputed rates differ slightly from the agency’s displayed averages [19, rows 1911–1936]. Neither opening estimate can be selected by compounding the census series alone.

### Where productive land can be miscounted

The August study includes pasture. It converts biomass to usable dry matter and then to livestock output using a standardised cattle gain and dressing fraction [21, lines 236–255, 269–279]. I divided the median livestock component by total wheat-equivalent output in each method [22, rows 6–8, 18–20, 90–92, 114–116].

| State | Livestock share by calories / value / blend | Model centre and range → script | Evidence |
|---|---|---|---|
| Hereroland | 2% / 22% / 7% | 17 (9–25) → 18 | [22, rows 90–92], [23, row 9], [24, line 73] |
| Namaqualand | 45% / 91% / 75% | 1 (1–1) → floor 4 → 5 | [22, rows 114–116], [23, row 11], [24, line 77] |
| Botswana | 8% / 52% / 24% | 8 (4–20) → 8 | [22, rows 18–20], [23, row 3], [11, line 1428] |
| Bechuanaland | 18% / 45% / 30% | 1 (1–1) → floor 4 | [22, rows 6–8], [23, row 2], [11, line 1407] |

Three weaknesses matter more than gross hectares.

1. The Bechuanaland calculation represents John Taolo Gaetsewe alone. Vryburg and Taung belong to the North West administrative unit used for West Transvaal [3, rows 5, 7], [4, lines 451–454], [5, district 3]. This suggests omitted eastern production in one state and overstatement in its neighbour. Likewise the population scope includes the Caprivi fringe, while the land crosswalk uses modern Botswana and assigns northern Namibia to Hereroland [8, line 306], [3, rows 14, 17–18]. The five LZO colours form a narrow northern band in the raster [10, lines 1977–1980], [12, x 4571–4669, y 2507–2530, origin top left]. Transfer mapped production once between the two states in each pair.
2. Southern Nama households relied on milk as well as meat, with variable water and seasonal pasture access [15, pp. 52, 55–56]. In Owambo, field cultivation, post-harvest grazing and distant cattle posts worked together [13, pp. 293–294]. A beef-only coefficient can miss milk and mixed farming benefits. The evidence cannot price them in extra levels.
3. A contrary bias matters in Botswana. Deep boreholes enabled later permanent cattle posts in western areas formerly grazed intermittently [25, §10.4, pp. 108–109]. Crediting all modern grazing potential in 1836 could inflate support. The excluded feed experiment gives 66 levels for Botswana by counting animal consumption [21, line 279]. It is unsuitable for calibrating food supply.

## Discussion and implications

The first comparison should hold population fixed and inspect the distribution of existing land. Location can be wrong even when a regional sum is sound. A separate demographic sensitivity can then distinguish excessive local population from misplaced capacity. Additional subsistence capacity can also raise the protected staffing threshold under some laws, and subsistence income differs from marketed food [26, ECON-07]. That evidence is version-specific.

## Limitations and evidence gaps

The precise number of Ovambo south of the modern border, the wet-corridor population, mobile San coverage and the number of displaced Barolong remain unresolved. I could not verify Lau’s Niais figure from the underlying thesis. The consumption proxies and census ratios cannot establish past in-game starvation. No owner’s employment, prices or mortality were inferred from province counts.

## Recommendations

1. **Keep the four scripted totals as controls.** Compare the 71,900 Ovambo sensitivity separately and reconcile the adjacent Angola rows first [1, lines 2576–2597, 2945–2954], [2, pp. 21, 43–44].
2. **Reallocate before expanding.** Remap the eastern Bechuanaland districts and northern Botswana strip in the paired land accounts [3, rows 5, 7, 14, 17–18]. Keep Namaqualand’s five and Bechuanaland’s four as provisional test values [23, rows 2, 11], [24, line 77].
3. **Pending DP replay.** For a fresh 1836 start and the first quarter, compare allocated land, filled and vacant subsistence jobs, unemployment, local food prices, market access, living standards and deaths by owner. Prioritise NAM and CAP in Namaqualand, HRO and OVB, then SAN in Botswana and Bechuanaland. If vacancies coexist with hunger, check hiring restrictions and food access before testing additional levels [26, ECON-07].

## References

Local references identify the inspected SB revision or dated research snapshot. CSV row numbers include the header.

[1] Spes Bona contributors, [Sub-Saharan population history](../../common/history/pops/04_subsaharan_africa.txt), rev. `4448dd4`, compared with `aeb54cc`, `f3e9973`, `6327bfc`, `9c57fbc` and `5b35e7a`.

[2] H. Siiskonen, [*Trade and Socioeconomic Change in Ovamboland, 1850–1906*](https://doria.fi/handle/10024/167593), Studia Historica 35. Helsinki, Finland, Suomen Historiallinen Seura, 1990. ISBN 951-8915-30-X.

[3] Spes Bona, [State geometry crosswalk](<../../../References/Resource rework/sb_full_resource_audit_2026-08-24/data/input_snapshots/state_geometry_crosswalk.csv>), Aug. 24, 2026.

[4] Spes Bona contributors, [English hub names](../../localization/english/sb_l_english.yml), rev. `4448dd4`.

[5] Department of Justice and Constitutional Development, South Africa, [North West magisterial district maps](https://www.justice.gov.za/maps/maps-nw.html), accessed Dec. 16, 2026.

[6] Spes Bona, [Population audit decisions](<../../../References/Pop rework/Audit results/pop_rework_v012_auditor_decisions.md>), v0.12.

[7] Spes Bona, [Namibia Western Corridor 1836 bevolkingsbaseline](<../../../References/Pop rework/Research results/06 Nam pop research.md>), v0.12.

[8] Spes Bona, [Vrystaat, Basotho-hoogland en Botswana-interieur](<../../../References/Pop rework/Research results/02 Vrystaat & surrounds pop research.md>), v0.12.

[9] Spes Bona, [Cape population research](<../../../References/Pop rework/Research results/01 Cape pop research v2.md>), v2.

[10] Spes Bona contributors, [Opening state ownership](../../common/history/states/00_states.txt), rev. `4448dd4`.

[11] Spes Bona contributors, [Sub-Saharan state regions](../../map_data/state_regions/04_subsaharan_africa.txt), rev. `4448dd4`.

[12] Spes Bona contributors, [Province colours](../../map_data/provinces.png), 8192 × 3616 px, rev. `4448dd4`.

[13] H. Siiskonen, “Deforestation in the Owambo Region, North Namibia, since the 1850s,” *Environment and History*, vol. 2, no. 3, pp. 291–308, 1996, [doi 10.3197/096734096779522301](https://doi.org/10.3197/096734096779522301).

[14] H. Siiskonen, A. Taskinen and V. Notkola, “Parish Registers: a Challenge for African Historical Demography,” *History in Africa*, vol. 32, pp. 385–402, 2005, [doi 10.1353/hia.2005.0024](https://doi.org/10.1353/hia.2005.0024).

[15] T. Dedering, [“Southern Namibia c.1700 – c.1840: Khoikhoi, missionaries and the advancing frontier,”](https://open.uct.ac.za/items/927b0d01-be3d-41be-a2f0-6328a7afe9a7) Ph.D. thesis, University of Cape Town, South Africa, 1989.

[16] K. F. Ketshabile, [“Methodist Burial Rites: An Inquiry into the Inculturation of Christianity among Barolong of Mahikeng, South Africa,”](https://hdl.handle.net/2144/3738) Th.D. dissertation, Boston University, 2012.

[17] Mahikeng Local Municipality, [“History,”](https://www.mahikeng.gov.za/history/) accessed Dec. 16, 2026.

[18] J. Ramsay, B. Morton and T. Mgadla, [*Building a Nation – A History of Botswana from 1800 to 1910*](https://www.academia.edu/88220223/The_manuscript_for_Building_a_Nation_A_History_of_Botswana_from_1800_to_1910_by_Jeff_Ramsay_Barry_Morton_and_Themba_Mgadla), reformatted 1996 Longman Botswana manuscript, cited by section.

[19] Statistics Botswana, [“Census History,”](https://www.statsbots.org.bw/census-history) accessed Dec. 16, 2026.

[20] Statistics Botswana, [*Population and Housing Census 2022, Administrative and Technical Report*](https://www.statsbots.org.bw/sites/default/files/publications/Population%20and%20Housing%20Census%202022-Administrative%20and%20Technical%20Report%20Version%202.pdf), ver. 2, 2025. ISBN 978-99968-918-9-2.

[21] Spes Bona, [Full resource audit](<../../../References/Resource rework/sb_full_resource_audit_2026-08-24/output/SB_full_resource_audit_2026-08-24.md>), Aug. 24, 2026.

[22] Spes Bona, [Agricultural output scenarios](<../../../References/Resource rework/sb_full_resource_audit_2026-08-24/data/derived/agriculture_output_equivalent_state_scenarios.csv>), Aug. 24, 2026.

[23] Spes Bona, [Agriculture recommendations with gameplay floors](<../../../References/Resource rework/sb_full_resource_audit_2026-08-24/data/derived/agriculture_gameplay_adjusted_recommendations.csv>), Aug. 24, 2026.

[24] Spes Bona contributors, [Resource gameplay overrides](../resource_gameplay_overrides.md), rev. `4448dd4`.

[25] A. van Engelen, P. Malope, J. Keyser and D. Neven, [*Botswana Agrifood Value Chain Project: Beef Value Chain Study*](https://www.fao.org/4/i3158e/i3158e.pdf), FAO and Ministry of Agriculture, Botswana, 2013. ISBN 978-92-5-107446-6.

[26] Spes Bona contributors, [Economy, resources and effect semantics](../pitfalls/economy.md), rev. `4448dd4`.
