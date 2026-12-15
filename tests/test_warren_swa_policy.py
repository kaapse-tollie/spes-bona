"""Source-level checks for the Warren handoffs and the coastal administration."""

import re
import unittest

from tests.test_1_14_story_war_routes import nested_blocks, text
from tests.test_klip_river_colonial_delivery import expression
from tools.validate import extract_braced


CORRIDOR_EVENTS = "events/sb_bechuanaland_corridor_events.txt"
CORRIDOR_TRIGGERS = "common/scripted_triggers/sb_bechuanaland_corridor_triggers.txt"
CORRIDOR_EFFECTS = "common/scripted_effects/sb_bechuanaland_corridor_effects.txt"
WARREN = "common/scripted_effects/sb_warren_negotiation_effects.txt"
KIMBERLEY = "common/scripted_effects/sb_warren_kimberley_effects.txt"
NAMIBIA_TRIGGERS = "common/scripted_triggers/sb_namibia_triggers.txt"
NAMIBIA_POLICIES = "common/scripted_effects/sb_namibia_policy_effects.txt"
NAMIBIA_EVENTS = "events/sb_namibia_events.txt"


def object_block(path, name):
    source = text(path)
    declaration = re.search(r"^" + re.escape(name) + r" = \{", source, re.MULTILINE)
    if declaration is None:
        raise AssertionError(f"{name} is not defined in {path}")
    return extract_braced(source, declaration.start())


