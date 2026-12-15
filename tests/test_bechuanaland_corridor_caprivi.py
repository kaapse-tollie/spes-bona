"""Offline checks for Caprivi loss routing, expired reservations and sponsor AI."""

import re
import unittest

from tests.test_1_14_story_war_routes import nested_blocks, object_block, text
from tests.test_bechuanaland_invalidation_and_power_bloc import (
    BUTTONS_PATH, EFFECTS_PATH, EVENTS_PATH, KIMBERLEY_PATH, ON_ACTIONS_PATH, TRIGGERS_PATH,
    TriggerEvaluator, base_world,
)
from tests.test_klip_river_colonial_delivery import expression


SB = "sb_bechuanaland_"
CC = "container:" + SB + "corridor_state"
KO = SB + "swa_overlord_knocked_out_var"
WARREN = "common/scripted_effects/sb_warren_negotiation_effects.txt"


def effect(name):
    return object_block(EFFECTS_PATH, SB + name)


class Play(TriggerEvaluator):
    def _eval_item(self, key, value, world, scope, prev_scope=None):
        if key == "is_diplomatic_play_type":
            return scope == value
        if key in ("initiator", "target") and value == "scope:actor":
            return self.actor == getattr(self, key)
        if key == "s:STATE_NAMAQUALAND.region_state:CAP":
            cape = world.countries["CAP"]
            size = cape.owned_states.get("STATE_NAMAQUALAND", 0)
            return size > 0 and self._eval_list(value, world, (cape, "STATE_NAMAQUALAND", size), scope)
        if key == "is_direct_subject_of" and value.startswith("var:"):
            return scope.overlord == self.cape_scopes[value.removeprefix("var:")]
        if key == "is_target_in_variable_list":
            assert dict(value)["target"].lower() == "prev"
            return prev_scope.tag in world.container_lists[dict(value)["name"]]
        if key == "var:" + SB + "crisis_play_scope":
            play = prev_scope if value == "root" else self.play
            return world.container_scopes.get(SB + "crisis_play_scope") == play
        if key == "scope:diplomatic_play":
            return self._eval_list(value, world, self.play, scope)
        if key in ("scope:target_country", "scope:actor"):
            actor = world.countries[self.actor]
            if isinstance(value, list):
                return self._eval_list(value, world, actor, scope)
            return actor.tag == value.removeprefix("c:") or actor.tag == world.container_scopes.get(value.removeprefix(CC + ".var:"))
        if key == "exists" and value.startswith("scope:"):
            return value == "scope:enforced_by_timer" and self.timer
        if key == "var:" + SB + "boer_transfer_recipient_scope":
            return self._eval_list([(CC + "." + key, value)], world, scope)
        if key in (SB + "kimberley_region_was_returned", SB + "kimberley_claim_was_revoked"):
            source = object_block(TRIGGERS_PATH, key)
            for parameter, token in value:
                source = source.replace(f"${parameter}$", token)
            return self._eval_list(expression(source), world, scope)
        if key == "has_variable_list":
            return bool(world.container_lists.get(value))
        if key == "is_player":
            return value == "no"
        if key == "sb_frontier_ai_scripting_enabled":
            return value == "yes"
        return super()._eval_item(key, value, world, scope, prev_scope)


