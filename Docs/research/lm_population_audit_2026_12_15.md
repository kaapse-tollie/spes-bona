# Who lived in Lourenço Marques in 1836?

Independent population audit for Spes Bona · 15 December 2026

## Executive summary

**Treat Gaza’s 890,000 as a high scenario.** Spes Bona assigns Gaza 99% of the region’s 900,000 residents [1, pops, lines 3230–3254]. Vanilla assigns it 77% of a larger regional total [2, pops, lines 3350–3379]. The closest estimate covers a different area and year. Liesegang suggests roughly 500,000 people south of the Save around 1860 and considers 300,000 possible [3, p. 180 and p. 202, n. 12]. I would test a lower start but cannot defend an exact replacement. The clearest historical weakness is treating all 10,000 people in Portugal’s province as Portuguese [1, pops, lines 3231–3237], given the small, mixed settlement documented in the 1840s [4, pp. 41–43, Table 3].

## Introduction

The target is everyone resident in the game’s `STATE_LOURENCO_MARQUES` at the 1836 start. I distinguish the settlement, the land represented by the game region, the subjects of the historical kingdom and the residents assigned to the game country `GZA`. A change of ruler alone gives no reason to remove residents.

## Research approach

This was a targeted English and Portuguese review on 15 December 2026. Searches combined Gaza, Musapa, Delagoa Bay, Lourenço Marques, population, *população*, *recenseamento* and *sul do Save*. I checked the University of Zimbabwe and KNAW repositories, Mozambique’s historical archive, IREDA, the journal *New Contree*, UN mapping and library records. I traced the regional estimate to its cautionary endnote and checked later scholarship citing the same chapter. I independently summed the two sets of population scripts. Neither supplies historical evidence.

## Findings

### Fewer residents overall, more in Gaza’s share

These are sums of scripted `create_pop` sizes before simulation [1, pops, lines 2807–2835, 3230–3254], [2, pops, lines 2837–2881, 3350–3379].

| Start | Portugal in region | Gaza in region | Region total | Gaza in Zambezia | Gaza country total |
|---|---:|---:|---:|---:|---:|
| Spes Bona [1, pops, lines 2807–2835, 3230–3254] | 10,000 | 890,000 | 900,000 | 80,000 | 970,000 |
| Vanilla [2, pops, lines 2837–2881, 3350–3379] | 227,761 | 746,043 | 973,804 | 388,400 | 1,134,443 |

Gaza has about 19% more residents locally in Spes Bona even though the region has about 8% fewer and the country about 14% fewer [1, pops, lines 2807–2835, 3230–3254], [2, pops, lines 2837–2881, 3350–3379]. Its local total combines 620,000 `tsonga`, 25,000 `shangaan` and 245,000 `shona` [1, pops, lines 3238–3253]. I found no enumeration validating those subdivisions.

### The Save divides the study area

Both maps allocate the same 42 province identifiers, one port province to Portugal and 41 to Gaza, including Inhambane [1, states, lines 3405–3421, region, lines 1443–1454], [2, states, lines 3405–3421, region, lines 1358–1368]. The inherited map’s mine province `x89F9FC` lies well north of Inhambane in the Spes Bona raster [1, region, lines 1449–1453, province map]. Vanilla identifies it with Chimoio [2, hubs, lines 3019–3023]. Comparing these landmarks with the UN map suggests coverage on **both sides of the Save** [5, Manica and Inhambane]. I use this as approximate geography only.

Liesegang’s 500,000 and 300,000 are alternative estimates for **all** residents of Mozambique south of the Save around 1860 [3, p. 180 and p. 202, n. 12]. He questions the early colonial figures and the direction of demographic change, and includes people outside Gaza’s allegiance [3, p. 202, n. 12]. He also describes drought and famine in 1828–29, warfare and smallpox around 1836 [3, p. 179]. A constant growth rate over the intervening 24 years would be a strong assumption.

**Scale check.** Even carrying 500,000 unchanged back to 1836 and including the entire southern population would leave 400,000 of the scripted regional total to explain elsewhere [1, pops, lines 3230–3254], [3, p. 180]. For perspective, the later Mozambique Company territory of Manica and Sofala extended even south of the Save [6, p. 36, Map 1]. Its returns recorded roughly 105,000 African residents in 1900 and 290,000 in 1915, with serious problems of coverage, migration and administration [6, pp. 115–116, Table 1]. This makes the residual look large. The different dates, boundaries and undercount risks preclude treating those returns as a ceiling or adding them to the southern estimate.

### Subjects, residents and the port

Liesegang places the Gaza centre north of the Save at Musapa in 1836–38 [3, p. 182]. Mathebula argues that Soshangane had lost control of southern Tsonga communities by 1836 and reasserted authority in the Limpopo valley in 1838 [7, “Migration of the Gaza into the vicinity of the Hlengwe”, nn. 48–51]. The extent of that loss is an interpretation. Neither study measures a percentage under direct rule. On this map, a large Gaza share follows naturally from the ownership arrangement. It says little about allegiance or ancestry.

For **Lourenço Marques settlement**, the archival series records 492 people in 1844, including 327 enslaved people, and 888 in 1858 [4, p. 43, Table 3]. Earlier Portuguese returns also grouped people of varied origins and legal status, covering only part of present-day Mozambique [8, pp. 843–845, Table 1]. I would distinguish a small Portuguese presence from the surrounding African population. The settlement count cannot determine the whole port province’s population.

