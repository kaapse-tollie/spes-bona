"""Run the discovery choice, submission receipt, retry and play-start callback from SB script."""
import os
import re
from functools import cache
from itertools import product
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tests.test_zulu_court_politics import CourtRuntime, definitions, with_parameters
from tests.test_zulu_institutions_laws import ROOT, child, read, statements
from tools.check_override_inventory import find_object

EVENTS = read(ROOT, "events/sb_griqualand_west_events.txt")
EFFECTS = definitions("common/scripted_effects/sb_griqualand_west_effects.txt")
TRIGGERS = definitions("common/scripted_triggers/sb_griqualand_west_triggers.txt")
TRIGGERS.update(definitions("common/scripted_triggers/sb_mineral_discoveries_triggers.txt"))
PULSES = definitions("common/on_actions/sb_mineral_discoveries_on_actions.txt")
REGION = "s:STATE_GRIQUALAND_WEST"
DISCOVERY_PENDING = "sb_kimberley_discovery_pending_var"
DISCOVERY_WINDOW = "sb_kimberley_discovery_window_var"
DISCOVERED = "sb_kimberley_discovered_global_var"
PENDING = "sb_griqualand_ingress_delivery_pending_global_var"
REFUSED = "sb_griqualand_submission_refused_var"
BOUND = "sb_griqualand_refusal_play_scope_global_var"
LEASE = "sb_griqualand_refusal_launch_lease_var"
FEDERATED = "sb_oranje_federated_into_trn_var"
PROXY = "sb_kimberley_oranje_proxy_var"
PRESSED = "sb_kimberley_ora_pressed_claim_var"
BOER_VICTORY = "sb_kimberley_boer_victory_global_var"
CAP_VICTORY = "sb_kimberley_cap_victory_global_var"
SEEDED = "sb_kimberley_remaining_potential_seeded_var"
ANNEXATION = "sb_griqualand_west_oranje_annexation_demand_var"
CONFEDERAL = "subject_type_sb_boer_confederal_partner"
PRESIDENTIAL = "subject_type_sb_boer_presidential_union"
PUPPET = "subject_type_puppet"
PROTECTORATE = "subject_type_protectorate"


def fields(nodes):
    return {key: value for key, _, value in nodes}


@cache
def event(number):
    return statements(find_object(EVENTS, "sb_griqualand_west." + number))


def option(number, letter):
    name = f"sb_griqualand_west.{number}.{letter}"
    (choice,) = (value for key, _, value in event(number) if key == "option" and fields(value)["name"] == name)
    return choice


DISCOVER = option("021", "a")
ACCEPT = option("025", "a")
REFUSE = option("025", "b")


class GriqualandRuntime(CourtRuntime):
    def __init__(self):
        super().__init__([])
        self.countries = {
            tag: dict(id=tag, alive=True, states=[], vars={}, is_at_war=False,
                      is_active_in_diplomatic_play=False, aggressive_diplomatic_plays_permitted=True,
                      can_take_wbl_puppet=True, can_take_wbl_protectorate=True)
            for tag in ("CAP", "ORA", "TRN", "WBL", "GBR")
        }
        self.wbl = self.countries["WBL"]
        self.kimberley = dict(state_region=REGION, num_provinces=9, owner=self.wbl, diamonds=0)
        self.wbl["states"] = [self.kimberley]
        self.claimants = set()
        self.claim_changes = []
        self.deliveries = []
        self.queue = []
        self.attempts = []
        self.tooltips = []
        self.tooltip_scopes = {}
        self.preview = False
        self.global_expiry = {}
        self.month = 0
        self.reject_creation = False
        self.reject_annexation = False
        self.reject_subject_change = False
        self.pact_attempts = []

    def ref(self, key, scope, prev=None):
        if key == "root":
            return self.scopes["root"]
        if key.startswith("c:"):
            tag, _, link = key[2:].partition(".")
            country = self.countries.get(tag)
            return self.ref(link, country) if link else country
        if key == "p:x68B5E8.state":
            return self.kimberley
        if key == "p:x68B5E8.state.owner":
            return self.kimberley["owner"]
        if key.startswith("s:"):
            return key
        if key in ("yes", "no"):
            return key == "yes"
        if key.startswith("relations_threshold:"):
            return {"relations_threshold:cordial": 20, "relations_threshold:poor": -20}[key]
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        matched = False
        for key, op, value in nodes:
            if key in ("trigger_if", "trigger_else_if", "trigger_else"):
                if key == "trigger_if":
                    matched = False
                if matched or not self.condition(fields(value).get("limit", []), scope, prev):
                    continue
                matched = True
                result = self.condition([n for n in value if n[0] != "limit"], scope, prev)
            elif key in TRIGGERS:
                result = self.condition(TRIGGERS[key], scope, prev) == (value == "yes")
            elif key == "hidden_trigger":
                result = self.condition(value, scope, prev)
            elif key == "has_claim":
                assert value == REGION
                result = scope["id"] in self.claimants
            elif key == "has_truce_with":
                result = self.ref(value, scope, prev)["id"] in scope.get("truces", set())
            elif key == "has_treaty_alliance_with":
                result = self.ref(fields(value)["TARGET"], scope, prev)["id"] in scope.get("allies", set())
            elif key == "has_technology_researched":
                result = value in scope.get("techs", set())
            elif key in ("is_direct_subject_of", "is_subject_of"):
                target = self.ref(value, scope, prev)
                overlord = scope.get("overlord")
                if key == "is_subject_of":
                    while overlord is not None and overlord is not target:
                        overlord = overlord.get("overlord")
                result = target is not None and overlord is target
            elif key == "is_subject":
                result = ("overlord" in scope) == (value == "yes")
            elif key == "is_subject_type":
                result = scope.get("subject_type") == value
            elif key == "can_have_as_subject":
                args = fields(value)
                assert self.ref(args["who"], scope, prev) is self.wbl
                assert args["type"] in (PUPPET, PROTECTORATE)
                result = scope["can_take_wbl_" + args["type"].removeprefix("subject_type_")]
            elif key == "has_potential_resource":
                assert value == "building_diamond_mine"
                result = scope["diamonds"] > 0
            elif key == "has_building":
                result = bool(scope.get(value, 0))
            elif key == "is_diplomatic_play_type":
                result = scope.get("type") == value
            else:
                result = super().condition([(key, op, value)], scope, prev)
            if not result:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key in ("name", "trigger", "default_option", "ai_chance"):
                continue
            if key == "custom_tooltip":
                label = fields(value)["text"] if isinstance(value, list) else value
                if self.preview:
                    self.tooltips.append(label)
                    self.tooltip_scopes[label] = self.scopes.copy()
                elif isinstance(value, list):
                    self.effect([n for n in value if n[0] != "text"], scope, prev)
                continue
            if key == "show_as_tooltip":
                if self.preview:
                    self.effect(value, scope, prev)
                continue
            if key == "hidden_effect" and self.preview:
                continue
            if key in ("sb_griqualand_west_ensure_migrant_labour_je",
                       "sb_griqualand_west_annul_wbl_guarantee"):
                continue  # JEs and treaty withdrawal are outside these scenarios.
            if key in EFFECTS:
                body = with_parameters(EFFECTS[key], value) if isinstance(value, list) else EFFECTS[key]
                self.effect(body, scope, prev)
            elif key == "overlord" or key.startswith(("c:", "s:", "p:")):
                target = self.ref(key, scope, prev)
                if target is not None:
                    self.effect(value, target, scope)
                else:
                    assert op == "?=", key
            elif key == "make_independent":
                scope.pop("overlord", None)
                scope.pop("subject_type", None)
            elif key == "create_diplomatic_pact":
                args = fields(value)
                assert self.ref(args["country"], scope, prev) is self.wbl
                self.pact_attempts.append((scope["id"], args["type"]))
                if not self.reject_subject_change:
                    self.wbl.update(overlord=scope, subject_type="subject_type_" + args["type"])
            elif key == "transfer_subject":
                assert self.ref(value, scope, prev) is self.wbl
                if not self.reject_subject_change:
                    self.wbl["overlord"] = scope
            elif key == "change_subject_type":
                assert scope is self.wbl
                if not self.reject_subject_change:
                    scope["subject_type"] = value
            elif key == "create_building":
                args = fields(value)
                assert args["building"] == "building_diamond_mine"
                scope["building_diamond_mine"] = int(args["level"])
            elif key == "annex":
                target = self.ref(value, scope, prev)
                assert target is self.wbl
                if not self.reject_annexation:
                    for state in target["states"]:
                        state["owner"] = scope
                    scope["states"].extend(target["states"])
                    target["states"].clear()
                    target["alive"] = False
            elif key == "add_resource_potential":
                assert value == "building_diamond_mine"
                scope["diamonds"] += 1
            elif key == "change_resource_potential":
                assert fields(value)["type"] == "building_diamond_mine"
                scope["diamonds"] += int(fields(value)["amount"])
            elif key in ("add_claim", "remove_claim"):
                assert scope == REGION
                tag = self.ref(value, scope, prev)["id"]
                self.claim_changes.append((key, tag))
                if not self.preview:
                    if key == "add_claim":
                        self.claimants.add(tag)
                    else:
                        self.claimants.remove(tag)
            elif key == "save_temporary_scope_as":
                self.scopes[value] = scope
            elif key == "set_global_variable":
                super().effect([(key, op, value)], scope, prev)
                if isinstance(value, list) and "months" in fields(value):
                    self.global_expiry[fields(value)["name"]] = self.month + int(fields(value)["months"])
            elif key == "remove_global_variable":
                super().effect([(key, op, value)], scope, prev)
                self.global_expiry.pop(value, None)
            elif key == "trigger_event":
                event_id = fields(value)["id"]
                number = event_id.split(".")[1]
                sender = self.scopes
                self.scopes = dict(sender, root=scope)
                try:
                    if scope["alive"] and self.condition(fields(event(number)).get("trigger", []), scope):
                        self.deliveries.append((event_id, scope["id"]))
                        self.queue.append((number, scope, self.scopes.copy()))
                finally:
                    self.scopes = sender
            elif key == "create_diplomatic_play":
                if self.preview:
                    self.tooltips.append(key)
                    continue
                args = fields(value)
                target = self.ref(args["target_country"], scope)
                demand = fields(args.get("add_war_goal", []))
                if demand:
                    assert demand["target_state"] == args["target_state"] == REGION + ".region_state:WBL"
                    assert demand["primary_demand"] == "yes"
                    assert self.ref(demand["holder"], scope) is self.wbl
                    assert self.ref(demand["target_country"], scope) is scope
                backers = [tag for tag, _, _ in args.get("add_initiator_backers", [])]
                self.attempts.append((scope["id"], target["id"], args["type"], demand.get("type"), backers))
                if not self.reject_creation:
                    if args["type"] == "dp_sb_griqualand_cap_return_wbl_locked":
                        play_type = definitions("common/diplomatic_plays/sb_diplomatic_plays.txt")[args["type"]]
                        outer = self.scopes
                        self.scopes = {"root": scope, "target_country": target}
                        assert scope["aggressive_diplomatic_plays_permitted"] or fields(play_type)["blocked_by_diplomatic_status"] == "no"
                        assert self.condition(fields(play_type)["possible"], scope)
                        self.scopes = outer
                    play = {"type": args["type"]}
                    outer = self.scopes
                    self.scopes = {"root": play, "initiator": scope, "target": target}
                    self.effect(EFFECTS["sb_griqualand_configure_started_aligned_proxy_play"], play)
                    self.scopes = outer
            else:
                super().effect([(key, op, value)], scope, prev)

    def dispatch_demand(self, route, actor):
        self.scopes = {"root": self.countries[actor]}
        self.effect(EFFECTS[f"sb_griqualand_west_prepare_{route}_demand"], self.countries[actor])
        assert self.queue[-1][:2] == ("025", self.wbl)

    def deliver(self, number, tag):
        index = next(i for i, (queued, actor, _) in enumerate(self.queue)
                     if queued == number and actor["id"] == tag)
        _, actor, saved = self.queue.pop(index)
        outer = self.scopes
        self.scopes = saved
        data = fields(event(number))
        if not actor["alive"] or not self.condition(data.get("trigger", []), actor):
            self.scopes = outer
            return False
        self.effect(data.get("immediate", []), actor)
        return True

    def deliver_demand(self):
        assert self.deliver("025", "WBL")

    def demand(self, route, actor):
        self.dispatch_demand(route, actor)
        self.deliver_demand()

    def monthly(self, tag="WBL"):
        self.scopes = {"root": self.countries[tag]}
        self.effect(EFFECTS["sb_griqualand_sequence_watchdog"], self.countries[tag])

    def pulse(self, name):
        self.scopes = {"root": None}
        self.effect(fields(PULSES[name])["effect"], None)

    def advance_months(self, months):
        self.month += months
        for name, expiry in list(self.global_expiry.items()):
            if self.month >= expiry:
                self.global_vars.pop(name, None)
                del self.global_expiry[name]

    def change_owner(self, tag, keep_wbl_land=True):
        owner = self.countries[tag]
        self.kimberley["owner"]["states"].remove(self.kimberley)
        self.kimberley["owner"] = owner
        owner["states"].append(self.kimberley)
        if keep_wbl_land:
            self.wbl["states"].append(dict(state_region=REGION, owner=self.wbl, num_provinces=1))
        self.wbl["alive"] = bool(self.wbl["states"])


