# Eastern Spes Bona in 1836

16 December 2026 · Population, culture, growth assumptions and arable land

## Executive summary

**Reopen the Transvaal culture split and the Zimbabwe population estimate first.** East and Northern Transvaal assign 51,000 people to `tsonga`, up from 3,000 in the selective upper-bound revision [1, pops, lines 3294–3340, 3384–3426 and revision `f5901f2`, same regions]. The prior review chose upper population estimates for regions below Vanilla and explicitly exempted Zambezi [2, lines 35–48, 67–71]. I found no common annual growth rate used to set these seven starting populations [1, pops, seven regions below], [2, lines 67–71].

Zimbabwe’s 875,000 rests on a near-flat comparison with a **1920** reconstruction of rural residents [3, lines 523–535]. The underlying paper raises 734,305 by an assumed 20% to 881,166 [4, pp. 38–39]. The apparent annual change from 1836 switches from −0.208% to +0.008% depending on this correction alone [1, pops, lines 2871–2901], [4, p. 38]. Retain both comparisons as diagnostics. Neither measures natural increase.

## Introduction

The unit is residence on 1 January 1836 in seven game regions. A region can contain several owners, and an owner can span regions [1, states, lines 6035–6045, 9203–9229]. I treat the culture keys as broad proxies. Political allegiance, language and legal status require separate evidence. I include the Basutoland portion of Vrystaat only for the comparison with Moshoeshoe’s following.

## Research approach

This targeted review on 16 December 2026 compared the population research and audit decisions, then independently summed each `create_pop` by owner and culture at five SB revisions and checked province identifiers against the installed Vanilla definitions. I examined the resource model’s regional rows, live settings and override rationale. Within the seven regions I found no province assigned twice or omitted from the ownership lists [1, states, lines 5153–5175, 6035–6045, 6078–6090, 9148–9192, 9203–9256 and corresponding region blocks].

I searched in English using Rustenburg/Mzilikazi, Spelonken/Shangaan, the 1904 Transvaal districts, Natal/Thukela settlement, Moshesh/1842 and Beach/Zimbabwean demography. Routes included university repositories, digitised historical works, Cambridge Core, UC Press, AfricaBib, Yale eHRAF and the African Economic History Network. I followed citations back to older estimates and checked later interpretations. I used the Dutch and English working notes as leads. No game session or simulation was run.

## Findings

### What changed between the research and the script

The first audit left Eastern and Northern Transvaal unresolved [5, lines 16–18, 61, 70]. The follow-up revised West, East and North from 65,000, 145,000 and 135,000 to 62,000, 110,000 and 85,000 respectively [6, lines 14–29, 240–256, 424–438]. The table compares those later centres with the selected upper bounds and live script. All figures count people. Each script citation covers both the total and the culture breakdown in its row.

| Region | Prior centre → upper [2, lines 25, 44–48] | Live total and culture keys [1, pops] |
|---|---:|---|
| West Transvaal | 62,000 → 75,000 | **75,000** · `tswana` 42,000, `ndebele` 23,000, `pedi` 10,000 [1, lines 3052–3068] |
| East Transvaal | 110,000 → 125,000 | **127,750** · `swazi` 47,500, `pedi` 40,000, `tsonga` 32,250, `ndebele` 6,000, `zulu` 2,000 [1, lines 3294–3340] |
| Northern Transvaal | 85,000 → 100,000 | **100,000** · `pedi` 37,500, `venda` 35,750, `tsonga` 18,750, `tswana` 5,000, `ndebele` 3,000 [1, lines 3384–3426] |
| Natal | Included below | **87,000** · `zulu` 86,945, `british` 55 [1, lines 3358–3382] |
| Zululand | 305,000 → 355,000 including Natal | **268,000** · `zulu` 266,000, `tsonga` 2,000 [1, lines 2977–2990] |
| Drakensberg | 22,000 → 28,000 | **28,035** · `sotho` 26,514, `san` 1,521 [1, lines 3280–3293] |
| Zambezi | 875,000 → 1,000,000 | **875,000** · `shona` 810,000, `tonga` 55,000, `chewa` 10,000 [1, lines 2871–2901] |

