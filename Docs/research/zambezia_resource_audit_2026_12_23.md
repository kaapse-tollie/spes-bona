# What could central Mozambique produce between 1836 and 1936?

23 December 2026 · Victoria 3 1.15.3, SB 0.23.13 working tree

## Executive summary

**Zambezia gains coal and timber, and loses most of its iron and gold.** The state kept Vanilla's resources when the August audit covered the other 17 Southern African states. It now follows the same method.

| Resource | Before | Now | Plausible range | Why |
|---|---:|---:|---:|---|
| Arable | 55 | **55** | 16–50 | Kept from the December employment settlement [1] |
| Wood | 0 | **10** | 6–22 | Vanilla gives none to a region with large commercial forests |
| Coal | 0 | **1 + 5** | 5–17 | Moatize, one level at the start and five at Pneumatic Tools |
| Iron | 33 | **2** | 0–2 | Good local ore, but the large deposit could not be smelted before the 1960s |
| Fishing | 6 | **3** | 2–5 | Between Lourenço Marques (2) and Hereroland (6) |
| Gold | 1 found + 4 hidden | **1 found** | 0–2 | The Tete washings were known and declining. The richer Manica field lies in Lourenço Marques |
| Rubber | 14 hidden | **14 hidden** | 9–15 | No evidence for a more precise figure |

Tea is removed, because the estates lay outside this state. Every other crop stays.

**Iron is the largest change.** One of DP's 1915 campaigns had built all 33 levels. A fresh campaign is needed to see the new limits. Running campaigns keep their old ones. They gain only the five coal levels, and an owner who already has Pneumatic Tools gets them at the first monthly check.

## Scope and method

The state is `STATE_ZAMBEZIA`: all of Tete, Manica and Sofala north of the Pungwe, and the lower Zambezi coast, 21.43 million hectares in all [1]. The Manica goldfield, Chimoio and Búzi belong to `STATE_LOURENCO_MARQUES`. Gurué, Milange and Lugela belong to `STATE_MOCAMBIQUE`.

A level measures game capacity, so each figure is a comparison with a state that already has an audited value. The ranges come from two independent estimates, one by Claude and one by Codex Astra. Where the two disagreed, both are shown. Gemini Neon gave a third opinion on which industries were major, from its own knowledge and without sources. It is not used as evidence.

## Findings

### Wood

**Ten levels, the same as Lourenço Marques.** The national forest inventory gives this comparison [2, Tables 3, 5 and 23]:

| Province | Forest, thousand ha | Allowable cut, thousand m³ a year, methods 1 and 2 |
|---|---:|---:|
| Tete | 4,221 | 133 / 200 |
| Sofala | 3,305 | 133 / 202 |
| Manica | 3,456 | 145 / 190 |
| Zambézia (only its southern coast is in this state) | 5,064 | 726 / 544 |
| Gaza, Inhambane and Maputo together | 7,019 | 132 / 199 |

- Scaling Lourenço Marques's 10 levels by forest area gives 9–11. Scaling by allowable cut gives 14–22, and by the volume of preferred species 7–9.
- Astra transferred the August audit's woodland densities to this footprint and found 6–11, with 8 as its centre.
- An earlier estimate of sustainable cut puts Sofala's yield per hectare the highest in the country [3, Table 2.2].

Ten sits where the two estimates overlap, and stays below Zimbabwe's 11.

### Coal

**One level at the start, and five more at Pneumatic Tools.**

- Livingstone reported in the 1850s that the Portuguese knew of nine seams near Tete [4, chs. 31–32].
- A Belgian-owned company worked Moatize from 1922 to 1948 [5, n. 14].
- Early working was small and open-cast. Underground mining began in 1940 at 10,000 tonnes a year, reached 25,000 in the mid-1950s and peaked at 575,000 in 1975 [6, p. 6].
- Wankie, by comparison, mined about 549,000 tonnes in 1917 [7].
- The Chipanga seam is 32–36 metres thick in all. Its best slice averages 4–5 metres and holds about 77 million tonnes that could be mined underground [8, PDF pp. 23, 30 and 49]. The coal can be coked, and belongs to the same formation as Witbank's [6, p. 6].

The limit was transport: the railway from Dona Ana entered service only in 1949 [15]. Zimbabwe, with Wankie, has 2 + 5 levels, so Moatize gets one fewer at the start and the same later addition.

### Iron

**Two levels from the start.**

- Livingstone found iron ore in abundance and describes good iron that local people made from it [4, chs. 31–32]. The 1911 *Britannica* says that ironstone "of the best quality" lay beside the coalfields [9].
- Vanilla's 33 levels suit the deposits known today, which a 2014 press report puts at 759 million tonnes [10]. That ore is a titaniferous magnetite, and its titanium-rich slag blocks a blast furnace. Smelting such ore at scale dates from the 1960s [11].
- I found no record of an industrial iron mine in the state before 1936.

Astra argued for holding both levels back until Pneumatic Tools. They are available from the start here, because the evidence is for surface ore that people already worked. The largest audited iron state is Griqualand West, with 20.

### Gold

**One field, already discovered.** Livingstone recorded about 130 lb a year from the Tete washings in earlier times and only 8–10 lb by his visit [4, chs. 31–32]. Mines in the Tete district began crushing in 1906 [9]. The four hidden Vanilla levels would allow a gold rush that this state never had. Astra would have hidden the remaining level. It stays discovered because the washings were known in 1836.

