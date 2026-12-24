"""Execute the gold gates and their registered callbacks on split-state ownership fixtures."""
from collections import Counter
import unittest

from tests.test_resource_rework_implementation import COAL, EXPECTED_CONFIGURED, GOLD, fields
from tests.test_zulu_court_politics import CourtRuntime, definitions, with_parameters


EFFECTS = definitions("common/scripted_effects/sb_resource_technology_gates_effects.txt")
HOOKS = definitions("common/on_actions/sb_mineral_discoveries_on_actions.txt")
REPAIR = definitions("common/on_actions/sb_save_repairs.txt")["sb_on_repair_0_23_13_records"]
HANDLERS = {
    "on_game_started_after_lobby": "sb_on_mineral_discoveries_game_started",
    "on_acquired_technology": "sb_on_mineral_discoveries_acquired_technology",
    "on_state_owner_change": "sb_on_mineral_discoveries_state_owner_change",
    "on_state_created": "sb_on_mineral_discoveries_state_owner_change",
    "on_monthly_pulse": "sb_on_gold_gates_monthly_pulse",
}
GOLD_STAGES = (
    ("STATE_BECHUANALAND", "nitroglycerin", 2, "sb_resource_bechuanaland_gold_nitroglycerin_added_var"),
    ("STATE_NORTHERN_TRANSVAAL", "nitroglycerin", 1, "sb_resource_northern_transvaal_gold_nitroglycerin_added_var"),
    ("STATE_TRANSVAAL", "dynamite", 25, "sb_resource_transvaal_gold_dynamite_added_var"),
    ("STATE_EAST_TRANSVAAL", "dynamite", 4, "sb_resource_east_transvaal_gold_dynamite_added_var"),
    ("STATE_TRANSVAAL", "pumpjacks", 50, "sb_resource_transvaal_gold_pumpjacks_added_var"),
    ("STATE_ZAMBEZI", "pumpjacks", 4, "sb_resource_zambezi_gold_pumpjacks_added_var"),
    ("STATE_VRYSTAAT", "pneumatic_tools", 4, "sb_vrystaat_gold_potential_seeded_var"),
)