class WarrenNegotiationTests(unittest.TestCase):
    def test_only_final_boer_resistance_can_launch_each_offer(self):
        start = object_block(WARREN, "sb_bechuanaland_start_warren_negotiation")
        self.assertIn("sb_bechuanaland_corridor.011", start)
        self.assertIn("sb_bechuanaland_consult_warren_sponsor = yes", start)
        consult = object_block(WARREN, "sb_bechuanaland_consult_warren_sponsor")
        self.assertIn("var:sb_warren_sponsor_scope", consult)
        self.assertIn("sb_bechuanaland_corridor.012", consult)
        answer = object_block(WARREN, "sb_bechuanaland_send_warren_answer")
        self.assertEqual(answer.count("trigger_event"), 1)
        self.assertIn("var:sb_bechuanaland_warren_defender_scope", answer)
        self.assertIn("sb_bechuanaland_corridor.013", answer)

        sponsor = object_block(CORRIDOR_EVENTS, "sb_bechuanaland_corridor.012")
        self.assertIn("default_option = yes", nested_blocks(sponsor, "option")[2])
        for offer, choice in zip((1, 2, 0), nested_blocks(sponsor, "option"), strict=True):
            with self.subTest(offer=offer):
                self.assertIn(f"OFFER = {offer}", choice)
                self.assertNotIn("launch_", choice)
                self.assertNotIn("change_infamy", choice)
        opening = object_block(CORRIDOR_EVENTS, "sb_bechuanaland_corridor.011")
        opening_options = nested_blocks(opening, "option")
        self.assertEqual(1, len(opening_options))
        self.assertIn("default_option = yes", opening_options[0])
        self.assertIn("sb_bechuanaland_consult_warren_sponsor = yes", opening_options[0])
        self.assertNotIn("sb_bechuanaland_accept_warren_terms", opening_options[0])

        scene = object_block(CORRIDOR_EVENTS, "sb_bechuanaland_corridor.013")
        default = nested_blocks(scene, "option")[0]
        self.assertIn("default_option = yes", default)
        self.assertIn("sb_bechuanaland_accept_warren_terms = yes", default)
        self.assertIn("sb_warren_boer_yield_weight", default)
        self.assertNotIn("launch_", default)
        resistance = nested_blocks(scene, "option")[1]
        self.assertIn("sb_bechuanaland_warren_answer_is_current = yes", resistance)
        self.assertIn("sb_bechuanaland_stand_firm_over_warren = yes", resistance)
        self.assertIn("sb_warren_boer_stand_firm_weight", resistance)

    def test_warren_ai_values_use_normalized_gp_balance_and_regional_proxy_matrix(self):
        values = text("common/script_values/sb_warren_values.txt")
        self.assertIn("sb_warren_british_regional_army_pp = {", values)
        self.assertIn("c:CAP.army_power_projection", values)
        self.assertIn("c:NAL.army_power_projection", values)
        self.assertIn("multiply = 0.65", values)
        self.assertIn("multiply = 0.35", values)
        self.assertIn("add = -50", values)
        self.assertIn("min = 2", values)
        self.assertIn("max = 98", values)
        self.assertIn("is_player = yes", values)
        self.assertIn("subtract = sb_warren_boer_stand_firm_weight", values)

    def test_british_allied_sponsor_greys_out_war_options_in_caprivi_and_warren(self):
        for event_id in ("sb_bechuanaland_corridor.012", "sb_bechuanaland_corridor.031"):
            options = nested_blocks(object_block(CORRIDOR_EVENTS, event_id), "option")
            for idx in (0, 1):
                with self.subTest(event=event_id, option=idx):
                    self.assertIn("sb_bechuanaland_has_no_british_security_treaty = yes", options[idx])
                    self.assertIn("show_as_unavailable = { always = yes }", options[idx])
            self.assertNotIn("show_as_unavailable", options[2])
        sponsor = object_block(CORRIDOR_TRIGGERS, "sb_bechuanaland_swa_active_sponsor")
        self.assertNotIn("sb_bechuanaland_has_no_british_security_treaty", sponsor)
        answer_guard = object_block(CORRIDOR_TRIGGERS, "sb_bechuanaland_warren_answer_is_current")
        self.assertIn("sb_bechuanaland_warren_sponsor_can_intervene = yes", answer_guard)
        crisis_core = object_block(CORRIDOR_TRIGGERS, "sb_bechuanaland_crisis_core_is_valid")
        self.assertIn("sb_bechuanaland_has_no_british_security_treaty = yes", crisis_core)

    def test_swa_transfer_to_gbr_enters_boers_vs_britain_mode_and_hides_bar(self):
        mode = object_block(CORRIDOR_EFFECTS, "sb_bechuanaland_enter_boers_vs_britain_mode")
        self.assertIn("set_variable = sb_bechuanaland_boers_vs_britain_mode_var", mode)
        self.assertIn("name = sb_bechuanaland_influence_score_var value = 40", mode)
        self.assertIn("remove_involved_country = c:SWA", mode)
        self.assertIn("remove_involved_country = scope:sb_bechuanaland_removed_swa_overlord", mode)
        proj = object_block(CORRIDOR_EFFECTS, "sb_bechuanaland_project_corridor_journal")
        self.assertIn("set_variable = sb_bechuanaland_hide_influence_bar_var", proj)
        involved = object_block(CORRIDOR_TRIGGERS, "sb_bechuanaland_is_involved_actor")
        self.assertIn("NOT = { is_subject_of = c:GBR }", involved)
        self.assertIn("NOT = { sb_bechuanaland_in_boers_vs_britain_mode = yes }", involved)
        resolve = object_block(CORRIDOR_EFFECTS, "sb_bechuanaland_resolve_crisis_war_at_end")
        self.assertIn("sb_bechuanaland_enter_boers_vs_britain_mode = yes", resolve)
        self.assertIn("sb_bechuanaland_clear_kimberley_play_state = yes", resolve)
        self.assertIn("NOT = { has_variable = sb_bechuanaland_british_corridor_evidence_var }", resolve)
        backdown = object_block(CORRIDOR_EFFECTS, "sb_bechuanaland_handle_crisis_backdown")
        self.assertIn("sb_bechuanaland_resolve_crisis_war_at_end = yes", backdown)
        widget = text("gui/sb_bechuanaland_corridor_progress_bars.gui")
        self.assertIn("sb_bechuanaland_hide_influence_bar_var", widget)
        outliner = text("gui/zzz_sb_international_situation_outliner.gui")
        self.assertIn("sb_bechuanaland_hide_influence_bar_var", outliner)
        custom_loc = text("common/customizable_localization/sb_bechuanaland_corridor_custom_loc.txt")
        for key in (
            "sb_bechuanaland_corridor_reason_loc",
            "sb_bechuanaland_boer_outcome_header_loc",
            "sb_bechuanaland_boer_outcome_effects_header_loc",
        ):
            self.assertIn(key, custom_loc)

    def test_replacing_a_lapsed_pledge_invalidates_the_previous_popup(self):
        dispatch = object_block(WARREN, "sb_bechuanaland_open_warren_decision")
        guard = object_block(CORRIDOR_TRIGGERS, "sb_bechuanaland_warren_event_is_current")
        repair = object_block(WARREN, "sb_bechuanaland_repair_warren_negotiation")
        self.assertIn("change_variable = { name = sb_warren_sequence_var add = 1 }", dispatch)
        self.assertIn("var:sb_warren_sequence_var = scope:sb_warren_event_sequence", guard)
        self.assertIn("sb_bechuanaland_send_warren_answer = { OFFER = 0 }", repair)
        self.assertIn("sb_bechuanaland_cancel_warren_negotiation = yes", repair)

    def test_only_direct_plays_allow_both_leaders_to_add_demands(self):
        plays = "common/diplomatic_plays/sb_diplomatic_plays.txt"
        prefix = "dp_sb_bechuanaland_"
        direct = {"direct_intervention_locked", "warren_direct_intervention", "warren_kimberley_direct"}
        locked = {"proxy_intervention_locked", "proxy_namaqualand_locked", "warren_intervention_locked",
                  "warren_kimberley_locked", "cap_sgo_return"}
        for route in direct | locked:
            play = dict(expression(object_block(plays, prefix + route)))
            for leader in ("initiator", "target"):
                self.assertEqual("yes" if route in direct else "no", play[leader + "_can_add_war_goals"])
        for route in ("direct", "proxy"):
            launcher = object_block(CORRIDOR_EFFECTS, f"sb_bechuanaland_launch_warren_{route}_crisis")
            target = "warren_direct_intervention" if route == "direct" else "warren_intervention_locked"
            creation, = nested_blocks(launcher, "create_diplomatic_play")
            self.assertEqual(prefix + target, dict(expression(creation))["type"])
            self.assertIn("c:GBR = {", launcher)
        kimberley = object_block(KIMBERLEY, "sb_bechuanaland_launch_kimberley_warren")
        branches = dict((key, body) for key, body in dict(expression(kimberley))["c:GBR"]
                        if key in ("if", "else") and "create_diplomatic_play" in dict(body))
        self.assertIn("sb_bechuanaland_crisis_direct_route_var", str(dict(branches["if"])["limit"]))
        for key, route in (("if", "direct"), ("else", "locked")):
            goal = dict(dict(branches[key])["create_diplomatic_play"])
            self.assertEqual(prefix + "warren_kimberley_" + route, goal["type"])
            self.assertEqual("scope:sb_warren_kimberley_target", goal["target_country"])
        for handler in ("add_warren_primary_goals", "track_kimberley_warren_enforcement", "reconcile_kimberley_warren"):
            self.assertIn("sb_bechuanaland_is_kimberley_warren_play = yes",
                          object_block(KIMBERLEY, "sb_bechuanaland_" + handler))

    def test_warren_direct_retains_territorial_demands_and_adds_primary_cape_transfer(self):
        config = object_block(CORRIDOR_EFFECTS, "sb_bechuanaland_configure_warren_direct_crisis_play")
        self.assertIn("sb_bechuanaland_add_warren_primary_goals = yes", config)
        self.assertIn("can_transfer_subject = c:CAP", config)
        self.assertIn("is_direct_subject_of = c:GBR", config)
        goals = [dict(expression(block)) for block in nested_blocks(config, "add_war_goal")]
        transfers = {g["target_country"]: g for g in goals if g["type"] == "transfer_subject"}
        self.assertEqual("scope:sb_bechuanaland_warren_direct_supporter", transfers["c:CAP"]["holder"])
        self.assertEqual("yes", transfers["c:CAP"]["primary_demand"])
        self.assertEqual("no", transfers["c:SWA"].get("primary_demand", "no"))
        self.assertIn("sb_bechuanaland_configure_warren_direct_crisis_play = yes",
                      object_block(KIMBERLEY, "sb_bechuanaland_configure_kimberley_warren"))

    def test_kimberley_uses_the_same_actual_states_for_peace_and_war(self):
        play = object_block("common/diplomatic_plays/sb_diplomatic_plays.txt",
                            "dp_sb_bechuanaland_warren_kimberley_locked")
        self.assertIn("sb_bechuanaland_warren_demand_is_current = yes", play)
        self.assertNotIn("c:SGO", play)
        self.assertNotIn("region_state:CAP", play)
        peace = object_block(WARREN, "sb_bechuanaland_accept_warren_terms")
        primary = object_block(KIMBERLEY, "sb_bechuanaland_add_warren_primary_goals")
        for state in ("bechuanaland", "griqualand"):
            self.assertIn(f"var:sb_warren_{state}_state = {{ set_state_owner = c:CAP }}", peace)
            self.assertIn("DEMAND = " + state, primary)
        goal = object_block(KIMBERLEY, "sb_bechuanaland_add_kimberley_region_demands")
        self.assertIn("var:sb_warren_$DEMAND$_owner", goal)
        self.assertIn("holder = c:CAP", goal)
        self.assertIn("primary_demand = yes", goal)
        revoke = object_block(KIMBERLEY, "sb_bechuanaland_add_kimberley_revoke_claim")
        self.assertIn("has_claim = s:$REGION$", revoke)
        self.assertIn("type = revoke_claim", revoke)
        self.assertIn("primary_demand = yes", revoke)
        for route in ("direct", "proxy", "total"):
            config = object_block(CORRIDOR_EFFECTS, "sb_bechuanaland_configure_" +
                                  (f"warren_{route}_crisis_play" if route != "total" else "total_crisis_play"))
            self.assertIn("sb_bechuanaland_add_warren_primary_goals = yes", config)
            self.assertIn("sb_bechuanaland_add_british_boer_subjugation_goals = yes", config)

    def test_only_final_enforcement_on_bound_play_can_stamp_results(self):
        callbacks = "common/on_actions/sb_diplomatic_play_on_action_handlers.txt"
        target = "sb_bechuanaland_track_kimberley_warren_enforcement = yes"
        self.assertIn(target, object_block(callbacks, "sb_on_spes_bona_wargoal_enforced"))
        self.assertNotIn(target, object_block(callbacks, "sb_on_spes_bona_wargoal_enforced_by_timer"))
        tracker = object_block(KIMBERLEY, "sb_bechuanaland_track_kimberley_warren_enforcement")
        self.assertIn("var:sb_bechuanaland_crisis_play_scope ?= scope:diplomatic_play", tracker)
        terminal = object_block(KIMBERLEY, "sb_bechuanaland_reconcile_kimberley_warren")
        territorial = nested_blocks(terminal, "limit")[2]
        self.assertIn("DEMAND = bechuanaland", territorial)
        self.assertIn("DEMAND = griqualand", territorial)
        self.assertNotIn("OR = {", territorial)