class KimberleyDiscoveryTests(unittest.TestCase):
    def test_standalone_import_and_demand_without_a_default_steam_install(self):
        probe = """
from pathlib import Path
import sys
from unittest.mock import patch

with patch.object(Path, 'home', return_value=Path(sys.argv[1])):
    from tests.test_griqualand_discovery_and_refusal import GriqualandRuntime
    GriqualandRuntime().demand('ora_submission', 'ORA')
"""
        with tempfile.TemporaryDirectory() as directory:
            alternate = Path(directory) / "alternate-game"
            (alternate / "common").mkdir(parents=True)
            for game_root in ("", str(alternate)):
                with self.subTest(game_root=game_root):
                    result = subprocess.run(
                        [sys.executable, "-B", "-c", probe, directory], cwd=ROOT,
                        env={**os.environ, "VIC3_GAME_ROOT": game_root}, capture_output=True, text=True,
                    )
                    self.assertEqual(0, result.returncode, result.stderr)

    def test_preview_and_execution_grant_the_same_claim_once(self):
        loc = read(ROOT, "localization/english/sb_griqualand_west_l_english.yml")
        cases = (
            # Recipient, Cape foothold, Oranje status, pre-existing claims, new grant, next event owner.
            ("CAP", True, "independent", set(), "CAP", "022", "ORA"),
            ("CAP", True, "subject", {"CAP"}, None, "022", "TRN"),
            ("CAP", True, "federated", set(), "CAP", "022", "TRN"),
            ("CAP", True, "absent", set(), "CAP", "246", "CAP"),
            ("ORA", False, "independent", {"CAP"}, "ORA", "245", "ORA"),
            ("TRN", False, "subject", {"CAP", "TRN"}, "ORA", "245", "TRN"),
            ("TRN", False, "federated", {"CAP"}, "TRN", "245", "TRN"),
            ("TRN", False, "federated", {"TRN"}, None, "245", "TRN"),
            ("WBL", False, "absent", {"CAP"}, None, "260", "WBL"),
        )
        for recipient, foothold, status, before, grant, next_event, next_actor in cases:
            with self.subTest(recipient=recipient, foothold=foothold, status=status):
                rt = GriqualandRuntime()
                actor = rt.countries[recipient]
                ora, trn = rt.countries["ORA"], rt.countries["TRN"]
                rt.scopes["root"] = actor
                rt.claimants = set(before)
                rt.global_vars["sb_kimberley_discovery_pending_var"] = 1
                if foothold:
                    rt.countries["CAP"]["states"].append(dict(state_region="s:STATE_NORTHERN_CAPE", num_provinces=1))
                if status == "subject":
                    ora.update(overlord=trn, subject_type="subject_type_sb_boer_confederal_partner")
                    if recipient == "TRN":
                        trn["vars"][PROXY] = 1
                if status in ("absent", "federated"):
                    ora["alive"] = False
                if status == "federated":
                    trn["vars"][FEDERATED] = 1
                self.assertTrue(rt.condition(fields(event("021"))["trigger"], actor))
                rt.effect(fields(event("021"))["immediate"], actor)
                descriptions = fields(fields(event("021"))["desc"])["first_valid"]
                selected = next(fields(entry)["desc"] for _, _, entry in descriptions
                                if rt.condition(fields(entry)["trigger"], actor))
                if foothold:
                    expected = "sb_griqualand_west_021_cap_only_d" if status == "absent" else "sb_griqualand_west.021.d"
                else:
                    expected = (
                        "sb_griqualand_west.021.waterboer_uncontested_d"
                        if recipient == "WBL"
                        else "sb_griqualand_west.021.oranje_uncontested_d"
                    )
                self.assertEqual(expected, selected)
                line = next((line for line in loc.splitlines() if line.lstrip().startswith(selected + ":")), None)
                self.assertIsNotNone(line, selected)
                names = re.findall(r"SCOPE\.sCountry\('([^']+)'\)", line)
                for name in names:
                    self.assertTrue(rt.scopes[name]["alive"], (selected, name))
                self.assertEqual(before, rt.claimants)
                rt.preview = True
                rt.effect(DISCOVER, actor)
                expected_grants = [("add_claim", grant)] if grant else []
                self.assertEqual(expected_grants, [op for op in rt.claim_changes if op[0] == "add_claim"])
                self.assertEqual(before, rt.claimants)
                self.assertEqual([], rt.deliveries)
                self.assertIn("sb_kimberley_discovery_pending_var", rt.global_vars)
                rt.preview = False
                rt.claim_changes.clear()
                rt.effect(DISCOVER, actor)
                self.assertEqual(expected_grants, [op for op in rt.claim_changes if op[0] == "add_claim"])
                self.assertNotIn("sb_kimberley_discovery_pending_var", rt.global_vars)
                self.assertEqual(foothold, "CAP" in rt.claimants)
                if not foothold and status == "subject":
                    self.assertNotIn("TRN", rt.claimants)
                if not foothold and recipient in ("ORA", "TRN"):
                    self.assertIn(PRESSED, actor["vars"])
                    self.assertEqual(recipient == "TRN", PROXY in actor["vars"])
                self.assertEqual([(f"sb_griqualand_west.{next_event}", next_actor)], rt.deliveries)

    def test_held_oranje_discovery_goes_to_the_actual_owner_before_any_claim(self):
        for keeps_land in (True, False):
            with self.subTest(keeps_land=keeps_land):
                rt = GriqualandRuntime()
                ora = rt.countries["ORA"]
                ora["techs"] = {"nitroglycerin"}
                rt.pulse("sb_on_kimberley_yearly_pulse")
                self.assertTrue(rt.deliver("021", "ORA"))
                rt.change_owner("GBR", keeps_land)
                rt.effect(DISCOVER, ora)
                self.assertEqual(set(), rt.claimants)
                self.assertNotIn(PRESSED, ora["vars"])
                self.assertNotIn(DISCOVERED, rt.global_vars)
                self.assertEqual([("sb_griqualand_west.021", "ORA"), ("sb_griqualand_west.027", "GBR")],
                                 rt.deliveries)
                self.assertTrue(rt.deliver("027", "GBR"))
                rt.effect(option("027", "a"), rt.countries["GBR"])
                rt.pulse("sb_on_kimberley_yearly_pulse")
                self.assertIn(DISCOVERED, rt.global_vars)
                self.assertNotIn(DISCOVERY_PENDING, rt.global_vars)
                self.assertEqual(1, rt.kimberley["building_diamond_mine"])
                self.assertEqual(19, rt.kimberley["diamonds"])
                self.assertFalse(rt.queue)

    def test_discarded_cape_dispatch_retries_including_an_undated_old_save(self):
        for old_save in (False, True):
            with self.subTest(old_save=old_save):
                rt = GriqualandRuntime()
                rt.wbl["techs"] = {"mechanical_tools"}
                cape = rt.countries["CAP"]
                cape["states"].append(dict(state_region="s:STATE_NORTHERN_CAPE", num_provinces=1))
                rt.pulse("sb_on_kimberley_yearly_pulse")
                rt.pulse("sb_on_kimberley_yearly_pulse")
                self.assertEqual([("sb_griqualand_west.021", "CAP")], rt.deliveries)
                cape["states"].clear()
                self.assertFalse(rt.deliver("021", "CAP"))
                if old_save:
                    del rt.global_vars[DISCOVERY_WINDOW]
                    del rt.global_expiry[DISCOVERY_WINDOW]
                rt.wbl["techs"].clear()  # The earlier qualification survives a lost courier.
                rt.advance_months(12)
                self.assertIn(DISCOVERY_PENDING, rt.global_vars)
                self.assertNotIn(DISCOVERY_WINDOW, rt.global_vars)
                rt.pulse("sb_on_kimberley_yearly_pulse")
                self.assertTrue(rt.deliver("021", "ORA"))
                rt.effect(DISCOVER, rt.countries["ORA"])
                self.assertTrue(rt.deliver("245", "ORA"))
                self.assertEqual({"ORA"}, rt.claimants)
                self.assertNotIn(DISCOVERY_PENDING, rt.global_vars)
                rt.pulse("sb_on_kimberley_yearly_pulse")
                self.assertFalse(rt.queue)

    def test_lost_title_invalidates_a_queued_demand_and_settles_on_the_monthly_pulse(self):
        rt = GriqualandRuntime()
        rt.wbl["techs"] = {"mechanical_tools"}
        rt.pulse("sb_on_kimberley_yearly_pulse")
        self.assertTrue(rt.deliver("021", "ORA"))
        rt.effect(DISCOVER, rt.countries["ORA"])
        rt.change_owner("GBR", keep_wbl_land=False)
        self.assertFalse(rt.deliver("245", "ORA"))
        # An already-invalid destination must also be discarded at dispatch.
        rt.effect([("trigger_event", "=", [("id", "=", "sb_griqualand_west.245")])], rt.countries["ORA"])
        self.assertFalse(rt.queue)
        for _ in range(2):
            rt.pulse("sb_on_griqualand_west_refusal_contest_monthly_pulse")
        self.assertTrue(rt.deliver("260", "GBR"))
        self.assertEqual(19, rt.kimberley["diamonds"])
        self.assertFalse(rt.queue)
        self.assertNotIn(BOER_VICTORY, rt.global_vars)

    def test_discovery_retries_if_the_new_owner_also_loses_its_open_offer(self):
        rt = GriqualandRuntime()
        rt.wbl["techs"] = {"mechanical_tools"}
        rt.pulse("sb_on_kimberley_yearly_pulse")
        self.assertTrue(rt.deliver("021", "ORA"))
        rt.change_owner("GBR")
        rt.effect(DISCOVER, rt.countries["ORA"])
        self.assertTrue(rt.deliver("027", "GBR"))
        rt.change_owner("TRN", keep_wbl_land=False)
        self.assertTrue(rt.condition(fields(event("027"))["cancellation_trigger"], rt.countries["GBR"]))
        rt.advance_months(12)
        rt.pulse("sb_on_kimberley_yearly_pulse")
        self.assertTrue(rt.deliver("027", "TRN"))
        rt.effect(option("027", "b"), rt.countries["TRN"])
        self.assertEqual(19, rt.kimberley["diamonds"])
        self.assertEqual(1, rt.kimberley["building_diamond_mine"])
        self.assertNotIn(DISCOVERY_PENDING, rt.global_vars)
        self.assertNotIn(DISCOVERY_WINDOW, rt.global_vars)
        self.assertFalse(rt.queue)

    def test_discovery_tooltip_has_no_visible_variable_reads_or_writes(self):
        def visible(nodes):
            for key, _, value in nodes:
                if key in ("hidden_trigger", "hidden_effect", "ai_chance"):
                    continue
                yield key
                if isinstance(value, list):
                    yield from visible(value)
                elif key in EFFECTS or key in TRIGGERS:
                    yield from visible(EFFECTS[key] if key in EFFECTS else TRIGGERS[key])
        keys = set(visible(DISCOVER))
        self.assertIn("add_claim", keys)
        self.assertFalse(any("variable" in key for key in keys))


