"""Run the proxy goal-construction branches with a diplomatic-play root."""

import itertools
import unittest

from tests.test_1_14_story_war_routes import nested_blocks, object_block, text
from tests.test_bechuanaland_invalidation_and_power_bloc import EFFECTS_PATH, TriggerEvaluator, base_world
from tests.test_klip_river_colonial_delivery import expression


SB = "sb_bechuanaland_"
PROXY = "dp_" + SB + "proxy_intervention_locked"
PORT = "p:x8031D0.state"
NORTH = "s:STATE_NORTHERN_CAPE.region_state:CAP"
SOUTH = "s:STATE_NAMAQUALAND.region_state:SWA"
CAPE = "s:STATE_NAMAQUALAND.region_state:CAP"


def effect(name):
    return object_block(EFFECTS_PATH, SB + name)


class Play(TriggerEvaluator):
    def _eval_item(self, key, value, world, scope, prev_scope=None):
        if key == "is_diplomatic_play_type":
            return scope == value
        if key == "exists":
            return value in self.states
        if key in self.states:
            return self._eval_list(value, world, self.states[key], scope)
        if key == "num_provinces":
            return scope[2] == int(value)
        if key == "is_treaty_port":
            return (scope == self.states[PORT] and self.treaty_port) == (value == "yes")
        if key == "has_claim_by":
            return scope[1] in world.countries[value.removeprefix("c:")].claims
        return super()._eval_item(key, value, world, scope, prev_scope)

    def construct(self, play, states, claimed=False, treaty_port=False):
        world = base_world()
        self.treaty_port = treaty_port
        self.states = {key: (world.countries[tag], region, size)
                       for key, (tag, region, size) in states.items()}
        if claimed:
            world.countries["SWA"].claims.add("STATE_NAMAQUALAND")
        # Caprivi opens with SWA's fallback. Britain's Warren placeholder
        # and the separate Boer demands are handled by the caller.
        goals = ([dict(holder="c:SWA", target_country="c:CAP", type="sb_story_humiliation",
                       primary_demand="yes")] if play == PROXY else [])

        def run(nodes):
            matched = False
            for key, value in nodes:
                if key in ("if", "else_if", "else"):
                    if key == "if":
                        matched = False
                    if not matched and self._eval_list(dict(value).get("limit", []), world, play):
                        matched = True
                        run([(k, v) for k, v in value if k != "limit"])
                elif key == "add_war_goal":
                    goals.append(dict(value))
                elif key == "remove_war_goal":
                    assert dict(value) == {"who": "initiator", "type": "sb_story_humiliation"}
                    assert play == PROXY and len(goals) > 1
                    goals.pop(0)
                elif key == SB + "add_walvisbaai_return":
                    run(expression(effect("add_walvisbaai_return").replace("$PRIMARY$", dict(value)["PRIMARY"])))
                elif key == "s:STATE_NAMAQUALAND":
                    world.countries[dict(value)["add_claim"][2:]].claims.add("STATE_NAMAQUALAND")
                elif key == "container:" + SB + "corridor_state":
                    field = dict(value)["set_variable"]
                    if isinstance(field, str):
                        world.container_vars.add(field)
                    else:
                        world.container_scopes[dict(field)["name"]] = dict(field)["value"]
                else:
                    raise AssertionError(key)

        run(expression(effect("add_proxy_colonial_goals")))
        return goals, world