class SouthWestAfricaPolicyTests(unittest.TestCase):
    def test_maturity_reads_the_actual_fragments_on_the_map(self):
        nodes = expression(object_block(NAMIBIA_TRIGGERS, "sb_nam_controls_administration_territory"))

        def complete(hereroland, namaqualand):
            def evaluate(items, fragment=None):
                for key, value in items:
                    if key in ("OR", "NOT", "NOR"):
                        passes = any(evaluate([item], fragment) for item in value)
                        if key != "OR":
                            passes = not passes
                    elif key == "owns_entire_state_region":
                        owned = hereroland if value == "STATE_HEREROLAND" else namaqualand
                        passes = all(holder == "SWA" for holder, _ in owned)
                    elif key == "AND" or key == "s:STATE_NAMAQUALAND":
                        passes = evaluate(value, fragment)
                    elif key == "p:x8031D0.state":
                        passes = evaluate(value, namaqualand[0])
                    elif key == "any_scope_state":
                        passes = any(evaluate(value, part) for part in namaqualand)
                    elif key == "owner":
                        passes = fragment[0] == value.removeprefix("c:").replace("$ADMINISTRATOR$", "SWA")
                    elif key == "num_provinces":
                        passes = fragment[1] == int(value)
                    elif key == "this":
                        passes = fragment is namaqualand[0] and value == "p:x8031D0.state"
                    else:
                        raise AssertionError(key)
                    if not passes:
                        return False
                return True

            return evaluate(nodes)

        cases = (
            ([("SWA", 44)], [("SWA", 22)], True),
            ([("SWA", 44)], [("CAP", 1), ("SWA", 21)], True),
            ([("SWA", 44)], [("CAP", 2), ("SWA", 20)], False),
            ([("SWA", 44)], [("CAP", 1), ("SWA", 20), ("RHB", 1)], False),
            ([("SWA", 43), ("ORL", 1)], [("CAP", 1), ("SWA", 21)], False),
            ([("SWA", 44)], [("PRT", 1), ("SWA", 21)], False),
        )
        for hereroland, namaqualand, expected in cases:
            with self.subTest(hereroland=hereroland, namaqualand=namaqualand):
                self.assertEqual(complete(hereroland, namaqualand), expected)

    def test_foundation_performs_policy_laws_after_land_transfer(self):
        attempt = object_block(NAMIBIA_POLICIES, "sb_nam_try_found_policy_colony")
        self.assertIn("sb_nam_controls_both_consolidation_ports = yes", attempt)
        self.assertIn("sb_nam_can_found_policy_colony = yes", attempt)
        foundation = object_block(NAMIBIA_POLICIES, "sb_nam_finish_policy_colony")
        self.assertLess(foundation.index("set_state_owner = c:SWA"),
                        foundation.index("sb_nam_apply_selected_policy_laws = yes"))
        self.assertIn("sb_nam_apply_administrative_capacity = yes", foundation)
        laws = object_block(NAMIBIA_POLICIES, "sb_nam_apply_selected_policy_laws")
        self.assertIn("var:sb_nam_selected_policy_var = 1 has_technology_researched = medical_degrees", laws)
        self.assertIn("law_type:law_charitable_health_system", laws)
        self.assertIn("law_type:law_slavery_banned", laws)
        capacity = object_block("common/static_modifiers/sb_namibia_modifiers.txt",
                                "sb_nam_administrative_capacity")
        self.assertIn("country_bureaucracy_mult = 0.20", capacity)

    def test_charges_and_slot_follow_different_receipts(self):
        establish = object_block(NAMIBIA_POLICIES, "sb_nam_establish_swa_company")
        monthly = object_block(NAMIBIA_POLICIES, "sb_nam_maintain_swa_company")
        self.assertLess(establish.index("add_owned_country = c:SWA"),
                        establish.index("sb_nam_company_payments_left_var value = 120"))
        branches = nested_blocks(monthly, "if")
        payments, slot = branches[0], branches[-1]
        self.assertIn("add_treasury = -2000", payments)
        self.assertIn("sb_nam_company_payments_left_var subtract = 1", payments)
        self.assertNotIn("sb_nam_company_is_linked", payments)
        self.assertIn("NOT = { sb_nam_company_is_linked = yes }", slot)

    def test_extermination_uses_one_live_gate_and_a_durable_choice(self):
        gate = object_block(NAMIBIA_TRIGGERS, "sb_nam_extermination_orders_available")
        self.assertIn("var:sb_nam_selected_policy_var = 3 var:sb_nam_selected_policy_var = 4", gate)
        self.assertIn("political_movement_radicalism >= 0.75", gate)
        self.assertIn("sb_nam_controls_administration_territory", gate)
        self.assertNotIn("expiry", gate)
        self.assertNotIn("corridor", gate)
        dispatch = object_block(NAMIBIA_POLICIES, "sb_nam_offer_extermination_orders")
        self.assertLess(dispatch.index("set_variable"), dispatch.index("trigger_event"))
        event = object_block(NAMIBIA_EVENTS, "sb_nam.201")
        for choice in nested_blocks(event, "option"):
            self.assertIn("sb_nam_extermination_orders_available = yes", choice)
            self.assertIn("set_variable = sb_nam_extermination_fired_var", choice)