### Fishing and rubber

- The Sofala Bank is a productive ground. A survey in 1977–78 estimated its stock of small pelagic fish at about 140,000 tonnes [12], and a recent official figure puts its potential shrimp catch at about 6,500 tonnes [13]. That supports more than Lourenço Marques's 2 levels and fewer than Hereroland's 6.
- Rubber stays at 14. Transferring the August suitability densities gives 9–15. The rainfall and altitude data needed for a closer figure have not been extracted for this state.

### Crops

| Crop | Decision | Reason |
|---|---|---|
| Millet | Keep | Sorghum and millet were the staples of the nineteenth century. Astra preferred maize, which leads the modern crop returns |
| Coffee, sugar, cotton, dye | Keep | Livingstone lists coffee, sugar and indigo among former exports, and calls indigo a weed [4, chs. 31–32]. The *Britannica* reports large plantations of coffee and sugar [9] |
| Tobacco, bananas, livestock | Keep | Grown or raised in the Tete interior and on the lower Zambezi |
| **Tea** | **Remove** | The estates were at Milange and Gurué. The *Britannica* calls tea "not a success" near Quelimane [9] |
| Opium | Leave out | A venture at Mopeia from 1874 ended in a rising in 1884, and a revival in 1888 failed [14] |

The Mozambique Company's AI no longer plans tea plantations in Zambezia or Lourenço Marques, since neither can grow it. Player eligibility is unchanged.

## Regional totals

With this state, the 18 audited states come to **441 arable, 75 wood, 155 coal, 36 fishing, 48 iron, 12 lead, 9 copper, 1 sulfur, 17 whaling, 93 gold potential, 115 diamonds, 46 rubber and 6 oil potential**. The [override record](../resource_gameplay_overrides.md) holds the live figures.

## Limits

- Modern forest and fishery surveys stand in for nineteenth-century conditions.
- The August audit's satellite and land-use data have not been extracted for this state, so its wood and rubber figures are transfers from neighbours.
- A search for iron smelting at a named site in Tete found nothing specific.
- Sources 7 and 10–15 were read only as search excerpts, not in full.
- Nothing here has been tested in the game.

## Sources

[1] Spes Bona research, [Arable method, replication and recalculation](mozambique_arable_recalculation_2026_12_15.md) and [override record](../resource_gameplay_overrides.md), Dec. 2026.

[2] A. Marzoli, [*Inventário Florestal Nacional*](https://biblioteca.biofund.org.mz/wp-content/uploads/2019/01/1548752956-F226.National%20Forest%20Inventory_Mozambique.pdf), Maputo, 2007.

[3] FAO, [Mozambique case study](https://www.fao.org/4/Y3061E/y3061e05.htm), Table 2.2, after Saket 1994.

[4] D. Livingstone, [*Missionary Travels and Researches in South Africa*](https://www.gutenberg.org/files/1039/1039-h/1039-h.htm), 1857.

[5] Observatório do Meio Rural, [*Observador Rural* 151](https://omrmz.org/wp-content/uploads/2024/12/OR-151.pdf), 2024, citing Matos and Medeiros 2018.

[6] [Paper on the Moatize coal deposits](https://www.ufrgs.br/rede-carvao/Sess%C3%B5es_A7_A8_A9/A9_ARTIGO_03.pdf), Rede Carvão, Universidade Federal do Rio Grande do Sul, citing MAE 2005.

[7] I. Phimister, [Coal, capital and labour in colonial Zimbabwe](https://sas-space.sas.ac.uk/4210/1/Ian_Phimister_-_Coal%2C_capital_and_labour_in_colonial_Zimbabwe.pdf).

[8] Montan-Consulting for UNIDO, [Moatize underground coal mines study](https://downloads.unido.org/ot/48/40/4840817/15001-20000_18387.pdf).

[9] [“Portuguese East Africa”](https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Portuguese_East_Africa), *Encyclopædia Britannica*, 11th ed., 1911.

[10] [Tete iron resource report](https://www.miningweekly.com/article/drill-results-lift-resource-block-at-baobabs-moz-play-2014-03-27), *Mining Weekly*, 27 Mar. 2014, and USGS, [Mozambique 2019](https://pubs.usgs.gov/myb/vol3/2019/myb3-2019-mozambique.pdf).

[11] W. S. Steinberg et al., [The history and development of titaniferous magnetite smelting](https://www.pyrometallurgy.co.za/Pyro2011/Papers/063-Steinberg.pdf), 2011.

[12] [An assessment of the stock of scad and mackerel at Sofala Bank and Boa Paz](https://core.ac.uk/download/33720569.pdf).

[13] [Report on the Sofala Bank shrimp fishery](https://allafrica.com/stories/202612100293.html), AllAfrica, Dec. 2026.

[14] [Opium in Mozambique and South Africa, c. 1880–1930](https://sahistory.org.za/sites/default/files/archive_files/Global%20Opium%20Politics%20in%20Mozambique%20and%20South%20Africa%20c%201880%201930.pdf).

[15] [Mine de Moatize](https://fr.wikipedia.org/wiki/Mine_de_Moatize), Wikipédia.
