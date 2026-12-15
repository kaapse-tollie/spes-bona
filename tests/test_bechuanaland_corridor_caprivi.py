"""Offline checks for Caprivi loss routing, expired reservations and sponsor AI."""

import unittest

from tests.test_1_14_story_war_routes import nested_blocks, object_block, text
from tests.test_bechuanaland_invalidation_and_power_bloc import (
    EFFECTS_PATH,
    TriggerEvaluator, base_world,
)
from tests.test_klip_river_colonial_delivery import expression


SB = "sb_bechuanaland_"
CC = "container:" + SB + "corridor_state"
WARREN = "common/scripted_effects/sb_warren_negotiation_effects.txt"


def effect(name):
    return object_block(EFFECTS_PATH, SB + name)


class CorridorLossTests(unittest.TestCase):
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