The seven rows total **1,560,785**, compared with a combined prior centre of 1,459,000 [1, pops, rows above], [2, lines 25, 44–48]. The selected upper bounds account for 99,000 of the 101,785 difference [2, lines 35–48, 69]. The other 2,785 can be traced exactly. Revision `8856775` raised SWZ’s 45,500 and 1,750 to 47,500 and 2,500, adding 2,750 [1, pops, `STATE_EAST_TRANSVAAL`, SWZ]. Revision `6327bfc` added 14 and 21 in Drakensberg [1, pops, `STATE_DRAKENSBERG`, BST]. These are edits to starting stocks.

### Transvaal

**West.** Kruger’s estimate of about 20,000 refers to people under Mzilikazi in the Rustenburg area by 1829, citing Rasmussen. The discussion includes recruitment and incorporation of Sotho and Tswana residents [7, pp. 139–140]. The prior review broadened this into an estimate of people occupying the area [6, lines 441, 546–549]. I would use it to check the scale of a following only. Neither the 23,000 `ndebele` nor the full 75,000 under MTB follows directly from that figure [1, pops, lines 3052–3068], [7, p. 140].

**East.** The 1905 work cited in the follow-up as a Pretoria departmental publication is actually Massie’s London War Office report in the linked edition [6, lines 31, 583], [8, title page and preface]. Its 137,354 covers Lydenburg including Sekukuniland, Sabi, Middelburg, Pokwani and Barberton in 1904 [8, p. 73]. Five south-eastern districts appear separately with 86,772 residents [8, p. 91]. The resource study uses an Mpumalanga–Eswatini footprint for East [9, row 7]. The subtraction of later immigrant communities from the first five districts leaves no allowance for differently drawn boundaries, births, deaths or those who left [6, line 34], [8, pp. 73, 85, 91]. I would reject that residual as a ceiling. Adding the entire south-east would introduce a second unverified boundary assumption.

**East and North.** The follow-up allowed 300 and 1,000 early Tsonga residents respectively, both with very low confidence [6, lines 157–171, 316–326]. The current two-state total of 51,000 includes 47,400 under TSO and 3,600 under PDI, SWZ and VND. TSO also has 900 `venda`, so its owner total is 48,300 [1, pops, lines 3310–3340, 3404–3426]. In the upper-bound revision each state had 1,500 `tsonga` [1, pops, revision `f5901f2`, East and Northern Transvaal]. Replacing an early estimate with a new polity allocation changed the historical proposition.

Massie links the Spelonken concentration to migration from 1861 and reports more than 41,000 people in Spelonken and Shivasa by his own period [8, pp. 64–65]. He also records displacement of Venda communities in 1898 and restrictions on Mpefu’s return until 1904 [8, pp. 61–62]. Harries finds earlier trade and movement, followed by substantial migration in the late 1830s, 1858–62 and later. He cautions against assigning a single political identity retrospectively [10, pp. 82–84]. Bonner’s chapter summary places Tsonga as well as Sotho and Nguni chiefdoms within Sobhuza’s expanding polity [11, “Summary”]. These accounts make a non-zero eastern presence plausible. They cannot establish 51,000 or the precise 1,300 proposed earlier. The 2,500 enslaved `tsonga` under SWZ require a separate status argument [1, pops, lines 3328–3339].

### Drakensberg and the Caledon frontier

Theal reports a French missionary estimate of 30,000–40,000 people under Moshoeshoe in 1842 and continuing refugee arrivals [12, p. 198]. This is a retrospective account of a following. The earlier study explicitly divided its 1836 working total between 22,000 in Lesotho and 8,000 west of the mountains [13, lines 70–79, 218–230]. The equivalent live BST total is **38,065**, including 10,030 in Vrystaat [1, pops, lines 3044–3051, 3280–3293]. Counting the entire 1842 estimate in Drakensberg and then adding the frontier again would inflate the comparison.

The earlier study described a small, weakly incorporated San and client population [13, lines 275–289]. SB assigns all 1,521 `san` in the region to `slaves` [1, pops, lines 3287–3291]. I found no evidence in that argument for universal enslavement. The 38,065 comparison assumes that everyone assigned to BST belonged to the following, including this uncertain group.

### Natal and Zululand

The old 305,000 centre covered both regions. The notes used about 250,000 for the kingdom, 55,000 to its south and 35 for the post, explicitly rounding the result [14, lines 28–46, 61–84, 86–101]. The live split is ZUL 270,000, NGI 84,945 and CAP 55 [1, pops, lines 2977–2990, 3358–3382]. Klip River's 2,000 lie in Natal and are already included in ZUL’s 270,000 [1, states, lines 9203–9229], [1, pops, lines 3358–3366]. The Cape-administered post is an explicit design choice [1, states, lines 9216–9225]. Treat the 55 as a post allocation and the regional `zulu` key as a broad approximation. Neither identifies the entire population of the bay or the allegiance of every resident.