class ProxyGoalTests(unittest.TestCase):
    def test_proxy_primaries_fall_back_independently_for_missing_empty_or_wrong_owner(self):
        for route in ("proxy", "warren_proxy"):
            caller = effect("configure_" + route + "_crisis_play")
            self.assertIn(SB + "add_proxy_colonial_goals = yes", caller)
        launches = nested_blocks(effect("launch_proxy_crisis"), "create_diplomatic_play")
        self.assertEqual([PROXY], [dict(expression(play))["type"] for play in launches])
        north_cases = (None, ("ORA", 3), ("CAP", 0), ("CAP", 5))
        for play, north, south in itertools.product(
                (PROXY, "dp_" + SB + "warren_intervention_locked", "dp_" + SB + "warren_kimberley_locked"),
                north_cases, (None, ("ORA", 3), ("SWA", 0), ("SWA", 4))):
            with self.subTest(play=play, north=north, south=south):
                states = {PORT: ("GBR", "STATE_NAMAQUALAND", 1)}
                expected = []
                for key, fragment, target, holder in ((NORTH, north, "CAP", "SWA"), (SOUTH, south, "SWA", "CAP")):
                    region = key.split(".")[0][2:]
                    if fragment:
                        states[key] = (fragment[0], region, fragment[1])
                    goal = dict(holder="c:" + holder, target_country="c:" + target,
                                type="sb_story_humiliation", primary_demand="yes")
                    if fragment and fragment[0] == target and fragment[1] > 0:
                        goal.update(type="sb_caprivi_occupy_" + region[6:].lower(), target_state=key)
                    expected.append(goal)
                goals, _ = Play().construct(play, states)
                self.assertCountEqual(expected, goals)

    def test_walvisbaai_claim_and_return_recheck_the_current_cape_fragment(self):
        for route, primary in (("direct", "yes"), ("warren_direct", "no")):
            caller = effect("configure_" + route + "_crisis_play")
            self.assertIn(SB + f"add_walvisbaai_return = {{ PRIMARY = {primary} }}", caller)
            self.assertNotIn(SB + "add_proxy_colonial_goals", caller)
        for owner, provinces, claimed in itertools.product(("CAP", "SWA", "GBR"), (1, 3), (False, True)):
            with self.subTest(owner=owner, provinces=provinces, claimed=claimed):
                states = {PORT: (owner, "STATE_NAMAQUALAND", provinces)}
                if owner == "CAP":
                    states[CAPE] = states[PORT]
                goals, world = Play().construct(PROXY, states, claimed)
                returns = owner == "CAP" and provinces == 1
                self.assertEqual(claimed or returns, "STATE_NAMAQUALAND" in world.countries["SWA"].claims)
                expected = []
                if returns:
                    expected.append(dict(holder="c:SWA", type="return_state", target_country="c:CAP",
                                         target_state=PORT, primary_demand="no"))
                if returns or (owner == "CAP" and claimed):
                    expected.append(dict(holder="c:CAP", type="revoke_claim", target_country="c:SWA",
                                         target_state=CAPE, primary_demand="no"))
                self.assertCountEqual(expected, [g for g in goals if g["primary_demand"] == "no"])
                self.assertEqual(returns or (owner == "CAP" and claimed),
                                 SB + "namaqualand_revoke_goal_added_var" in world.container_vars)
                self.assertEqual(PORT if returns else None, world.container_scopes.get(SB + "namaqualand_goal_target_scope"))
        for path in ("common/on_actions/sb_namibia_on_actions.txt", "common/scripted_triggers/sb_namibia_triggers.txt"):
            self.assertNotRegex(text(path), "sb_(bechuanaland|caprivi)_")

    def test_inland_cape_revocation_is_independent_of_walvisbaai_and_swa_occupation(self):
        for owner, size, claimed in itertools.product(("GBR", "SWA"), (0, 1, 4), (False, True)):
            states = {PORT: (owner, "STATE_NAMAQUALAND", 1), CAPE: ("CAP", "STATE_NAMAQUALAND", size),
                      SOUTH: ("SWA", "STATE_NAMAQUALAND", 1 if owner == "SWA" else 4)}
            goals, world = Play().construct(PROXY, states, claimed)
            occupation, = [g for g in goals if g["type"] == "sb_caprivi_occupy_namaqualand"]
            self.assertEqual(SOUTH, occupation["target_state"])
            self.assertEqual([CAPE] if size and claimed else [],
                             [g["target_state"] for g in goals if g["type"] == "revoke_claim"])
            self.assertNotIn("return_state", [g["type"] for g in goals])
            self.assertNotIn(SB + "namaqualand_goal_target_scope", world.container_scopes)
            self.assertEqual(claimed, "STATE_NAMAQUALAND" in world.countries["SWA"].claims)

    def test_treaty_port_never_grants_a_claim_or_records_a_return(self):
        fragment = ("CAP", "STATE_NAMAQUALAND", 1)
        for claimed in (False, True):
            goals, world = Play().construct(PROXY, {PORT: fragment, CAPE: fragment}, claimed, treaty_port=True)
            self.assertNotIn("return_state", [g["type"] for g in goals])
            self.assertNotIn(SB + "namaqualand_goal_target_scope", world.container_scopes)
            self.assertEqual(claimed, "STATE_NAMAQUALAND" in world.countries["SWA"].claims)
            self.assertEqual(claimed, SB + "namaqualand_revoke_goal_added_var" in world.container_vars)

    def test_only_joined_caprivi_adds_the_secondary_boer_package(self):
        proxy = effect("configure_proxy_crisis_play")
        joined, = [block for block in nested_blocks(proxy, "if") if SB + "crisis_boer_support_var" in block]
        self.assertNotIn(SB + "add_proxy_colonial_goals", joined)
        self.assertIn(SB + "add_reciprocal_corridor_goals = yes", joined)
        self.assertIn(SB + "add_british_boer_subjugation_goals = yes", joined)
        subjugation = effect("add_british_boer_subjugation_goals")
        for source, types in ((joined, {"transfer_subject", "liberate_subject"}),
                              (subjugation, {"make_protectorate", "transfer_subject"})):
            goals = [dict(expression(block)) for block in nested_blocks(source, "add_war_goal")]
            self.assertEqual(types, {goal["type"] for goal in goals})
            self.assertTrue(all(goal.get("primary_demand", "no") == "no" for goal in goals))
        regime_goals = nested_blocks(subjugation, "sb_saw_register_regime_demand")
        self.assertEqual(["no", "no"], [dict(expression(goal))["PRIMARY"] for goal in regime_goals])

    def test_reciprocal_returns_target_the_enemy_and_revocations_defend_the_holder(self):
        for kind in ("reciprocal", "secondary"):
            demands = nested_blocks(effect("add_" + kind + "_corridor_goals"), "add_war_goal")
            self.assertEqual(4, len(demands))
            for demand in demands:
                goal = dict(expression(demand))
                owner = goal["holder" if goal["type"] == "revoke_claim" else "target_country"]
                self.assertEqual("scope:" + SB + owner[2:].lower() + "_corridor_state", goal["target_state"])
                self.assertEqual("yes", goal["primary_demand"])
