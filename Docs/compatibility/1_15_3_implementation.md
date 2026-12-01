# Victoria 3 1.15.3 implementation

**1 December 2026.** Spes Bona `0.22.1` targets Victoria 3 `1.15.3`, Steam public build `27028128`, all DLC, and CMF `1.68.0 + sb-1.15.3-r1`. The port changes the political strength granted by seven army laws and merges three state-history changes. DP’s fresh-campaign replay is pending. [Runtime matrix](1_15_3_runtime_matrix.md)

## Upstream evidence

Steam core depot `529341` moved from manifest `5942745929618312121` to `8621285068416742654`. The latter contains 27,681 records in 4,910,812 bytes and was created at `2026-11-30T10:02:59Z`. Its SHA-256 is `df8ea17c1f0fc4b72f41380c128d5f6c1d14d3e0fbca5763c907c91f705081f4`. Both manifests reproduce **548 changed files and four additions**, with zero removals. All 552 installed files match the current depot size and SHA-1. The verifier pins the report’s SHA-256 to `81e321feaef05e7881640aff5b4affdbd346479582182834cf2231706eb48bf7`. [Depot comparison](evidence/1_15_3_implementation/current_target.json) · [Verifier](../../tools/check_1_15_3_target.py)

The Co-op digest at commit `ca7a15410c0ad1b9b6f0cb6cd021fcbb51a26630` names 556 paths. Its paths and change types match all 552 depot records. The other four are the Caligula and Clausewitz branch and revision files outside the core depot. The four additions are the country-formation specification, the protectorate and tributary treaty articles, and the construction-amount menu. The regression test reconstructs the exact digest file from the reviewed path lists. [Pinned digest](https://github.com/Victoria-3-Modding-Co-op/Modding-Digests/tree/ca7a15410c0ad1b9b6f0cb6cd021fcbb51a26630/1.15.3) · [Path reconciliation](evidence/1_15_3_implementation/coverage_review.json)

The digest adds `trade_capacity_delta` and `ai_become_subject_value`, clarifies both state-contesting triggers, and adds two construction-menu data types. SB and CMF have no callers of those interfaces in their active scripts or GUI. The staged formation, interest-tier and modifier-type specifications match the installed files byte for byte. SB’s SAF formation still disables ordinary formation, and STA retains its own eligibility. Both omit the optional `inherit_primary_culture` filter, whose documented default keeps former primary cultures. [Script interfaces](https://github.com/Victoria-3-Modding-Co-op/Modding-Digests/blob/ca7a15410c0ad1b9b6f0cb6cd021fcbb51a26630/1.15.3/changes_script_docs.md) · [GUI types](https://github.com/Victoria-3-Modding-Co-op/Modding-Digests/blob/ca7a15410c0ad1b9b6f0cb6cd021fcbb51a26630/1.15.3/changes_data_types.md) · [SB formations](../../common/country_formation/sb_formable_countries.txt)

## Spes Bona overrides

The only exact-path overlap was `common/history/states/00_states.txt`. Kashmir and Pashtunistan each gain the Kho homeland (`cu:kho`). In South Australia, `xD67B75` moves from Kaurna (`KAU`) to South Australia (`SAS`). Reversing those three changes in Vanilla reproduces the complete 1.15.2 source hash. Comparing SB with its pre-port commit found three changed state blocks out of 682. All 18 Southern African history blocks that differ from Vanilla retain their previous bytes. The blank line after Gabon now matches Vanilla. [State-history evidence](evidence/1_15_3_implementation/coverage_review.json) · [Regression tests](../../tests/test_1_15_3_compatibility.py)

Twenty keyed overrides use ten changed Vanilla source files. **Five native object bodies changed and 15 retained their 1.15.2 hashes.** The latter are the Zulu arms, two companies, three cultures, the Junker ideology, two monarchy laws, three incorporation triggers, the Zambezi river trait and two technologies. Both non-shadowed AI contracts also verified. The full inventory covers 40 exact paths, 161 keyed overrides, 18 changed map state-region blocks, one additive override, eight localisation replace files and 20 localisation key/source collisions. [Object-level comparison](evidence/1_15_3_implementation/coverage_review.json) · [Override inventory](override_inventory.json)

All five army-law replacements match their installed Vanilla objects byte for byte after inserting SB’s firearms tooltip and predicate in `can_enact`. Restoring each previous modifier block reproduces its 1.15.2 native object hash. The two customary laws keep their recruitment and reform rules. The table gives the flat `country_*_pol_str_add` values for each occupation. A dash means that the law grants no separate bonus to that occupation. [Army-law replacements](../../common/laws/zz_sb_customary_army_reform.txt) · [Reform-gate tests](../../tests/test_zulu_institutions_laws.py)

| Army law | Officers | Soldiers | Aristocrats |
| --- | ---: | ---: | ---: |
| Peasant Levies | 10 | 1 | 2.5 |
| Warrior Caste | 15 | 2 | — |
| Professional Army | 25 | 1.5 | — |
| National Militia | 5 | 1 | — |
| Mass Conscription | 10 | 1 | — |
| Amabutho System | 15 | 2 | 5 |
| Chiefly Levy | 10 | 1 | 1.5 |

The Contested Crown fixture verifies 24 Vanilla sources or objects, 16 native defines and one CMF source. The Chiefdoms fixture verifies 16 CMF movement bodies and the permitted SB differences. Each retained its prior hash or value on the new installation. [Contested Crown contracts](zulu_contested_crown_contracts_1_15_3.json) · [Chiefdoms contracts](chiefdoms_uprising_contracts_1_15_3.json)

### Subjects and diplomacy

The new treaty articles load from Vanilla. Removing the three added line ranges from the installed English diplomacy file reconstructs its exact 1.15.2 size, Steam SHA-1 and inventory SHA-256. The native lines for `become_dominion_desc`, `dominion_desc` and `dominion_pact_desc` are byte-identical across builds. SB’s three descriptions retain the 10% payment and elective participation in overlord wars. Only their upstream file pins needed refreshing. [Localisation proof](evidence/1_15_3_implementation/coverage_review.json)

## Community Mod Framework

The official `release-1.68.0.zip` at commit `b7a4e72a786a10200f4e8f0315f1d66446d452c6` has SHA-256 `0d19fed8d3a1acdc1d59707419db2273db346778635fa79a6910e1d363360dde`. All eleven installed CMF party files match the release archive byte for byte. Their executable tokens match the retired SB party payloads, including the existing-member exception during or after enactment of the matching dominance amendment and the +1,000 joining weight. [Official CMF release](https://github.com/Victoria-3-Modding-Co-op/Community-Mod-Framework/releases/tag/1.68.0) · [Party hash comparison](evidence/1_15_3_implementation/coverage_review.json)

The `sb-1.15.3-r1` patch contains two trigger files, for ideology and progress-bar logging, and 14 Vanilla contracts. The SHA-256 of the pristine 622-file tree is `b58bfe81c299f1803f4338d465e8c9ff4e1f434c2d32acbde0319ba863a9d45a`. The verified installation has tree SHA-256 `8cca3b003dfea843109c95adb4b8eb48d270c968e3872a1bf67c7e12ced951a5`. All 24 CMF definitions copied by SB match their dependency baselines. [Patch manifest](../../patches/cmf/sb-1.15.3-r1/manifest.json) · [Installer](../../tools/sync_cmf.py)

Vanilla, CMF and SB all set `spacing = 6` between stacked outliner bars. The SB row’s sole functional difference from CMF is the Bechuanaland influence-bar visibility condition. Ordinary journals, international situations and organisations share this row. Note one upstream CMF `1.68.0` GUI caveat: `gui/00_MPM_building_browser_panel.gui` predates `1.15.3` and omits Vanilla’s new `tooltip_enabled = "[Not(RightClickMenuManager.IsConstructionAmountMenuOpenFor( Building.Self ))]"` guard on `building_browser_building_item` (tracked as Case 11 in the runtime matrix pending upstream CMF update or an optional `sb-1.15.3-r2` patch). [Outliner comparison](../../tests/test_1_15_overlay_contracts.py)

## Province raster

The only changed native map files are `01_south_europe.txt` and `03_north_africa.txt` under `map_data/state_regions/`. Both load directly from Vanilla. There is **zero drift in SB’s map sources**, including the province raster, Southern African state regions, terrain, locators and splines. The installed native raster and SB raster still match their respective pins. The naval check verifies 10,995 nodes and 11,076 connections. Hereroland’s harbour route and the two native river cases retain their engine replay checks. [Map evidence](evidence/1_15_3_implementation/coverage_review.json) · [Map contracts](../../tools/map_connectivity_manifest.json)

## Verification

The default validator completed **16/16 checks with 15 passes, one warning and zero failures**. The warning lists the five open release gates. Unit discovery ran **1,589 tests** in 76.450 seconds, with **1,578 passes, 11 historical-input skips and zero failures or errors**. Both manifests for this rebase were available. The installed CMF checks, Vanilla/CMF comparison, 104 scripted war-goal blocks, map data and naval connectivity passed. [Validation record](evidence/1_15_3_implementation/validation.txt)

The explicit `--tiger` run completed **17/17 checks with 15 passes, two warnings and zero failures**. Tiger 1.19.0 lacks the 1.15 journal-outcome and once-only event fields, so the validator recorded the schema warning before parser execution. [Tiger schema evidence](evidence/1_15_0_implementation/tiger_schema.json)

DP’s fresh-start checks cover political-strength tooltips, the firearms gate, state ownership, party dominance, outliner rendering, levy recruitment and movement. [Fresh-campaign replay](1_15_3_runtime_matrix.md) · [Release gates](../../tools/deferred_release_gates.json)