Welsh records estimates of only 5,000–11,000 Africans in Natal in 1838, but also documents the land-claim incentives behind the argument for very few prior residents, surviving tributaries and concealed communities [15, pp. 3–4]. For 1843, Meintjes reports 50,000–100,000 between the Thukela, Mzimkulu and Drakensberg and describes substantial returns after 1838 [16, pp. 35–36]. Connolly reports Atkins’s higher 100,000–150,000 and discusses political displacement and disputed land claims [17, p. 510, nn. 60–62]. Those reconstructions meet only at 100,000. I would reject both a depopulated Natal and a mechanical projection from the 1840s.

Cope reports approximately 200,000 for the Zulu kingdom and 319,934 Africans in Natal in 1879, citing a seminar paper and the Natal Blue Book respectively [18, p. 15, n. 4]. This lower kingdom estimate challenges the earlier brief’s reliance on roughly 300,000 in the 1870s [14, lines 56–66]. Movement between the two areas continued through the mid-century [18, pp. 14–15]. A pooled check is less sensitive to internal migration than separate growth estimates, although borders and external migration still matter.

### Zambezi or Zimbabwe

The prior owner split was MSH 455,000, MNC 170,000 and MTP 250,000. Its own group table assigned MSH 500,000 before valley communities were counted [3, lines 537–585]. SB instead gives these owners 555,000, 160,000 and 160,000, placing all 55,000 `tonga` under MSH even though the earlier table associated them chiefly with the MTP fringe [1, pops, lines 2871–2901], [3, lines 618–631]. Both allocations sum to 875,000. The owner differences of +100,000, −10,000 and −90,000 cancel. The 10,000 `chewa` represent a mixed residual in the prior study [3, lines 633–646].

Adjacent Zambezia separately assigns 150,000 `shona` to MTP and 300,000 to MNC [1, pops, lines 2848–2869]. The matching MTP number on both sides is reason to check provenance, insufficient evidence of duplicated people [1, pops, lines 2848–2853, 2883–2888]. Keep the Zimbabwe and Mozambique sides of the Manyika and Mutapa zones geographically separate. An Ndebele homeland in Zambezi does not add residents [1, states, lines 5172–5174], [1, pops, lines 2871–2901].

Beach’s 1911 approximation was 715,000 [4, p. 36]. He explains variable tax multipliers and incomplete coverage, then derives a conditional rural estimate for 1920 excluding people classified as foreign [4, pp. 38–39]. His later lecture argues for relative stability until about 1911 and mentions the exceptional 1823–31 famine period [19, pp. 11–12]. That lecture restates his earlier reconstruction. It supplies no independent 1836 count. Chirikure and colleagues report an alternative national projection of roughly 665,000 in 1850 and note the large disagreement between the later series [20, “Data sources and methodology” and “Demographic projection”]. Their archaeological focus is Great Zimbabwe. I use only their discussion of the national series.

### Growth rates that the comparisons imply

I calculated 100 × [(later population ÷ starting population)^(1 ÷ elapsed years) − 1]. Each result is conditional on the comparison in that row. The calculations measure the discrepancy between two stocks over time. Changes in coverage, migration, incorporation and mortality cannot be separated from births here.

| Assumed comparison | Compound annual change | Interpretation |
|---|---:|---|
| Three Transvaals 302,750 → 811,753 in 1904 [1, pops, three Transvaal blocks], [8, pp. 12–14] | +1.46% | The later category covers African residents of the Transvaal. Removing the 50,000 under SWZ as a rough boundary test raises this to +1.73%. Massie flags uncertain overlap with temporary workers [8, p. 14, footnote]. |
| BST 38,065 → 30,000–40,000 in 1842 [1, pops, BST rows above], [12, p. 198] | −3.89% to +0.83% | Using the earlier combined 30,000 would give 0% to +4.91% [13, line 230]. The estimate cannot resolve even the direction from the current start. |
| Natal 86,945 excluding the British post → 50,000–150,000 in 1843 [1, pops, lines 3358–3382], [16, pp. 35–36], [17, p. 510] | −7.60% to +8.10% | The shared endpoint of 100,000 gives +2.02%. These extremes reflect disagreement and movement. |
| Natal and Zululand 354,945 excluding the post → about 519,934 in 1879 [1, pops, lines 2977–2990, 3358–3382], [18, p. 15, n. 4] | +0.89% | Combining the estimates reduces the effect of internal moves. The component figures are less secure than their printed precision suggests. |
| Zambezi 875,000 → 715,000 in 1911 or 881,166 in 1920 [1, pops, lines 2871–2901], [4, pp. 36, 38] | −0.269% or +0.008% | The 20% adjustment to the later rural estimate changes the result materially. |

