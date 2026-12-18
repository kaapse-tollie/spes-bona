"""Regression tests for Bechuanaland Corridor British power-bloc victory and invalidation edge cases."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
import unittest

from tests.je_outcomes import outcome_field
from tests.test_klip_river_colonial_delivery import expression
from tests.test_v022b_union_and_federation import SettlementRuntime
from tests.test_zulu_frontier_followup import block, field as clause
from tools.validate import extract_braced


ROOT = Path(__file__).resolve().parents[1]
TRIGGERS_PATH = "common/scripted_triggers/sb_bechuanaland_corridor_triggers.txt"
EFFECTS_PATH = "common/scripted_effects/sb_bechuanaland_corridor_effects.txt"
KIMBERLEY_PATH = "common/scripted_effects/sb_warren_kimberley_effects.txt"
JE_PATH = "common/journal_entries/1-11_sb_bechuanaland_corridor.txt"
EVENTS_PATH = "events/sb_bechuanaland_corridor_events.txt"
BUTTONS_PATH = "common/scripted_buttons/sb_bechuanaland_corridor_buttons.txt"
ON_ACTIONS_PATH = "common/on_actions/sb_diplomatic_play_on_action_handlers.txt"
CUSTOM_LOC_PATH = "common/customizable_localization/sb_bechuanaland_corridor_custom_loc.txt"
LOC_PATH = "localization/english/sb_bechuanaland_corridor_l_english.yml"


def text(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8-sig")


def object_block(rel_path: str, name: str) -> str:
    source = text(rel_path)
    match = re.search(rf"^{re.escape(name)}\s*=\s*\{{", source, re.MULTILINE)
    if match is None:
        raise AssertionError(f"{name} is not defined in {rel_path}")
    return extract_braced(source, match.start())


@dataclass
class Country:
    tag: str
    alive: bool = True
    overlord: str | None = None
    subject_type: str | None = None
    power_bloc: str | None = None
    is_power_bloc_leader: bool = False
    primary_cultures: set[str] = field(default_factory=set)
    country_type: str = "recognized"
    country_rank: str = "rank_value:minor_power"
    variables: set[str] = field(default_factory=set)
    owned_states: dict[str, int] = field(default_factory=dict)  # region -> provinces
    claims: set[str] = field(default_factory=set)


@dataclass
class World:
    countries: dict[str, Country]
    container_exists: bool = True
    container_vars: set[str] = field(default_factory=set)
    container_scopes: dict[str, str] = field(default_factory=dict)  # var -> country tag
    container_state_scopes: dict[str, tuple[str, str, int]] = field(default_factory=dict)  # var -> (tag, region, provs)
    container_lists: dict[str, set[str]] = field(default_factory=dict)
    global_vars: set[str] = field(default_factory=set)
    province_owners: dict[str, str] = field(default_factory=dict)  # prov -> tag

    def overlord_of(self, tag: str) -> Country | None:
        c = self.countries.get(tag)
        if not c or not c.alive or not c.overlord:
            return None
        ov = self.countries.get(c.overlord)
        return ov if ov and ov.alive else None

    def top_overlord_of(self, tag: str) -> Country | None:
        seen = set()
        cur = self.overlord_of(tag)
        last = cur
        while cur is not None and cur.tag not in seen:
            seen.add(cur.tag)
            last = cur
            cur = self.overlord_of(cur.tag)
        return last

    def is_subject_of(self, sub_tag: str, master_tag: str) -> bool:
        seen = set()
        cur = self.overlord_of(sub_tag)
        while cur is not None and cur.tag not in seen:
            if cur.tag == master_tag:
                return True
            seen.add(cur.tag)
            cur = self.overlord_of(cur.tag)
        return False


class TriggerEvaluator:
    """Evaluates real scripted triggers parsed from Bechuanaland JE and trigger files.

    Matches Clausewitz semantics including multi-child NOT == NOR.
    """

    def __init__(self) -> None:
        self._cache: dict[str, list] = {}
        self._je_outcomes: dict[str, list] = {}

    def nodes(self, name: str) -> list:
        if name not in self._cache:
            path = (TRIGGERS_PATH if name.startswith("sb_bechuanaland_")
                    else "common/scripted_triggers/sb_dutch_settler_triggers.txt")
            self._cache[name] = expression(object_block(path, name))
        return self._cache[name]

    def eval_trigger(self, name: str, world: World, scope: Country | str | None = None, prev_scope: Country | str | None = None) -> bool:
        return self._eval_list(self.nodes(name), world, scope, prev_scope)

    def eval_je_outcomes(self, world: World) -> dict[str, bool]:
        if not self._je_outcomes:
            journal = object_block(JE_PATH, "je_sb_bechuanaland_corridor")
            for kind in ("complete", "fail", "invalid"):
                self._je_outcomes[kind] = expression(outcome_field(journal, kind, "trigger"))
        return {
            kind: self._eval_list(nodes, world, None, None)
            for kind, nodes in self._je_outcomes.items()
        }

    def _eval_list(
        self,
        items: list,
        world: World,
        scope: Country | str | None,
        prev_scope: Country | str | None = None,
    ) -> bool:
        branch_matched = False
        for k, v in items:
            if k == "trigger_if":
                limit = [lv for lk, lv in v if lk == "limit"][0]
                body = [(bk, bv) for bk, bv in v if bk != "limit"]
                if self._eval_list(limit, world, scope, prev_scope):
                    branch_matched = True
                    if not self._eval_list(body, world, scope, prev_scope):
                        return False
                else:
                    branch_matched = False
                continue
            if k == "trigger_else_if":
                if not branch_matched:
                    limit = [lv for lk, lv in v if lk == "limit"][0]
                    body = [(bk, bv) for bk, bv in v if bk != "limit"]
                    if self._eval_list(limit, world, scope, prev_scope):
                        branch_matched = True
                        if not self._eval_list(body, world, scope, prev_scope):
                            return False
                continue
            if k == "trigger_else":
                if not branch_matched:
                    if not self._eval_list(v, world, scope, prev_scope):
                        return False
                branch_matched = False
                continue
            branch_matched = False
            if not self._eval_item(k, v, world, scope, prev_scope):
                return False
        return True

    def _eval_item(
        self,
        key: str,
        value,
        world: World,
        scope: Country | str | None,
        prev_scope: Country | str | None = None,
    ) -> bool:
        if key == "AND":
            return self._eval_list(value, world, scope, prev_scope)
        if key == "OR":
            return any(self._eval_item(k, v, world, scope, prev_scope) for k, v in value)
        if key in ("NOT", "NOR"):
            # Clausewitz NOT with multiple children is NOR: false if any child is true.
            return not any(self._eval_item(k, v, world, scope, prev_scope) for k, v in value)
        if key == "always":
            return value == "yes"
        if key == "custom_tooltip":
            return self._eval_list(
                [(k, v) for k, v in value if k != "text"], world, scope, prev_scope
            )
        if key == "container_exists":
            return world.container_exists and value == "sb_bechuanaland_corridor_state"
        if key == "container:sb_bechuanaland_corridor_state":
            if not world.container_exists:
                return False
            return self._eval_list(value, world, "CONTAINER", scope)
        if key.startswith("container:sb_bechuanaland_corridor_state.var:"):
            if not world.container_exists:
                return False
            var_name = key.removeprefix("container:sb_bechuanaland_corridor_state.var:")
            if var_name in world.container_state_scopes:
                owner_tag, region, provs = world.container_state_scopes[var_name]
                owner_c = world.countries.get(owner_tag)
                if owner_c is None or not owner_c.alive:
                    return False
                return self._eval_list(value, world, (owner_c, region, provs), scope)
            tag = world.container_scopes.get(var_name)
            if tag is None:
                return False
            target = world.countries.get(tag)
            if target is None or not target.alive:
                return False
            return self._eval_list(value, world, target, scope)
        if key == "has_variable":
            if scope == "CONTAINER":
                return (
                    value in world.container_vars
                    or value in world.container_scopes
                    or value in world.container_state_scopes
                )
            assert isinstance(scope, Country)
            return value in scope.variables
        if key == "has_global_variable":
            return value in world.global_vars
        if key == "exists" and value.startswith("c:"):
            target = world.countries.get(value.removeprefix("c:"))
            return target is not None and target.alive
        if key.startswith("c:"):
            tag = key.removeprefix("c:")
            target = world.countries.get(tag)
            if target is None or not target.alive:
                return False
            return self._eval_list(value, world, target, scope)
        if key.startswith("s:"):
            region = key.removeprefix("s:")
            return self._eval_list(value, world, f"REGION:{region}", scope)
        if key.startswith("p:") and key.endswith(".state.owner"):
            prov = key.removeprefix("p:").removesuffix(".state.owner")
            owner_tag = world.province_owners.get(prov)
            if value == "THIS":
                assert isinstance(scope, Country)
                return owner_tag == scope.tag
            return owner_tag == value.removeprefix("c:")
        if key == "overlord":
            assert isinstance(scope, Country)
            ov = world.overlord_of(scope.tag)
            return ov is not None and self._eval_list(value, world, ov, scope)
        if key == "top_overlord":
            assert isinstance(scope, Country)
            tov = world.top_overlord_of(scope.tag)
            return tov is not None and self._eval_list(value, world, tov, scope)
        if key == "any_country":
            return any(
                self._eval_list(value, world, c, scope)
                for c in world.countries.values()
                if c.alive
            )
        if key == "any_in_list":
            var_name = [v for k, v in value if k == "variable"][0]
            rest = [(k, v) for k, v in value if k != "variable"]
            members = world.container_lists.get(var_name, set())
            return any(
                self._eval_list(rest, world, world.countries[t], scope)
                for t in members
                if t in world.countries and world.countries[t].alive
            )
        if key == "any_scope_state":
            if isinstance(scope, Country):
                return any(
                    self._eval_list(value, world, (scope, region, provs), scope)
                    for region, provs in scope.owned_states.items()
                )
            if isinstance(scope, str) and scope.startswith("REGION:"):
                region = scope.removeprefix("REGION:")
                states = [
                    (c, region, c.owned_states[region])
                    for c in world.countries.values()
                    if c.alive and region in c.owned_states
                ]
                return any(self._eval_list(value, world, st, scope) for st in states)
            raise AssertionError(f"Unsupported any_scope_state scope: {scope!r}")
        if key == "owner":
            assert isinstance(scope, tuple)
            if isinstance(value, list):
                return self._eval_list(value, world, scope[0], scope)
            if isinstance(value, str) and value.startswith("container:sb_bechuanaland_corridor_state.var:"):
                var_name = value.removeprefix("container:sb_bechuanaland_corridor_state.var:")
                return scope[0].tag == world.container_scopes.get(var_name)
            return scope[0].tag == value.removeprefix("c:")
        if key == "state_region":
            assert isinstance(scope, tuple)
            return scope[1] == value.removeprefix("s:")
        if key in ("num_provinces", "num_provinces >="):
            assert isinstance(scope, tuple)
            return scope[2] >= int(value)
        if key == "this":
            assert isinstance(scope, Country)
            if value.lower() == "prev":
                assert isinstance(prev_scope, Country)
                return scope.tag == prev_scope.tag
            if value.startswith("container:sb_bechuanaland_corridor_state.var:"):
                var_name = value.removeprefix("container:sb_bechuanaland_corridor_state.var:")
                return scope.tag == world.container_scopes.get(var_name)
            return scope.tag == value.removeprefix("c:")
        if key == "country_definition":
            assert isinstance(scope, Country)
            return scope.tag == value.removeprefix("cd:")
        if key == "country_has_primary_culture":
            assert isinstance(scope, Country)
            return value.removeprefix("cu:") in scope.primary_cultures
        if key == "country_rank":
            assert isinstance(scope, Country)
            return scope.country_rank == value
        if key == "is_country_type":
            assert isinstance(scope, Country)
            return scope.country_type == value
        if key == "is_country_alive":
            assert isinstance(scope, Country)
            return scope.alive == (value == "yes")
        if key == "is_subject":
            assert isinstance(scope, Country)
            return (world.overlord_of(scope.tag) is not None) == (value == "yes")
        if key == "is_subject_of":
            assert isinstance(scope, Country)
            return world.is_subject_of(scope.tag, value.removeprefix("c:"))
        if key == "is_direct_subject_of":
            assert isinstance(scope, Country)
            ov = world.overlord_of(scope.tag)
            if value.lower() == "prev":
                assert isinstance(prev_scope, Country)
                return ov is not None and ov.tag == prev_scope.tag
            if value.startswith("container:sb_bechuanaland_corridor_state.var:"):
                var_name = value.removeprefix("container:sb_bechuanaland_corridor_state.var:")
                return ov is not None and ov.tag == world.container_scopes.get(var_name)
            return ov is not None and ov.tag == value.removeprefix("c:")
        if key == "is_subject_type":
            assert isinstance(scope, Country)
            return scope.subject_type == value
        if key == "is_power_bloc_leader":
            assert isinstance(scope, Country)
            return scope.is_power_bloc_leader == (value == "yes")
        if key == "is_in_same_power_bloc":
            assert isinstance(scope, Country)
            other = world.countries.get(value.removeprefix("c:"))
            return (
                other is not None
                and other.alive
                and scope.power_bloc is not None
                and scope.power_bloc == other.power_bloc
            )
        if key == "has_claim":
            assert isinstance(scope, Country)
            return value.removeprefix("s:") in scope.claims
        if key == "owns_entire_state_region":
            assert isinstance(scope, Country)
            holders = [
                c.tag
                for c in world.countries.values()
                if c.alive and c.owned_states.get(value, 0) >= 1
            ]
            return holders == [scope.tag]
        if (key.startswith("sb_bechuanaland_") or key == "sb_has_boer_or_afrikaner_primary") and value == "yes":
            return self.eval_trigger(key, world, scope, prev_scope)
        raise AssertionError(f"Unhandled trigger key {key!r} = {value!r} in scope {scope!r}")


def base_world() -> World:
    return World(
        countries={
            "GBR": Country("GBR", power_bloc="PB_GBR", is_power_bloc_leader=True, primary_cultures={"british"}),
            "CAP": Country(
                "CAP",
                overlord="GBR",
                subject_type="subject_type_sb_responsible_colony",
                power_bloc="PB_GBR",
                primary_cultures={"british"},
                owned_states={"STATE_GRIQUALAND_WEST": 6, "STATE_BECHUANALAND": 5},
                claims={"STATE_BECHUANALAND", "STATE_GRIQUALAND_WEST"},
            ),
            "TRN": Country(
                "TRN",
                primary_cultures={"boer"},
                variables={"sb_transvaal_unity_resolved_var"},
                owned_states={"STATE_TRANSVAAL": 10, "STATE_EAST_TRANSVAAL": 5, "STATE_NORTHERN_TRANSVAAL": 5},
            ),
            "ORA": Country("ORA", primary_cultures={"boer"}),
            "SGO": Country(
                "SGO",
                overlord="TRN",
                subject_type="subject_type_vassal",
                primary_cultures={"boer"},
                owned_states={"STATE_BECHUANALAND": 3},
            ),
            "SWA": Country("SWA", overlord="GER", subject_type="subject_type_colony", power_bloc="PB_GER"),
            "GER": Country(
                "GER",
                power_bloc="PB_GER",
                is_power_bloc_leader=True,
                country_rank="rank_value:great_power",
            ),
            "LZO": Country("LZO"),
        },
        container_exists=True,
        container_vars=set(),
        container_scopes={"sb_bechuanaland_swa_overlord_scope": "GER"},
        global_vars={"sb_bechuanaland_corridor_open_global_var"},
        province_owners={
            "x773A13": "LZO",
            "x4401C5": "LZO",
            "x3D4350": "LZO",
            "x6001D0": "LZO",
            "x0DDFB8": "LZO",
        },
    )


class BechuanalandPowerBlocAndInvalidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ev = TriggerEvaluator()

    def test_blossoming_nationhood_excludes_cape_and_albany_with_boer_primary_culture(self):
        failure = expression(object_block(
            "common/scripted_effects/sb_eastern_sphere_effects.txt", "sb_imperial_confederation_fail_scheme"
        ))
        modifier = "sb_boer_blossoming_nationhood"
        (grant,) = [body for key, body in dict(failure)["if"]
                    if key == "every_country" and ("add_modifier", [("name", modifier)]) in body]
        limit = dict(grant)["limit"].copy()
        # Each candidate is a live, independent participant receiving the award for the first time.
        for prerequisite in [
            ("sb_is_imperial_confederation_participant", "yes"),
            ("is_country_alive", "yes"),
            ("NOT", [("sb_is_imperial_confederation_level_1_british_subject", "yes")]),
            ("NOT", [("has_modifier", modifier)]),
        ]:
            limit.remove(prerequisite)
        for tag, cultures, qualifies in (
            ("TRN", {"boer"}, True),
            ("ORA", {"boer"}, True),
            ("ORA", {"afrikaner"}, True),
            ("ORA", {"cape_dutch"}, False),
            ("TRN", {"british", "afrikaner"}, False),
            ("TRN", {"anglo_african", "afrikaner"}, False),
            ("CAP", {"afrikaner"}, False),
            ("ABY", {"afrikaner"}, False),
            ("TRN", {"boer", "anglo_african"}, False),
            ("CAP", {"anglo_african"}, False),
            ("CAP", {"boer"}, False),
            ("CAP", {"anglo_african", "boer"}, False),
            ("ABY", {"boer"}, False),
            ("ABY", {"british", "boer"}, False),
        ):
            with self.subTest(tag=tag, cultures=cultures):
                country = Country(tag, primary_cultures=cultures)
                self.assertEqual(qualifies, self.ev._eval_list(limit, World({tag: country}), country))

    def test_sgo_overlord_in_british_power_bloc_is_british_victory_not_invalidation(self):
        # Exact autosave scenario: SGO is a vassal of TRN and TRN enters GBR's power bloc.
        w = base_world()
        w.countries["TRN"].power_bloc = "PB_GBR"
        w.countries["SGO"].power_bloc = "PB_GBR"

        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_sgo_in_british_power_bloc", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_is_third_party_subject", w))
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_british_power_bloc_victory_met", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_boer_actor", w, w.countries["TRN"]))
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_sgo_overlord_in_british_bloc_without_sgo_bloc_propagation_still_counts(self):
        w = base_world()
        w.countries["TRN"].power_bloc = "PB_GBR"
        w.countries["SGO"].power_bloc = None

        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_sgo_in_british_power_bloc", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_is_third_party_subject", w))
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_indirect_boer_confederal_chain_sgo_ora_trn_and_warren_cancellation(self):
        # SGO -> ORA -> TRN outside Britain's bloc must NOT invalidate as third-party,
        # and active Warren / Caprivi windows must evaluate TRUE before TRN joins Britain's bloc.
        w = base_world()
        w.countries["ORA"].overlord = "TRN"
        w.countries["ORA"].subject_type = "subject_type_sb_boer_confederal_partner"
        w.countries["SGO"].overlord = "ORA"
        w.container_vars.update(
            {
                "sb_bechuanaland_warren_cap_source_var",
                "sb_bechuanaland_crisis_decision_pending_var",
                "sb_bechuanaland_caprivi_decision_pending_var",
            }
        )
        w.container_scopes["sb_bechuanaland_warren_defender_scope"] = "ORA"
        w.container_scopes["sb_warren_bechuanaland_owner"] = "SGO"
        w.container_scopes["sb_bechuanaland_caprivi_requester_scope"] = "GER"
        w.container_state_scopes["sb_warren_bechuanaland_state"] = ("SGO", "STATE_BECHUANALAND", 3)

        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_is_third_party_subject", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_in_british_power_bloc", w))
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_warren_demand_is_current", w))
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_caprivi_decision_window_is_valid", w))
        self.assertEqual({"complete": False, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

        # When top overlord TRN joins Britain's power bloc, Britain wins AND ORA's open Warren / Caprivi windows cancel.
        w.countries["TRN"].power_bloc = "PB_GBR"
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_sgo_in_british_power_bloc", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_is_third_party_subject", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_warren_demand_is_current", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_caprivi_decision_window_is_valid", w))
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_trigger_else_chaining_and_cap_as_swa_overlord_subject(self):
        # Verify trigger_if / trigger_else chaining evaluates CAP as GER's subject cleanly.
        w = base_world()
        w.countries["CAP"].overlord = "GER"
        w.countries["CAP"].power_bloc = "PB_GER"

        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_cap_is_swa_overlord_subject", w))
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_cap_is_non_british_swa_overlord_subject", w))

    def test_overlord_aligned_ora_corridor_holder_counts_as_british_sphere_victory(self):
        # SGO dead, ORA is confederal subject of TRN, TRN is in Britain's power bloc (without bloc propagation to ORA).
        w = base_world()
        w.countries["SGO"].alive = False
        w.countries["ORA"].overlord = "TRN"
        w.countries["ORA"].subject_type = "subject_type_sb_boer_confederal_partner"
        w.countries["ORA"].owned_states["STATE_BECHUANALAND"] = 4
        w.countries["TRN"].power_bloc = "PB_GBR"
        w.countries["ORA"].power_bloc = None
        w.countries["ORA"].variables.add("sb_kimberley_ora_claimant_var")

        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_is_unaligned_boer_country", w, w.countries["ORA"]))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_boer_actor", w, w.countries["ORA"]))
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_boer_corridor_in_british_sphere", w))
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_british_power_bloc_victory_met", w))
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_indirect_british_bloc_subject_boer_excluded_from_boer_actor_and_warren_button(self):
        # TRN/ORA subject of a third-party British power-bloc member (without direct bloc propagation)
        # must NOT qualify as Boer actor, Warren sphere holder, or current Warren defender.
        w = base_world()
        w.countries["POR"] = Country("POR", power_bloc="PB_GBR", country_rank="rank_value:minor_power")
        w.countries["ORA"].overlord = "POR"
        w.countries["ORA"].power_bloc = None
        w.countries["TRN"].overlord = "POR"
        w.countries["TRN"].power_bloc = None
        w.countries["TRN"].owned_states["STATE_BECHUANALAND"] = 4
        w.countries["SGO"].power_bloc = None
        w.container_vars.update(
            {
                "sb_bechuanaland_warren_cap_source_var",
                "sb_bechuanaland_crisis_decision_pending_var",
            }
        )
        w.container_scopes["sb_bechuanaland_warren_defender_scope"] = "TRN"
        w.container_scopes["sb_warren_bechuanaland_owner"] = "TRN"
        w.container_state_scopes["sb_warren_bechuanaland_state"] = ("TRN", "STATE_BECHUANALAND", 4)

        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_is_unaligned_boer_country", w, w.countries["ORA"]))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_boer_actor", w, w.countries["ORA"]))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_boer_actor", w, w.countries["TRN"]))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_warren_sphere_holds_both_regions", w, w.countries["TRN"]))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_warren_demand_is_current", w))

    def test_caprivi_window_rejects_sponsor_swap_on_original_requester(self):
        w = base_world()
        w.container_vars.update(
            {
                "sb_bechuanaland_crisis_decision_pending_var",
                "sb_bechuanaland_caprivi_decision_pending_var",
            }
        )
        w.container_scopes["sb_bechuanaland_caprivi_requester_scope"] = "GER"
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_caprivi_decision_window_is_valid", w))

        # SWA changes overlord from GER to FRA mid-window -> requester GER is no longer active sponsor.
        w.countries["FRA"] = Country("FRA", power_bloc="PB_FRA", is_power_bloc_leader=True, country_rank="rank_value:great_power")
        w.countries["SWA"].overlord = "FRA"
        w.container_scopes["sb_bechuanaland_swa_overlord_scope"] = "FRA"
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_caprivi_decision_window_is_valid", w))

    def test_trn_civil_war_does_not_invalidate_sgo_or_award_unearned_british_victory(self):
        # Case A: SGO alive under TRN, TRN loses a Transvaal core fragment -> no invalidation, no British victory.
        w = base_world()
        w.countries["TRN"].variables.clear()
        w.countries["TRN"].owned_states = {"STATE_TRANSVAAL": 5}
        w.countries["REV"] = Country("REV", primary_cultures={"boer"}, owned_states={"STATE_TRANSVAAL": 5})

        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_boer_actor", w, w.countries["TRN"]))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_is_third_party_subject", w))
        self.assertEqual({"complete": False, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

        # Case B: SGO dead, SWA removed (boers_vs_britain mode), unaligned TRN holds Bechuanaland & suffers civil war.
        w.countries["SGO"].alive = False
        w.countries["SWA"].alive = False
        w.countries["TRN"].owned_states["STATE_BECHUANALAND"] = 3
        w.container_vars.add("sb_bechuanaland_boers_vs_britain_mode_var")
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_british_power_bloc_victory_met", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_british_unopposed_collapse_met", w))
        self.assertEqual({"complete": False, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_unaligned_non_claimant_ora_holding_corridor_blocks_british_sphere_victory(self):
        # Aligned TRN owns 1 Bechuanaland province, unaligned ORA (no Kimberley flag) owns 7 provinces.
        w = base_world()
        w.countries["SGO"].alive = False
        w.countries["CAP"].owned_states = {"STATE_GRIQUALAND_WEST": 6}
        w.countries["TRN"].power_bloc = "PB_GBR"
        w.countries["TRN"].owned_states["STATE_BECHUANALAND"] = 1
        w.countries["ORA"].owned_states["STATE_BECHUANALAND"] = 7

        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_boer_corridor_in_british_sphere", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_british_power_bloc_victory_met", w))
        self.assertEqual({"complete": False, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_independent_sgo_in_british_power_bloc_is_british_victory_not_boer_actor(self):
        w = base_world()
        w.countries["SGO"].overlord = None
        w.countries["SGO"].subject_type = None
        w.countries["SGO"].power_bloc = "PB_GBR"
        w.countries["SGO"].owned_states = {"STATE_BECHUANALAND": 8}
        w.countries["CAP"].owned_states = {"STATE_GRIQUALAND_WEST": 6}

        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_boer_actor", w, w.countries["SGO"]))
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_sgo_in_british_power_bloc", w))
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_direct_british_subject_sgo_keeps_event_035_route(self):
        w = base_world()
        w.countries["SGO"].overlord = "GBR"
        w.countries["SGO"].power_bloc = "PB_GBR"

        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_sgo_is_british_subject", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_in_british_power_bloc", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_is_third_party_subject", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_warren_demand_is_current", w))

    def test_genuine_third_party_subject_still_invalidates_unless_in_british_bloc(self):
        w = base_world()
        w.countries["FRA"] = Country("FRA", power_bloc="PB_FRA", is_power_bloc_leader=True)
        w.countries["SGO"].overlord = "FRA"
        w.countries["SGO"].power_bloc = "PB_FRA"

        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_sgo_is_third_party_subject", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_in_british_power_bloc", w))

        # If SGO's third-party overlord is itself in Britain's power bloc, Britain wins.
        w.countries["POR"] = Country("POR", power_bloc="PB_GBR")
        w.countries["SGO"].overlord = "POR"
        w.countries["SGO"].power_bloc = "PB_GBR"
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_sgo_in_british_power_bloc", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_is_third_party_subject", w))
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_shared_non_british_power_bloc_does_not_trigger_british_victory(self):
        w = base_world()
        w.countries["FRA"] = Country("FRA", power_bloc="PB_FRA", is_power_bloc_leader=True)
        w.countries["GBR"].is_power_bloc_leader = False
        w.countries["GBR"].power_bloc = "PB_FRA"
        w.countries["TRN"].power_bloc = "PB_FRA"
        w.countries["SGO"].power_bloc = "PB_FRA"

        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_in_british_power_bloc", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_british_power_bloc_victory_met", w))
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_sgo_is_third_party_subject", w))

    def test_boer_corridor_holder_entering_british_sphere_without_sgo_awards_british_victory(self):
        w = base_world()
        w.countries["SGO"].alive = False
        w.countries["TRN"].owned_states["STATE_BECHUANALAND"] = 3
        w.countries["TRN"].power_bloc = "PB_GBR"

        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_boer_corridor_in_british_sphere", w))
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_british_power_bloc_victory_met", w))
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_boers_vs_britain_unopposed_collapse_does_not_falsely_light_bloc_tooltip(self):
        w = base_world()
        w.countries["SGO"].alive = False
        w.countries["TRN"].alive = False
        w.countries["ORA"].alive = False
        w.container_vars.add("sb_bechuanaland_boers_vs_britain_mode_var")

        # Nobody joined Britain's power bloc: bloc trigger is False, unopposed collapse is True -> Outcome 1 wins!
        self.assertFalse(self.ev.eval_trigger("sb_bechuanaland_british_power_bloc_victory_met", w))
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_british_unopposed_collapse_met", w))
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_je_outcomes_are_mutually_exclusive_when_saf_forms_or_cape_is_lost(self):
        # 1) Independent CAP controlling both regions -> ONLY invalid_outcome is true.
        w1 = base_world()
        w1.countries["SGO"].alive = False
        w1.countries["CAP"].overlord = None
        w1.countries["CAP"].owned_states = {"STATE_GRIQUALAND_WEST": 6, "STATE_BECHUANALAND": 8}
        self.assertEqual({"complete": False, "fail": False, "invalid": True}, self.ev.eval_je_outcomes(w1))

        # 2) Dead CAP after GBR inherited both regions -> ONLY invalid_outcome is true.
        w2 = base_world()
        w2.countries["SGO"].alive = False
        w2.countries["CAP"].alive = False
        w2.countries["GBR"].owned_states = {"STATE_GRIQUALAND_WEST": 6, "STATE_BECHUANALAND": 8}
        self.assertEqual({"complete": False, "fail": False, "invalid": True}, self.ev.eval_je_outcomes(w2))

        # 3) SAF formed while CAP/GBR held both regions -> ONLY invalid_outcome is true.
        w3 = base_world()
        w3.countries["SGO"].alive = False
        w3.countries["CAP"].owned_states = {"STATE_GRIQUALAND_WEST": 6, "STATE_BECHUANALAND": 8}
        w3.countries["SAF"] = Country("SAF", overlord="GBR")
        self.assertEqual({"complete": False, "fail": False, "invalid": True}, self.ev.eval_je_outcomes(w3))

        # 4) SAF formed while independent SGO holds all of Bechuanaland -> ONLY invalid_outcome is true.
        w4 = base_world()
        w4.countries["SGO"].overlord = None
        w4.countries["SGO"].owned_states = {"STATE_BECHUANALAND": 8}
        w4.countries["CAP"].owned_states = {"STATE_GRIQUALAND_WEST": 6}
        w4.countries["SAF"] = Country("SAF", overlord="GBR")
        self.assertEqual({"complete": False, "fail": False, "invalid": True}, self.ev.eval_je_outcomes(w4))

        # 5) Durable British settlement finished before JE tick (container destroyed) -> ONLY complete is true.
        w5 = base_world()
        w5.container_exists = False
        w5.global_vars = {
            "sb_bechuanaland_corridor_resolved_global_var",
            "sb_bechuanaland_terminal_outcome_british_global_var",
        }
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w5))

        # 6) Durable Boer settlement finished before JE tick (container destroyed) -> ONLY fail is true.
        w6 = base_world()
        w6.container_exists = False
        w6.global_vars = {
            "sb_bechuanaland_corridor_resolved_global_var",
            "sb_bechuanaland_terminal_outcome_boer_global_var",
        }
        self.assertEqual({"complete": False, "fail": True, "invalid": False}, self.ev.eval_je_outcomes(w6))

    def test_split_cap_gbr_control_of_bechuanaland_and_direct_gbr_griqualand(self):
        w = base_world()
        w.countries["SGO"].alive = False
        w.countries["CAP"].owned_states = {"STATE_BECHUANALAND": 5}
        w.countries["GBR"].owned_states = {"STATE_BECHUANALAND": 3, "STATE_GRIQUALAND_WEST": 6}

        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_cap_controls_nw_corridor", w))
        self.assertTrue(self.ev.eval_trigger("sb_bechuanaland_cap_controls_griqualand_west", w))
        self.assertEqual({"complete": True, "fail": False, "invalid": False}, self.ev.eval_je_outcomes(w))

    def test_040_only_calls_subject_helpers_for_living_tsw_and_still_finishes(self):
        event = block(EVENTS_PATH, "sb_bechuanaland_corridor.040")
        apply = "sb_bechuanaland_apply_british_settlement"
        settlement = block(EFFECTS_PATH, apply)
        ready = "sb_bechuanaland_british_settlement_ready_var"
        for lord in ("GBR", "CAP"):
            for status in ("alive", "dead", "absent"):
                with self.subTest(lord=lord, status=status):
                    rt = SettlementRuntime()
                    gbr = rt.scopes["root"] = rt.country_for("GBR", alive=True)
                    rt.country_for("CAP", alive=True)
                    if status != "absent":
                        rt.country_for("TSW", alive=status == "alive")
                    rt.global_vars["sb_bechuanaland_corridor_open_global_var"] = 1
                    state = rt.containers["sb_bechuanaland_corridor_state"] = {
                        "vars": dict(sb_bechuanaland_british_victory_var=1, sb_bechuanaland_british_settlement_pending_var=1)
                    }
                    for gate, result in (("sb_cap_is_responsible_or_dominion", True),
                                         ("sb_bechuanaland_cap_hardline_for_botswana", lord == "GBR"),
                                         ("sb_cap_has_liberal_franchise_route", True),
                                         ("sb_pink_map_precedes_bechuanaland", True)):
                        rt.triggers[gate] = [("always", "=", "yes" if result else "no")]
                    liberal = "sb_bechuanaland_cap_liberal_botswana_route"
                    rt.triggers[liberal] = block(TRIGGERS_PATH, liberal)
                    self.assertTrue(rt.condition(clause(event, "trigger"), gbr))
                    self.assertIn((apply, "=", "yes"), rt.branches(clause(event, "option"), gbr))
                    calls = []
                    for node in rt.branches(settlement, gbr):
                        key = node[0]
                        if key.startswith("sb_bechuanaland_make_tsw_subject_of_"):
                            calls.append(key)
                            self.assertEqual("alive", status)
                            # Model a successful pact, then execute the actual readiness check.
                            rt.refs["c:TSW"].update(overlord=rt.refs["c:" + lord], is_subject_type="subject_type_puppet")
                        elif key.startswith("sb_bechuanaland_"):
                            calls.append(key)
                        elif key != "every_country":  # No Boer subjects in this fixture.
                            rt.effect([node], gbr)
                    expected = ["sb_bechuanaland_make_tsw_subject_of_" + lord.lower()] if status == "alive" else []
                    self.assertEqual(expected + ["sb_bechuanaland_record_british_terminal_outcome",
                                                 "sb_bechuanaland_cleanup_corridor_crisis"], calls)
                    self.assertIn("sb_bechuanaland_corridor_resolved_global_var", rt.global_vars)
                    self.assertNotIn(ready, state["vars"])

    def test_041_transfers_only_tsw_splits_even_after_sta_absorbs_tsw(self):
        event = block(EVENTS_PATH, "sb_bechuanaland_corridor.041")
        apply = "sb_bechuanaland_apply_boer_swa_settlement"
        transfer = "sb_bechuanaland_transfer_tsw_corridor_to_root"
        helper = block(EFFECTS_PATH, transfer)
        split = clause(clause(helper, "s:STATE_BECHUANALAND"), "every_scope_state")
        for score in (-1, 0, 1):
            rt = SettlementRuntime()
            gbr = rt.scopes["root"] = rt.country_for("GBR", alive=True)
            claimant = rt.scopes["sb_bechuanaland_boer_claimant_scope"] = rt.country_for("TRN", alive=True)
            sta = rt.country_for("STA", alive=True)
            tsw = rt.country_for("TSW", alive=True)
            rt.global_vars["sb_bechuanaland_corridor_open_global_var"] = 1
            rt.containers["sb_bechuanaland_corridor_state"] = {
                "vars": dict(sb_bechuanaland_boer_swa_settlement_pending_var=1,
                             sb_bechuanaland_boer_swa_victory_var=1, sb_bechuanaland_influence_score_var=score)
            }
            rt.triggers["sb_pink_map_precedes_bechuanaland"] = [("always", "=", "yes")]
            self.assertTrue(rt.condition(clause(event, "trigger"), gbr))
            choice = clause(clause(event, "option"), "hidden_effect")
            self.assertEqual([(apply, "=", "yes")], list(rt.branches(choice, gbr)))
            routes = [v for k, _, v in rt.branches(block(EFFECTS_PATH, apply), gbr) if k == "hidden_effect"]
            if score < 0:
                self.assertEqual([], routes)
                continue
            route, = routes
            (recipient, _, calls), = route
            self.assertEqual([(transfer, "=", "yes")], calls)
            rt.scopes[clause(helper, "save_temporary_scope_as")] = rt.ref(recipient, gbr)
            for alive in (True, False):
                tsw["alive"] = alive
                owners = [sta, tsw if alive else sta, gbr]
                for i, owner in enumerate(owners):
                    state = {"owner": owner}
                    if rt.condition(clause(split, "limit"), state):
                        owners[i] = rt.ref(clause(split, "set_state_owner"), state)
                self.assertEqual([sta, claimant if alive else sta, gbr], owners)

    def test_lifecycle_ordering_war_end_caprivi_settlement_safety_and_je_presentation(self):
        lifecycle = object_block(EFFECTS_PATH, "sb_bechuanaland_handle_post_open_lifecycle")
        self.assertLess(
            lifecycle.index("sb_bechuanaland_british_power_bloc_victory_met = yes"),
            lifecycle.index("sb_bechuanaland_sgo_is_third_party_subject = yes"),
        )
        self.assertIn("sb_bechuanaland_british_unopposed_collapse_met = yes", lifecycle)
        self.assertIn("NOT = { c:SWA ?= { is_country_alive = yes } }", lifecycle)
        self.assertIn("sb_bechuanaland_boer_swa_settlement_recipient_scope", lifecycle)

        backdown = object_block(EFFECTS_PATH, "sb_bechuanaland_handle_crisis_backdown")
        resolve = object_block(EFFECTS_PATH, "sb_bechuanaland_resolve_crisis_war_at_end")
        # Both endpoints use the same political precedence and transfer predicates.
        self.assertIn("sb_bechuanaland_resolve_crisis_war_at_end = yes", backdown)
        self.assertIn("sb_bechuanaland_sgo_in_british_power_bloc = yes", resolve)
        self.assertIn("sb_bechuanaland_boer_corridor_in_british_sphere = yes", resolve)
        self.assertIn("sb_bechuanaland_swa_to_gbr_goal_added_var", resolve)
        self.assertIn("c:SWA ?= { is_country_alive = yes is_direct_subject_of = c:GBR }", resolve)
        self.assertGreaterEqual(resolve.count("c:CAP ?= { is_country_alive = yes is_subject_of = c:GBR }"), 1)
        # Unopposed collapse during war awards British victory instead of falling through to .042.
        self.assertLess(
            resolve.index("NOT = { any_country = { sb_bechuanaland_is_unaligned_boer_republic = yes } }"),
            resolve.index("sb_bechuanaland_queue_unresolved_settlement_event = yes"),
        )
        self.assertLess(
            resolve.index("sb_bechuanaland_sgo_in_british_power_bloc = yes"),
            resolve.index("sb_bechuanaland_invalidate_for_third_party_sgo = yes"),
        )
        self.assertLess(
            resolve.index("sb_bechuanaland_queue_sgo_annexation_offer = yes"),
            resolve.index("sb_bechuanaland_queue_unresolved_settlement_event = yes"),
        )

        # Failed Warren launch must NOT call unresolved settlement (.042) and wipe Botswana claims.
        self.assertNotIn("sb_bechuanaland_queue_unresolved_settlement_event", object_block(KIMBERLEY_PATH, "sb_bechuanaland_launch_kimberley_warren"))
        self.assertNotIn("sb_bechuanaland_queue_unresolved_settlement_event", object_block(EFFECTS_PATH, "sb_bechuanaland_start_cap_sgo_annex_war"))

        # Leases for 3-month events (.030/.031/.035/.040/.041) must outlive 3 months.
        caprivi_res = object_block(EFFECTS_PATH, "sb_bechuanaland_reserve_caprivi_decision")
        self.assertIn("months = 4", caprivi_res)
        self.assertNotIn("days = 30", caprivi_res)
        self.assertIn("months = 4", object_block(EFFECTS_PATH, "sb_bechuanaland_queue_sgo_annexation_offer"))
        self.assertIn("months = 4", object_block(EFFECTS_PATH, "sb_bechuanaland_queue_british_settlement_once"))
        self.assertIn("months = 4", object_block(EFFECTS_PATH, "sb_bechuanaland_queue_boer_swa_settlement_event"))

        # Caprivi requester scope is saved on the button, dispatched in .030.b, and cleared on reset.
        self.assertIn("sb_bechuanaland_caprivi_requester_scope", object_block(BUTTONS_PATH, "je_sb_bechuanaland_demand_caprivi_button"))
        self.assertIn("sb_bechuanaland_caprivi_requester_scope", object_block(EVENTS_PATH, "sb_bechuanaland_corridor.030"))
        self.assertIn("sb_bechuanaland_caprivi_requester_scope", object_block(EFFECTS_PATH, "sb_bechuanaland_reset_caprivi_attempt_country_flags"))

        # .013 ai_chance maps script values through literal scripted_modifier steps (1.15.3 requires a literal in add =).
        ev013 = object_block(EVENTS_PATH, "sb_bechuanaland_corridor.013")
        ev013_compact = re.sub(r"\s+", " ", ev013)
        self.assertIn("sb_ai_weight_from_percent = { VALUE = sb_warren_boer_yield_weight }", ev013_compact)
        self.assertIn("sb_ai_weight_from_percent = { VALUE = sb_warren_boer_stand_firm_weight }", ev013_compact)
        self.assertNotIn("add = sb_warren_", ev013_compact)
        for key, opt_body in expression(ev013):
            if key == "option":
                for okey, oval in opt_body:
                    if okey == "ai_chance":
                        for akey, aval in oval:
                            if akey == "modifier":
                                for mkey, mval in aval:
                                    if mkey == "add":
                                        self.assertFalse(isinstance(mval, list), "1.15.3 ai_chance add must be a literal number")
                                        int(mval)
        ai_macro = object_block("common/scripted_modifiers/sb_ai_weight_modifiers.txt", "sb_ai_weight_from_percent")
        ai_macro_nodes = expression(ai_macro)
        self.assertEqual(100, len(ai_macro_nodes))
        for mkey, mbody in ai_macro_nodes:
            self.assertEqual("modifier", mkey)
            adds = [v for k, v in mbody if k == "add"]
            self.assertEqual(1, len(adds))
            self.assertFalse(isinstance(adds[0], list), "1.15.3 ai_chance add must be a literal number")
            self.assertEqual(1, int(adds[0]))

        # Boer network rebuild requires unaligned-Boer check on all 3 insertion paths (rejects British-bloc subjects).
        rebuild_boer = object_block(EFFECTS_PATH, "sb_bechuanaland_mark_current_boer_network")
        self.assertGreaterEqual(rebuild_boer.count("sb_bechuanaland_is_unaligned_boer_country = yes"), 3)
        self.assertNotIn("NOT = { is_in_same_power_bloc = c:GBR }", rebuild_boer)

        # .031 guards against sponsor swap before charging infamy.
        ev031 = object_block(EVENTS_PATH, "sb_bechuanaland_corridor.031")
        self.assertIn("NOT = { sb_bechuanaland_swa_active_sponsor = yes }", ev031)
        self.assertGreaterEqual(ev031.count("sb_bechuanaland_swa_active_sponsor = yes"), 4)

        # Peaceful British takeover of SWA captures outgoing sponsor before refresh and removes it on mode entry.
        refresh = object_block(EFFECTS_PATH, "sb_bechuanaland_refresh_influence_scopes")
        enter_bvb = object_block(EFFECTS_PATH, "sb_bechuanaland_enter_boers_vs_britain_mode")
        self.assertIn("sb_bechuanaland_outgoing_swa_overlord_scope", refresh)
        self.assertIn("sb_bechuanaland_outgoing_swa_overlord_scope", enter_bvb)
        self.assertIn("remove_involved_country = scope:sb_bechuanaland_removed_outgoing_swa_overlord", enter_bvb)

        # Independent SGO and sole-ORA claimants snapshot before settlement; tie flag & SWA arbiter snapshot are preserved.
        boer_snapshot = object_block(EFFECTS_PATH, "sb_bechuanaland_snapshot_boer_swa_settlement_actors")
        boer_record = object_block(EFFECTS_PATH, "sb_bechuanaland_record_boer_swa_terminal_outcome")
        boer_apply = object_block(EFFECTS_PATH, "sb_bechuanaland_apply_boer_swa_settlement")
        self.assertIn("sb_bechuanaland_settled_boer_claimant_scope", boer_snapshot)
        self.assertIn("sb_bechuanaland_settled_boer_claimant_scope", boer_record)
        self.assertIn("sb_bechuanaland_settled_boer_claimant_scope", boer_apply)
        self.assertIn("sb_bechuanaland_terminal_outcome_tied_global_var", boer_record)
        self.assertIn("sb_bechuanaland_terminal_outcome_tied_global_var", object_block(EFFECTS_PATH, "sb_bechuanaland_clear_pink_map_terminal_state"))
        self.assertIn("sb_bechuanaland_settled_swa_arbiter_scope", boer_record)
        self.assertIn("sb_bechuanaland_settled_influence_score_var", boer_apply)

        # .041 negative-score preview falls back cleanly when SWA is unavailable or British.
        ev041 = object_block(EVENTS_PATH, "sb_bechuanaland_corridor.041")
        self.assertIn("sb_bechuanaland_corridor_041_swa_sponsor_settlement_tt", ev041)

        # British settlement must not deadlock when TSW or CAP is dead, nor if GBR dies before .040.
        british_settlement = object_block(EFFECTS_PATH, "sb_bechuanaland_apply_british_settlement")
        self.assertGreaterEqual(british_settlement.count("NOT = { c:TSW ?= { is_country_alive = yes } }"), 2)
        self.assertIn("sb_bechuanaland_apply_british_settlement = yes", object_block(EFFECTS_PATH, "sb_bechuanaland_queue_british_settlement_once"))

        # Outcome 3 (invalid) preserves SAF Botswana claim transfer order; Outcome 2 preview handles post-cleanup state & exact ties.
        journal = object_block(JE_PATH, "je_sb_bechuanaland_corridor")
        invalid_effect = outcome_field(journal, "invalid", "effect")
        self.assertLess(
            invalid_effect.index("sb_bechuanaland_handle_post_open_lifecycle = yes"),
            invalid_effect.index("sb_bechuanaland_remove_british_botswana_claim = yes"),
        )
        fail_preview = outcome_field(journal, "fail", "event_outcome_desc")
        self.assertIn("has_global_variable = sb_bechuanaland_terminal_outcome_boer_global_var", fail_preview)
        self.assertIn("NOT = { has_global_variable = sb_bechuanaland_terminal_outcome_tied_global_var }", fail_preview)
        self.assertIn("has_global_variable = sb_bechuanaland_terminal_outcome_swa_global_var", fail_preview)

        # Subject status on_action also reacts immediately when TRN, ORA, or CAP changes subject status.
        subject_hook = object_block(ON_ACTIONS_PATH, "sb_on_bechuanaland_subject_status_changed")
        for tag in ("SGO", "SWA", "TRN", "ORA", "CAP"):
            self.assertIn(f"country_definition = cd:{tag}", subject_hook)

        # Progress-bar hover tooltips use global country scopes (JournalEntry datacontext is absent there).
        loc_src = text(LOC_PATH)
        for key in (
            "sb_bechuanaland_influence_boer_in_swa_bloc",
            "sb_bechuanaland_influence_swa_investment_rights",
            "sb_bechuanaland_influence_swa_mutual_trade",
            "sb_bechuanaland_influence_swa_military_aid",
            "sb_bechuanaland_influence_swa_boer_relations_cordial",
            "sb_bechuanaland_influence_swa_boer_relations_friendly",
            "sb_bechuanaland_influence_swa_boer_relations_hostile",
        ):
            line = next(l for l in loc_src.splitlines() if l.strip().startswith(key + ":"))
            self.assertNotIn("JournalEntry.MakeScope", line)
            self.assertIn("GetGlobalVariable('sb_bechuanaland_", line)
        self.assertIn("sb_bechuanaland_boer_actor_global_scope", refresh)
        self.assertIn("sb_bechuanaland_swa_overlord_global_scope", refresh)

        # British-subject ORA receives transfer_subject or liberate_subject in corridor DPs.
        pkg = object_block(EFFECTS_PATH, "sb_bechuanaland_mark_current_british_subject_package")
        self.assertIn("country_definition = cd:ORA", pkg)
        early_boer = object_block(EFFECTS_PATH, "sb_bechuanaland_add_early_boer_war_secondary_goals")
        self.assertIn("target_country = c:ORA", early_boer)
        self.assertIn("type = transfer_subject", early_boer)
        self.assertIn("type = liberate_subject", early_boer)
        for play_fn in (
            "sb_bechuanaland_configure_direct_crisis_play",
            "sb_bechuanaland_configure_warren_direct_crisis_play",
            "sb_bechuanaland_configure_proxy_crisis_play",
            "sb_bechuanaland_configure_warren_proxy_crisis_play",
        ):
            self.assertIn("type = liberate_subject", object_block(EFFECTS_PATH, play_fn))

        # Landing TSW in British settlement transfers remaining TSW/decentralised STATE_BECHUANALAND to CAP.
        self.assertIn("sb_bechuanaland_transfer_remaining_corridor_to_cap = yes", object_block(EFFECTS_PATH, "sb_bechuanaland_make_tsw_subject_of_gbr"))
        self.assertIn("sb_bechuanaland_transfer_remaining_corridor_to_cap = yes", object_block(EFFECTS_PATH, "sb_bechuanaland_make_tsw_subject_of_cap"))

        # Every Bechuanaland corridor static modifier declares an explicit icon.
        corr_mods = text("common/static_modifiers/sb_bechuanaland_corridor_modifiers.txt")
        for mod_name in (
            "sb_bechuanaland_crisis_support",
            "sb_bechuanaland_finance_boer_settlers_cost",
            "sb_bechuanaland_financed_boer_settlement",
            "sb_bechuanaland_interior_trade_mission_cost",
            "sb_bechuanaland_interior_trade_missions",
            "sb_bechuanaland_interior_trade_missions_colonial_growth",
            "sb_bechuanaland_crisis_support_cost",
        ):
            self.assertIn("icon = ", object_block("common/static_modifiers/sb_bechuanaland_corridor_modifiers.txt", mod_name))

        # Imperial Confederation failure event must not clear sb_imperial_confederation_scheme_failed_var or stack Blossoming Nationhood.
        confed_fail = object_block("common/scripted_effects/sb_eastern_sphere_effects.txt", "sb_imperial_confederation_fail_scheme")
        self.assertIn("NOT = { has_modifier = sb_boer_blossoming_nationhood }", confed_fail)
        self.assertIn("NOT = { has_global_variable = sb_imperial_confederation_scheme_resolved_var }", confed_fail)
        confed_ev051 = object_block("events/sb_imperial_confederation_events.txt", "sb_imperial_confederation.051")
        self.assertNotIn("remove_global_variable = sb_imperial_confederation_scheme_failed_var", confed_ev051)
        self.assertIn("sb_imperial_confederation_failure_notice_done_var", confed_ev051)

        # Localisation highlights SGO / overlord in Britain's power bloc and provides non-British SWA removal & sponsor fallback text.
        loc = text(LOC_PATH)
        self.assertIn("je_sb_bechuanaland_corridor_british_power_bloc_victory_tt:0", loc)
        self.assertIn("[concept_overlord]", loc)
        self.assertIn("[concept_power_bloc]", loc)
        self.assertIn("je_sb_bechuanaland_corridor_reason_boers_vs_britain_no_swa:0", loc)
        self.assertIn("sb_bechuanaland_corridor.013.f_boers_only_no_swa:", loc)
        self.assertIn("sb_bechuanaland_corridor_041_swa_sponsor_settlement_tt:0", loc)
        self.assertIn("sb_bechuanaland_boer_actor_name_loc", text(CUSTOM_LOC_PATH))


if __name__ == "__main__":
    unittest.main()