class GoldRuntime(CourtRuntime):
    def __init__(self):
        super().__init__([])
        self.countries = []
        self.regions = {name: {"id": name, "states": []} for name in EXPECTED_CONFIGURED}
        self.capacity = Counter()
        self.gold_toasts = []
        self.toasts = []

    def add_country(self, tag, techs=(), kind="recognized", overlord=None):
        country = dict(id=tag, alive=True, states=[], techs=set(techs), kind=kind, overlord=overlord)
        self.countries.append(country)
        return country

    def hold(self, country, region):
        for state in self.regions[region]["states"]:
            if state["owner"] is country:
                return state
        state = {"owner": country, "state_region": self.regions[region]}
        country["states"].append(state)
        self.regions[region]["states"].append(state)
        return state

    def transfer(self, state, recipient):
        region = state["state_region"]
        state["owner"]["states"].remove(state)
        region["states"].remove(state)
        return self.hold(recipient, region["id"])

    def fire(self, hook, root=None):
        handler = HANDLERS[hook]
        assert (handler, "bare", handler) in fields(HOOKS[hook])["on_actions"]
        self.scopes = {"root": root}
        action = fields(HOOKS[handler])
        if self.condition(action.get("trigger", []), root):
            self.effect(action["effect"], root)

    def ref(self, key, scope, prev=None):
        if key.startswith("s:STATE_"):
            return self.regions[key[2:]]
        if key == "root":
            return self.scopes["root"]
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key == "has_state_in_state_region":
                passed = any(state["state_region"] is self.regions[value] for state in scope["states"])
            elif key == "has_technology_researched":
                passed = value in scope["techs"]
            elif key == "is_country_type":
                passed = scope["kind"] == value
            else:
                passed = super().condition([(key, op, value)], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key in EFFECTS:
                body = with_parameters(EFFECTS[key], value) if isinstance(value, list) else EFFECTS[key]
                self.effect(body, scope, prev)
            elif key in ("every_country", "every_scope_state"):
                targets = self.countries if key == "every_country" else scope["states"]
                for target in targets:
                    if self.condition(fields(value).get("limit", []), target, scope):
                        self.effect([node for node in value if node[0] != "limit"], target, scope)
            elif key.startswith("s:STATE_") or key == "state_region":
                self.effect(value, self.ref(key, scope, prev), scope)
            elif key == "change_resource_potential":
                change = fields(value)
                self.capacity[scope["id"], change["type"]] += int(change["amount"])
            elif key == "save_scope_value_as":
                saved = fields(value)
                self.scopes[saved["name"]] = int(saved["value"])
            elif key == "post_notification":
                if value == "sb_resource_gold_discovered":
                    self.gold_toasts.append((scope["id"], self.scopes["sb_gold_found_region"]["id"],
                                            self.scopes["sb_gold_found_levels"]))
                self.toasts.append((scope["id"], value))
            elif key == "sb_admit_rand_owners":
                continue  # Domestic journal admission is covered by the WP-B123 suite.
            elif key in ("sb_register_diamond_deposits", "sb_diamond_check_research", "sb_diamond_check_new_owner"):
                continue  # Covered by test_diamond_discovery.
            else:
                super().effect([(key, op, value)], scope, prev)


class ZambeziaCoalTests(unittest.TestCase):
    COAL_HERE = ("STATE_ZAMBEZIA", COAL)
    TOAST = "sb_resource_zambezia_coal_pneumatic_tools"

    def test_moatize_opens_once_whichever_way_an_owner_qualifies(self):
        for route in ("start", "research", "acquisition"):
            world = GoldRuntime()
            portugal = world.add_country("POR", [] if route != "start" else ["pneumatic_tools"])
            britain = world.add_country("GBR", ["pneumatic_tools"])
            state = world.hold(portugal, "STATE_ZAMBEZIA")
            world.fire("on_game_started_after_lobby")
            self.assertEqual(5 if route == "start" else 0, world.capacity[self.COAL_HERE], route)
            owner = "POR"
            if route == "research":
                portugal["techs"].add("pneumatic_tools")
                world.fire("on_acquired_technology", portugal)
            elif route == "acquisition":
                state, owner = world.transfer(state, britain), "GBR"
                world.fire("on_state_owner_change", state)
            self.assertEqual(5, world.capacity[self.COAL_HERE], route)
            # A later transfer or a second owner's research adds nothing.
            world.fire("on_state_owner_change", world.transfer(state, portugal if owner == "GBR" else britain))
            portugal["techs"].add("pneumatic_tools")
            world.fire("on_acquired_technology", portugal)
            self.assertEqual(5, world.capacity[self.COAL_HERE], route)
            self.assertEqual([(owner, self.TOAST)], [t for t in world.toasts if t[1] == self.TOAST], route)

    def test_a_first_colony_beside_an_unqualified_neighbour_opens_it(self):
        world = GoldRuntime()
        world.hold(world.add_country("POR"), "STATE_ZAMBEZIA")
        britain = world.add_country("GBR", ["pneumatic_tools"])
        world.fire("on_game_started_after_lobby")
        self.assertEqual(0, world.capacity[self.COAL_HERE])
        world.fire("on_state_created", world.hold(britain, "STATE_ZAMBEZIA"))
        self.assertEqual(5, world.capacity[self.COAL_HERE])
        self.assertEqual([("GBR", self.TOAST)], world.toasts)

    def test_a_running_campaign_whose_owner_already_qualifies_gets_it_once(self):
        # The January 1880 Mzansi save. Its lobby hook ran long ago and never runs again.
        for techs, levels in ((["pneumatic_tools"], 5), ([], 0)):
            world = GoldRuntime()
            mzansi = world.add_country("MZA", techs)
            state = world.hold(mzansi, "STATE_ZAMBEZIA")
            for _ in range(2):
                if world.condition(fields(REPAIR)["trigger"], None):
                    world.effect(fields(REPAIR)["effect"], None)
                self.assertEqual(levels, world.capacity[self.COAL_HERE])
            world.fire("on_state_owner_change", state)  # A later owner change adds nothing more.
            self.assertEqual(levels, world.capacity[self.COAL_HERE])
            self.assertEqual([("MZA", self.TOAST)] if levels else [], world.toasts)


class GoldTechnologyGateTests(unittest.TestCase):
    def test_subject_must_research_each_technology_itself(self):
        for region, tech, levels, flag in GOLD_STAGES:
            with self.subTest(region=region, tech=tech):
                world = GoldRuntime()
                britain = world.add_country("GBR", [tech])
                cape = world.add_country("CAP", kind="colonial", overlord=britain)
                world.hold(britain, "STATE_NATAL")
                world.hold(cape, region)
                world.fire("on_game_started_after_lobby")
                world.fire("on_acquired_technology", britain)
                world.fire("on_acquired_technology", cape)
                world.fire("on_monthly_pulse")
                self.assertNotIn(flag, world.global_vars)
                self.assertEqual(0, world.capacity[region, GOLD])
                self.assertEqual([], world.gold_toasts)

                cape["techs"].add(tech)
                world.fire("on_acquired_technology", cape)
                self.assertIn(flag, world.global_vars)
                self.assertEqual(levels, world.capacity[region, GOLD])
                self.assertEqual([("CAP", region, levels)], world.gold_toasts)

    def test_last_fragment_unlocks_for_an_existing_co_owner_with_or_without_transfer_callback(self):
        for region, tech, levels, flag in GOLD_STAGES:
            for hook in ("on_state_owner_change", "on_monthly_pulse"):
                with self.subTest(region=region, tech=tech, hook=hook):
                    world = GoldRuntime()
                    discoverer = world.add_country("TRN", [tech], kind="unrecognized")
                    recipient = world.add_country("ORA")
                    first = world.add_country("D1", [tech], kind="decentralized")
                    last = world.add_country("D2", [tech], kind="decentralized")
                    world.hold(discoverer, region)
                    existing_state = world.hold(recipient, region)
                    first_fragment = world.hold(first, region)
                    last_fragment = world.hold(last, region)
                    world.hold(last, "STATE_NATAL")
                    world.fire("on_game_started_after_lobby")
                    world.fire("on_acquired_technology", discoverer)
                    world.fire("on_state_owner_change", world.transfer(first_fragment, recipient))
                    world.fire("on_monthly_pulse")
                    self.assertNotIn(flag, world.global_vars)
                    self.assertEqual(0, world.capacity[region, GOLD])
                    self.assertEqual([], world.gold_toasts)

                    self.assertIs(existing_state, world.transfer(last_fragment, recipient))
                    world.fire(hook, existing_state if hook == "on_state_owner_change" else None)
                    self.assertIn(flag, world.global_vars)
                    recipient["techs"].add(tech)
                    world.fire("on_acquired_technology", recipient)
                    world.fire("on_state_owner_change", existing_state)
                    world.fire("on_monthly_pulse")
                    self.assertEqual(levels, world.capacity[region, GOLD])
                    self.assertEqual([("TRN", region, levels)], world.gold_toasts)

    def test_transvaal_stages_notify_independently_and_respect_existing_save_flags(self):
        region = "STATE_TRANSVAAL"
        for dynamite_already_added in (False, True):
            with self.subTest(dynamite_already_added=dynamite_already_added):
                world = GoldRuntime()
                owner = world.add_country("TRN", ["dynamite", "pumpjacks"])
                world.hold(owner, region)
                expected_toasts = [("TRN", region, 50)]
                if dynamite_already_added:
                    world.global_vars["sb_resource_transvaal_gold_dynamite_added_var"] = True
                    world.capacity[region, GOLD] = 25
                else:
                    expected_toasts.insert(0, ("TRN", region, 25))
                world.fire("on_game_started_after_lobby")
                world.fire("on_monthly_pulse")
                self.assertEqual(75, world.capacity[region, GOLD])
                self.assertEqual(expected_toasts, world.gold_toasts)

    def test_decentralised_owner_blocks_only_its_own_region_until_annexation(self):
        world = GoldRuntime()
        owner = world.add_country("TRN", ["nitroglycerin"])
        neighbour = world.add_country("D1", ["nitroglycerin"], kind="decentralized")
        world.hold(owner, "STATE_BECHUANALAND")
        fragment = world.hold(neighbour, "STATE_NORTHERN_TRANSVAAL")
        world.fire("on_game_started_after_lobby")
        self.assertEqual([("TRN", "STATE_BECHUANALAND", 2)], world.gold_toasts)
        self.assertEqual(0, world.capacity["STATE_NORTHERN_TRANSVAAL", GOLD])

        world.fire("on_state_owner_change", world.transfer(fragment, owner))
        self.assertEqual(1, world.capacity["STATE_NORTHERN_TRANSVAAL", GOLD])
        self.assertEqual([("TRN", "STATE_BECHUANALAND", 2), ("TRN", "STATE_NORTHERN_TRANSVAAL", 1)],
                         world.gold_toasts)