**Independent model comparison.** The Frankema–Jerven workbook applies a 0.99 annual backward multiplier to South Africa before 1900. Eswatini, Lesotho and Zimbabwe inherit the same ratios in succession, equivalent to +1.0101% annually forwards [21, `SOUTHERN AFRICA`, C6:H9]. This is a common model assumption. The authors warn that the series uses largely 1960s borders [21, `COUNTRY SERIES 1850-2020`, A2–A3]. I extended the 1850 values back fourteen more years solely to test scale.

| Country proxy [21, `COUNTRY SERIES 1850-2020`, B15:B17] | Model 1850 | My 1836 extension | Annual rate needed from SB to model 1850 |
|---|---:|---:|---:|
| Eswatini versus SWZ’s 50,000 [1, pops, lines 3328–3339] | 62,662 | 54,437 | +1.63% |
| Lesotho versus Drakensberg’s 28,035 [1, pops, lines 3280–3293] | 133,683 | 116,136 | +11.80% |
| Zimbabwe versus 875,000 [1, pops, lines 2871–2901] | 643,767 | 559,270 | −2.17% |

Zimbabwe’s model reaches 1,460,924 by 1920, implying +0.612% annually from SB [21, `SOUTHERN AFRICA`, J9], [1, pops, lines 2871–2901]. The conflict with Beach is substantial, but the model’s national coverage and Beach’s rural coverage differ [4, p. 38], [21, `COUNTRY SERIES 1850-2020`, A2]. Lesotho’s particularly large discrepancy is a reason to check the borrowed growth trajectory and changing territorial coverage before multiplying the start.

### Land and geography

I compared province sets directly. The three Transvaals reproduce Vanilla Transvaal’s 67 provinces, the two coastal regions plus Drakensberg reproduce Vanilla Zululand’s 29, and Zambezi retains all 80 [1, regions, blocks below], [22, regions, lines 1136–1146, 1200–1211, 1246–1257]. This confirms the resource crosswalk [23, rows 9–11, 13–15, 18]. The pooled comparisons are 302,750 people on 85 arable levels versus Vanilla’s 841,388 on 50, 383,035 on 44 versus 409,896 on 40, and 875,000 on 60 versus 424,000 on 70 respectively [1, pops and regions, seven rows], [22, pops, lines 2936–2986, 3053–3087, 3135–3195 and regions as above].

| Region | Resource study centre [range] [9, named rows] | Live levels [1, regions] | Scripted residents per level, rounded [1, pops above] |
|---|---:|---:|---:|
| West Transvaal | 38 [26–61] | 26 [1, line 1297] | 2,885 |
| East Transvaal | 35 [30–50] | 35 [1, line 1502] | 3,650 |
| Northern Transvaal | 29 [23–32] | 24 [1, line 1523] | 4,167 |
| Natal | 20 [20–28] | 24 [1, line 1256] | 3,625 |
| Zululand | 10 [9–13] | 12 [1, line 1234] | 22,333 |
| Drakensberg | 4 [2–6] | 8 [1, line 1481] | 3,504 |
| Zambezi | 62 [42–86] | 60 [1, line 1147] | 14,583 |

Drakensberg alone exceeds its study range. The override records a starvation trial at six levels [24, line 66]. The other departures were deliberate balance decisions [24, lines 53, 56, 61, 64, 71]. The two coastal regions together carry about 9,861 people per level, obscuring a sixfold difference between them [1, pops and regions, Natal and Zululand]. These ratios say nothing directly about filled jobs, food access or growth.

## Discussion and implications

The old policy raised the population of regions below Vanilla while the resource pass separately changed land supply [2, lines 67–71], [24, lines 53–71]. Their combined effect varies sharply by region. Raising land to fit a contested population or lowering population to match an arable level would make a gameplay preference appear to be historical evidence.

## Limitations and evidence gaps