class CorridorLossTests(unittest.TestCase):
    def test_proxy_defeat_closes_only_after_the_last_boer_contestant_disappears(self):
        ev = TriggerEvaluator()
        world = base_world()
        world.countries["LZO"].owned_states = world.countries["SGO"].owned_states
        world.countries["SGO"].alive = world.countries["ORA"].alive = False
        sponsor = world.countries[world.container_scopes[SB + "swa_overlord_scope"]]
        sponsor.variables.add(KO)
        gate = SB + "british_unopposed_collapse_met"
        self.assertFalse(ev.eval_trigger(gate, world))
        world.countries["TRN"].alive = False
        self.assertTrue(ev.eval_trigger(gate, world))
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, ev.eval_je_outcomes(world))
        for blocker in ("crisis_war_active_var", "unresolved_settlement_pending_var"):
            world.container_vars.add(SB + blocker)
            self.assertFalse(ev.eval_trigger(gate, world))
            world.container_vars.remove(SB + blocker)
        sponsor.variables.remove(KO)
        self.assertFalse(ev.eval_trigger(gate, world))

    def setUp(self):
        self.ev = Play()
        self.ev.timer = False

    def crisis(self, route, joined=True):
        world = base_world()
        self.ev.cape_scopes = {}
        self.ev.play = play = "dp_" + SB + route
        self.ev.actor = "GER" if route.startswith("direct") else "TRN"
        self.ev.initiator, self.ev.target = ("SWA", "CAP") if route.startswith("proxy") else ("GBR", "TRN")
        world.container_scopes[SB + "crisis_play_scope"] = play
        world.container_scopes[SB + "crisis_swa_overlord_scope"] = "GER"
        world.container_scopes["sb_warren_kimberley_defending_principal"] = "TRN"
        world.container_vars.add(SB + "crisis_war_active_var")
        world.container_lists[SB + "british_war_side"] = {"GBR", "CAP"}
        world.container_lists[SB + "boer_network"] = {"TRN", "SGO"}
        side = {"SWA"}
        if joined:
            side.update(("TRN", "SGO"))
        if "direct" in route:
            side.add("GER")
        world.container_lists[SB + "boer_swa_war_side"] = side
        return world

    def decisions(self, world, nodes, scope=None):
        """Follow actual branches, container receipts and the shared settlement calls."""
        calls = []
        matched = False
        for key, value in nodes:
            if key in ("if", "else_if", "else"):
                if key == "if":
                    matched = False
                if not matched and self.ev._eval_list(dict(value).get("limit", []), world, scope):
                    matched = True
                    calls.extend(self.decisions(world, value, scope))
            elif key == CC:
                calls.extend(self.decisions(world, value, "CONTAINER"))
            elif key == "c:CAP":
                calls.extend(self.decisions(world, value, world.countries["CAP"]))
            elif key == "set_variable" and scope == world.countries["CAP"]:
                field = dict(value)
                self.assertEqual("1", field["days"])
                self.ev.cape_scopes[field["name"]] = world.container_scopes[field["value"].removeprefix(CC + ".var:")]
                scope.variables.add(field["name"])
            elif key == "remove_variable" and scope == world.countries["CAP"]:
                scope.variables.remove(value)
                self.ev.cape_scopes.pop(value)
            elif key == "remove_variable" and scope == "CONTAINER":
                world.container_vars.discard(value)
                world.container_scopes.pop(value, None)
                world.container_state_scopes.pop(value, None)
            elif key == "clear_variable_list":
                world.container_lists.pop(value, None)
            elif key == "set_variable" and isinstance(value, str):
                world.container_vars.add(value)
            elif key == "set_variable" and dict(value)["value"].startswith("c:CAP.var:"):
                field = dict(value)
                world.container_scopes[field["name"]] = self.ev.cape_scopes[field["value"].removeprefix("c:CAP.var:")]
            elif key.startswith(SB):
                name = key.removeprefix(SB)
                if name == "reconcile_kimberley_warren":
                    calls.extend(self.decisions(world, expression(object_block(KIMBERLEY_PATH, key)), scope))
                elif name in ("resolve_crisis_war_at_end", "reconcile_proxy_peace"):
                    calls.extend(self.decisions(world, expression(effect(name)), scope))
                else:
                    calls.append(name)
        return calls

    def settle(self, world, backdown=False):
        name = "handle_crisis_backdown" if backdown else "resolve_crisis_war_at_end"
        return self.decisions(world, expression(effect(name)), self.ev.play)

    def release(self, world, calls):
        if "continue_corridor" in calls:
            cleanup = self.decisions(world, expression(effect("continue_corridor")), self.ev.play)
            for name in ("clear_crisis_participant_markers", "clear_kimberley_play_state"):
                self.assertIn(name, cleanup)
                self.decisions(world, expression(effect(name)), self.ev.play)
        self.assertIn("clear_exact_goal_target_scopes", calls)
        self.decisions(world, expression(effect("clear_exact_goal_target_scopes")), self.ev.play)
        self.assertNotIn(SB + "crisis_play_scope", world.container_scopes)

    def test_only_matched_proxy_assent_records_the_correct_objective_once(self):
        record = expression(object_block("common/scripted_effects/sb_story_war_effects.txt",
                                         SB + "record_colonial_objective"))
        for route in ("proxy_intervention_locked", "warren_intervention_locked",
                      "warren_kimberley_locked", "direct_intervention_locked"):
            for holder, target in (("CAP", "SWA"), ("SWA", "CAP"), ("CAP", "TRN"), ("GBR", "SWA")):
                world = self.crisis(route)
                before = world.container_vars.copy()
                self.ev.actor = target
                for self.ev.timer in (True, False, False):
                    calls = self.decisions(world, record, world.countries[holder])
                    self.assertFalse(calls)
                    expected = set()
                    if not self.ev.timer and "direct" not in route and {holder, target} == {"CAP", "SWA"}:
                        expected.add(SB + holder.lower() + "_colonial_objective_var")
                    self.assertEqual(expected, world.container_vars - before)
                world.container_scopes[SB + "crisis_play_scope"] = "foreign"
                world.container_vars = before.copy()
                self.decisions(world, record, world.countries[holder])
                self.assertEqual(before, world.container_vars)
                self.assertFalse(self.settle(world))
                self.assertFalse(self.settle(world, backdown=True))

    def test_joined_proxy_requires_agreement_between_both_disputes(self):
        for route in ("proxy_intervention_locked", "warren_intervention_locked", "warren_kimberley_locked"):
            for colonial in ("cap", "swa", None):
                for corridor in ("british", "boer", None):
                    with self.subTest(route=route, colonial=colonial, corridor=corridor):
                        world = self.crisis(route)
                        if colonial:
                            world.container_vars.add(SB + colonial + "_colonial_objective_var")
                        if corridor:
                            world.container_vars.add(SB + corridor + "_corridor_evidence_var")
                        calls = self.settle(world)
                        outcomes = [call for call in calls if call in (
                            "continue_corridor", "set_british_crisis_victory", "set_boer_swa_crisis_victory",
                            "queue_unresolved_settlement_event")]
                        expected = "queue_unresolved_settlement_event"
                        if (colonial, corridor) == ("cap", "british"):
                            expected = "set_british_crisis_victory"
                        elif (colonial, corridor) == ("swa", "boer"):
                            expected = "set_boer_swa_crisis_victory"
                        elif bool(colonial) != bool(corridor):
                            expected = "continue_corridor"
                        self.assertEqual([expected], outcomes)
                        self.assertEqual(colonial == "cap" and not corridor, "record_caprivi_defeat" in calls)
                        self.assertEqual(colonial == "swa" and not corridor,
                                         SB + "swa_colonial_success_var" in world.container_vars)

    def test_walvisbaai_and_actual_boer_demands_are_independent(self):
        for joined in (False, True):
            world = self.crisis("proxy_intervention_locked", joined)
            world.container_vars.add(SB + "namaqualand_goal_target_scope")
            world.province_owners["x8031D0"] = "SWA"  # Original fragment merged.
            self.assertIn("continue_corridor" if joined else "set_boer_swa_crisis_victory", self.settle(world))
        for owner, size, claimed in (("CAP", 1, False), ("GBR", 2, False), ("SWA", 0, False), ("GBR", 2, True)):
            world = self.crisis("warren_intervention_locked")
            world.container_vars.add(SB + "namaqualand_revoke_goal_added_var")
            world.province_owners["x8031D0"] = owner
            world.countries["CAP"].owned_states["STATE_NAMAQUALAND"] = size
            if claimed:
                world.countries["SWA"].claims.add("STATE_NAMAQUALAND")
            self.assertEqual(bool(size and not claimed), "continue_corridor" in self.settle(world))
        world = self.crisis("warren_intervention_locked")
        world.countries["TRN"].overlord = "GBR"
        world.container_lists[SB + "british_boer_goal_targets"] = {"TRN"}
        self.assertIn("continue_corridor", self.settle(world))
        self.assertIn(SB + "colonial_dispute_pending_var", world.container_vars)
        world.container_vars.discard(SB + "crisis_war_active_var")
        world.countries["SGO"].alive = False
        world.countries["SWA"].owned_states["STATE_HEREROLAND"] = 5
        world.countries["ORA"].variables.add("sb_kimberley_ora_claimant_var")
        self.assertFalse(self.ev.eval_je_outcomes(world)["complete"])
        world.countries["GER"].variables.add(KO)
        self.assertTrue(self.ev.eval_je_outcomes(world)["complete"])

    def test_merged_bechuanaland_return_needs_a_recorded_demand(self):
        for holder, target, side in (("CAP", "SGO", "british"), ("SGO", "CAP", "boer")):
            for recorded in (False, True):
                world = self.crisis("warren_intervention_locked")
                del world.countries[target].owned_states["STATE_BECHUANALAND"]
                if recorded:
                    world.container_vars.add(SB + target.lower() + "_corridor_goal_target_scope")
                calls = self.settle(world)
                self.assertEqual(recorded, SB + side + "_corridor_evidence_var" in world.container_vars)
                self.assertEqual(recorded, "continue_corridor" in calls)

    def test_kimberley_needs_actual_returns_and_its_own_principal(self):
        for route in ("warren_kimberley_direct", "warren_kimberley_locked"):
            world = self.crisis(route)
            self.ev.actor = "CAP"  # Britain leads this play.
            self.assertFalse(self.settle(world, backdown=True))
            self.ev.actor = "TRN"
            world.countries["TRN"].owned_states["STATE_GRIQUALAND_WEST"] = 6
            del world.countries["CAP"].owned_states["STATE_GRIQUALAND_WEST"]
            world.container_vars.update({"sb_warren_returned_bechuanaland_var", "sb_warren_returned_griqualand_var"})
            if route.endswith("locked"):
                world.container_vars.add(SB + "cap_colonial_objective_var")
            self.assertIn("continue_corridor", self.settle(world))
            del world.countries["SGO"].owned_states["STATE_BECHUANALAND"]
            world.countries["CAP"].owned_states["STATE_GRIQUALAND_WEST"] = 6
            del world.countries["TRN"].owned_states["STATE_GRIQUALAND_WEST"]
            self.assertIn("set_british_crisis_victory", self.settle(world))

    def assert_late_callbacks_ignored(self, world, calls):
        record = expression(object_block("common/scripted_effects/sb_story_war_effects.txt",
                                         SB + "record_colonial_objective"))
        self.release(world, calls)
        self.assertFalse(self.settle(world, backdown=True))
        before = world.container_vars.copy()
        for holder, target in (("CAP", "SWA"), ("SWA", "CAP")):
            self.ev.actor = target
            for _ in range(2):
                self.assertFalse(self.decisions(world, record, world.countries[holder]))
                self.assertFalse(self.settle(world))
        self.assertEqual(before, world.container_vars)

    def test_joined_proxy_backdown_precedes_enforcement_and_settles_once(self):
        for actor, target in (("SWA", "CAP"), ("CAP", "CAP"), ("GBR", "GBR")):
            world = self.crisis("proxy_intervention_locked")
            self.ev.actor, self.ev.target = actor, target
            if actor == "SWA":
                world.container_vars.update({SB + "cap_corridor_goal_target_scope", SB + "sgo_corridor_goal_target_scope"})
            calls = self.settle(world, backdown=True)
            self.assertIn("continue_corridor", calls)
            self.assertNotIn("queue_unresolved_settlement_event", calls)
            self.assertEqual(int(actor == "SWA"), calls.count("record_caprivi_defeat"))
            self.assertEqual(actor != "SWA", SB + "swa_colonial_success_var" in world.container_vars)
            self.assert_late_callbacks_ignored(world, calls)

    def test_proxy_backdown_only_concedes_primaries_against_the_withdrawing_principal(self):
        for route, demand in (("proxy_intervention_locked", SB + "cap_corridor_goal_target_scope"),
                              ("warren_intervention_locked", SB + "cap_corridor_goal_target_scope"),
                              ("warren_kimberley_locked", "sb_warren_revoke_griqualand_CAP_var")):
            world = self.crisis(route)
            world.container_vars.add(demand)
            self.ev.actor = "CAP" if route.startswith("proxy") else "GBR"
            calls = self.settle(world, backdown=True)
            self.assertIn("set_boer_swa_crisis_victory", calls)
            self.assert_late_callbacks_ignored(world, calls)

        for route in ("warren_intervention_locked", "warren_kimberley_locked"):
            world = self.crisis(route)
            world.container_vars.add("sb_warren_kimberley_play_var" if "kimberley" in route else
                                     SB + "sgo_corridor_goal_target_scope")
            self.ev.actor = "SWA"  # Backer, not the defending principal.
            self.assertFalse(self.settle(world, backdown=True))
            self.ev.actor = "TRN"
            calls = self.settle(world, backdown=True)
            self.assertIn("continue_corridor", calls)
            self.assertIn(SB + "colonial_dispute_pending_var", world.container_vars)
            self.assertNotIn("record_caprivi_defeat", calls)
            self.assertNotIn("queue_unresolved_settlement_event", calls)
            self.assert_late_callbacks_ignored(world, calls)

    def test_kimberley_trn_protectorate_alone_cannot_preempt_proxy_reconciliation(self):
        for colonial in (None, "cap", "swa", "absent"):
            world = self.crisis("warren_kimberley_locked")
            world.countries["SGO"].alive = False
            trn = world.countries["TRN"]
            trn.owned_states.update(world.countries["CAP"].owned_states)
            world.countries["CAP"].owned_states.clear()
            trn.overlord, trn.subject_type = "GBR", "subject_type_protectorate"
            world.container_lists[SB + "british_boer_goal_targets"] = {"TRN"}
            self.assertTrue(self.ev.eval_trigger(SB + "boer_corridor_in_british_sphere", world))
            if colonial == "absent":
                world.countries["SWA"].alive = False
            elif colonial:
                world.container_vars.add(SB + colonial + "_colonial_objective_var")
            calls = self.settle(world)
            if colonial is None:
                self.assertIn("continue_corridor", calls)
                self.assertIn(SB + "colonial_dispute_pending_var", world.container_vars)
                self.release(world, calls)
                self.assertFalse(any(self.ev.eval_je_outcomes(world).values()))
                world.countries["SWA"].alive = False
                self.assertTrue(self.ev.eval_je_outcomes(world)["complete"])
            elif colonial == "swa":
                self.assertIn("queue_unresolved_settlement_event", calls)
            else:
                self.assertIn("set_british_crisis_victory", calls)

    def test_warren_sponsor_must_actually_receive_the_cape(self):
        for route in ("warren_direct_intervention", "warren_kimberley_direct"):
            world = self.crisis(route)
            world.container_scopes[SB + "boer_transfer_recipient_scope"] = "GER"
            world.container_lists[SB + "boer_transfer_goal_targets"] = {"CAP"}
            self.assertIn("continue_corridor", self.settle(world))
            world.countries["CAP"].overlord = "GER"
            self.assertIn("set_boer_swa_crisis_victory", self.settle(world))

    def test_warren_backdown_retains_only_the_recorded_cape_recipient_after_sponsor_change(self):
        hook = expression(object_block(ON_ACTIONS_PATH, "sb_on_bechuanaland_subject_status_changed"))
        receive = dict(hook)["effect"]
        for route in ("warren_direct_intervention", "warren_kimberley_direct"):
            world = self.crisis(route)
            self.ev.actor = "GBR"
            world.container_scopes[SB + "boer_transfer_recipient_scope"] = "GER"
            self.settle(world, backdown=True)
            self.assertFalse(self.ev.cape_scopes)
            world = self.crisis(route)
            cape = world.countries["CAP"]
            world.countries["SWA"].overlord = "LZO"
            world.container_scopes[SB + "swa_overlord_scope"] = "LZO"
            world.container_scopes[SB + "boer_transfer_recipient_scope"] = "GER"
            self.ev.actor = "GBR"
            world.container_lists[SB + "boer_transfer_goal_targets"] = {"CAP"}
            calls = self.settle(world, backdown=True)
            self.assertNotIn("set_boer_swa_crisis_victory", calls)
            self.release(world, calls)
            self.assertNotIn(SB + "boer_transfer_recipient_scope", world.container_scopes)
            self.assertNotIn(SB + "crisis_swa_overlord_scope", world.container_scopes)
            self.assertEqual(["GER"], list(self.ev.cape_scopes.values()))
            for owner in ("GBR", "ORA", "GER"):
                cape.overlord = owner
                calls = self.decisions(world, receive, cape)
                self.assertEqual(owner == "GER", "set_boer_swa_crisis_victory" in calls)
            self.assertLess(calls.index("set_boer_swa_crisis_victory"), calls.index("handle_post_open_lifecycle"))
            self.assertEqual("GER", world.container_scopes[SB + "crisis_swa_overlord_scope"])
            self.assertFalse(self.ev.cape_scopes)
            self.decisions(world, expression(effect("set_boer_swa_crisis_victory")), cape)
            self.assertEqual({"complete": False, "fail": True, "invalid": False}, self.ev.eval_je_outcomes(world))
            self.assertNotIn("set_boer_swa_crisis_victory", self.decisions(world, receive, cape))

    def test_direct_transfer_requires_the_real_endpoint_even_on_backdown(self):
        for backdown in (False, True):
            for marked, owner in ((False, "GBR"), (True, "GER"), (True, "GBR")):
                world = self.crisis("direct_intervention_locked", joined=False)
                world.countries["SWA"].overlord = owner
                if marked:
                    world.container_vars.add(SB + "swa_to_gbr_goal_added_var")
                calls = self.settle(world, backdown)
                transfer = marked and owner == "GBR"
                self.assertEqual(transfer, "enter_boers_vs_britain_mode" in calls)
                self.assertEqual(transfer, "record_caprivi_defeat" in calls)
                self.assertNotIn("set_british_crisis_victory", calls)
                self.assertNotIn("queue_unresolved_settlement_event", calls)

    def test_pre_transfer_backdown_waits_for_british_subject_status(self):
        world = self.crisis("direct_intervention_locked", joined=False)
        world.container_vars.add(SB + "swa_to_gbr_goal_added_var")
        branch = dict(expression(effect("handle_crisis_backdown")))["if"]
        deferred, = [dict(body) for key, body in branch if key == "if" and "c:SWA" in dict(body)]
        self.assertTrue(self.ev._eval_list(deferred["limit"], world, self.ev.play))
        lease = dict(dict(deferred["c:SWA"])["set_variable"])
        self.assertEqual(("scope:actor", "1"), (lease["value"], lease["days"]))
        self.ev.actor = "GBR"
        self.assertFalse(self.ev._eval_list(deferred["limit"], world, self.ev.play))
        swa = world.countries["SWA"]
        swa.variables.add(lease["name"])
        hook = expression(object_block(ON_ACTIONS_PATH, "sb_on_bechuanaland_subject_status_changed"))
        receive = dict(dict(dict(hook)["effect"])["if"])
        outer = dict(receive["if"])
        self.assertTrue(self.ev._eval_list(outer["limit"], world, swa))
        self.assertEqual(lease["name"], outer["remove_variable"])
        check = dict(outer["if"])
        self.assertIn((SB + "knock_out_sponsor", "yes"), check["var:" + lease["name"]])
        for owner in (None, "GER", "GBR"):
            swa.overlord = owner
            self.assertEqual(owner == "GBR", self.ev._eval_list(check["limit"], world, swa))
        self.assertIn(SB + "handle_post_open_lifecycle", receive)

    def test_arbitrary_direct_terms_and_timer_callbacks_never_close_the_journal(self):
        for route in ("direct_intervention_locked", "warren_direct_intervention", "warren_kimberley_direct"):
            world = self.crisis(route)
            for self.ev.timer in (True, False):
                self.decisions(world, expression(effect("track_crisis_wargoal_enforcement")), world.countries[self.ev.actor])
            self.ev.timer = False
            self.assertIn("continue_corridor", self.settle(world))
            self.assertIn("clear_exact_goal_target_scopes", self.settle(world))
        cleanup = effect("clear_exact_goal_target_scopes")
        for marker in ("crisis_play_scope", "cap_colonial_objective_var", "swa_colonial_objective_var",
                       "boer_corridor_evidence_var", "british_corridor_evidence_var"):
            self.assertIn("remove_variable = " + SB + marker, cleanup)

    def test_unjoined_play_uses_committed_side_even_if_boer_network_exists(self):
        ev = Play()
        world = base_world()
        world.container_lists[SB + "boer_network"] = {"TRN", "ORA", "SGO"}
        world.container_vars.add(SB + "crisis_war_active_var")
        world.container_scopes[SB + "crisis_swa_overlord_scope"] = "GER"
        gate = ev.nodes(SB + "caprivi_without_boers")
        for play in ("proxy_namaqualand_locked", "proxy_intervention_locked", "direct_intervention_locked",
                     "warren_intervention_locked", "warren_kimberley_locked", "cap_sgo_return"):
            for joined in (set(), {"TRN"}, {"ORA", "SGO"}):
                side = {"SWA"} | joined
                if play.startswith("direct"):
                    side.add("GER")
                world.container_lists[SB + "boer_swa_war_side"] = side
                with self.subTest(play=play, joined=joined):
                    actual = ev._eval_list(gate, world, "dp_" + SB + play)
                    self.assertEqual(actual, not joined and play.startswith(("proxy_", "direct_")))

    def test_joined_republic_disappearing_cannot_reclassify_the_war(self):
        world = base_world()
        world.container_vars.update({SB + "crisis_war_active_var", SB + "crisis_boer_support_var"})
        world.container_lists[SB + "boer_network"] = set()
        world.container_lists[SB + "boer_swa_war_side"] = {"SWA"}
        launch = expression(effect("finish_crisis_launch"))
        receipt = dict(dict(dict(launch)["if"])[CC])["if"]
        ev = Play()
        self.assertTrue(ev._eval_list(dict(receipt)["limit"], world, "CONTAINER"))
        world.container_vars.add(dict(receipt)["set_variable"])
        world.container_vars.remove(SB + "crisis_boer_support_var")
        self.assertFalse(ev.eval_trigger(SB + "caprivi_without_boers", world, "dp_" + SB + "proxy_intervention_locked"))

    def test_defeated_sponsor_is_the_saved_actor_and_the_contested_je_remains_live(self):
        world = base_world()
        world.container_vars.add(SB + "crisis_war_active_var")
        world.container_scopes[SB + "crisis_swa_overlord_scope"] = "GER"
        world.container_scopes[SB + "swa_overlord_scope"] = "ORA"
        # Play root, saved sponsor and current sponsor deliberately differ.
        (target, country), = expression(effect("record_caprivi_defeat"))
        actor = world.countries[world.container_scopes[target.removeprefix(CC + ".var:")]]
        self.assertIn((SB + "knock_out_sponsor", "yes"), country)
        grant = dict(dict(expression(effect("knock_out_sponsor")))["if"])
        self.assertTrue(TriggerEvaluator()._eval_list(grant["limit"], world, actor))
        actor.variables.add(grant["set_variable"])
        self.assertIn(KO, actor.variables)
        self.assertFalse(TriggerEvaluator()._eval_list(grant["limit"], world, actor))
        self.assertEqual("GER", actor.tag)
        self.assertNotIn(KO, world.countries["ORA"].variables)
        self.assertEqual({"name": "sb_prestige_loss_medium", "months": "120"}, dict(grant["add_modifier"]))
        self.assertIn("country_prestige_add = -20",
                      object_block("common/static_modifiers/sb_modifiers.txt", "sb_prestige_loss_medium"))
        crisis = self.crisis("proxy_intervention_locked", joined=False)
        crisis.container_vars.add(SB + "cap_colonial_objective_var")
        calls = self.settle(crisis)
        self.assertIn("record_caprivi_defeat", calls)
        self.assertIn("continue_corridor", calls)
        self.assertIn("apply_influence_score_to_all", calls)
        self.assertNotIn("set_british_crisis_victory", calls)
        self.assertIn("name = sb_bechuanaland_influence_score_var value = 40", effect("reconcile_proxy_peace"))
        branch = dict(expression(effect("continue_corridor")))
        self.assertIn(SB + "clear_crisis_participant_markers", branch)
        world.container_vars.remove(dict(branch[CC])["remove_variable"])
        ev = TriggerEvaluator()
        self.assertTrue(ev.eval_trigger(SB + "crisis_escalation_available", world))
        self.assertFalse(any(ev.eval_je_outcomes(world).values()))
        self.assertIn("remove_variable = " + KO, effect("cleanup_corridor_crisis"))

    def test_transfer_endpoint_requires_a_real_recipient_and_cape_goal(self):
        ev = TriggerEvaluator()
        world = base_world()
        key = SB + "cap_has_exact_boer_endpoint"
        world.countries["CAP"].overlord = "GER"
        self.assertFalse(ev.eval_trigger(key, world))
        world.container_scopes[SB + "boer_transfer_recipient_scope"] = "GER"
        self.assertFalse(ev.eval_trigger(key, world))
        world.container_lists[SB + "boer_transfer_goal_targets"] = {"CAP"}
        self.assertTrue(ev.eval_trigger(key, world))

    def test_only_country_timers_can_own_dispatch_expiry(self):
        for source in (text(EFFECTS_PATH), text(WARREN)):
            for block in nested_blocks(source, CC):
                self.assertNotRegex(block, r"set_variable\s*=\s*\{[^{}]*months\s*=")
        for name in ("reserve_caprivi_decision", "queue_sgo_annexation_offer", "queue_british_settlement_once",
                     "queue_boer_swa_settlement_event", "try_launch_pending_crisis"):
            self.assertIn("c:GBR = { set_variable = { name = sb_bechuanaland_response_window_var months = 4 } }",
                          effect(name))
        self.assertIn("sb_bechuanaland_response_window_var months = 4", text(WARREN))
        expiry = effect("expire_corridor_timers")
        repair = dict(expression(expiry))["if"]
        world = base_world()
        ev = TriggerEvaluator()
        window = SB + "response_window_var"
        world.countries["GBR"].variables.add(window)
        self.assertFalse(ev._eval_list(dict(repair)["limit"], world, "CONTAINER"))
        world.countries["GBR"].variables.remove(window)
        self.assertTrue(ev._eval_list(dict(repair)["limit"], world, "CONTAINER"))
        for flag in ("sb_warren_choice_window_var", SB + "crisis_boer_choice_dispatched_var",
                     SB + "sgo_annexation_offer_pending_var", SB + "british_settlement_pending_var",
                     SB + "boer_swa_settlement_pending_var"):
            world.container_vars = {flag}
            actions = [dict(b) for k, b in repair if k == "if" and ev._eval_list(dict(b)["limit"], world, "CONTAINER")]
            self.assertEqual([flag], [action["remove_variable"] for action in actions])
        self.assertIn("sb_bechuanaland_expire_corridor_timers = yes", effect("handle_post_open_lifecycle"))

    def test_grace_deadline_reconciles_old_save_without_restarting_the_year(self):
        opening = dict(expression(effect("open_corridor_is")))[CC]
        deadline = SB + "grace_until_var"
        self.assertIn(("set_variable", [("name", deadline), ("value", "game_date")]), opening)
        duration = int(dict(dict(opening)["change_variable"])["add"])
        self.assertEqual(360, duration)
        grace = expression(effect("expire_corridor_timers"))[0][1]
        migrate, release = [b for k, b in grace if k == "if"]
        migrate = dict(migrate)
        self.assertEqual([("NOT", [("has_variable", deadline)])], migrate["limit"])
        formula = dict(dict(migrate["set_variable"])["value"])
        self.assertEqual("game_date", formula["value"])
        self.assertEqual([("je:je_sb_bechuanaland_corridor", [("subtract", "journal_entry_age")])], formula["c:GBR"])
        self.assertEqual([("var:" + deadline + " <=", "game_date")], dict(release)["limit"])
        for age in (359, 360, 610):
            world = base_world()
            world.countries["SGO"].alive = False
            world.container_vars.add(SB + "resolution_grace_var")
            until = 10000 + int(formula["add"]) - age
            if until <= 10000:
                world.container_vars.difference_update(v for k, v in release if k == "remove_variable")
            self.assertEqual(age >= duration, TriggerEvaluator().eval_je_outcomes(world)["complete"])


class SponsorWeightsTests(unittest.TestCase):
    def test_only_sponsor_button_ai_stands_down(self):
        names = re.findall(r"^je_sb_bechuanaland_\w+_button", text(BUTTONS_PATH), re.M)
        self.assertEqual(8, len(names))
        for name in names:
            button = object_block(BUTTONS_PATH, name)
            chance, = nested_blocks(button, "ai_chance")
            self.assertEqual(KO in chance, "sb_bechuanaland_swa_active_sponsor = yes" in button)
            if KO in chance:
                self.assertIn("multiply = 0", chance)
            self.assertNotIn(KO, button.replace(chance, ""))
