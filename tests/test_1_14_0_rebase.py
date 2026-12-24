import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
CMF_ID = "com.github.Victoria-3-Modding-Co-op.Community-Mod-Framework"
ALLOWED_CORRIDOR_GLOBALS = {
    "sb_bechuanaland_corridor_watch_global_var",
    "sb_bechuanaland_corridor_open_global_var",
    "sb_bechuanaland_corridor_resolved_global_var",
    "sb_bechuanaland_boer_actor_global_scope",
    "sb_bechuanaland_swa_overlord_global_scope",
    "sb_bechuanaland_terminal_outcome_invalid_global_var",
    "sb_bechuanaland_terminal_outcome_british_global_var",
    "sb_bechuanaland_terminal_outcome_boer_global_var",
    "sb_bechuanaland_terminal_outcome_tied_global_var",
    "sb_bechuanaland_terminal_outcome_swa_global_var",
}


def text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8-sig")


class RebaseTests(unittest.TestCase):
    def test_release_metadata_targets_1_15_3_and_cmf_1_68_x(self):
        self.assertIn('supported_version="1.15.3"', text("descriptor.mod"))
        self.assertIn('version="0.23.14"', text("descriptor.mod"))
        metadata = json.loads(text(".metadata/metadata.json"))
        self.assertEqual("1.15.3", metadata["supported_game_version"])
        self.assertEqual("0.23.14", metadata["version"])
        relationships = [item for item in metadata["relationships"] if item["id"] == CMF_ID]
        self.assertEqual(["1.68.*"], [item["version"] for item in relationships])

        inventory = json.loads(text("Docs/compatibility/override_inventory.json"))
        self.assertEqual("1.15.3", inventory["target_game_version"])
        self.assertEqual("27028128", inventory["target_steam_build"])
        self.assertEqual("public", inventory["target_steam_branch"])
        self.assertEqual("529341", inventory["target_core_depot"])
        self.assertEqual(
            "8621285068416742654", inventory["target_core_depot_manifest"]
        )
        self.assertEqual(3, inventory["schema_version"])
        self.assertEqual(50, len(inventory["same_path_files"]))
        self.assertEqual(172, len(inventory["keyed_overrides"]))
        self.assertEqual(21, len(inventory["state_region_blocks"]))
        self.assertEqual(1, len(inventory["additive_overrides"]))
        self.assertEqual(9, len(inventory["localization_replace_files"]))
        self.assertEqual(21, len(inventory["localization_key_collisions"]))
        reviewed_entries = (
            inventory["same_path_files"]
            + inventory["keyed_overrides"]
            + inventory["additive_overrides"]
            + inventory["localization_replace_files"]
            + inventory["localization_key_collisions"]
            + inventory["upstream_contracts"]
        )
        previous = json.loads(text("Docs/compatibility/evidence/1_15_2_implementation/current_target.json"))
        changed_in_1_15_2 = {item["path"].removeprefix("game/") for item in previous["entries"]}
        port = json.loads(text("Docs/compatibility/evidence/1_15_3_implementation/current_target.json"))
        changed_in_1_15_3 = {item["path"].removeprefix("game/") for item in port["entries"]}
        autonomy_overrides = {
            f"common/{folder}/zz_sb_colonial_autonomy.txt"
            for folder in ("diplomatic_actions", "diplomatic_plays", "war_goal_types")
        }
        v022_3_dec13_paths = {
            "common/history/countries/gza - gaza.txt",
            "common/history/countries/hro - herero.txt",
            "common/history/countries/lzo - barotse.txt",
            "common/history/countries/msh - mashona.txt",
            "common/history/countries/mtb - matabele.txt",
            "common/history/countries/nam - nama.txt",
            "common/history/countries/ovb - ovambo.txt",
            "common/history/countries/pdi - pedi.txt",
            "common/history/countries/san - san.txt",
            "common/history/countries/tsw - botswana.txt",
            "common/history/countries/vnd - venda.txt",
            "common/history/countries/xho - xhosa.txt",
            "events/misc_unifications.txt",
        }
        v022_3_dec13_keyed = {
            ("common/country_definitions/zz_sb_southern_africa_country_definition_overrides.txt", "REPLACE", "MSK"),
        }
        v022_rebases = {
            "events/iberia_events/struggle_for_the_highveld_events.txt",
            "da_stake_colonial_claim", "je_abolish_monarchy", "law_frontier_colonization",
            "ORA_francis_william_reitz", "ORA_johannes_brand", "TRN_frans_lion_cachet",
            "TRN_jan_viljoen", "TRN_marthinus_wessel_pretorius", "TRN_stephanus_schoeman",
            "TRN_thomas_francois_burgers",
            "battle_victory_score", "is_in_guerilla_war", "dp_increase_autonomy",
        }
        v022_4_dec14_keyed = {
            ("common/law_groups/zz_sb_slavery_law_group.txt", "REPLACE", "lawgroup_slavery"),
            ("common/scripted_effects/zz_sb_slavery_ideology_effects.txt", "REPLACE", "switch_from_colonial_slavery_to_pro_slavery"),
        }
        v022_5_dec15_keyed = {
            ("common/strategic_regions/sb_african_strategic_regions.txt", "REPLACE", "region_east_africa"),
            ("common/strategic_regions/sb_african_strategic_regions.txt", "REPLACE", "region_southern_africa"),
        }
        v023_dec17_paths = {
            "common/history/countries/gza - gaza.txt",
            "common/history/pops/04_subsaharan_africa.txt",
            "common/history/states/00_states.txt",
            "localization/english/replace/sb_effects_l_english.yml",
        }
        v023_dec17_keyed = {
            ("common/scripted_rules/zz_sb_gaza_diplomatic_play_rules.txt", "REPLACE", "can_start_diplomatic_plays_against"),
            ("common/scripted_rules/zz_sb_swazi_join_rules.txt", "REPLACE", "can_join_side_in_diplomatic_play"),
        }
        v023_11_dec22_keyed = {
            ("common/decrees/zz_sb_institutions_social_mobility.txt", "REPLACE", key)
            for key in ("decree_promote_social_mobility", "decree_promote_social_mobility_tsarpoints")
        }
        v023_dec17_collisions = {
            ("localization/english/replace/sb_effects_l_english.yml", "ADD_TREASURY_EFFECT_FIRST_POSITIVE"),
        }
        v023_4_dec18_paths = {
            "common/history/countries/gza - gaza.txt",
            "common/history/countries/swz - swaziland.txt",
            "common/history/countries/zul - zulu.txt",
        }
        southern_bantu_dec19_keyed = {
            ("common/cultures/sb_culture_overrides.txt", "REPLACE", key)
            for key in ("nguni", "sena", "shona", "sotho", "tonga", "tswana", "xhosa")
        } | {
            ("common/cultures/sb_zulu_names.txt", "REPLACE", "zulu"),
            ("common/political_movements/zz_sb_cultural_minority_movement_override.txt", "REPLACE", "movement_cultural_minority"),
        } | {
            ("common/scripted_effects/zz_sb_dynamic_state_names_southern_africa.txt", "REPLACE", f"STATE_{state}_state_name_assign")
            for state in ("LOURENCO_MARQUES", "TRANSVAAL", "VRYSTAAT", "ZAMBEZIA", "ZULULAND")
        }
        self.assertFalse(southern_bantu_dec19_keyed - {
            (entry["mod_path"], entry["directive"], entry["key"])
            for entry in inventory["keyed_overrides"]
        })
        a1_paths = {
            "common/history/pops/04_subsaharan_africa.txt",
            "common/history/population/kzm - kazembe.txt",
            "common/history/states/00_states.txt",
            "map_data/state_regions/04_subsaharan_africa.txt",
        }
        for entry in reviewed_entries:
            if (entry.get("mod_path"), entry.get("directive"), entry.get("key")) in southern_bantu_dec19_keyed:
                self.assertEqual("2026-12-19", entry["rebase_date"], entry)
                continue
            if entry.get("path") == "localization/english/replace/cultures_l_english.yml":
                self.assertEqual("2026-12-19", entry["rebase_date"], entry)
                continue
            if (entry.get("mod_path"), entry.get("directive"), entry.get("key")) in v023_11_dec22_keyed:
                self.assertEqual("2026-12-22", entry["rebase_date"], entry)
                continue
            if entry.get("path") in v023_4_dec18_paths:
                self.assertEqual("2026-12-18", entry["rebase_date"], entry)
                continue
            if (
                entry.get("path") in v023_dec17_paths
                or (entry.get("mod_path"), entry.get("directive"), entry.get("key")) in v023_dec17_keyed
                or (entry.get("mod_file"), entry.get("key")) in v023_dec17_collisions
            ):
                self.assertEqual("2026-12-17", entry["rebase_date"], entry)
                continue
            if entry.get("path") in a1_paths:
                self.assertEqual("2026-12-16", entry["rebase_date"], entry)
                continue
            if (
                entry.get("path") == "common/history/military_formations/07_military_formations_subsaharan_africa.txt"
                or (entry.get("mod_path"), entry.get("directive"), entry.get("key")) in v022_5_dec15_keyed
            ):
                self.assertEqual("2026-12-15", entry["rebase_date"], entry)
                continue
            if (entry.get("mod_path"), entry.get("directive"), entry.get("key")) in v022_4_dec14_keyed:
                self.assertEqual("2026-12-14", entry["rebase_date"], entry)
                continue
            if (
                entry.get("path") in v022_3_dec13_paths
                or (entry.get("mod_path"), entry.get("directive"), entry.get("key")) in v022_3_dec13_keyed
            ):
                self.assertEqual("2026-12-13", entry["rebase_date"], entry)
                continue
            saf_definition = (entry.get("key") == "SAF" and entry.get("mod_path") ==
                              "common/country_definitions/zz_sb_southern_africa_country_definition_overrides.txt")
            flag_or_name = entry.get("key") in {"NAL", "SAF"} and entry.get("mod_path") in {
                "common/flag_definitions/sb_flag_definitions.txt",
                "common/dynamic_country_names/sb_dynamic_names.txt",
            }
            if saf_definition or flag_or_name or entry.get("key", entry.get("path")) in v022_rebases:
                self.assertEqual("2026-12-01", entry["rebase_date"])
                continue
            if entry.get("mod_path") == "common/scripted_effects/zz_sb_krakatoa_effects.txt":
                self.assertEqual("2026-11-30", entry["rebase_date"])
                continue
            if entry.get("mod_path") in autonomy_overrides:
                self.assertEqual("2026-11-24", entry["rebase_date"])
                continue
            source = (entry.get("upstream") or {}).get("path") or entry.get("path")
            if entry.get("upstream_file"):
                source = "localization/english/" + entry["upstream_file"]
            if source in changed_in_1_15_3:
                self.assertEqual("2026-12-01", entry["rebase_date"], source)
                continue
            if source in changed_in_1_15_2:
                self.assertEqual("2026-11-19", entry["rebase_date"], source)
                continue
            if entry.get("dependency_baseline", {}).get("path") == "common/political_movements/ycom_02_cultural_movement.txt":
                self.assertEqual("2026-11-19", entry["rebase_date"])
                continue
            if entry.get("mod_path") == "common/political_movements/zzz_sb_chiefdoms_uprising_overrides.txt" and entry.get("key") == "movement_reactionary":
                self.assertEqual("2026-11-13", entry["rebase_date"])
                continue
            expected_date = ("2026-11-10" if entry.get("mod_path") in {
                "common/political_movements/zz_sb_absolutist_override.txt",
                "common/political_movements/zz_sb_minority_rights_movement_override.txt",
                "common/political_movements/zzz_sb_cape_political_movement_overrides.txt",
                "common/political_movements/zzz_sb_chiefdoms_uprising_overrides.txt",
            } else "2026-11-07" if entry.get("mod_path") in {
                "common/laws/zz_sb_law_journal_readiness.txt",
                "common/scripted_effects/zz_sb_law_journal_readiness_effects.txt",
            } else "2026-11-05")
            self.assertIn(entry["rebase_date"], {expected_date, "2026-11-11"})
        self.assertEqual(
            {"1.15.3"},
            {entry["upstream_version"] for entry in inventory["same_path_files"]},
        )
        self.assertEqual(
            {
                ("common/ai_strategies/00_default_strategy.txt", "ai_strategy_default"),
                ("common/treaty_articles/06_transfer_state.txt", "state_transfer"),
            },
            {(entry["path"], entry["key"]) for entry in inventory["upstream_contracts"]},
        )
        dependencies = [
            item for item in inventory["dependencies"]
            if item["name"] == "Community Mod Framework"
        ]
        self.assertEqual(1, len(dependencies))
        self.assertEqual("1.68.2", dependencies[0]["version"])
        self.assertEqual("1.68.*", dependencies[0]["version_range"])
        self.assertEqual("1.68.2", dependencies[0]["release_tag"])
        self.assertEqual("release-1.68.2.zip", dependencies[0]["asset_name"])
        self.assertEqual(
            "2e66db0ebf0074f7561cde28da0259654addeca0",
            dependencies[0]["commit"],
        )
        self.assertEqual(
            "9576760c44403011251d1dccc1e0b43b87f84731b1b92b105f9db64b2a64248f",
            dependencies[0]["asset_sha256"],
        )

    def test_live_baseline_surfaces_have_no_stale_1_13_or_cmf_1_65_labels(self):
        paths = []
        for base in ("common", "events", "localization"):
            paths.extend(
                path
                for path in (ROOT / base).rglob("*")
                if path.is_file() and path.suffix in {".txt", ".yml", ".gui"}
            )
        paths.extend(
            ROOT / relative
            for relative in (
                "descriptor.mod",
                ".metadata/metadata.json",
                "README.md",
                "AGENTS.md",
                "Docs/audit_issues_open.md",
                "Docs/compatibility/override_inventory.json",
                "Docs/compatibility/override_manifest.md",
                "Docs/compatibility/third_party_compatibility.md",
            )
        )
        stale = re.compile(
            r"1\.13\.11|1\.65\.\*|"
            r"(?:CMF|Community Mod Framework)[^\n]{0,32}1\.65(?:\.0)?"
        )
        findings = []
        for path in paths:
            for line_number, line in enumerate(
                path.read_text(encoding="utf-8-sig", errors="ignore").splitlines(), 1
            ):
                if stale.search(line):
                    findings.append(f"{path.relative_to(ROOT)}:{line_number}:{line.strip()}")
        self.assertEqual([], findings)

    def test_1_14_5_preserves_1_13_11_hotfix_files_as_vanilla_owned(self):
        self.assertFalse((ROOT / "common/production_methods/04_plantations.txt").exists())
        self.assertFalse((ROOT / "events/tech_events/military_tech_events.txt").exists())

    def test_corridor_has_one_named_container_and_no_debug_scan(self):
        effects = text("common/scripted_effects/sb_bechuanaland_corridor_effects.txt")
        self.assertEqual(1, effects.count("name = sb_bechuanaland_corridor_state"))
        self.assertIn("tags = { sb_story sb_bechuanaland_corridor }", effects)
        self.assertIn("parent = c:GBR", effects)
        self.assertIn("destroy_container = yes", effects)
        corridor_files = "\n".join(
            path.read_text(encoding="utf-8-sig")
            for path in [*ROOT.glob("common/**/*.txt"), *ROOT.glob("events/*.txt")]
            if "bechuanaland" in path.name
        )
        self.assertNotIn("every_container", corridor_files)
        self.assertNotIn("sb_bechuanaland_container_canary", corridor_files)

    def test_corridor_shared_state_is_container_owned(self):
        paths = [*ROOT.glob("common/**/*.txt"), *ROOT.glob("events/*.txt")]
        pattern = re.compile(
            r"(?:global_var:|(?:has|set|remove|change)_global_variable\s*=\s*"
            r"(?:\{\s*name\s*=\s*)?)(sb_bechuanaland_[A-Za-z0-9_]+)"
        )
        unexpected = []
        for path in paths:
            source = path.read_text(encoding="utf-8-sig")
            for match in pattern.finditer(source):
                if match.group(1) not in ALLOWED_CORRIDOR_GLOBALS:
                    line = source.count("\n", 0, match.start()) + 1
                    unexpected.append(f"{path.relative_to(ROOT)}:{line}:{match.group(1)}")
        self.assertEqual([], unexpected)

    def test_corridor_uses_container_lists_and_singleton_journal_projection(self):
        effects = text("common/scripted_effects/sb_bechuanaland_corridor_effects.txt")
        journal = text("common/journal_entries/1-11_sb_bechuanaland_corridor.txt")
        for variable in (
            "sb_bechuanaland_boer_network",
            "sb_bechuanaland_british_subject_targets",
        ):
            self.assertIn(f"name = {variable}", effects)
            self.assertIn(f"variable = {variable}", effects)
        self.assertNotIn("com_save_journal_to_variable = {", journal)
        self.assertNotIn("sb_bechuanaland_corridor_journal_handle_var", journal)
        self.assertNotIn("sb_bechuanaland_journal_entries", effects)
        self.assertNotIn("com_set_situation_left_title = {", journal)
        self.assertNotIn("com_set_situation_right_title = {", journal)
        self.assertIn("sb_bechuanaland_project_corridor_journal = yes", journal)
        self.assertIn("je:je_sb_bechuanaland_corridor ?= {", effects)
        self.assertIn("sb_bechuanaland_project_corridor_journal = {", effects)
        self.assertNotIn("com_remove_situation_left_title = yes", effects)
        self.assertNotIn("com_remove_situation_right_title = yes", effects)
        self.assertNotIn("com_situation_left_title_var", effects)
        self.assertNotIn("com_situation_right_title_var", effects)
        self.assertIn(
            "container:sb_bechuanaland_corridor_state.var:sb_bechuanaland_influence_score_var < 0",
            journal,
        )

    def test_corridor_progress_bar_reads_cached_container_sources(self):
        bars = text("common/scripted_progress_bars/sb_progress_bars.txt")
        block = bars.split("sb_bechuanaland_boer_swa_influence_bar = {", 1)[1]
        block = block.split("########################## END ZULU", 1)[0]
        self.assertIn("container:sb_bechuanaland_corridor_state = {", block)
        self.assertEqual(
            14,
            block.count("has_variable = sb_bechuanaland_influence_source_"),
        )
        self.assertIn("c:GBR ?= {", block)
        self.assertIn("container_exists = sb_bechuanaland_corridor_state", block)
        self.assertLess(
            block.index("container_exists = sb_bechuanaland_corridor_state"),
            block.index("container:sb_bechuanaland_corridor_state = {"),
        )
        self.assertNotIn("owner = {", block)
        self.assertNotIn("scope:journal_entry = {", block)

    def test_startup_relations_do_not_target_dormant_transvaal(self):
        relations = text("common/history/diplomacy/00_relations.txt")
        self.assertNotIn(
            "set_relations = { country = c:TRN value = 50 }",
            relations,
        )
        self.assertIn(
            "TRN forms later, so no valid TRN country exists during startup history",
            relations,
        )

    def test_inboekstelsel_reopens_only_after_prior_invalidation(self):
        journal = text("common/journal_entries/1-10_sb_inboekstelsel.txt")
        effects = text("common/scripted_effects/sb_inboekstelsel_effects.txt")
        cape_events = text("events/sb_cape_events.txt")
        self.assertIn("is_shown_when_inactive = {", journal)
        self.assertIn(
            "NOT = { has_variable = sb_inboekstelsel_reopen_required_var }",
            journal,
        )
        self.assertIn("set_variable = sb_inboekstelsel_reopen_required_var", journal)
        self.assertIn("has_variable = sb_inboekstelsel_reopen_required_var", effects)
        self.assertIn("NOT = { has_journal_entry = je_sb_inboekstelsel_system }", effects)
        self.assertIn("NOT = { has_inactive_journal_entry = je_sb_inboekstelsel_system }", effects)
        self.assertIn("sb_inboekstelsel_reopen_pending_var", effects)
        self.assertNotIn("sb_inboekstelsel_je_add_pending_var", effects)
        self.assertNotIn(
            "add_journal_entry = { type = je_sb_inboekstelsel_system }",
            cape_events,
        )
        self.assertIn("sb_ensure_inboekstelsel_journal_entry = yes", cape_events)

    def test_corridor_illustration_has_no_actor_title_overlays(self):
        journal = text("common/journal_entries/1-11_sb_bechuanaland_corridor.txt")
        localization = text("localization/english/sb_bechuanaland_corridor_l_english.yml")
        for key in (
            "sb_bechuanaland_situation_left_title",
            "sb_bechuanaland_situation_right_title",
        ):
            self.assertNotIn(key, journal)
            self.assertNotIn(key, localization)

    def test_corridor_ui_uses_journal_projection_not_global_display_scopes(self):
        journal = text("common/journal_entries/1-11_sb_bechuanaland_corridor.txt")
        effects = text("common/scripted_effects/sb_bechuanaland_corridor_effects.txt")
        localization = text("localization/english/sb_bechuanaland_corridor_l_english.yml")
        self.assertIn('name = "com_journal_scripted_buttons"', journal)
        self.assertIn('container = "custom_widget_container_2"', journal)
        self.assertIn("set_variable = com_hide_scripted_buttons", effects)
        global_refs = set(re.findall(r"GetGlobalVariable\('(sb_bechuanaland_[A-Za-z0-9_]+)'\)", localization))
        self.assertLessEqual(
            global_refs,
            {"sb_bechuanaland_boer_actor_global_scope", "sb_bechuanaland_swa_overlord_global_scope"},
        )
        self.assertIn("JournalEntry.MakeScope.Var('sb_bechuanaland_boer_actor_scope')", localization)
        self.assertIn("JournalEntry.MakeScope.Var('sb_bechuanaland_swa_overlord_scope')", localization)

    def test_corridor_subject_predicate_and_dynamic_hubs_are_log_safe(self):
        triggers = text("common/scripted_triggers/sb_bechuanaland_corridor_triggers.txt")
        predicate = triggers.split(
            "sb_bechuanaland_cap_is_swa_overlord_subject = {", 1
        )[1].split("\n}", 1)[0]
        hubs = text(
            "localization/english/replace/dynamic_state_and_hub_names_l_english.yml"
        )

        self.assertNotIn("any_country", predicate)
        self.assertNotIn("is_direct_subject_of = PREV", predicate)
        self.assertIn("sb_bechuanaland_swa_overlord_scope", predicate)
        self.assertIn("HUB_NAME_STATE_BECHUANALAND_port_european:0", hubs)
        self.assertIn("HUB_NAME_STATE_ZAMBEZI_port_european:0", hubs)

    def test_mozambique_company_keeps_player_gate_and_ai_asset_floor(self):
        company = text("common/company_types/zz_sb_mozambique_company_override.txt")
        possible = company.split("\tpossible = {", 1)[1].split("\n\tprosperity_modifier", 1)[0]
        self.assertIn("level >= 5", possible)
        self.assertIn("is_ai = yes", possible)
        self.assertIn("country_definition = cd:POR", possible)
        self.assertIn("country_definition = cd:IBE", possible)
        self.assertIn("level >= 2", possible)

    def test_obsolete_corridor_migration_symbols_are_removed(self):
        source = "\n".join(
            path.read_text(encoding="utf-8-sig")
            for path in [*ROOT.glob("common/**/*.txt"), *ROOT.glob("events/*.txt")]
        )
        for symbol in (
            "sb_bechuanaland_caprivi_escalated_var",
            "sb_bechuanaland_boer_influence_positive_var",
            "sb_bechuanaland_swa_influence_positive_var",
        ):
            self.assertNotIn(symbol, source)


if __name__ == "__main__":
    unittest.main()