I found no matched 1836 enumeration for any of the seven regions. The 1842 missionary estimate and both 1879 figures were consulted through Theal and Cope [12, p. 198], [18, p. 15, n. 4]. Bonner’s publisher summary was available [11, “Summary”]. The old 1870s estimate of 300,000 remains an unverified claim in the prior work [14, lines 56–66]. I used the workbook linked as version 4.1. Its notes retain a 3.0 label while the country sheet identifies the 2024 UN revision [21, `NOTES`, A1 and `COUNTRY SERIES 1850-2020`, A3].

## Recommendations

1. **High priority, high confidence in the accounting.** Reconcile each eastern and northern Transvaal owner with a resident community and date. Keep the 51,000 visible as a design assumption until supported by evidence for settlement before 1836 [1, pops, lines 3310–3340, 3404–3426], [10, pp. 83–84]. Do not automatically revert to the old 1,300.
2. **High priority, low confidence in an exact replacement.** Compare Zambezi’s 875,000 with a lower sensitivity case around 560,000 derived from the shared model [1, pops, lines 2871–2901], [21, `SOUTHERN AFRICA`, C6:H9]. Track MNC and MTP separately on each side of the border [1, pops, lines 2848–2901]. The scenarios carry no statistical confidence level.
3. **Preserve separate checks.** Compare BST across both holdings for political estimates, and compare the coastal regions together before testing local allocation. Review slave status separately from culture. Use actual employment and migration data to evaluate land changes [1, pops, lines 2977–2990, 3044–3051, 3280–3293, 3328–3339, 3358–3382], [12, p. 198], [18, pp. 14–15].

## References

[1] Spes Bona, *A Southern Africa Flavour Pack*, revision `4448dd40a71a`, inspected 16 Dec. 2026. [Pops](../../common/history/pops/04_subsaharan_africa.txt), [states](../../common/history/states/00_states.txt), [regions](../../map_data/state_regions/04_subsaharan_africa.txt). Historical comparisons use the same pops path in local revisions `aeb54cc`, `f5901f2`, `6327bfc` and `8856775`.

[2] Spes Bona, “[v0.12 Population Deltas: Vanilla vs Current SB vs Research Upper Bounds](../../../References/Pop%20rework/pop_rework_v012_vanilla_current_upper_deltas.md),” internal comparison, inspected 16 Dec. 2026.

[3] Spes Bona, “[Onderzoeksrapport 1836-bevolkingsbasis Mozambique en Zimbabwe voor Spes Bona](../../../References/Pop%20rework/Research%20results/05%20Mozam%20%26%20Zim%20pop%20research.md),” v0.12 research notes.

