# Egypt, Gaza and the East African strategic regions

**Implemented for playtest · 15 December 2026 · SB 0.22.5 · Victoria 3 1.15.3**

**Decision.** Lourenço Marques (LM) and Zambezia now belong to Southern Africa. Either choice of Gaza's capital puts the Zulu annexation demand there. [Gaza's starting HQ](../../common/history/military_formations/07_military_formations_subsaharan_africa.txt#L79) follows its LM battalions. Moçambique and the Horn remain in East Africa. AI strategies, joining rules and company transfers are unchanged.

## British intervention watch

**Open risk · GBR–GZA.** On 17 August Britain repeatedly made Gaza a subject very early in playtesting. Commit `53dfcd9` returned LM to East Africa in response. Commit `eeedeb9` followed on 21 August to realign the HQ. This change puts both possible capitals in Southern Africa, so watch for a recurrence whichever way [Gaza's court](../../events/sb_gaza_events.txt#L65) moves.

Britain already had 1,574.35 Involvement in East Africa and 2,054.96 in Southern Africa in the October 1839 save. Both exceed the joining threshold. Vanilla's `ai_strategy_colonial_expansion` increases British aggression and the weights for domination and conquest against a country with a Southern African capital once Britain has Malaria Prevention and a subject based there. This later incentive does not establish why Britain acted early in August. If Gaza becomes a direct British subject, it can also enter the [British Bechuanaland contingent](../../common/scripted_effects/sb_bechuanaland_corridor_effects.txt#L2386).

**Pending DP replay.** From a fresh 1836 start, record the first British move towards subjugation, the initiator, the date, Gaza's capital and whether the relationship arose by agreement or diplomatic play. Keep a save immediately before it. Record whether it predates the Zulu campaign and British Malaria Prevention. [Replay checklist](1_15_3_runtime_matrix.md#gaza-and-southern-africa)

## Before the move

Dynamic Historical, Player Challenge off, seed 6. The [Gaza follow-up](../../events/sb_frontier_ai_wars_events.txt#L306) launched the annexation play on 14 September 1839. The [start callback](../../common/on_actions/sb_diplomatic_play_on_action_handlers.txt#L361) recorded it on ZUL.

| Date | Evidence from the campaign |
| --- | --- |
| 1 October 1839 | Play `50331650` has ZUL (486) attacking GZA (619). The initial annexation demand targets state 420, **Zambezia**, in East Africa. Gaza's political capital is 420 and its market capital is 412, LM. Egypt (472) appears among the 34 involved countries. Only the principals have picked sides. |
| 4 November, recorded by 1 December | Gaza owes Egypt an obligation dated 4 November. Sway 5 records an accepted `ask_for_support` from 619 to 472 offering an obligation. The play lists 472 on Gaza's side. No bilateral alliance or defensive pact appeared in the October records. |
| 11 December, recorded by 1 January 1840 | The play ended without a linked war. Gaza retained both states. The records establish an intervention but cannot tell us whether it determined the outcome. |

Egypt owned part of Eritrea and had 2,823.1 Involvement in East Africa. **17 of the 34** involved countries owned land in the proposed Horn and none in the other 14 states. Ownership alone cannot determine eligibility. Egypt had no recorded Interest in Southern Africa. After the move the Nile Basin shares no direct land border with the expanded Southern Africa region. Egypt can still qualify through a new Interest, treaty or subject relationship.

## What Portugal can do

The August report explicitly cited Britain. The Portuguese border concern is plausible independently. Commit `973f617` added the AI Portugal requirement in December, after the August reversal.

| Route | Minimum territory and other decisive conditions | With LM and Zambezia south |
| --- | --- | --- |
| Open the Colonial Administration journal | A single Sub-Saharan holding can satisfy its land check. Civilising Mission and country eligibility still apply. | Portugal can still see the journal. Opening it transfers nothing. |
| [Establish Zanj](../../common/scripted_buttons/zz_sb_portuguese_east_africa.txt#L20) | At least **two** directly held East African states passing `is_largest_state_in_region`. Only AI Portugal must also own the Mozambique Company. The button then selects all its East African holdings for transfer. | Portugal has only Moçambique left in that region in the October snapshot. One cannot qualify. Later acquisitions can reopen this route. |
| Expand Zanj | A subject marked `zanj_subject_var` and **one** directly held East African state no longer under colonisation can suffice. A separate path merges two marked subjects. No new company check. | The ordinary expansion can transfer Moçambique but skips later Portuguese acquisitions in the two southern states. SB [disables both Southern Africa buttons](../../common/scripted_buttons/zz_sb_highveld_vanilla_overrides.txt#L32). |
| [Charter MZQ](../../common/decisions/sb_mozambique_decisions.txt) | Independent Portugal or Iberia, company established, MZQ absent and **one fully owned** state region among Moçambique, Zambezia and LM. Peace and diplomatic participation checks apply. | [The charter](../../common/scripted_effects/sb_eastern_sphere_effects.txt#L427) transfers the founder's existing holdings and claims in all three by name, including partial holdings. It leaves other owners' land alone. MZQ gets the Zanj marker. |

In October 1839 Portugal held a share of each of the three regions, with **no whole region**, no Mozambique Company and no Zanj subject. The paired move therefore blocks generic creation on geography alone in this snapshot. It also brings Portugal into Southern Africa through its own land. Check for new Portuguese interventions there.

**Border risk.** Charter MZQ after Portugal has acquired both southern holdings, then reverse the order. The charter includes both if Portugal already owns them. Later acquisitions fall outside normal Zanj expansion. Record any Portuguese enclaves before considering a follow-up transfer to an existing MZQ.

## Why the Horn split was shelved

The [joining rule](../../common/scripted_rules/zz_sb_swazi_join_rules.txt#L31) uses the **initial** demand's region. Its interest route needs tier 2 (Engaged), starting at 1,000 current Involvement. In 1.15.3 the highest neighbouring contribution applies once per adjacent land region. A five-state Horn split would leave the following route through Equatoria.

```mermaid
flowchart TD
    N["Egypt in the Nile Basin · 10,000 · Hegemonic"] --> E["Equatoria remains in the Nile Basin"]
    E --> U["Uganda · 9 bordering province pairs"]
    E --> R["Rift Valley · 6 bordering province pairs"]
    U --> SE["South-East Africa · one neighbour contribution of 1,200"]
    R --> SE
    SE --> Q{"Current Involvement reaches 1,000?"}
    Q -->|Yes| A["Interest route open · Gaza can try a sway"]
    Q -->|No| B["Check independent treaty and subject routes"]
```

In the 1836 start Egypt had 8,567.2 in the Nile Basin and 600 in Equatorial Africa. By January 1839 these were 10,000 and 1,200. Egypt had no land or claims in Equatorial Africa. If Egypt stays below 9,000 in the Nile Basin, that neighbour contributes at most 600. An open route never guarantees acceptance.

## Options and decision record

| Direction | Expected play and trade-off | Status |
| --- | --- | --- |
| Move LM and Zambezia together | Both capitals put this play in Southern Africa. Portugal gains a southern foothold and British strategy can target either capital. | **Implemented for playtest** |
| Keep both Gaza states east | The 1839 play drew Egypt in through an obligation. | Previous baseline |
| Horn of Africa and South-East Africa | Group Somaliland, Oromia, Amhara, Gonder (`STATE_GONDER`) and Eritrea in the Horn. The other 14 retain the Nile border. | Shelved |
| Also move Equatoria to Equatorial Africa | Removes the remaining Nile border but changes Upper Nile diplomacy and two further Vanilla definitions. | Shelved |
| Return LM alone to Southern Africa | The court can stay in LM (weight 70) or move north (30). A northern capital would leave this play in East Africa. | Rejected |
| Limit interest-only AI participation in this play | The [Swazi precedent](../../common/scripted_triggers/sb_swazi_triggers.txt#L76) could limit the interest branch. The hook exposes sides and region without a documented offer type, so filtering obligations here could also affect voluntary joins and other offers. | Deferred |

## Major map compatibility and replay

- Merge [both strategic region replacements](../../common/strategic_regions/sb_african_strategic_regions.txt) and Gaza's HQ together on every rebase. The [override inventory](override_inventory.json) pins both keys and the shared formation file. Vanilla 1.13.10 and 1.15.3 place LM in East Africa. The older `geographic_region_southern_africa_old` still serves naming scripts.
- The effective map assigns all 682 land states exactly once across 36 land regions. Southern Africa now has 18 states and East Africa 17. Zambezi was already southern. The move changes no province boundaries, ownership, region markers or [generated BSA handover routes](../../tools/generate_frontier_parcels.py). [Regression coverage](../../tests/test_frontier_tweaks.py#L563) checks both capitals, Moçambique, Gaza and Angoche. Portugal's Sena HQ and the British East African station remain east.
- Both states now fall under [De Beers' Southern African checks](../../common/company_types/zz_sb_de_beers_override.txt#L28), the [Southern African Krakatoa value](../../common/scripted_effects/zz_sb_krakatoa_effects.txt#L20) of 5 instead of 10 and Vanilla's New World grouping for land reform. Zambezia supports coffee plantations and loses geographic eligibility for wet processing. Recheck these inherited effects when rebasing.
- Use fresh 1836 games for the [replay](1_15_3_runtime_matrix.md#gaza-and-southern-africa). The October 1839 save already contains an East African play. It is a historical control. Existing-save compatibility remains unverified.

## Evidence for future rebases

The installed `common/interest_tier_types/interest_tier_types.txt` and its companion `.md` define the thresholds and neighbour rule. See also `common/script_values/00_diplomacy_values.txt`, `common/strategic_regions/african_strategic_regions.txt`, and [Paradox's introduction to tiered interests](https://store.steampowered.com/news/app/529340/view/503978984819655097).

The border check used horizontal and vertical shared edges between distinct passable provinces in the effective SB state definitions and `map_data/provinces.png`. The pre-change map had 62 Nile–East province pairs. The five-state Horn proposal left 15 and the further Equatoria change left zero. The implemented move leaves zero Nile–Southern Africa pairs. This checks topology only. The engine's recalculated interests still need replay.

| Evidence | SHA-256 |
| --- | --- |
| `zul-gza-dyn-sb-22-5_1839_10_01.v3` | `9b9b301490170471c31a3bf4868d05be48c2904fcd6a026bd4a7e75d033c9eef` |
| 1 December 1839 snapshot, sway and relationship extract above | `ceabdfb1b20c5c156fe5035626c201c410567d8812531f0d47eef0a692e096d1` |
| 1 January 1840 snapshot, terminal play extract above | `1c8d361d09bbaf59d77b9fcfa02da8ab5fae12fcefcb76c45f1344e74af12391` |
| SB province raster | `91834c11cab497aefdf31d2ddb0a6d928b6f564de07d69ae106276fef1701332` |
