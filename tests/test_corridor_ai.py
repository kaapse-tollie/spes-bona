"""Execute the corridor's event weights and button gates, without simulating AI draws."""

from fractions import Fraction
from functools import cache
from operator import ge, gt, le, lt
import unittest

from tests.test_1_14_story_war_routes import nested_blocks, object_block
from tests.test_bechuanaland_invalidation_and_power_bloc import (
    BUTTONS_PATH, EVENTS_PATH, TriggerEvaluator, base_world,
)
from tests.test_klip_river_colonial_delivery import expression


SB = "sb_bechuanaland_"
SPONSOR = ("031", "012", "020", "021")
VALUES = "common/script_values/sb_warren_values.txt"
RULES = "common/scripted_triggers/sb_game_rule_triggers.txt"
MACRO = expression(object_block("common/scripted_modifiers/sb_ai_weight_modifiers.txt", "sb_ai_weight_from_percent"))
KO = SB + "swa_overlord_knocked_out_var"


@cache
def choices(event):
    return [dict(expression(option))["ai_chance"]
            for option in nested_blocks(object_block(EVENTS_PATH, SB + "corridor." + event), "option")]


@cache
def script(path, name):
    return expression(object_block(path, name))


class Weights(TriggerEvaluator):
    """Supply the economic, military and diplomatic inputs to the parsed source."""

    def __init__(self, mode="dynamic_historical", player=None):
        super().__init__()
        self.world = base_world()
        self.rule = "sb_frontier_ai_behavior_" + mode
        self.player = player
        self.infamy = self.finances = 0
        self.army = self.gdp = 100
        self.default = self.bankrupt = self.treaty = self.rival = self.strong = False
        self.stand_firm = 13

    def _eval_item(self, key, value, world, scope, prev_scope=None):
        if key == "has_game_rule":
            return self.rule == value
        if key.startswith("sb_frontier_ai_"):
            return self._eval_list(script(RULES, key), world, scope) == (value == "yes")
        if key in ("is_player", "is_ai"):
            return (scope.tag == self.player) == (key == "is_player")
        if key == "has_diplomatic_pact":
            return self.rival and dict(value)["type"] == "rivalry"
        if key == "in_default":
            return self.default
        if key == "has_modifier":
            return self.bankrupt and value == "declared_bankruptcy"
        if key == "any_scope_treaty":
            return self.treaty
        if key in ("any_political_movement", "any_enemy_in_war"):
            return False
        if key.startswith(SB + "ai_main_boer_"):
            return self.strong and key.endswith("_twice_cap")
        if key.startswith(SB) and value == "no":
            return not self.eval_trigger(key, world, scope, prev_scope)
        if " " in key:
            name, op = key.split()
            compare = {">=": ge, ">": gt, "<=": le, "<": lt}[op]
            if name.startswith('"relations('):
                # Neutral British relations.
                return compare(0, {"friendly": 80, "amicable": 50, "cordial": 20,
                                   "poor": -20, "cold": -50, "hostile": -80}[value.split(":")[1]])
            if name in ("gdp", "army_power_projection", "naval_power_projection"):
                if scope.tag == "SWA":
                    stat = self.gdp if name == "gdp" else self.army
                    mult = Fraction(dict(value)["multiply"]) if isinstance(value, list) else 1
                    return compare(stat, 100 * mult)
                return self.strong
            stat = (self.number(name) if name.startswith(SB) else
                    {"infamy": self.infamy, "net_fixed_income": self.finances, "gold_reserves": self.finances}[name])
            return compare(stat, int(value))
        return super()._eval_item(key, value, world, scope, prev_scope)

    def number(self, name):
        if name == "sb_warren_boer_dynamic_stand_firm_weight":
            return self.stand_firm  # Test the strict branch independently of the military ratios.
        if name.startswith("sb_"):
            return self.calculate(script(VALUES, name))
        return Fraction(name)

    def matches(self, condition):
        return self._eval_list(condition, self.world, self.actor)

    def calculate(self, nodes, total=0):
        taken = False
        for key, value in nodes:
            if key == "limit":
                continue
            if key in ("if", "else_if", "else"):
                if key == "if":
                    taken = False
                if not taken and (key == "else" or self.matches(dict(value)["limit"])):
                    total = self.calculate(value, total)
                    taken = True
            elif key.startswith("container:"):
                assert self.world.container_scopes[key.split(".var:")[1]] == self.actor.tag
                total = self.calculate(value, total)
            else:
                amount = self.number(value)
                if key == "value":
                    total = amount
                elif key == "add":
                    total += amount
                elif key == "subtract":
                    total -= amount
                elif key == "min":
                    total = max(total, amount)
                elif key == "multiply":
                    total *= amount
                elif key == "divide":
                    total /= amount
                elif key == "modulo":
                    total %= amount
                else:
                    raise AssertionError(key)
        return total

    def chance(self, nodes):
        total = 0
        for key, value in nodes:
            if key == "base":
                total = int(value)
            elif key == "sb_ai_weight_from_percent":
                units = self.number(dict(value)["VALUE"])
                assert 0 <= units <= 100 and units == int(units)
                for kind, body in MACRO:
                    assert kind == "modifier"
                    threshold = dict(dict(body)["trigger"])["$VALUE$ >="]
                    if units >= int(threshold):
                        total += int(dict(body)["add"])
            else:
                assert key == "modifier"
                mod = dict(value)
                if self.matches(mod["trigger"]):
                    total += int(mod.get("add", 0))
                    total *= Fraction(mod.get("factor", 1))
        assert total == int(total)
        return int(total)

    def weights(self, event):
        recipient = {"030": "GBR", "032": "TRN", "033": "TRN", "013": "TRN", "035": "SGO"}
        self.actor = self.world.countries[recipient.get(event, "GER")]
        flag = SB + "caprivi_decision_pending_var"
        self.world.container_vars.discard(flag)
        if event == "031":
            self.world.container_vars.add(flag)
        return tuple(self.chance(option) for option in choices(event))

    def button(self, name, actor):
        self.actor = self.world.countries[actor]
        return self.calculate(dict(script(BUTTONS_PATH, "je_" + SB + name + "_button"))["ai_chance"])