class WaterboerRefusalTests(unittest.TestCase):
    def test_colonial_cape_refusal_launches_one_locked_play_after_peace(self):
        rt = GriqualandRuntime()
        cape = rt.countries["CAP"]
        cape.update(overlord=rt.countries["GBR"], subject_type="subject_type_colony",
                    aggressive_diplomatic_plays_permitted=False, is_at_war=True)
        rt.claimants.add("CAP")
        rt.demand("cap_annexation", "CAP")
        self.assertTrue(rt.condition(fields(REFUSE)["trigger"], rt.wbl))
        rt.effect(REFUSE, rt.wbl)
        rt.monthly()
        cape.update(is_at_war=False, is_active_in_diplomatic_play=True)
        rt.monthly()
        cape.update(is_active_in_diplomatic_play=False, truces={"WBL"})
        rt.monthly()
        cape["truces"].clear()
        cape["allies"] = {"WBL"}
        rt.monthly()
        self.assertEqual([], rt.attempts)
        self.assertIn(REFUSED, rt.wbl["vars"])
        self.assertIn(PENDING, rt.global_vars)
        cape["allies"].clear()
        rt.monthly()
        rt.monthly()
        play = "dp_sb_griqualand_cap_return_wbl_locked"
        self.assertEqual([("CAP", "WBL", play, "sb_griqualand_story_revoke_claim", [])], rt.attempts)
        self.assertEqual(play, rt.global_vars[BOUND]["type"])
        self.assertNotIn(PENDING, rt.global_vars)
        self.assertNotIn(REFUSED, rt.wbl["vars"])
        self.assertNotIn(SEEDED, rt.global_vars)

    def test_all_acceptance_routes_require_waterboer_to_own_kimberley(self):
        for route, issuer in (("cap_annexation", "CAP"), ("oranje_annexation", "ORA"),
                              ("ora_submission", "ORA"), ("ora_submission", "TRN")):
            for when in ("before delivery", "before choice", "before monthly retry"):
                with self.subTest(route=route, issuer=issuer, when=when):
                    rt = GriqualandRuntime()
                    rt.claimants.add(issuer)
                    rt.dispatch_demand(route, issuer)
                    if when != "before delivery":
                        rt.deliver_demand()
                        self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                    rt.change_owner("GBR")
                    if when == "before delivery":
                        self.assertFalse(rt.deliver("025", "WBL"))
                    elif when == "before choice":
                        self.assertFalse(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                        rt.effect(ACCEPT, rt.wbl)  # Revalidate even an already selected option.
                    rt.monthly()
                    rt.monthly()
                    self.assertTrue(rt.wbl["alive"])
                    self.assertNotIn("overlord", rt.wbl)
                    self.assertEqual([], rt.pact_attempts)
                    self.assertNotIn(CAP_VICTORY, rt.global_vars)
                    self.assertNotIn(BOER_VICTORY, rt.global_vars)
                    self.assertNotIn(PENDING, rt.global_vars)
                    self.assertEqual(19, rt.kimberley["diamonds"])
                    self.assertEqual([("sb_griqualand_west.025", "WBL"), ("sb_griqualand_west.260", "GBR")],
                                     rt.deliveries)

    def test_rejected_cape_annexation_reissues_the_offer_without_seeding_or_credit(self):
        rt = GriqualandRuntime()
        rt.claimants.add("CAP")
        rt.demand("cap_annexation", "CAP")
        rt.reject_annexation = True
        rt.effect(ACCEPT, rt.wbl)
        self.assertIs(rt.wbl, rt.kimberley["owner"])
        self.assertIn(PENDING, rt.global_vars)
        self.assertNotIn(CAP_VICTORY, rt.global_vars)
        self.assertNotIn("sb_bechuanaland_corridor_watch_global_var", rt.global_vars)
        self.assertEqual(0, rt.kimberley["diamonds"])
        rt.monthly()
        rt.deliver_demand()
        rt.reject_annexation = False
        rt.effect(ACCEPT, rt.wbl)
        self.assertIs(rt.countries["CAP"], rt.kimberley["owner"])
        self.assertIn(CAP_VICTORY, rt.global_vars)
        self.assertNotIn(PENDING, rt.global_vars)
        self.assertEqual(19, rt.kimberley["diamonds"])
        self.assertTrue(rt.deliver("260", "CAP"))
        self.assertFalse(rt.queue)

    def test_puppet_created_as_kimberley_changes_hands_cannot_award_boer_victory(self):
        class ContestedPact(GriqualandRuntime):
            def effect(self, nodes, scope, prev=None):
                before = len(self.pact_attempts)
                super().effect(nodes, scope, prev)
                if len(self.pact_attempts) > before and self.kimberley["owner"] is self.wbl:
                    self.change_owner("GBR")

        rt = ContestedPact()
        rt.demand("ora_submission", "ORA")
        self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
        rt.effect(ACCEPT, rt.wbl)
        self.assertIs(rt.countries["ORA"], rt.wbl["overlord"])
        self.assertIs(rt.countries["GBR"], rt.kimberley["owner"])
        self.assertNotIn(BOER_VICTORY, rt.global_vars)
        self.assertNotIn("sb_kimberley_ora_claimant_var", rt.countries["ORA"]["vars"])
        self.assertNotIn(PENDING, rt.global_vars)
        self.assertEqual(19, rt.kimberley["diamonds"])
        self.assertTrue(rt.deliver("260", "GBR"))

    def test_federated_transvaal_can_demand_direct_incorporation_from_243_b(self):
        rt = GriqualandRuntime()
        trn = rt.countries["TRN"]
        trn["vars"][FEDERATED] = 1
        rt.countries["ORA"]["alive"] = False
        rt.claimants.add("TRN")
        rt.scopes = {"root": trn}
        demand = fields(event("243"))
        self.assertTrue(rt.condition(demand["trigger"], trn))
        rt.effect(demand["immediate"], trn)
        choice = option("243", "b")
        self.assertTrue(rt.condition(fields(choice)["trigger"], trn))
        rt.effect(choice, trn)
        self.assertIn(ANNEXATION, rt.wbl["vars"])
        rt.deliver_demand()
        self.assertIs(trn, rt.scopes["sb_oranje_country_scope"])
        self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
        rt.effect(ACCEPT, rt.wbl)
        self.assertIs(trn, rt.kimberley["owner"])
        self.assertIn(BOER_VICTORY, rt.global_vars)
        self.assertEqual(19, rt.kimberley["diamonds"])

    def test_refusal_preview_and_settlement_agree_for_ineligible_boer_claimants(self):
        for issuer in ("ORA", "TRN"):
            for cape_alive in (False, True):
                for reason in ("ineligible protectorate", "unauthorised puppet"):
                    with self.subTest(issuer=issuer, cape_alive=cape_alive, reason=reason):
                        rt = GriqualandRuntime()
                        rt.countries["CAP"]["alive"] = cape_alive
                        claimant = rt.countries[issuer]
                        if reason == "ineligible protectorate":
                            claimant["can_take_wbl_protectorate"] = False
                        else:
                            claimant.update(overlord=rt.countries["GBR"], subject_type=PUPPET,
                                            aggressive_diplomatic_plays_permitted=False)
                        rt.demand("ora_submission", issuer)
                        rt.preview = True
                        rt.effect(REFUSE, rt.wbl)
                        self.assertEqual(["sb_griqualand_west_025_refuse_settle_tt"], rt.tooltips)
                        self.assertEqual(0, rt.kimberley["diamonds"])
                        rt.preview = False
                        rt.effect(REFUSE, rt.wbl)
                        self.assertNotIn(PENDING, rt.global_vars)
                        self.assertNotIn(REFUSED, rt.wbl["vars"])
                        rt.monthly()
                        self.assertNotIn(BOER_VICTORY, rt.global_vars)
                        self.assertIs(rt.wbl, rt.kimberley["owner"])
                        self.assertEqual(19, rt.kimberley["diamonds"])
                        self.assertEqual([], rt.attempts)
                        self.assertTrue(rt.deliver("260", "WBL"))
                        self.assertFalse(rt.queue)

    def test_ineligible_protectorate_demand_ends_after_refusal_including_federation(self):
        for issuer, federate in (("ORA", False), ("TRN", False), ("ORA", True)):
            with self.subTest(issuer=issuer, federate=federate):
                rt = GriqualandRuntime()
                ora, trn = rt.countries["ORA"], rt.countries["TRN"]
                rt.demand("ora_submission", issuer)
                rt.wbl["is_at_war"] = True
                rt.effect(REFUSE, rt.wbl)
                self.assertIn(REFUSED, rt.wbl["vars"])
                if federate:
                    ora.update(overlord=trn, subject_type=CONFEDERAL)
                    rt.scopes = {"root": trn}
                    rt.effect(EFFECTS["sb_griqualand_west_inherit_oranje_federation"], trn)
                    ora["alive"] = False
                claimant = trn if federate else rt.countries[issuer]
                claimant["can_take_wbl_protectorate"] = False  # Puppet eligibility is independent.
                rt.wbl["is_at_war"] = False
                rt.monthly()
                rt.monthly()
                self.assertEqual([], rt.attempts)
                self.assertNotIn(REFUSED, rt.wbl["vars"])
                self.assertNotIn(PENDING, rt.global_vars)
                self.assertNotIn(BOUND, rt.global_vars)
                self.assertNotIn(BOER_VICTORY, rt.global_vars)
                self.assertEqual(19, rt.kimberley["diamonds"])
                self.assertEqual([("sb_griqualand_west.025", "WBL"), ("sb_griqualand_west.260", "WBL")],
                                 rt.deliveries)

    def test_submission_requires_puppet_eligibility_and_a_confirmed_direct_puppet(self):
        for issuer in ("ORA", "TRN"):
            for prior_overlord in (None, "GBR", issuer):
                with self.subTest(issuer=issuer, prior_overlord=prior_overlord):
                    rt = GriqualandRuntime()
                    claimant = rt.countries[issuer]
                    rt.demand("ora_submission", issuer)
                    if issuer == "ORA":
                        claimant.update(overlord=rt.countries["TRN"], subject_type=CONFEDERAL)
                    claimant["can_take_wbl_puppet"] = False
                    self.assertFalse(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                    self.assertTrue(rt.condition(fields(REFUSE)["trigger"], rt.wbl))
                    claimant.pop("overlord", None)
                    claimant.pop("subject_type", None)
                    claimant.update(can_take_wbl_puppet=True, can_take_wbl_protectorate=False)
                    if prior_overlord:
                        rt.wbl.update(overlord=rt.countries[prior_overlord], subject_type=PROTECTORATE)
                        if prior_overlord == "GBR":
                            rt.countries["GBR"]["overlord"] = claimant  # An indirect subject is insufficient.
                    self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                    rt.reject_subject_change = True
                    rt.effect(ACCEPT, rt.wbl)
                    if prior_overlord is None:
                        self.assertEqual([(issuer, "puppet")], rt.pact_attempts)
                    self.assertIs(rt.countries.get(prior_overlord), rt.wbl.get("overlord"))
                    self.assertNotIn(BOER_VICTORY, rt.global_vars)
                    self.assertNotIn("sb_bechuanaland_corridor_watch_global_var", rt.global_vars)
                    self.assertNotIn(f"sb_kimberley_{issuer.lower()}_claimant_var", claimant["vars"])
                    self.assertNotIn(SEEDED, rt.global_vars)
                    self.assertEqual(0, rt.kimberley["diamonds"])
                    self.assertIn(PENDING, rt.global_vars)
                    self.assertIn(f"sb_griqualand_west_{issuer.lower()}_submission_demand_var", rt.wbl["vars"])
                    rt.monthly()
                    self.assertEqual([("sb_griqualand_west.025", "WBL")] * 2, rt.deliveries)
                    rt.deliver_demand()
                    rt.reject_subject_change = False
                    rt.effect(ACCEPT, rt.wbl)
                    rt.monthly()
                    self.assertIs(claimant, rt.wbl["overlord"])
                    self.assertEqual(PUPPET, rt.wbl["subject_type"])
                    self.assertIn(BOER_VICTORY, rt.global_vars)
                    self.assertIn(f"sb_kimberley_{issuer.lower()}_claimant_var", claimant["vars"])
                    self.assertEqual(19, rt.kimberley["diamonds"])
                    self.assertNotIn(PENDING, rt.global_vars)
                    self.assertEqual([("sb_griqualand_west.025", "WBL")] * 2 + [("sb_griqualand_west.260", "WBL")],
                                     rt.deliveries)

    def test_bound_backdown_checks_the_puppet_with_the_play_as_root(self):
        handlers = read(ROOT, "common/on_actions/sb_diplomatic_play_on_action_handlers.txt")
        callback = fields(statements(find_object(handlers, "sb_on_spes_bona_diplo_play_back_down")))["effect"]
        (settlement,) = (node for node in callback if node[0] == "if"
                         and ("has_global_variable", "=", BOUND) in fields(node[2])["limit"])
        for issuer in ("ORA", "TRN"):
            for rejected in (False, True):
                with self.subTest(issuer=issuer, rejected=rejected):
                    rt = GriqualandRuntime()
                    claimant = rt.countries[issuer]
                    rt.demand("ora_submission", issuer)
                    rt.effect(REFUSE, rt.wbl)
                    play = rt.global_vars[BOUND]
                    play.update(initiator=claimant, target=rt.wbl)
                    rt.scopes = {"root": play, "actor": rt.wbl}
                    rt.reject_subject_change = rejected
                    rt.effect([settlement], play)
                    rt.effect([settlement], play)
                    self.assertEqual([(issuer, "puppet")], rt.pact_attempts)
                    self.assertIs(None if rejected else claimant, rt.wbl.get("overlord"))
                    self.assertEqual(not rejected, BOER_VICTORY in rt.global_vars)
                    self.assertNotIn(BOUND, rt.global_vars)
                    self.assertNotIn(PENDING, rt.global_vars)
                    self.assertEqual(19, rt.kimberley["diamonds"])
                    self.assertEqual([("sb_griqualand_west.025", "WBL"), ("sb_griqualand_west.260", "WBL")],
                                     rt.deliveries)

    def test_territorial_refusal_settles_from_kimberley_when_waterboer_keeps_other_land(self):
        for route, issuer in (("cap_annexation", "CAP"), ("oranje_annexation", "ORA")):
            for new_owner in ("CAP", "TRN", "GBR"):
                with self.subTest(route=route, new_owner=new_owner):
                    rt = GriqualandRuntime()
                    rt.claimants.add(issuer)
                    rt.demand(route, issuer)
                    rt.wbl["is_at_war"] = True
                    rt.effect(REFUSE, rt.wbl)
                    self.assertIn(REFUSED, rt.wbl["vars"])
                    rt.wbl["states"] = [dict(state_region=REGION, owner=rt.wbl, num_provinces=1)]
                    rt.kimberley["owner"] = rt.countries[new_owner]
                    rt.countries[new_owner]["states"].append(rt.kimberley)
                    rt.wbl["is_at_war"] = False
                    rt.monthly()
                    rt.monthly()
                    self.assertTrue(rt.wbl["alive"])
                    self.assertIs(rt.wbl, rt.wbl["states"][0]["owner"])
                    self.assertEqual([], rt.attempts)
                    self.assertNotIn(REFUSED, rt.wbl["vars"])
                    self.assertNotIn(PENDING, rt.global_vars)
                    self.assertEqual(new_owner == "CAP", CAP_VICTORY in rt.global_vars)
                    self.assertEqual(new_owner == "TRN", BOER_VICTORY in rt.global_vars)
                    self.assertEqual(19, rt.kimberley["diamonds"])
                    self.assertEqual([("sb_griqualand_west.025", "WBL"), ("sb_griqualand_west.260", new_owner)],
                                     rt.deliveries)

    def test_cape_absent_refusal_names_its_launcher_and_only_boer_partners_can_delegate(self):
        for subject_type in (CONFEDERAL, PRESIDENTIAL, PUPPET):
            with self.subTest(subject_type=subject_type):
                rt = GriqualandRuntime()
                ora, trn = rt.countries["ORA"], rt.countries["TRN"]
                rt.countries["CAP"]["alive"] = False
                rt.dispatch_demand("ora_submission", "ORA")
                ora.update(overlord=trn, subject_type=subject_type, aggressive_diplomatic_plays_permitted=False)
                rt.deliver_demand()
                named_claimant = rt.scopes["sb_demanding_claimant_scope"]
                rt.wbl["is_at_war"] = True
                rt.effect(REFUSE, rt.wbl)
                rt.wbl["is_at_war"] = False
                rt.monthly()
                if subject_type == PUPPET:
                    self.assertEqual([], rt.attempts)
                    self.assertNotIn(BOUND, rt.global_vars)
                    self.assertNotIn(BOER_VICTORY, rt.global_vars)
                else:
                    self.assertIs(trn, named_claimant)
                    self.assertEqual([("TRN", "WBL", "dp_make_protectorate", None, [])], rt.attempts)
                self.assertNotIn(PENDING, rt.global_vars)
                self.assertNotIn(REFUSED, rt.wbl["vars"])

    def test_annexation_resolves_the_same_live_title_for_both_answers(self):
        for claims, beneficiary in (({"TRN"}, "TRN"), ({"ORA", "TRN"}, "ORA")):
            for choice in (ACCEPT, REFUSE):
                with self.subTest(claims=claims, accept=choice is ACCEPT):
                    rt = GriqualandRuntime()
                    rt.countries["TRN"]["vars"][FEDERATED] = 1
                    rt.claimants = set(claims)
                    rt.demand("oranje_annexation", "TRN")
                    rt.countries[beneficiary]["is_at_war"] = True
                    self.assertFalse(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                    rt.countries[beneficiary]["is_at_war"] = False
                    self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                    self.assertIs(rt.countries[beneficiary], rt.scopes["sb_oranje_country_scope"])
                    self.assertIs(rt.countries[beneficiary], rt.scopes["sb_oranje_claimant_scope"])
                    rt.effect(choice, rt.wbl)
                    if choice is ACCEPT:
                        self.assertIs(rt.countries[beneficiary], rt.kimberley["owner"])
                        self.assertEqual(19, rt.kimberley["diamonds"])
                    else:
                        self.assertEqual([(beneficiary, "WBL", "dp_sb_griqualand_oranje_return_wbl_locked",
                                           "sb_griqualand_story_revoke_claim", [])], rt.attempts)

    def test_ordinary_puppet_cannot_delegate_its_territorial_claim_on_retry(self):
        rt = GriqualandRuntime()
        rt.claimants.add("ORA")
        rt.demand("oranje_annexation", "ORA")
        rt.wbl["is_at_war"] = True
        rt.effect(REFUSE, rt.wbl)
        self.assertIn(REFUSED, rt.wbl["vars"])
        rt.countries["ORA"].update(overlord=rt.countries["TRN"], subject_type=PUPPET,
                                   aggressive_diplomatic_plays_permitted=False)
        rt.wbl["is_at_war"] = False
        rt.monthly()
        self.assertEqual([], rt.attempts)
        self.assertNotIn(PENDING, rt.global_vars)
        self.assertNotIn(REFUSED, rt.wbl["vars"])

    def test_held_annexation_offer_reopens_for_a_changed_or_missing_beneficiary(self):
        for change in ("federation", "claim transfer", "replaced country", "missing saved scope"):
            with self.subTest(change=change):
                rt = GriqualandRuntime()
                ora, trn = rt.countries["ORA"], rt.countries["TRN"]
                ora.update(overlord=trn, subject_type=CONFEDERAL)
                rt.claimants.add("ORA")
                rt.demand("oranje_annexation", "TRN")
                self.assertIs(ora, rt.scopes["sb_oranje_country_scope"])
                if change == "missing saved scope":
                    del rt.scopes["sb_oranje_country_scope"]
                    beneficiary = ora
                elif change == "replaced country":
                    # Even a live saved object with the same definition is not the current country.
                    rt.countries["ORA"] = beneficiary = dict(ora, vars={}, states=[])
                else:
                    popup = rt.scopes
                    rt.scopes = {"root": trn}
                    rt.effect(EFFECTS["sb_griqualand_west_inherit_oranje_federation"], trn)
                    ora["alive"] = change != "federation"
                    rt.scopes = popup
                    beneficiary = trn
                rt.effect(ACCEPT, rt.wbl)
                self.assertIs(rt.wbl, rt.kimberley["owner"])
                self.assertNotIn(BOER_VICTORY, rt.global_vars)
                self.assertNotIn(SEEDED, rt.global_vars)
                self.assertIn(PENDING, rt.global_vars)
                self.assertIn(ANNEXATION, rt.wbl["vars"])
                rt.monthly()
                self.assertEqual([("sb_griqualand_west.025", "WBL")] * 2, rt.deliveries)
                rt.deliver_demand()
                self.assertIs(beneficiary, rt.scopes["sb_oranje_country_scope"])
                self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                rt.effect(ACCEPT, rt.wbl)
                self.assertIs(beneficiary, rt.kimberley["owner"])
                self.assertIn(BOER_VICTORY, rt.global_vars)
                self.assertEqual(19, rt.kimberley["diamonds"])
                self.assertNotIn(PENDING, rt.global_vars)

    def test_submission_description_falls_back_without_a_living_saved_cape(self):
        descriptions = fields(fields(event("025"))["desc"])["first_valid"]
        for issuer in ("ORA", "TRN"):
            for cape in ("alive", "absent", "died after delivery"):
                with self.subTest(issuer=issuer, cape=cape):
                    rt = GriqualandRuntime()
                    rt.countries["CAP"]["alive"] = cape != "absent"
                    rt.demand("ora_submission", issuer)
                    rt.countries["CAP"]["alive"] = cape == "alive"
                    desc = next(fields(entry)["desc"] for _, _, entry in descriptions
                                if rt.condition(fields(entry)["trigger"], rt.wbl))
                    self.assertEqual("sb_griqualand_west.025." + ("ora_d" if cape == "alive" else "d"), desc)

    def test_cape_present_submission_names_the_republic_receiving_the_puppet(self):
        rt = GriqualandRuntime()
        ora = rt.countries["ORA"]
        ora.update(overlord=rt.countries["TRN"], subject_type=PRESIDENTIAL, aggressive_diplomatic_plays_permitted=False)
        rt.demand("ora_submission", "ORA")
        self.assertIs(ora, rt.scopes["sb_demanding_claimant_scope"])
        self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
        rt.effect(ACCEPT, rt.wbl)
        self.assertIs(ora, rt.wbl["overlord"])
        self.assertIn("sb_kimberley_ora_claimant_var", ora["vars"])
        self.assertNotIn("sb_kimberley_trn_claimant_var", rt.countries["TRN"]["vars"])

    def test_cape_absent_refusal_reissues_the_offer_for_the_new_launcher(self):
        rt = GriqualandRuntime()
        ora, trn = rt.countries["ORA"], rt.countries["TRN"]
        rt.countries["CAP"]["alive"] = False
        rt.demand("ora_submission", "ORA")
        self.assertIs(ora, rt.scopes["sb_demanding_claimant_scope"])
        ora.update(overlord=trn, subject_type=CONFEDERAL, aggressive_diplomatic_plays_permitted=False)
        rt.preview = True
        rt.effect(REFUSE, rt.wbl)
        self.assertEqual([], rt.tooltips)
        rt.preview = False
        rt.effect(REFUSE, rt.wbl)
        self.assertNotIn(REFUSED, rt.wbl["vars"])
        self.assertEqual([], rt.attempts)
        rt.monthly()
        rt.deliver_demand()
        rt.preview = True
        rt.effect(REFUSE, rt.wbl)
        shown = rt.tooltip_scopes["sb_griqualand_west_025_refuse_boer_tt"]
        self.assertIs(trn, shown["sb_demanding_claimant_scope"])
        self.assertEqual([], rt.attempts)
        rt.preview = False
        rt.effect(REFUSE, rt.wbl)
        self.assertEqual([("TRN", "WBL", "dp_make_protectorate", None, [])], rt.attempts)

    def test_held_offer_reasks_both_answers_after_confederation_or_federation(self):
        for route in ("oranje_annexation", "ora_submission"):
            for choice in (ACCEPT, REFUSE):
                with self.subTest(route=route, accept=choice is ACCEPT):
                    rt = GriqualandRuntime()
                    ora, trn = rt.countries["ORA"], rt.countries["TRN"]
                    rt.claimants.add("ORA")
                    rt.demand(route, "ORA")
                    self.assertIs(ora, rt.scopes["sb_demanding_claimant_scope"])
                    self.assertIs(ora, rt.scopes["sb_oranje_claimant_scope"])
                    ora.update(overlord=trn, subject_type=CONFEDERAL, aggressive_diplomatic_plays_permitted=False)
                    if route == "ora_submission":
                        popup = rt.scopes
                        rt.scopes = {"root": trn}
                        rt.effect(EFFECTS["sb_griqualand_west_inherit_oranje_federation"], trn)
                        ora["alive"] = False
                        rt.scopes = popup
                    self.assertTrue(rt.condition(fields(choice)["trigger"], rt.wbl))
                    rt.effect(choice, rt.wbl)
                    self.assertIs(rt.wbl, rt.kimberley["owner"])
                    self.assertNotIn("overlord", rt.wbl)
                    self.assertNotIn(SEEDED, rt.global_vars)
                    self.assertNotIn(REFUSED, rt.wbl["vars"])
                    self.assertIn(PENDING, rt.global_vars)
                    self.assertEqual([], rt.attempts)
                    rt.monthly()
                    rt.monthly()
                    self.assertEqual([("sb_griqualand_west.025", "WBL")] * 2, rt.deliveries)
                    rt.deliver_demand()
                    self.assertIs(trn, rt.scopes["sb_demanding_claimant_scope"])
                    self.assertIs(trn, rt.scopes["sb_oranje_claimant_scope"])
                    self.assertIs(ora if route == "oranje_annexation" else trn, rt.scopes["sb_oranje_country_scope"])
                    rt.effect(choice, rt.wbl)
                    self.assertNotIn(PENDING, rt.global_vars)
                    if choice is REFUSE:
                        expected = ("dp_sb_griqualand_oranje_independent_return_wbl_proxy_locked"
                                    if route == "oranje_annexation" else "dp_make_protectorate")
                        self.assertEqual([("TRN", "WBL", expected)], [play[:3] for play in rt.attempts])
                    elif route == "oranje_annexation":
                        self.assertIs(ora, rt.kimberley["owner"])
                    else:
                        self.assertIs(trn, rt.wbl["overlord"])
                        self.assertEqual(PUPPET, rt.wbl["subject_type"])

    def test_proxy_annexation_readiness_and_ai_refusal_follow_the_recipient(self):
        rt = GriqualandRuntime()
        ora, trn = rt.countries["ORA"], rt.countries["TRN"]
        ora.update(overlord=trn, subject_type=CONFEDERAL)
        trn.update(is_ai=True, army_power_projection=2)
        rt.wbl["army_power_projection"] = 1
        rt.claimants.add("ORA")
        rt.demand("oranje_annexation", "TRN")
        for busy in ("is_at_war", "is_active_in_diplomatic_play"):
            with self.subTest(busy=busy):
                ora[busy] = True
                self.assertFalse(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                self.assertTrue(rt.condition(fields(REFUSE)["trigger"], rt.wbl))
                chances = fields(REFUSE)["ai_chance"]
                weight = int(fields(chances)["base"]) + sum(
                    int(fields(modifier)["add"]) for key, _, modifier in chances
                    if key == "modifier" and rt.condition(fields(modifier)["trigger"], rt.wbl)
                )
                self.assertGreater(weight, 0)
                ora[busy] = False
        rt.claimants.clear()
        self.assertFalse(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
        rt.claimants.add("ORA")
        self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
        rt.kimberley["owner"] = rt.countries["CAP"]
        self.assertFalse(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))

    def test_failed_annexation_preserves_the_demand_until_kimberley_changes_owner(self):
        for beneficiary in ("ORA", "TRN"):
            with self.subTest(beneficiary=beneficiary):
                rt = GriqualandRuntime()
                ora, trn = rt.countries["ORA"], rt.countries["TRN"]
                if beneficiary == "ORA":
                    ora.update(overlord=trn, subject_type=CONFEDERAL)
                else:
                    ora["alive"] = False
                    trn["vars"][FEDERATED] = 1
                rt.claimants.add(beneficiary)
                rt.wbl["overlord"] = rt.countries["GBR"]
                rt.demand("oranje_annexation", "TRN")
                self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                rt.reject_annexation = True
                rt.effect(ACCEPT, rt.wbl)
                self.assertIs(rt.wbl, rt.kimberley["owner"])
                self.assertTrue(rt.wbl["alive"])
                self.assertIs(rt.countries["GBR"], rt.wbl["overlord"])
                self.assertNotIn(BOER_VICTORY, rt.global_vars)
                self.assertNotIn(SEEDED, rt.global_vars)
                self.assertEqual(0, rt.kimberley["diamonds"])
                self.assertIn(PENDING, rt.global_vars)
                self.assertIn(ANNEXATION, rt.wbl["vars"])
                rt.monthly()
                self.assertEqual([("sb_griqualand_west.025", "WBL")] * 2, rt.deliveries)
                rt.deliver_demand()
                rt.reject_annexation = False
                self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                rt.effect(ACCEPT, rt.wbl)
                self.assertIs(rt.countries[beneficiary], rt.kimberley["owner"])
                self.assertFalse(rt.wbl["alive"])
                self.assertIn(BOER_VICTORY, rt.global_vars)
                self.assertIn(SEEDED, rt.global_vars)
                self.assertEqual(19, rt.kimberley["diamonds"])
                self.assertNotIn(PENDING, rt.global_vars)
                self.assertEqual(("sb_griqualand_west.260", beneficiary), rt.deliveries[-1])

    def test_deferred_proxy_refusal_settles_once_under_waterboers_new_overlord(self):
        for partner, overlord in product((CONFEDERAL, PRESIDENTIAL), ("CAP", "ORA", "TRN", "GBR")):
            with self.subTest(partner=partner, overlord=overlord):
                rt = GriqualandRuntime()
                trn = rt.countries["TRN"]
                rt.countries["ORA"].update(overlord=trn, subject_type=partner)
                rt.claimants.add("ORA")
                rt.demand("oranje_annexation", "TRN")
                rt.wbl["is_at_war"] = True
                rt.effect(REFUSE, rt.wbl)
                self.assertIn(PENDING, rt.global_vars)
                rt.wbl["is_at_war"] = False
                # A failed launch can leave the story's independence marker behind.
                rt.reject_creation = True
                rt.monthly()
                self.assertIn("sb_griqualand_west_wbl_independent_var", rt.wbl["vars"])
                rt.reject_creation = False
                rt.wbl["overlord"] = rt.countries[overlord]
                rt.wbl["subject_type"] = PROTECTORATE
                rt.monthly()
                rt.monthly()
                self.assertEqual(1, len(rt.attempts))
                self.assertIs(rt.countries[overlord], rt.wbl["overlord"])
                self.assertNotIn(PENDING, rt.global_vars)
                self.assertNotIn(REFUSED, rt.wbl["vars"])
                self.assertNotIn(ANNEXATION, rt.wbl["vars"])
                self.assertNotIn("sb_griqualand_west_wbl_independent_var", rt.wbl["vars"])
                self.assertNotIn(BOUND, rt.global_vars)
                self.assertNotIn(LEASE, trn["vars"])
                self.assertEqual(overlord == "CAP", CAP_VICTORY in rt.global_vars)
                self.assertEqual(overlord in ("ORA", "TRN"), BOER_VICTORY in rt.global_vars)
                self.assertEqual(overlord == "ORA", "sb_kimberley_ora_claimant_var" in rt.countries["ORA"]["vars"])
                self.assertEqual(overlord == "TRN", "sb_kimberley_trn_claimant_var" in trn["vars"])
                self.assertEqual(19, rt.kimberley["diamonds"])
                self.assertEqual([("sb_griqualand_west.025", "WBL"), ("sb_griqualand_west.260", "WBL")],
                                 rt.deliveries)

    def test_deferred_submission_uses_an_eligible_confederal_senior_partner(self):
        partner = fields(statements(child(read(ROOT, "common/subject_types/sb_subject_types.txt"), CONFEDERAL)))
        for permitted, can_take_subject in ((True, True), (False, True), (True, False)):
            with self.subTest(permitted=permitted, can_take_subject=can_take_subject):
                rt = GriqualandRuntime()
                ora, trn = rt.countries["ORA"], rt.countries["TRN"]
                rt.demand("ora_submission", "ORA")
                ora["is_at_war"] = True
                rt.effect(REFUSE, rt.wbl)
                self.assertIn(REFUSED, rt.wbl["vars"])
                ora.update(overlord=trn, subject_type=CONFEDERAL, is_at_war=False,
                           aggressive_diplomatic_plays_permitted=partner["can_start_own_diplomatic_plays"] == "yes")
                trn.update(aggressive_diplomatic_plays_permitted=permitted,
                           can_take_wbl_protectorate=can_take_subject, is_active_in_diplomatic_play=True)
                rt.monthly()
                self.assertEqual([], rt.attempts)
                if permitted and can_take_subject:
                    self.assertIn(PENDING, rt.global_vars)
                trn["is_active_in_diplomatic_play"] = False
                rt.monthly()
                rt.monthly()
                if permitted and can_take_subject:
                    self.assertEqual([("TRN", "WBL", "dp_make_protectorate", None, [])], rt.attempts)
                    self.assertIn(BOUND, rt.global_vars)
                else:
                    self.assertEqual([], rt.attempts)
                    self.assertNotIn(BOUND, rt.global_vars)
                    self.assertNotIn(BOER_VICTORY, rt.global_vars)
                self.assertNotIn(PENDING, rt.global_vars)
                self.assertNotIn(REFUSED, rt.wbl["vars"])

    def test_annexation_delivery_names_the_country_receiving_the_return_state_goal(self):
        for federated in (False, True):
            with self.subTest(federated=federated):
                rt = GriqualandRuntime()
                ora, trn = rt.countries["ORA"], rt.countries["TRN"]
                ora.update(overlord=trn, subject_type=CONFEDERAL)
                trn["vars"][PROXY] = 1
                rt.claimants.add("ORA")
                rt.dispatch_demand("oranje_annexation", "TRN")
                rt.effect(EFFECTS["sb_griqualand_west_save_country_loc_scopes"], trn)
                self.assertIs(ora, rt.scopes["sb_oranje_country_scope"])
                if federated:
                    rt.effect(EFFECTS["sb_griqualand_west_inherit_oranje_federation"], trn)
                    ora["alive"] = False
                rt.deliver_demand()
                self.assertIs(trn if federated else ora, rt.scopes["sb_oranje_country_scope"])
                self.assertIs(trn, rt.scopes["sb_oranje_claimant_scope"])
                rt.preview = True
                rt.effect(REFUSE, rt.wbl)
                self.assertEqual(["sb_griqualand_west_025_refuse_oranje_annexation_tt"], rt.tooltips)
                rt.preview = False
                rt.effect(REFUSE, rt.wbl)
                expected = ("dp_sb_griqualand_oranje_return_wbl_locked" if federated
                            else "dp_sb_griqualand_oranje_independent_return_wbl_proxy_locked")
                self.assertEqual(expected, rt.global_vars[BOUND]["type"])

    def test_cape_absent_refusal_previews_the_decision_and_launches_only_when_idle(self):
        for leader in ("ORA", "TRN"):
            for busy_party in (None, leader, "WBL"):
                with self.subTest(leader=leader, busy_party=busy_party):
                    rt = GriqualandRuntime()
                    rt.countries["CAP"]["alive"] = False
                    rt.demand("ora_submission", leader)
                    if busy_party:
                        rt.countries[busy_party]["is_at_war"] = True
                    rt.preview = True
                    rt.effect(REFUSE, rt.wbl)
                    self.assertEqual(["sb_griqualand_west_025_refuse_boer_tt"], rt.tooltips)
                    self.assertEqual([], rt.attempts)
                    self.assertNotIn(REFUSED, rt.wbl["vars"])
                    rt.preview = False
                    rt.effect(REFUSE, rt.wbl)
                    if busy_party:
                        self.assertIn(REFUSED, rt.wbl["vars"])
                        self.assertIn(PENDING, rt.global_vars)
                        self.assertEqual([], rt.attempts)
                        rt.countries[busy_party]["is_at_war"] = False
                    rt.monthly()
                    self.assertEqual([(leader, "WBL", "dp_make_protectorate", None, [])], rt.attempts)
                    self.assertNotIn(PENDING, rt.global_vars)

    def test_busy_parties_and_failed_creation_keep_the_same_refusal_until_bound(self):
        cases = (
            ("cap_annexation", "CAP", "CAP", "dp_sb_griqualand_cap_return_wbl_locked"),
            ("ora_submission", "ORA", "ORA", "dp_make_protectorate"),
            ("ora_submission", "TRN", "TRN", "dp_make_protectorate"),
            ("oranje_annexation", "ORA", "ORA", "dp_sb_griqualand_oranje_return_wbl_locked"),
            ("oranje_annexation", "TRN", "ORA", "dp_sb_griqualand_oranje_independent_return_wbl_proxy_locked"),
            ("oranje_annexation", "TRN", "TRN", "dp_sb_griqualand_oranje_return_wbl_locked"),
        )
        for route, leader, title, play in cases:
            with self.subTest(route=route, leader=leader, title=title):
                rt = GriqualandRuntime()
                initiator = rt.countries[leader]
                rt.claimants.add(title)
                proxy = title != leader
                if proxy:
                    rt.countries["ORA"].update(overlord=initiator, subject_type=CONFEDERAL)
                    initiator["vars"][PROXY] = 1
                if route == "oranje_annexation" and title == "TRN":
                    rt.countries["ORA"]["alive"] = False
                    initiator["vars"][FEDERATED] = 1
                rt.demand(route, leader)
                initiator["is_at_war"] = True
                # A peaceful subject Oranje can still receive an accepted annexation.
                self.assertEqual(proxy, rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                self.assertTrue(rt.condition(fields(REFUSE)["trigger"], rt.wbl))
                rt.effect(REFUSE, rt.wbl)
                self.assertIn(REFUSED, rt.wbl["vars"])
                self.assertIn(PENDING, rt.global_vars)
                self.assertNotIn(LEASE, initiator["vars"])
                self.assertFalse(rt.condition(fields(event("025"))["trigger"], rt.wbl))
                self.assertFalse(rt.condition(fields(REFUSE)["trigger"], rt.wbl))
                self.assertFalse(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
                for party in (initiator, rt.wbl):
                    for busy in ("is_at_war", "is_active_in_diplomatic_play"):
                        party[busy] = True
                        rt.monthly()
                        party[busy] = False
                if proxy:
                    rt.countries["ORA"]["is_at_war"] = True
                    rt.monthly()
                    rt.countries["ORA"]["is_at_war"] = False
                initiator["truces"] = {"WBL"}
                rt.monthly()
                self.assertEqual([], rt.attempts)
                initiator["truces"].clear()
                rt.monthly("GBR")  # The elected coordinator is WBL.
                self.assertEqual([], rt.attempts)
                rt.reject_creation = True
                rt.monthly()
                self.assertIn(REFUSED, rt.wbl["vars"])
                self.assertIn(PENDING, rt.global_vars)
                self.assertNotIn(BOUND, rt.global_vars)
                self.assertNotIn(LEASE, initiator["vars"])
                rt.reject_creation = False
                # The helper must still target WBL if a foreign country owns the outer scope.
                rt.scopes = {"root": rt.countries["GBR"]}
                rt.effect(EFFECTS["sb_griqualand_recover_ingress_delivery"], rt.scopes["root"])
                rt.monthly()
                revoke = "sb_revoke_oranje_griqualand_claim" if proxy else "sb_griqualand_story_revoke_claim"
                expected = (leader, "WBL", play, None if play == "dp_make_protectorate" else revoke,
                            ["c:ORA"] if proxy else [])
                self.assertEqual([expected, expected], rt.attempts)
                self.assertEqual(play, rt.global_vars[BOUND]["type"])
                self.assertNotIn(REFUSED, rt.wbl["vars"])
                self.assertNotIn(LEASE, initiator["vars"])
                self.assertNotIn(PENDING, rt.global_vars)
                self.assertEqual([("sb_griqualand_west.025", "WBL")], rt.deliveries)

    def test_only_available_ai_option_has_positive_weight_against_an_ai_claimant(self):
        rt = GriqualandRuntime()
        cap = rt.countries["CAP"]
        cap.update(is_ai=True, army_power_projection=2)
        cap["relations:root"] = 40
        rt.wbl.update(army_power_projection=1, is_in_same_power_bloc=cap)
        rt.claimants.add("CAP")
        rt.demand("cap_annexation", "CAP")
        chances = fields(REFUSE)["ai_chance"]
        for busy in (False, True):
            cap["is_at_war"] = busy
            weight = int(fields(chances)["base"])
            for key, _, modifier in chances:
                if key == "modifier" and rt.condition(fields(modifier)["trigger"], rt.wbl):
                    weight += int(fields(modifier)["add"])
            self.assertEqual(busy, weight > 0)

    def test_federation_during_a_refused_oranje_demand_transfers_the_pending_play(self):
        rt = GriqualandRuntime()
        ora, trn = rt.countries["ORA"], rt.countries["TRN"]
        rt.claimants.add("ORA")
        rt.demand("oranje_annexation", "ORA")
        ora["is_at_war"] = True
        rt.effect(REFUSE, rt.wbl)
        ora.update(overlord=trn, subject_type="subject_type_sb_boer_confederal_partner")
        rt.scopes = {"root": trn}
        rt.effect(EFFECTS["sb_griqualand_west_inherit_oranje_federation"], trn)
        ora["alive"] = False
        rt.monthly()
        self.assertEqual([("TRN", "WBL", "dp_sb_griqualand_oranje_return_wbl_locked",
                           "sb_griqualand_story_revoke_claim", [])], rt.attempts)
        self.assertNotIn(PENDING, rt.global_vars)

    def test_idle_claimant_starts_immediately_and_lost_title_reconciles(self):
        rt = GriqualandRuntime()
        rt.claimants.add("CAP")
        rt.demand("cap_annexation", "CAP")
        self.assertTrue(rt.condition(fields(ACCEPT)["trigger"], rt.wbl))
        rt.effect(REFUSE, rt.wbl)
        self.assertEqual(1, len(rt.attempts))
        self.assertIn(BOUND, rt.global_vars)

        rt = GriqualandRuntime()
        rt.claimants.add("CAP")
        rt.demand("cap_annexation", "CAP")
        rt.countries["CAP"]["is_at_war"] = True
        rt.effect(REFUSE, rt.wbl)
        rt.claimants.clear()
        rt.monthly()
        self.assertNotIn(REFUSED, rt.wbl["vars"])
        self.assertNotIn(PENDING, rt.global_vars)
        self.assertEqual([], rt.attempts)
        self.assertEqual([("sb_griqualand_west.025", "WBL"), ("sb_griqualand_west.260", "WBL")], rt.deliveries)
