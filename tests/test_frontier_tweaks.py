from pathlib import Path
import re
import struct
import unittest

from tests.je_outcomes import outcome_field, outcome_nodes

from tools import validate


ROOT = Path(__file__).resolve().parents[1]


def text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8-sig")


def object_block(path: str, name: str) -> str:
    source = text(path)
    match = re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{", source, re.MULTILINE)
    if match is None:
        raise AssertionError(f"missing {name} in {path}")
    return validate.extract_braced(source, match.start())


class FrontierTweaksTests(unittest.TestCase):
    def test_waterboersland_and_philippolis_start_at_plus_fifty(self):
        from tests.test_not_grouping import definition, field

        pair = {"c:WBL", "c:PHL"}
        relations = []
        for path in (ROOT / "common/history/diplomacy").glob("*.txt"):
            for country, _, effects in definition(path, "DIPLOMACY"):
                if country not in pair:
                    continue
                for effect, _, params in effects:
                    if effect == "set_relations" and {country, field(params, "country")} == pair:
                        relations.append(field(params, "value"))
        self.assertEqual(["50"], relations)

    def test_xhosa_resistance_preserves_frontier_effects_without_infrastructure_loss(self):
        from tests.test_not_grouping import definition, field

        trait = definition("common/state_traits/sb_state_traits.txt", "state_trait_sb_xhosa_resistance")
        self.assertEqual({
            "state_colony_growth_speed_mult": "-0.66",
            "state_construction_mult": "-0.05",
            "building_group_bg_agriculture_tax_mult": "-0.05",
            "building_group_bg_ranching_tax_mult": "-0.05",
            "building_mobilization_cost_mult": "0.05",
        }, {k: v for k, _, v in field(trait, "modifier")})

    def test_blood_river_firearms_progress_avoids_zero_delta_variables(self):
        path = "common/scripted_effects/sb_firearms_effects.txt"
        progress = object_block(path, "sb_update_firearms_progress")
        penalty = object_block(path, "sb_sync_iron_age_weapons_penalty")
        for temporary in (
            "sb_firearms_progress_source_delta_var",
            "sb_firearms_tier_delta_var",
        ):
            self.assertNotIn(temporary, progress + penalty)
        self.assertIn(
            "value = var:sb_firearms_supply_weeks_var multiply = 60 divide = 260",
            progress,
        )
        self.assertIn(
            "var:sb_firearms_applied_tier_var = "
            "var:sb_firearms_progress_months_var",
            penalty,
        )

    def test_firearms_progress_bar_declares_weekly_supply_progress_for_tooltip(self):
        from tests.test_zulu_institutions_laws import statements

        bar = object_block(
            "common/scripted_progress_bars/sb_progress_bars.txt",
            "sb_firearms_adoption_bar",
        )
        nodes = statements(bar)
        self.assertFalse(any(k == "monthly_progress" for k, _, _ in nodes))
        weekly = next(v for k, _, v in nodes if k == "weekly_progress")
        outer_if = next(v for k, _, v in weekly if k == "if")
        outer_limit = next(v for k, _, v in outer_if if k == "limit")
        self.assertIn(("NOT", "=", [("has_variable", "=", "sb_firearms_modernized_var")]), outer_limit)
        self.assertIn(("has_variable", "=", "sb_firearms_supply_weeks_var"), outer_limit)
        self.assertIn(("var:sb_firearms_supply_weeks_var", "<", "260"), outer_limit)
        condition = next(v for k, _, v in outer_if if k == "progress_condition")
        self.assertIn(("sb_has_firearms_market_supply", "=", "yes"), next(v for k, _, v in condition if k == "limit"))
        add_block = next(v for k, _, v in condition if k == "add")
        self.assertIn(("desc", "=", '"sb_firearms_adoption_bar_market_supply"'), add_block)
        self.assertIn(("value", "=", "60"), add_block)
        self.assertIn(("divide", "=", "260"), add_block)

        loc = text("localization/english/sb_firearms_l_english.yml")
        self.assertIn('sb_firearms_adoption_bar_market_supply:0 "', loc)
        queue = text("Docs/localisation_review_queue.md")
        self.assertIn("`sb_firearms_adoption_bar_market_supply`", queue)

    def test_bst_starts_with_partial_firearms_progress(self):
        seed = object_block(
            "common/scripted_effects/sb_firearms_effects.txt",
            "sb_seed_initial_firearms_progress",
        )
        bst_seed = object_block_from_source(seed, "if")
        self.assertIn("country_definition = cd:BST", bst_seed)
        self.assertIn("name = sb_firearms_supply_weeks_var", bst_seed)
        self.assertIn("value = 104", bst_seed)
        self.assertNotIn("sb_firearms_industry_progress_months_var", bst_seed)

    def test_bst_starts_with_chiefly_levy_law(self):
        law = object_block(
            "common/laws/04_sb_chiefly_levy.txt", "law_sb_chiefly_levy"
        )
        history = text("common/history/countries/bst - basuto.txt")
        amendments = text("common/amendments/sb_amendments.txt")
        for token in (
            "parent = law_peasant_levies",
            "country_can_only_conscript_peasants_bool = yes",
            "state_conscription_rate_add = 0.60",
            "country_aristocrats_pol_str_add = 1.5",
            "unit_morale_loss_mult = 0.1",
            "unit_experience_gain_mult = -0.25",
            "state_building_barrack_max_level_add = 5",
            "state_building_conscription_center_max_level_add = 25",
            "country_definition = cd:BST",
            "has_law = law_type:law_sb_chiefly_levy",
        ):
            self.assertIn(token, law)
        self.assertNotIn("building_training_rate", law)
        self.assertNotIn("country_military_goods_cost_mult", law)
        self.assertIn("activate_law = law_type:law_sb_chiefly_levy", history)
        self.assertNotIn("amendment_sb_chiefly_levy", history)
        self.assertNotIn("amendment_sb_chiefly_levy", amendments)

    def test_customary_muster_uses_low_officer_staffing_and_excludes_competitors(self):
        from tests.test_not_grouping import definition, field

        path = "common/production_methods/sb_customary_muster.txt"
        key = "pm_sb_customary_muster_conscription"
        muster = definition(path, key)
        self.assertEqual([
            ("unscaled", "=", [("building_training_rate_add", "=", "100")]),
            ("level_scaled", "=", [("building_training_rate_add", "=", "20")]),
        ], field(muster, "building_modifiers"))
        self.assertEqual({"soldiers": "99", "officers": "1"},
                         {k: v for k, _, v in field(muster, "profession_ratio")})
        self.assertCountEqual(["law_sb_amabutho_system", "law_sb_chiefly_levy"],
                              [k for k, _, _ in field(muster, "unlocking_laws")])
        self.assertIn(f'{key}:0 "Traditional training"', text("localization/english/sb_bst_l_english.yml"))
        icon = ROOT / field(muster, "texture").strip('"')
        header = icon.read_bytes()[:128]
        self.assertEqual(b"DDS ", header[:4])
        self.assertEqual((104, 104, 7), struct.unpack_from("<II8xI", header, 12))  # Height, width, mip levels.

        for method in (
            "pm_no_organization_conscription",
            "pm_general_training_conscription",
            "pm_advanced_tactics_training_conscription",
            "pm_training_streamlining_conscription",
            "pm_nco_incorporation_conscription",
            "pm_mobile_warfare_tactics_conscription",
        ):
            injection = object_block(path, f"INJECT:{method}")
            self.assertIn("law_sb_amabutho_system", injection)
            self.assertIn("law_sb_chiefly_levy", injection)

        group = object_block(
            "common/production_method_groups/sb_customary_muster.txt",
            "INJECT:pmg_training_conscription",
        )
        self.assertIn("pm_sb_customary_muster_conscription", group)

    def test_frontier_floors_do_not_add_reconstitution_training(self):
        effects = object_block(
            "common/scripted_effects/sb_frontier_force_effects.txt",
            "sb_restore_ai_frontier_force_floor",
        )
        eligibility = object_block(
            "common/scripted_triggers/sb_game_rule_triggers.txt",
            "sb_frontier_ai_force_floor_eligible",
        )
        amabutho_law = object_block(
            "common/laws/03_sb_amabutho_system.txt", "law_sb_amabutho_system"
        )
        self.assertFalse(
            (ROOT / "common/static_modifiers/sb_conscription_modifiers.txt").exists()
        )
        self.assertNotIn("building_training_rate", effects)
        self.assertNotIn("sb_native_conscription_MTB", effects)
        self.assertNotIn("building_training_rate_mult", amabutho_law)
        self.assertIn("is_ai = yes", eligibility)
        self.assertIn("sb_frontier_artificial_assistance_enabled = yes", eligibility)
        self.assertIn("cd:XHO", eligibility)
        self.assertNotIn("cd:MTB", eligibility)

    def test_shared_heir_assignment_keeps_native_lifecycle_order(self):
        assign = object_block("common/scripted_effects/sb_zulu_dynasty_succession_effects.txt", "sb_zulu_assign_new_heir_scope")
        self.assertLess(assign.index("set_heir = scope:new_heir_scope"), assign.index("free_character_from_void = yes"))
        self.assertNotIn("replace_character_roles", assign)
        self.assertNotIn("kill_character", assign)

    def test_dynasty_endpoints_do_not_kill_or_secure_the_court(self):
        effects = text("common/scripted_effects/sb_zulu_dynasty_succession_effects.txt")
        journal = object_block("common/journal_entries/1-03_sb_zulu_kingdom.txt", "je_sb_zulu_kingdom")
        for token in ("sb_resolve_zulu_dynastic_collapse", "sb_resolve_zulu_dynasty_secured", "sb_zulu_kill_current_heir"):
            self.assertNotIn(token, effects)
        self.assertNotIn("on_complete", journal)
        self.assertNotIn("kill_character", effects)

    def test_nguni_inherits_the_ongoing_court_without_resetting_it(self):
        inherited = object_block("common/scripted_effects/sb_nguni_effects.txt", "sb_nguni_apply_formation_inheritance")
        self.assertIn("sb_ngu_inherited_zul_content_var", inherited)
        self.assertIn("sb_institutions_reconcile = yes", inherited)
        self.assertNotIn("sb_zulu_dynasty_secured_var", inherited)
        self.assertNotIn("set_variable = { name = sb_prerogative_var", inherited)

    def test_potgieter_has_no_colonial_administrator_trait(self):
        history = text("common/history/characters/ora - oranje.txt")
        characters = [
            validate.extract_braced(history, match.start())
            for match in re.finditer(r"^\s*create_character\s*=\s*\{", history, re.MULTILINE)
        ]
        potgieter = next(
            candidate
            for candidate in characters
            if "template = ORA_hendrik_potgieter" in candidate
        )
        self.assertNotIn("add_trait = basic_colonial_administrator", potgieter)
        self.assertNotIn("add_trait = experienced_colonial_administrator", potgieter)
        self.assertNotIn("add_trait = expert_colonial_administrator", potgieter)

    def test_ndebele_vegkop_frontier_transfers_to_oranje(self):
        vrystaat = object_block(
            "common/history/states/00_states.txt", "s:STATE_VRYSTAAT"
        )
        oranje_start = vrystaat.index("country = c:ORA")
        ndebele_start = vrystaat.index("country = c:MTB")
        philippolis_start = vrystaat.index("country = c:PHL")
        oranje_fragment = vrystaat[oranje_start:ndebele_start]
        ndebele_fragment = vrystaat[ndebele_start:philippolis_start]
        vegkop = object_block("events/sb_great_trek_events.txt", "sb_great_trek.002")

        for province in ("x52B31E", "xF17D3D"):
            self.assertNotIn(province, oranje_fragment)
            self.assertIn(province, ndebele_fragment)
            self.assertIn(province, vegkop)

    def test_bst_starts_with_six_conscripts_and_one_standing_battalion(self):
        buildings = object_block(
            "common/history/buildings/04_subsaharan_africa.txt",
            "s:STATE_DRAKENSBERG",
        )
        bst_buildings = object_block_from_source(buildings, "region_state:BST")
        self.assertRegex(
            bst_buildings,
            r'(?s)building="building_barrack".*?country="c:BST".*?levels=1',
        )
        self.assertRegex(
            bst_buildings,
            r'(?s)building="building_conscription_center".*?country="c:BST".*?levels=6',
        )
        self.assertIn("pm_sb_customary_muster_conscription", bst_buildings)
        self.assertNotIn("pm_no_organization_conscription", bst_buildings)
        self.assertNotIn("levels=14", bst_buildings)

    def test_british_corridor_settlement_incorporates_cape_fragment(self):
        settlement = object_block(
            "common/scripted_effects/sb_bechuanaland_corridor_effects.txt",
            "sb_bechuanaland_apply_british_settlement",
        )
        self.assertIn("s:STATE_BECHUANALAND", settlement)
        self.assertIn("region_state:CAP ?=", settlement)
        self.assertIn("set_state_type = incorporated", settlement)

    def test_landed_tswana_uses_puppet_status(self):
        path = "common/scripted_effects/sb_bechuanaland_corridor_effects.txt"
        gbr_effect = object_block(path, "sb_bechuanaland_make_tsw_subject_of_gbr")
        self.assertIn("is_direct_subject_of = c:GBR", gbr_effect)
        self.assertIn("can_have_as_subject = { who = c:TSW type = subject_type_puppet }", gbr_effect)
        self.assertIn("type = puppet", gbr_effect)
        self.assertIn("subject_type_puppet", gbr_effect)
        self.assertNotIn("type = protectorate", gbr_effect)
        self.assertNotIn("subject_type_protectorate", gbr_effect)

        cap_effect = object_block(path, "sb_bechuanaland_make_tsw_subject_of_cap")
        self.assertIn("is_direct_subject_of = c:CAP", cap_effect)
        self.assertIn("can_have_as_subject = { who = c:TSW type = subject_type_puppet }", cap_effect)
        self.assertIn("type = puppet", cap_effect)
        self.assertIn("subject_type_puppet", cap_effect)
        self.assertIn("can_have_as_subject = { who = c:TSW type = subject_type_protectorate }", cap_effect)
        self.assertIn("sb_bechuanaland_make_tsw_subject_of_gbr = yes", cap_effect)

        settlement = object_block(path, "sb_bechuanaland_apply_british_settlement")
        self.assertGreaterEqual(settlement.count("is_subject_type = subject_type_puppet"), 2)

    def test_grondwet_retains_agrarianism_and_adopts_protectionism(self):
        event = object_block("events/sb_boer_republics_events.txt", "sb_boer_republics.130")
        option = object_block_from_source(event, "option")
        self.assertIn("activate_law = law_type:law_agrarianism", option)
        self.assertIn("activate_law = law_type:law_protectionism", option)
        self.assertNotIn("activate_law = law_type:law_interventionism", option)
        self.assertRegex(
            option,
            r"hidden_effect\s*=\s*\{\s*activate_law\s*=\s*law_type:law_agrarianism",
        )

    def test_grondwet_normalization_is_shared_after_ten_days(self):
        finalizer = object_block(
            "common/scripted_effects/sb_trek_migration.txt",
            "sb_great_trek_finalize_republic",
        )
        self.assertIn(
            "trigger_event = { id = sb_boer_republics.130 days = 10 popup = yes }",
            finalizer,
        )
        for tag in ("TRN", "ORA", "ZPB", "LYD", "NAL", "KLR", "SGO"):
            self.assertIn(f"country_definition = cd:{tag}", finalizer)

        event = object_block("events/sb_boer_republics_events.txt", "sb_boer_republics.130")
        for tag in ("TRN", "ORA", "ZPB", "LYD", "NAL", "SGO"):
            self.assertIn(f"country_definition = cd:{tag}", event)
        self.assertEqual(2, event.count("\n\toption = {"))
        self.assertIn("fire_only_once = yes", event)
        self.assertNotIn("sb_great_trek_normalized_var", event)

        sources = "\n".join(
            text(path)
            for path in (
                "common/scripted_effects/sb_trek_migration.txt",
                "common/on_actions/sb_boer_story_on_action_handlers.txt",
                "events/sb_great_trek_events.txt",
            )
        )
        self.assertNotIn("sb_great_trek.101", sources)

    def test_vaal_republic_popup_lock_persists_until_an_option_resolves_it(self):
        monthly = object_block(
            "common/on_actions/sb_boer_story_on_action_handlers.txt",
            "sb_on_trek_monthly_pulse_country",
        )
        colony = object_block(
            "common/on_actions/sb_startup_on_action_handlers.txt",
            "sb_on_spes_bona_colony_created",
        )
        event = object_block("events/sb_great_trek_events.txt", "sb_great_trek.006")
        spawn = object_block(
            "common/scripted_effects/sb_trek_migration.txt",
            "sb_spawn_transvaal_republic_v2",
        )

        for scheduler in (monthly, colony):
            self.assertIn("set_variable = sb_trn_v2_spawn_pending_var", scheduler)
            self.assertNotRegex(
                scheduler,
                r"name\s*=\s*sb_trn_v2_spawn_pending_var[\s\S]{0,80}days\s*=",
            )
        self.assertIn("has_variable = sb_trn_v2_spawn_pending_var", event)
        self.assertEqual(2, event.count("sb_spawn_transvaal_republic_v2 = yes"))
        self.assertLess(
            spawn.index("remove_variable = sb_trn_v2_spawn_pending_var"),
            spawn.index("set_variable = sb_trn_v2_spawned_var"),
        )

    def test_spawned_boer_commandants_take_their_scripted_commandos(self):
        starter = object_block(
            "common/scripted_effects/sb_boer_commandant_effects.txt",
            "sb_ensure_boer_republic_starting_commando",
        )
        trek_path = "common/scripted_effects/sb_trek_migration.txt"
        zoutpansberg = object_block(trek_path, "sb_found_zoutpansberg_republic")
        lydenburg = object_block(trek_path, "sb_found_lydenburg_republic")
        transvaal = object_block(trek_path, "sb_spawn_transvaal_republic_v2")
        transvaal_muster = object_block(trek_path, "sb_seed_trn_v2_start_package")

        self.assertEqual(2, starter.count("save_scope_as = sb_boer_starting_commando_scope"))
        self.assertNotIn("transfer_to_formation", starter)
        for founder in (zoutpansberg, lydenburg):
            self.assertIn("sb_apply_boer_republic_spawn_setup = yes", founder)
            self.assertIn("set_character_as_ruler = yes", founder)
            self.assertIn(
                "transfer_to_formation = scope:sb_boer_starting_commando_scope",
                founder,
            )
            self.assertLess(
                founder.index("set_character_as_ruler = yes"),
                founder.index(
                    "transfer_to_formation = scope:sb_boer_starting_commando_scope"
                ),
            )

        self.assertIn("save_scope_as = trn_pretorius_commando_scope", transvaal_muster)
        self.assertIn(
            "transfer_to_formation = scope:trn_pretorius_commando_scope", transvaal
        )

    def test_great_trek_stages_are_sequential_and_natal_is_the_nal_or_klr_target(self):
        journal = object_block(
            "common/journal_entries/1-02_sb_great_trek.txt", "je_sb_great_trek"
        )
        self.assertRegex(
            journal,
            r"STAGE 2:[\s\S]*?else_if\s*=\s*\{[\s\S]*?country_definition\s*=\s*cd:NAL"
            r"[\s\S]*?country_definition\s*=\s*cd:KLR"
            r"[\s\S]*?owns_entire_state_region\s*=\s*STATE_NATAL"
            r"[\s\S]*?id\s*=\s*sb_great_trek\.043",
        )
        self.assertNotIn("sb_controls_natalia_core", journal)
        self.assertIn(
            'sb_great_trek_stage2_completion_nal:0 "Natal"',
            text("localization/english/sb_l_english.yml"),
        )

    def test_natalia_uses_its_specific_stage_one_event_text(self):
        journal = object_block(
            "common/journal_entries/1-02_sb_great_trek.txt", "je_sb_great_trek"
        )
        event = object_block("events/sb_great_trek_events.txt", "sb_great_trek.032")
        localization = text("localization/english/sb_great_trek_l_english.yml")

        self.assertRegex(
            journal,
            r"STAGE 1:[\s\S]*?country_definition\s*=\s*cd:NAL"
            r"[\s\S]*?id\s*=\s*sb_great_trek\.032[\s\S]*?STAGE 2:",
        )
        for token in (
            "title = sb_great_trek.032.t",
            "desc = sb_great_trek.032.d",
            "flavor = sb_great_trek.032.f",
            "name = sb_great_trek.032.a",
            "sb_great_trek_stage_item_boer_slice_reward = yes",
        ):
            self.assertIn(token, event)
        for suffix in ("t", "d", "f", "a"):
            self.assertIn(f"sb_great_trek.032.{suffix}:0", localization)
        self.assertNotIn("sb_great_trek.033.", localization)

    def test_caledon_raid_only_blocks_shared_conflicts_and_truces(self):
        target = object_block(
            "common/scripted_triggers/sb_bst_triggers.txt",
            "sb_bst_oranje_frontier_actor_can_be_raided",
        )
        trigger = object_block(
            "common/scripted_triggers/sb_bst_triggers.txt", "sb_bst_frontier_raid_valid"
        )
        effect = object_block(
            "common/scripted_effects/sb_bst_effects.txt", "sb_bst_execute_oranje_raid"
        )
        event = object_block("events/sb_bst_frontier_events.txt", "sb_bst_frontier.010")
        for block in (target, trigger, effect, event):
            self.assertNotIn("is_at_war = no", block)
            self.assertNotIn("is_active_in_diplomatic_play = no", block)
        self.assertIn("NOT = { has_truce_with = c:BST }", target)
        self.assertIn("NOT = { has_war_with = c:BST }", target)
        self.assertIn("NOT = { is_diplomatic_play_participant_with = c:BST }", target)
        self.assertNotIn("= root", target)
        self.assertIn("country_definition = cd:BST", trigger)
        self.assertIn("sb_bst_oranje_frontier_actor_can_be_raided = yes", trigger)
        self.assertIn("sb_bst_frontier_raid_valid = yes", effect)
        self.assertIn("sb_bst_oranje_frontier_actor_can_be_raided = yes", effect)
        self.assertIn("sb_bst_oranje_frontier_actor_can_be_raided = yes", event)
        self.assertRegex(
            effect,
            r"sb_bst_execute_oranje_raid\s*=\s*\{\s*if\s*=\s*\{\s*limit\s*=\s*\{\s*sb_bst_frontier_raid_valid\s*=\s*yes",
        )

    def test_caledon_frontier_resolves_when_opposing_land_is_gone(self):
        journal = object_block(
            "common/journal_entries/1-07_sb_bst_frontier.txt",
            "je_sb_bst_ora_frontier",
        )
        complete = outcome_field(journal, "complete", "trigger")
        on_complete = outcome_field(journal, "complete", "effect")
        fail = outcome_field(journal, "fail", "trigger")
        on_fail = outcome_field(journal, "fail", "effect")
        triggers = text("common/scripted_triggers/sb_bst_triggers.txt")
        events = text("events/sb_bst_frontier_events.txt")
        oranje_result = object_block_from_source(events, "sb_bst_frontier.300")
        basotho_result = object_block_from_source(events, "sb_bst_frontier.310")

        self.assertIn("sb_bst_any_oranje_frontier_land_holder_exists = yes", complete)
        self.assertIn("c:BST ?=", complete)
        self.assertIn("sb_bst_holds_frontier_land = yes", complete)
        self.assertNotIn("owns_entire_state_region", complete)
        self.assertIn("sb_bst_oranje_frontier_land_holder = yes", on_complete)
        self.assertNotIn("owns_entire_state_region", on_complete)
        self.assertIn(
            "trigger_event = { id = sb_bst_frontier.300 days = 1 popup = yes }",
            on_complete,
        )
        self.assertLess(
            on_complete.index("set_variable = sb_ora_annexed_bst_var"),
            on_complete.index("trigger_event = { id = sb_bst_frontier.300"),
        )

        self.assertIn("sb_bst_holds_frontier_land = yes", fail)
        self.assertIn(
            "NOT = { sb_bst_any_oranje_frontier_land_holder_exists = yes }", fail
        )
        self.assertIn("trigger_event = { id = sb_bst_frontier.310", on_fail)
        self.assertIn("sb_bst_oranje_frontier_land_holder = {", triggers)
        self.assertIn("state_region = s:STATE_VRYSTAAT", triggers)
        self.assertIn("state_region = s:STATE_DRAKENSBERG", triggers)
        oranje_trigger = object_block_from_source(oranje_result, "trigger")
        self.assertNotIn("sb_bst_oranje_frontier_land_holder", oranje_trigger)
        self.assertIn("has_variable = sb_ora_annexed_bst_var", oranje_trigger)
        self.assertNotIn("owns_entire_state_region", basotho_result)

    def test_caledon_victory_only_modernises_the_current_living_moshoeshoe(self):
        from tests.test_zulu_court_politics import CourtRuntime
        from tests.test_zulu_frontier_followup import block, field

        event = block("events/sb_bst_frontier_events.txt", "sb_bst_frontier.310")
        option = field(event, "option")
        self.assertEqual("sb_bst_frontier.310.a", field(option, "name"))
        effects = [n for n in option if n[0] not in ("name", "default_option")]
        limit = field(field(effects, "if"), "limit")
        self.assertIn(("ruler", "?=", field(limit, "ruler")), limit)
        rt = CourtRuntime([])
        bst = rt.scopes["root"] = {"id": "BST"}
        modern = "ideology_modernizer_leader"
        for template, alive, ideology, changes in (
            (None, False, None, False),
            ("BST_Moshoeshoe", False, "ideology_moderate", False),
            ("successor", True, "ideology_moderate", False),
            ("BST_Moshoeshoe", True, modern, False),
            ("BST_Moshoeshoe", True, "ideology_moderate", True),
        ):
            ruler = bst["ruler"] = dict(template=template, alive=alive, ideology=ideology) if template else None
            self.assertEqual(changes, bool(list(rt.branches(effects, bst))), (template, alive, ideology))
            rt.effect(effects, bst)
            if ruler:
                self.assertEqual(modern if changes else ideology, ruler["ideology"])

    def test_drakensberg_settlement_invalidates_without_a_foothold(self):
        journal = object_block(
            "common/journal_entries/1-07_sb_bst_frontier.txt",
            "je_sb_settle_drakensberg",
        )
        possible = object_block_from_source(journal, "possible")
        invalid = outcome_field(journal, "invalid", "trigger")
        monthly = text("common/on_actions/sb_bst_on_actions.txt")

        self.assertIn("sb_bst_holds_drakensberg = yes", possible)
        self.assertIn("NOT = { sb_bst_holds_drakensberg = yes }", invalid)
        self.assertRegex(
            monthly,
            r"has_variable = sb_ora_annexed_bst_var\s+"
            r"sb_bst_holds_drakensberg = yes\s+"
            r"NOT = \{ has_journal_entry = je_sb_settle_drakensberg \}",
        )

    def test_ovambo_fragment_is_restored(self):
        pops = object_block(
            "common/history/pops/04_subsaharan_africa.txt", "s:STATE_SOUTH_ANGOLA"
        )
        states = object_block(
            "common/history/states/00_states.txt", "s:STATE_SOUTH_ANGOLA"
        )
        ovb = object_block_from_source(pops, "region_state:OVB")
        self.assertIn("culture = ovambo", ovb)
        self.assertIn("size = 28100", ovb)
        self.assertIn("add_homeland = cu:ovambo", states)

    def test_both_gaza_capitals_and_army_hq_are_in_southern_africa(self):
        from tests.test_not_grouping import definition, field
        from tests.test_zulu_institutions_laws import statements

        path = "common/strategic_regions/sb_african_strategic_regions.txt"
        southern = field(definition(path, "region_southern_africa", "REPLACE"), "states")
        eastern = field(definition(path, "region_east_africa", "REPLACE"), "states")
        for state, home, other in (
            ("STATE_LOURENCO_MARQUES", southern, eastern),
            ("STATE_ZAMBEZIA", southern, eastern),
            ("STATE_MOCAMBIQUE", eastern, southern),
        ):
            with self.subTest(state=state):
                entry = (state, "bare", state)
                self.assertEqual(1, home.count(entry))
                self.assertNotIn(entry, other)

        formations = text(
            "common/history/military_formations/07_military_formations_subsaharan_africa.txt"
        )
        for country, region in (("GZA", "region_southern_africa"), ("AGC", "region_east_africa")):
            block = object_block_from_source(formations, f"c:{country} ?")
            army = field(statements(block), "create_military_formation")
            self.assertEqual(f"sr:{region}", field(army, "hq_region"))

    def test_zoutpansberg_binds_only_the_exact_started_crackdown_play(self):
        path = "common/scripted_effects/sb_treaty_effects.txt"
        launch = object_block(path, "sb_open_trn_zpb_crackdown_play")
        configure = object_block(path, "sb_configure_started_trn_zpb_crackdown_play")
        terminal = object_block(path, "sb_zpb_crackdown_resolve_bound_terminal")
        succession = object_block(path, "sb_zpb_assume_transvaal_after_crackdown_victory")
        delivery = object_block(path, "sb_zpb_crackdown_prepare_held_delivery")
        preflight = object_block(
            "common/scripted_triggers/sb_boer_conventions_triggers.txt",
            "sb_trn_zpb_crackdown_preflight",
        )
        held = object_block("events/sb_boer_conventions_events.txt", "sb_boer_conventions.150")
        route_live = object_block(
            "common/scripted_triggers/sb_boer_conventions_triggers.txt",
            "sb_trn_zpb_crackdown_route_live_authority",
        )
        cleanup = object_block(path, "sb_zpb_crackdown_clear_route_runtime")
        receipt_cleanup = object_block(path, "sb_zpb_crackdown_clear_generation_receipt")
        on_actions = text("common/on_actions/sb_diplomatic_play_on_action_handlers.txt")

        self.assertIn("sb_trn_zpb_crackdown_popup_authority = yes", launch)
        self.assertIn("set_variable = sb_zpb_crackdown_launch_lease_var", launch)
        self.assertIn("sb_zpb_crackdown_frozen_target_state_var", launch)
        self.assertIn("sb_zpb_crackdown_frozen_contested_state_var", launch)
        self.assertLess(
            launch.index("sb_zpb_crackdown_frozen_contested_state_var"),
            launch.index("sb_zpb_crackdown_frozen_target_state_var"),
        )
        self.assertNotIn("random_diplomatic_play", launch)
        self.assertNotIn("sb_zpb_crackdown_break_compacts = yes", launch)
        self.assertIn("sb_zpb_crackdown_launch_lease_var", preflight)
        self.assertIn("is_active_in_diplomatic_play = no", preflight)
        self.assertIn("any_scope_state = { always = yes }", preflight)
        self.assertIn("NOT = { has_truce_with = c:ZPB }", preflight)
        self.assertIn("aggressive_diplomatic_plays_permitted = yes", route_live)
        self.assertIn("any_scope_state = { always = yes }", route_live)

        self.assertIn("create_container", delivery)
        self.assertIn("sb_zpb_crackdown_generation_state", delivery)
        self.assertIn("sb_zpb_crackdown_dispatch_lease_var days = 30", delivery)
        self.assertIn("sb_zpb_crackdown_popup_authority_var months = 4", delivery)
        self.assertIn("sb_zpb_crackdown_prepare_held_delivery = yes", held)
        self.assertIn("sb_zpb_crackdown_handle_invalid_held_delivery = yes", held)
        self.assertIn("sb_trn_zpb_crackdown_popup_authority = yes", held)
        invalid_held = object_block(path, "sb_zpb_crackdown_handle_invalid_held_delivery")
        self.assertIn("sb_zpb_crackdown_clear_generation_receipt = yes", invalid_held)

        self.assertIn("is_diplomatic_play_type = dp_sb_trn_zpb_crackdown_locked", configure)
        self.assertIn("has_variable = sb_zpb_crackdown_receipt_launch_lease_var", configure)
        self.assertIn("set_variable = { name = sb_zpb_crackdown_play_scope value = root }", configure)
        self.assertIn("set_variable = { name = sb_zpb_crackdown_contested_state_scope", configure)
        self.assertIn("sb_zpb_crackdown_break_compacts = yes", configure)
        goal_loop = configure[configure.index("# Do not rescan live TRN territory") :]
        self.assertIn("limit = { has_variable = sb_zpb_crackdown_frozen_target_state_var }", goal_loop)
        self.assertNotIn("sb_zpb_crackdown_frozen_contested_state_var", goal_loop)
        self.assertIn("sb_zpb_crackdown_frozen_contested_state_var", configure[: configure.index("# Do not rescan live TRN territory")])
        self.assertIn("holder = c:ZPB", configure)
        self.assertIn("type = conquer_state", configure)
        self.assertIn("target_state = prev", configure)

        self.assertIn("var:sb_zpb_crackdown_play_scope = root", terminal)
        self.assertIn(
            "sb_zpb_crackdown_frozen_contested_state_var owner = scope:sb_zpb_crackdown_terminal_target",
            terminal,
        )
        self.assertNotIn("sb_zpb_crackdown_frozen_target_state_var owner", terminal)
        self.assertIn("sb_zpb_assume_transvaal_after_crackdown_victory = yes", terminal)
        self.assertIn("initiator = {", terminal)
        self.assertIn("target = {", terminal)
        self.assertNotIn("scope:initiator", terminal)
        self.assertNotIn("scope:target", terminal)
        self.assertNotIn("is_direct_subject_of", terminal)
        self.assertIn("NOT = { var:sb_zpb_crackdown_trn_scope ?= { is_country_alive = yes } }", succession)
        self.assertIn("sb_zpb_crackdown_frozen_contested_state_var owner = c:ZPB", succession)
        self.assertNotIn("sb_zpb_crackdown_frozen_target_state_var owner = root", succession)
        for marker in (
            "sb_zpb_crackdown_active_var",
            "sb_zpb_crackdown_appealed_var",
            "sb_zpb_crackdown_backed_zpb_var",
            "sb_zpb_crackdown_backer_resolved_var",
            "sb_zpb_crackdown_play_scope",
            "sb_zpb_crackdown_target_scope",
            "sb_zpb_crackdown_trn_scope",
            "sb_zpb_crackdown_contested_state_scope",
            "sb_zpb_crackdown_generation_scope",
            "sb_zpb_crackdown_launch_lease_var",
            "sb_zpb_crackdown_launch_ack_var",
            "sb_zpb_crackdown_delivery_pending_var",
            "sb_zpb_crackdown_total_conquest_route_var",
            "sb_zpb_player_trn_civil_war_support_var",
        ):
            self.assertIn(marker, cleanup)
        self.assertIn("sb_zpb_crackdown_clear_generation_receipt = yes", cleanup)
        self.assertIn("every_country = {", cleanup)
        for fixed_actor in ("c:TRN ?=", "c:ZPB ?=", "c:ORA ?=", "c:LYD ?=", "c:NAL ?="):
            self.assertNotIn(fixed_actor, cleanup)
        self.assertIn("sb_zpb_crackdown_generation_scope", receipt_cleanup)
        self.assertIn("every_country = {", receipt_cleanup)
        self.assertIn("every_scope_state = {", receipt_cleanup)
        self.assertNotIn("c:TRN ?= {\n\t\tevery_scope_state", receipt_cleanup)
        self.assertNotIn("c:ZPB ?= {\n\t\tevery_scope_state", receipt_cleanup)
        self.assertIn("activate_law = law_type:law_discrete_inboekstelsel", succession)
        self.assertIn("sb_add_expanded_inboekstelsel_amendment = yes", succession)
        self.assertIn("change_tag = TRN", succession)
        self.assertEqual(on_actions.count("sb_zpb_crackdown_resolve_bound_terminal = yes"), 2)

    def test_walvis_bay_has_prime_weight_and_namaqualand_trial_cap(self):
        namaqualand = object_block(
            "map_data/state_regions/04_subsaharan_africa.txt",
            "STATE_NAMAQUALAND",
        )
        prime_land = re.search(r"prime_land\s*=\s*\{([^}]*)\}", namaqualand)
        self.assertIsNotNone(prime_land)
        self.assertIn('"x8031D0"', prime_land.group(1))
        self.assertIn("arable_land = 5", namaqualand)

    def test_maseko_starts_with_ngoni_not_shangaan_population(self):
        zambezia = object_block(
            "common/history/pops/04_subsaharan_africa.txt",
            "s:STATE_ZAMBEZIA",
        )
        maseko = object_block_from_source(zambezia, "region_state:MSK")
        self.assertIn("culture = ngoni", maseko)
        self.assertNotIn("culture = nguni", maseko)
        self.assertIn("culture = chewa", maseko)
        self.assertNotIn("culture = shangaan", maseko)

    def test_maseko_and_jere_have_a_distinct_ngoni_culture(self):
        ngoni = object_block(
            "common/cultures/sb_southern_african_cultures.txt", "ngoni"
        )
        for token in (
            "heritage = heritage_southern_bantu",
            "language = language_nguni",
            "Mputa",
            "Zwangendaba",
            "Maseko",
            "Jere",
        ):
            self.assertIn(token, ngoni)

        cultures_loc = text("localization/english/sb_cultures_l_english.yml")
        self.assertIn('ngoni:0 "Ngoni"', cultures_loc)
        self.assertIn('sotho_tswana:0 "Sotho-Tswana"', cultures_loc)
        self.assertNotIn("nguni:0", cultures_loc)
        self.assertFalse(
            (ROOT / "localization/english/replace/sb_culture_overrides_l_english.yml").exists()
        )

        states = text("common/history/states/00_states.txt")
        zambezia = object_block_from_source(states, "s:STATE_ZAMBEZIA")
        self.assertNotIn("add_homeland = cu:ngoni", zambezia)
        self.assertNotIn("add_homeland = cu:nguni", zambezia)

    def test_commandant_general_law_uses_opt_in_interest_group_commands(self):
        law = object_block(
            "common/laws/00_sb_governance_principles.txt",
            "law_sb_commandant_general_republic",
        )
        interaction = object_block(
            "common/character_interactions/sb_commandant_general_interactions.txt",
            "sb_grant_command_to_interest_group_leader",
        )
        effects = text("common/scripted_effects/sb_boer_commandant_effects.txt")
        on_actions = text("common/on_actions/sb_boer_commandant_on_actions.txt")

        self.assertNotIn("sb_ensure_commandant_general_interest_group_commands", law)
        self.assertNotIn("sb_ensure_commandant_general_interest_group_commands", effects)
        self.assertNotIn("on_new_interest_group_leader", on_actions)
        self.assertIn("is_interest_group_leader = yes", interaction)
        self.assertIn("has_law = law_type:law_sb_commandant_general_republic", interaction)
        self.assertIn("add_character_role = general", interaction)
        self.assertIn("value = 0", interaction)


def object_block_from_source(source: str, name: str) -> str:
    match = re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{", source, re.MULTILINE)
    if match is None:
        raise AssertionError(f"missing {name} block")
    return validate.extract_braced(source, match.start())


if __name__ == "__main__":
    unittest.main()