class CorridorAITests(unittest.TestCase):
    def test_infamy_bands_include_their_lower_boundary_once(self):
        ai = Weights()
        # The sponsor weights are all scaled by four, including the 0.5 Warren direct weight.
        for points, bonus, caprivi, warren in (
            ((0, 24.99), 0, (10, 30, 60), (5, 60, 35)),
            ((25, 49.99), 5, (8, 30, 65), (4, 60, 40)),
            ((50, 74.99), 10, (6, 30, 70), (3, 60, 45)),
            ((75, 94.99), 20, (4, 27, 80), (2, 60, 55)),
            ((95, 140), 50, (1, 15, 110), (0.5, 45, 85)),
        ):
            for ai.infamy in points:
                self.assertEqual((85 + bonus, 15), ai.weights("030"))
                for event in SPONSOR:
                    expected = caprivi if event == "031" else warren
                    self.assertEqual(tuple(4 * n for n in expected), ai.weights(event), (event, ai.infamy))

    def test_strength_tiers_and_independent_floors(self):
        ai = Weights()
        for ai.army, ai.gdp, bonus in ((100, 75, -20), (100, 125, 20), (75, 100, -30),
                                       (124, 124, 0), (125, 100, 30), (200, 125, 50), (75, 75, -50)):
            tier = 20 if ai.army >= 200 else 10 if ai.army > 100 else 0
            for event in SPONSOR:
                direct = 5 if event != "031" else 15 if tier else 10
                proxy = (60 if event != "031" else 40 - direct) + tier + bonus
                peace = 100 - direct - proxy
                self.assertEqual((4 * direct, 4 * max(0, proxy), 4 * max(1, peace)), ai.weights(event))
        ai.finances = -1
        ai.world.container_vars.add(SB + "caprivi_conceded_var")
        self.assertEqual((0, 0, 4 * 120), ai.weights("031"))
        self.assertEqual((0, 0, 4 * 125), ai.weights("012"))
        ai.infamy = 95
        ai.world.countries["GER"].variables.add(KO)
        self.assertEqual((0, 0, 4 * 375), ai.weights("012"))

    def test_high_strength_and_fractional_weights(self):
        ai = Weights()
        ai.rival = ai.strong = True
        ai.army, ai.gdp, ai.finances = 200, 125, 1
        self.assertEqual((440, 400, 4), ai.weights("031"))
        self.assertEqual((380, 560, 4), ai.weights("012"))
        ai.infamy = 95
        self.assertEqual((44, 200, 204), ai.weights("031"))
        self.assertEqual((38, 420, 204), ai.weights("012"))
        ai.finances, ai.army, ai.gdp = 0, 100, 100
        ai.strong = False
        ai.infamy = 75
        self.assertEqual((32, 126, 260), ai.weights("031"))

    def test_hard_restrictions_always_leave_the_peaceful_choice(self):
        for restriction in ("default", "bankrupt", "treaty", "knockout", "all"):
            ai = Weights()
            ai.strong = True
            ai.infamy = 95
            ai.default = restriction in ("default", "all")
            ai.bankrupt = restriction in ("bankrupt", "all")
            ai.treaty = restriction in ("treaty", "all")
            if restriction in ("knockout", "all"):
                ai.world.countries["GER"].variables.add(KO)
            if ai.default or ai.bankrupt:
                self.assertEqual((80, 0), ai.weights("030"))
            for event in SPONSOR:
                peace = (60 if event == "031" else 35) if ai.default or ai.bankrupt else 1
                self.assertEqual((0, 0, 4 * (peace + 50 + 200)), ai.weights(event))

    def test_strict_outcomes_and_player_principals(self):
        strict = {"030": (100, 0), "032": (0, 100), "033": (0, 100), "013": (100, 0), "035": (100, 0)}
        strict.update(dict.fromkeys(SPONSOR, (0, 0, 100)))
        ai = Weights("strict_historical")
        ai.strong, ai.infamy, ai.stand_firm = True, 95, 98
        ai.player = "LZO"  # Unrelated observer.
        self.assertEqual(strict, {event: ai.weights(event) for event in strict})
        for actor in ("GBR", "CAP", "SWA", "GER", "TRN", "ORA", "SGO"):
            ai.player = actor
            self.assertEqual((2, 98), ai.weights("013"))
            self.assertEqual((75, 25), ai.weights("033"))
            self.assertEqual((90, 10), ai.weights("035"))
            self.assertEqual((75, 75), ai.weights("030"))
            self.assertEqual((30, 180, 204), ai.weights("012"))
        ai.player = "LZO"
        for field in ("sb_warren_sponsor_scope", SB + "warren_defender_scope", SB + "crisis_swa_overlord_scope",
                      SB + "caprivi_requester_scope", SB + "boer_actor_scope"):
            ai.world.container_scopes[field] = "LZO"
            self.assertEqual((2, 98), ai.weights("013"))
            del ai.world.container_scopes[field]

    def test_disabled_stops_ai_launches_but_retains_dynamic_responses(self):
        for mode, launch in (("strict_historical", 1000), ("dynamic_historical", 1000), ("off", 0)):
            ai = Weights(mode)
            self.assertEqual(launch, ai.button("send_warren_expedition", "CAP"))
            self.assertEqual(launch, ai.button("gbr_direct_warren", "GBR"))
            self.assertEqual(0 if mode == "strict_historical" else 100, ai.button("send_crisis_support", "GER"))
            ai.world.container_scopes[SB + "crisis_swa_overlord_scope"] = "GER"
            self.assertEqual(100, ai.button("send_crisis_support", "GER"))
            ai.player = "CAP"
            self.assertEqual((85, 15), ai.weights("030"))
            self.assertEqual((20, 240, 140), ai.weights("012"))
            self.assertEqual((80, 20), ai.weights("032"))
            self.assertEqual((55, 45), ai.weights("033"))
            self.assertEqual((87, 13), ai.weights("013"))