[4] D. N. Beach, “[Zimbabwean demography: Early colonial data](https://pdfproc.lib.msu.edu/?file=%2FDMC%2FAfrican+Journals%2Fpdfs%2FJournal+of+the+University+of+Zimbabwe%2Fvol17n1%2Fjuz017001003.pdf),” *Zambezia*, vol. 17, no. 1, pp. 31–83, 1990.

[5] Spes Bona, “[v0.12 Population Rework Auditor Decisions](../../../References/Pop%20rework/Audit%20results/pop_rework_v012_auditor_decisions.md),” internal review.

[6] Spes Bona, “[Spes Bona v0.12 population rework research report](../../../References/Pop%20rework/Research%20results/07%20Follow%20up%20research.md),” Transvaal follow-up.

[7] F. J. Kruger, “[Investigation of class 3 and class 4 (Doornspruit) homesteads in the North West Province, South Africa](https://open.uct.ac.za/items/57925c7a-5d2e-4be8-8348-8fe0b622103d),” M.Phil. thesis, University of Cape Town, South Africa, 2010. [Text consulted](https://www.academia.edu/73308778/Investigation_of_class_3_and_class_4_Doornspruit_homesteads_in_the_North_West_Province_South_Africa).

[8] R. H. Massie, comp., [*The Native Tribes of the Transvaal*](https://commons.wikimedia.org/wiki/File%3AThe_Native_tribes_of_the_Transvaal_%28IA_nativetribesoftr00grea%29.pdf), General Staff, War Office, London, HMSO, 1905.

[9] Spes Bona, “[Agriculture gameplay adjusted recommendations](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/derived/agriculture_gameplay_adjusted_recommendations.csv),” *Full resource audit*, 24 Aug. 2026.

[10] P. Harries, “Exclusion, classification and internal colonialism: The emergence of ethnicity among the Tsonga-speakers of South Africa,” in [*The Creation of Tribalism in Southern Africa*](https://publishing.cdlib.org/ucpressebooks/public/book/the-creation-of-tribalism-in-southern-africa.html), L. Vail, Ed. London and Berkeley, Currey and University of California Press, 1989, ch. 3, pp. 82–117. [Chapter record](https://ehrafworldcultures.yale.edu/cultures/ft06/documents/004).

[11] P. Bonner, “[The conquest state 1820–1838](https://doi.org/10.1017/cbo9780511563027.006),” in *Kings, Commoners and Concessionaires: The Evolution and Dissolution of the Nineteenth-Century Swazi State*. Cambridge University Press, 1983, pp. 27–46. [Online edition](https://www.cambridge.org/core/books/kings-commoners-and-concessionaires/3D6D18F4712F9B541141AEA56247C531), ISBN 9780511563027. Publisher summary only.

[12] G. M. Theal, [*History of the Emigrant Boers in South Africa*](https://archive.org/stream/historyofemigran00theauoft/historyofemigran00theauoft_djvu.txt). London, Swan Sonnenschein, Lowrey & Co., 1888.

[13] Spes Bona, “[Onderzoeksrapport over de bevolkingsbasis in 1836 voor Vrystaat, Basotho-hoogland en Botswana-interieur](../../../References/Pop%20rework/Research%20results/02%20Vrystaat%20%26%20surrounds%20pop%20research.md),” v0.12 research notes.

[14] Spes Bona, “[Zululand en Natal in 1836](../../../References/Pop%20rework/Research%20results/04%20Zululand%20pop%20research.md),” v0.12 research notes.

[15] D. Welsh, “[Natal racial policy and the institutions of traditional African society, 1845 to 1910](https://open.uct.ac.za/items/3d1f104c-eeb4-4df6-a217-4b45c1f76769),” Ph.D. thesis, University of Cape Town, South Africa, 1969.

[16] S. Meintjes, [*In the Shadow of the Great White Queen: The Edendale Kholwa of Colonial Natal, 1850–1906*](https://www.natalia.org.za/Files/Publications/In%20The%20Shadow%20Of%20The%20Great%20White%20Queen%20LR%2030-3-20.pdf). Pietermaritzburg, Natal Society Foundation, 2020. ISBN 9780639804019.

[17] J. Connolly, “[Antislavery, ‘Native Labour,’ and the turn to indenture in British colonial Natal, 1842–1860](https://doi.org/10.1017/s0010417523000014),” *Comparative Studies in Society and History*, vol. 65, no. 3, pp. 500–525, 2023.

[18] R. L. Cope, “[The origins of the Anglo-Zulu War of 1879](https://researchspace.ukzn.ac.za/items/71c39741-c424-4ceb-a07b-f80d7e3c069d),” Ph.D. thesis, University of the Witwatersrand, Johannesburg, 1995.

[19] D. Beach, “[Zimbabwe: Pre-colonial history, demographic disaster and the university](https://archive.lib.msu.edu/DMC/African%20Journals/pdfs/Journal%20of%20the%20University%20of%20Zimbabwe/vol26n1/juz026001003.pdf),” *Zambezia*, vol. 26, no. 1, pp. 5–33, 1999.

[20] S. Chirikure, T. Moultrie, F. Bandama, C. Dandara and M. Manyanga, “[What was the population of Great Zimbabwe (CE1000 – 1800)?](https://doi.org/10.1371/journal.pone.0178335),” *PLOS ONE*, vol. 12, no. 6, Art. no. e0178335, 2017.

[21] E. Frankema and M. Jerven, “[African Population Database 1850–1960](https://aehnetwork.org/data-research/african-population-database-1850-1960/),” African Economic History Network, [workbook labelled version 4.1](https://aehnetwork.org/wp-content/uploads/2016/02/FRANKEMA-JERVEN-African-Population-Database-1850-1960-version-4.1.xlsx), accessed 16 Dec. 2026.

[22] Paradox Development Studio, *Victoria 3*, installed 1.15.3, inspected 16 Dec. 2026. [Pops](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/history/pops/04_subsaharan_africa.txt>), [regions](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/map_data/state_regions/04_subsaharan_africa.txt>).

[23] Spes Bona, “[Current to Vanilla province crosswalk](../../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/data/derived/current_to_vanilla_province_crosswalk.csv),” *Full resource audit*, 24 Aug. 2026.

[24] Spes Bona, “[Resource Gameplay Override Record](../resource_gameplay_overrides.md),” internal implementation record, inspected 16 Dec. 2026.