## Discussion and implications

The regional land setting falls from 80 to 32 [2, region, line 1368], [1, region, line 1454]. Dividing region totals by those settings gives about 12,200 versus 28,100 residents per arable unit, a 2.3-fold difference [2, pops, lines 3350–3379], [1, pops, lines 3230–3254]. This crude comparison cannot measure Gaza’s actual jobs or prove why growth collapsed. A lower start could relieve pressure while leaving a separate employment or subsistence problem unresolved.

## Limitations and evidence gaps

Nineteenth-century enumerations were partial [9, p. 203]. Mozambique’s first general census came in 1940, and later counts also faced boundary and migration problems [9, pp. 204–205]. I found no matched 1836 count for either side of the Save or the port hinterland. This audit used no gameplay or save observations.

## Recommendations

1. **Test population separately.** Compare the present 890,000 with roughly 750,000 in Gaza’s local share, a rounded Vanilla comparator [1, pops, lines 3238–3253], [2, pops, lines 3365–3378]. Hold cultural proportions, ownership, Portugal, Zambezia and land fixed. Treat this as a sensitivity test only.
2. **Pending DP replay.** From fresh starts, compare local employment, subsistence vacancies, food access, births, deaths and net migration at matched dates. Record any border changes. If growth still collapses, investigate those flows before reducing population further.
3. **Keep the historical questions separate.** Revisit the port’s cultural mix first [4, pp. 41–43]. For any permanent regional revision, estimate settlement north of the Save separately and check overlap with Zambezia. Preserve residents when changing jurisdiction.

## References

[1] Spes Bona, *A Southern Africa Flavour Pack*, local revision `4448dd40a71a`, inspected 15 Dec. 2026. [Pops](../../common/history/pops/04_subsaharan_africa.txt), [states](../../common/history/states/00_states.txt), [region](../../map_data/state_regions/04_subsaharan_africa.txt), [province map](../../map_data/provinces.png).

[2] Paradox Development Studio, *Victoria 3*, installed version 1.15.3, inspected 15 Dec. 2026. [Pops](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/history/pops/04_subsaharan_africa.txt>), [states](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/common/history/states/00_states.txt>), [region](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/map_data/state_regions/04_subsaharan_africa.txt>), [hubs](</Users/depro/Library/Application Support/Steam/steamapps/common/Victoria 3/game/localization/english/hub_names_l_english.yml>).

[3] G. Liesegang, “[Notes on the internal structure of the Gaza kingdom of southern Mozambique 1840–1895](https://ir.uz.ac.zw/xmlui/bitstream/handle/10646/3686/Liesegang_Notes_on_the_internal_structure_of_The_Gaza_Kingdom.pdf?isAllowed=y&sequence=1),” in [*Before and After Shaka: Papers in Nguni History*](https://books.google.com/books/about/Before_and_After_Shaka.html?id=lNcKAQAAIAAJ), J. B. Peires, Ed. Grahamstown, South Africa, Institute of Social and Economic Research, Rhodes University, 1981, pp. 178–209. ISBN 9780868100500.

[4] G. Liesegang, “[Lourenço Marques antes de 1895. Aspectos da história dos estados vizinhos, da interacção entre a povoação e aqueles estados e do comércio na baía e na povoação](https://ahm.ghost.uem.mz/wp-content/uploads/sites/38/2025/10/Boletim-do-Arquivo-Historico-de-Mocambique-No2-Outubro-de-1987.pdf#page=47),” *Arquivo, Boletim do Arquivo Histórico de Moçambique*, no. 2, pp. 19–75, Oct. 1987.

[5] United Nations, “[Mozambique](https://www.un.org/geospatial/sites/default/files/files/documents/2020/Apr/mozambique_3706_r6_may_16_125.pdf),” Map 3706, rev. 6, May 2016.

[6] B. P. T. Direito, “[Políticas coloniais de terras em Moçambique: O caso de Manica e Sofala sob a Companhia de Moçambique, 1892–1942](https://landsoverseas.wordpress.com/wp-content/uploads/2012/01/direito2013_polc3adticas-coloniais-de-terras-em-moc3a7ambique.pdf),” Ph.D. dissertation, Universidade de Lisboa, Lisbon, Portugal, 2013.

[7] M. M. Mathebula, “[Bounding the frontiers: An assessment of the Gaza’s relations with the Hlengwe of Zimbabwe (1835–1895)](https://newcontree.org.za/index.php/nc/article/view/247/986),” *New Contree*, vol. 91, Art. no. a247, 2024, doi: [10.4102/nc.v91.247](https://doi.org/10.4102/nc.v91.247).

[8] F. Ribeiro da Silva, “[Relações laborais em Moçambique, 1800](https://pure.knaw.nl/ws/files/1570128/FRS_Mozambique.pdf),” *Diálogos*, vol. 17, no. 3, pp. 835–868, 2013, doi: [10.4025/dialogos.v17i3.796](https://doi.org/10.4025/dialogos.v17i3.796).

[9] C. A. da Costa Carvalho and M. Ferreira da Silva, “[Mozambique](https://ireda.ceped.org/inventaire/ressources/gda-population-size-in-african-countries-evaluation_vol1_1986.pdf#page=215),” in *Population Size in African Countries: An Evaluation*, vol. I. Paris, France, Groupe de Démographie Africaine, 1986, pp. 201–208.
