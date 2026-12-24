# Resource Gameplay Override Record

**Decision date:** 2026-08-25

**Status:** implemented; fresh campaign required

**Playtest status:** Drakensberg, Walvis Bay and Zambezia checks pending

**Evidence baseline:** [full resource audit, 24 August 2026](../../References/Resource%20rework/sb_full_resource_audit_2026-08-24/README.md)
**Implementation guide:** [Resource Update: Contributor and Maintainer Guide](resource_update_guide.md)

## 1.15.1 compatibility update — 11 November 2026

The port follows native copper: Namaqualand **9**, Zambia **21** and Katanga
**35**, for **65** across the regional file. The researched SB allocation contains
Namaqualand's 9; Zambia and Katanga remain unchanged native state blocks.
Northern Cape's eight lead proxy levels remain removed. Hereroland 10 and
Namaqualand 2 lead remain, giving the SB allocation **12 lead** and **9 copper**.
The historical tables below retain their dated research/comparison baselines.
See the [hotfix report](compatibility/cmf_1_67_3_and_1_15_1_patch_2026_11_11.md).
The copper-focused follow-up remains RES115-01 in the
[open register](audit_issues_open.md#victoria-3-115--remaining-verification-and-secondary-extensions).

## Zambezia joins the audit — 23 December 2026

`STATE_ZAMBEZIA`, central Mozambique, kept Vanilla's resources until 0.23.13. It is
now the eighteenth audited state. The [audit note](research/zambezia_resource_audit_2026_12_23.md)
gives the evidence, sources and limits.

| Resource | Vanilla and earlier SB | Range | Live design | Design choice |
|---|---:|---:|---:|---|
| Arable | 70, then 55 | 16–50 | **55** | Keep the December employment settlement below. |
| Wood | 0 | 6–22 | **10** | Match Lourenço Marques and stay below Zimbabwe's 11. |
| Coal | 0 | 5–17 | **6** | One level at the start and five at Pneumatic Tools, a level behind Zimbabwe. |
| Iron | 33 | 0–2 | **2** | The large titaniferous deposit could not be smelted in the period. The surface ore could, so there is no gate. |
| Fishing | 6 | 2–5 | **3** | Between Lourenço Marques and Hereroland. |
| Gold potential | 5 | 0–2 | **1** | The known Tete washings only, discovered from the start. |
| Rubber | 14 | 9–15 | **14** | Keep the Vanilla allowance. |

Tea is removed because the estates lay in `STATE_MOCAMBIQUE`. The Mozambique
Company's AI therefore plans tea only there. Running campaigns keep their saved caps
and gain the coal stage. The 18-state total stands beside the 17-state figures:

| Resource | 17-state audit | Zambezia | 18-state total |
|---|---:|---:|---:|
| Arable | 386 | 55 | **441** |
| Wood | 65 | 10 | **75** |
| Coal | 149 | 6 | **155** |
| Fishing | 33 | 3 | **36** |
| Iron | 46 | 2 | **48** |
| Lead | 12 | 0 | **12** |
| Copper | 9 | 0 | **9** |
| Sulfur | 1 | 0 | **1** |
| Whaling | 17 | 0 | **17** |
| Gold potential | 92 | 1 | **93** |
| Diamonds | 115 | 0 | **115** |
| Rubber | 32 | 14 | **46** |
| Oil potential | 6 | 0 | **6** |

## Decision rule

The full resource audit remains the evidence record, including every lower, central,
and upper estimate. The live mod now uses that research proposal as its base and then
applies the maintainer's explicit gameplay layer below. These entries are balance and
state-specialisation choices; they must not be cited later as revised historical
estimates.

"Configured horizon" includes static capacity, native reserves, diamond survey
budgets and the one-time scripted stages. Each of the eight diamond deposits
opens to annual surveys when a territorial owner researches the regional
technology. A successful survey reveals capacity for the same Diamond Mines
building used by Kimberley's event-driven 1 + 19 route.
Iron and coal stages still add usable capacity with an owner-visible notification.

The seven gold stages require a territorial owner's own technology and block
while any decentralised country holds land in the region. Each stage adds capped
Gold Field capacity and posts one toast to the qualifying owner. The Lourenço
Marques oil stage adds capped capacity at Pumpjacks. Native undiscovered reserves
are tracked separately in the [open audit register](audit_issues_open.md).

## Approved overrides

| State | Resource | Research proposal | Live design | Design choice |
|---|---|---:|---:|---|
| Bechuanaland | Gold potential | 1 [1–2] | **2** | Use the evidential upper bound because the state has little economic differentiation. The regional gold gate opens at Nitroglycerin. |
| Eastern Cape | Arable | 24 [16–28] | **28** | Use the upper bound to support a state that may be divided among Cape, Xhosa, and Griqualand East owners. |
| Eastern Cape | Wood | 5 [4–9] | **6** | Small forestry uplift within the historical reconstruction range. |
| Eastern Cape | Coal | 1 [1–2] | **2** | Use the upper bound for modest extractive depth. |
| West Transvaal | Arable | 38 [26–61] | **26** | Use the lower bound to curb stacking in the gold-and-diamond core. |
| West Transvaal | Iron | 1 [0–2] | **2** | Use the upper bound while remaining minor beside its precious-mineral economy. |
| Eastern Transvaal | Wood | 3 [1–6] | **6** | Restore part of the former forestry capacity at the upper evidence bound. |
| Northern Transvaal | Arable | 29 [23–32] | **24** | Near-lower allocation chosen to reduce the three-state Transvaal arable surplus. |
| Northern Transvaal | Iron | 4 [3–6] | **6** | Adopt the upper bound here rather than in Eastern Transvaal because this state has fewer competing resource strengths. |
| Transorangia | Arable | 57 [38–94] | **56** | Balance rounding; materially the evidence centre. |
| Transorangia | Wood | 7 [5–18] | **8** | Small within-range forestry uplift. |
| Transorangia | Iron | 0 [0–1] | **1** | Retain a one-level abstraction/gameplay token at the upper bound. |
| Natal | Arable | 20 [20–28] | **24** | Restore the pre-audit playable allocation while remaining within range. |
| Natal | Coal | 1 [1–2] | **2** | Use the upper bound. |
| Natal | Iron | 1 [1–2] | **2** | Use the upper bound as a small abstraction. |
| Zululand | Arable | 10 [9–13] | **12** | Raise the split-state allocation without returning to the full upper bound. |
| Zululand | Wood | 3 [1–5] | **4** | Within-range uplift for the separate state economy. |
| Drakensberg | Arable | 4 [2–6] | **8** | Conservative playtesting exception above the evidence band: add two levels after the six-level trial produced immediate starvation and poor growth. |
| Drakensberg | Coal | 0 [0–1] | **1** | Retain the prior one-level gameplay token. |
| Drakensberg | Diamonds | 5 [5–12] | **6** | Explicit balance exception above the previously approved lower-bound rule; remains gated by pneumatic tools. |
| Lourenço Marques | Arable | 24 [16–33] | **35** | Scenario A1 clearing level with +10% growth buffer for Gaza and Lourenço Marques (updated 16 December 2026). |
| Lourenço Marques | Wood | 9 [7–14] | **10** | Small within-range forestry uplift. |
| Zambezi | Arable | 62 [42–86] | **60** | Minor balance rounding. |
| Zambezi | Rubber | 17 [14–20] | **16** | Match the Vanilla state allowance while retaining plausible plantation potential. |
| Hereroland | Arable | 17 [9–25] | **18** | Small within-range playability uplift. |
| Hereroland | Wood | 1 [0–2] | **2** | Use the historical upper bound. |
| Hereroland | Fishing | 7 [5–8] | **6** | Match the Vanilla allowance. |
| Hereroland | Lead | 9 [7–12] | **10** | Small within-range increase for the Tsumeb mining identity. |
| Namaqualand | Arable | 4 [raw evidence 1] | **5** | Conservative one-level playtesting increase. This is a split-state allocation diagnostic, not a claim that Walvis Bay is already guaranteed an arable level. |
| Namaqualand | Fishing | 5 [4–7] | **7** | Use the upper bound and match Vanilla. |
| Namaqualand | Lead | 1 [0–2] | **2** | Use the upper bound as a small base-metal abstraction. |

Botswana receives no gameplay override and therefore keeps the complete research
proposal. Cape Colony, Northern Cape, and Griqualand West likewise retain their
research-proposal values.

## Explicitly resolved alternatives

- Eastern Transvaal iron remains **6**, not the optional upper value of 8. Its existing
  104 coal and 4 gated gold potential already create a dense extractive portfolio.
- Northern Transvaal iron **does** rise to 6. This is the selected location for the
  extra Transvaal iron capacity.
- The crop abstractions previously protected by the maintainer remain: Natal coffee,
  Zululand cotton, and Lourenço Marques cotton.
- The two approved grain corrections are implemented: Griqualand West uses maize
  instead of wheat, and Bechuanaland uses maize instead of millet. Every state still
  exposes only one grain building.

## Active playtesting checks

- **Drakensberg `8`:** start a fresh campaign as Basutoland and confirm that
  starvation does not begin immediately and that the population can sustain positive
  growth. If it still fails, record local grain and meat prices, standard of living,
  market access, and subsistence-farm staffing before raising the cap again; the
  failure may be an income or market problem rather than exhausted land.
- **Namaqualand `5`:** start a fresh campaign and inspect the Cape-owned Walvis Bay
  fragment directly. Success requires at least one effective arable level there. The
  previous four-level cap apportioned `0 / 3 / 1` to Cape / Nama / San, and the current
  province-weight reconstruction predicts that five may still apportion `0 / 3 / 2`.
  Treat a zero at Walvis as a failed check, even though `x8031D0` is marked prime land.

## Configured-horizon totals

Vanilla counts each unsplit parent state once. Old SB includes its scripted additions. The table below tracks the original 17-state Southern African resource-audit subtotal (updated to **386** arable following the 16 December 2026 Lourenço Marques Scenario A1 cap increase from `32` to `35`).

| Resource | Old SB | Unique-parent Vanilla | Research proposal | Live design | Δ vs old SB | Δ vs Vanilla |
|---|---:|---:|---:|---:|---:|---:|
| Arable | 383 | 540 | 379 | **386** | +3 | −154 |
| Wood | 51 | 73 | 57 | **65** | +14 | −8 |
| Coal | 128 | 496 | 146 | **149** | +21 | −347 |
| Fishing | 32 | 44 | 32 | **33** | +1 | −11 |
| Iron | 35 | 123 | 41 | **46** | +11 | −77 |
| Lead | 12 | 0 | 18 | **20** | +8 | +20 |
| Sulfur | 1 | 0 | 1 | **1** | 0 | +1 |
| Whaling | 17 | 4 | 17 | **17** | 0 | +13 |
| Gold potential | 104 | 37 | 91 | **92** | −12 | +55 |
| Diamonds | 20 | 0 | 114 | **115** | +95 | +115 |
| Rubber | 33 | 32 | 33 | **32** | −1 | 0 |
| Oil potential | 0 | 0 | 6 | **6** | +6 | +6 |

### Separate Mozambique and Zambia Scenario A1 arable and prime-land adjustments (16 December 2026)

Outside the 17-state audit subtotal above, the 16 December 2026 Mozambique/Zambia demographic rework also updates four neighbouring Sub-Saharan state regions in `map_data/state_regions/04_subsaharan_africa.txt`:

| State | Arable cap (old → live) | Prime-land allocation |
|---|---:|---|
| Zambezia (`STATE_ZAMBEZIA`) | `70` → **55** | 6 primes (`POR2_MNC_to_GZA`: replaces `x2AB129`, `x30D099` with POR `x667225`, `xD7451D` and `x42453B` with GZA `x598E16`, retaining `x357FEE`, `x6EDE1E`, `xF0ABE1`) |
| Moçambique (`STATE_MOCAMBIQUE`) | `80` → **86** | +2 primes (`x02EB92`, `x694CF9`) |
| Zambia (`STATE_ZAMBIA`) | `60` → **30** | +2 primes (`x55D19D`, `x6FBDD5`) |
| Kazembe (`STATE_KAZEMBE`) | `60` → **32** | +2 primes (`xD2E030`, `x99BE2B`) |

## Implementation contract

- Static caps and crop slots live in
  [`map_data/state_regions/04_subsaharan_africa.txt`](../map_data/state_regions/04_subsaharan_africa.txt).
- The [regional survey register](../common/scripted_effects/sb_diamond_surveys.txt)
  defines each diamond budget and technology. There is one active survey calendar
  per region, checked every month. Timed variables on the region hold the next yearly
  survey and the wait before a find, because the game drops a delay set on a state
  region ([EVT-16](pitfalls/events.md#evt-16)). The
  [mine](../common/buildings/sb_diamond_mines.txt) applies its construction
  requirement to the local owner in split states.
- The remaining scripted technology stages live in
  [`common/scripted_effects/sb_resource_technology_gates_effects.txt`](../common/scripted_effects/sb_resource_technology_gates_effects.txt).
- Technology acquisition, starting-technology catch-up, and later ownership changes
  all call the same idempotent gate effect through
  [`common/on_actions/sb_mineral_discoveries_on_actions.txt`](../common/on_actions/sb_mineral_discoveries_on_actions.txt).
- A monthly check of the six gold regions catches a final colonial province joining
  an existing state. Transvaal has separate once-only grants at Dynamite and Pumpjacks.
- Eight direct iron/coal stages use one-time custom notifications naming
  the state, resource, capacity increase, and technology.
- Kimberley retains its existing event-led 1 + 19 diamond design.
- Static-map changes require a fresh campaign; filewatcher reload and existing saves
  are not valid balance tests for this revision.

The executable contract is locked by
[`tests/test_resource_rework_implementation.py`](../tests/test_resource_rework_implementation.py),
which reconstructs every configured state value and the regional totals from the live
state file, survey register, gate stages and Kimberley event. `tests/test_diamond_discovery.py`
checks annual odds, the survey calendar, territorial eligibility, finds, remaining reserves,
Kimberley's separate route and De Beers support. DP's fresh-game checks are pending.
