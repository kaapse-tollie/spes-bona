"""Owner-gated diamond surveys, run day by day. The native countdown and notifications require DP replay."""
from decimal import Decimal, ROUND_HALF_UP
from operator import add, mul, sub
import re
import unittest

from tests.test_gold_technology_gates import GoldRuntime
from tests.test_resource_rework_implementation import DIAMOND, ROOT, SURVEY_PATH, fields, object_block
from tests.test_script_usage import top_level
from tests.test_zulu_court_politics import definitions, with_parameters
from tests.test_zulu_institutions_laws import statements

DEPOSITS = {
    "STATE_VRYSTAAT": ("dynamite", 5),
    "STATE_NORTHERN_CAPE": ("pumpjacks", 4),
    "STATE_TRANSVAAL": ("pumpjacks", 20),
    "STATE_NAMAQUALAND": ("pumpjacks", 14),
    "STATE_NORTHERN_TRANSVAAL": ("pneumatic_tools", 6),
    "STATE_DRAKENSBERG": ("pneumatic_tools", 6),
    "STATE_BOTSWANA": ("pneumatic_tools", 30),
    "STATE_ZAMBEZI": ("pneumatic_tools", 10),
}


def text(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


SURVEYS = SURVEY_PATH.read_text(encoding="utf-8-sig")
HOOKS = text("common/on_actions/sb_mineral_discoveries_on_actions.txt")
VALUES = text("common/script_values/sb_diamond_surveys.txt")
TRIGGER = text("common/scripted_triggers/sb_diamond_surveys.txt")


def evaluate(nodes, inputs, pick=max):
    """Run the arithmetic subset used by both survey values, including native min/max bounds."""
    current = Decimal(0)
    for key, _, arg in nodes:
        if key == "save_temporary_value_as":
            inputs["scope:" + arg] = current
        elif key == "round":
            current = current.to_integral_value(rounding=ROUND_HALF_UP)
        elif key == "integer_range":
            bounds = [evaluate(v, inputs, pick) if isinstance(v, list) else Decimal(v) for _, _, v in arg]
            current = pick(bounds)
        else:
            value = evaluate(arg, inputs, pick) if isinstance(arg, list) else Decimal(inputs.get(arg, arg))
            if key == "value":
                current = value
            else:
                current = {"add": add, "subtract": sub, "multiply": mul, "min": max, "max": min}[key](current, value)
    return current


EFFECTS = definitions("common/scripted_effects/sb_diamond_surveys.txt")
ACTIONS = definitions("common/on_actions/sb_mineral_discoveries_on_actions.txt")
PULSE = "sb_on_diamond_surveys_monthly_pulse"
GATE = definitions("common/scripted_triggers/sb_diamond_surveys.txt")["sb_diamond_owner_has_survey_technology"]
FIND_SIZE = definitions("common/script_values/sb_diamond_surveys.txt")["sb_diamond_find_size"]
MONTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
FIRST_OF_MONTH = {sum(MONTHS[:month]) for month in range(12)}
TECHS = ("dynamite", "pumpjacks", "pneumatic_tools")


class SurveyWorld(GoldRuntime):
    """Eight regions on the game's 365-day calendar. `lucky` and `wait` stand in for the dice."""

    def __init__(self, lucky=True, wait=1, pick=max, pulse_first=False, day=0):
        super().__init__()
        self.lucky, self.wait, self.pick, self.pulse_first, self.day = lucky, wait, pick, pulse_first, day
        self.rolls, self.finds = [], []
        for region in self.regions.values():
            region.update(vars={}, timers={})
        self.effect([("sb_register_diamond_deposits", "=", "yes")], None)

    def add_country(self, tag, techs=TECHS, **kwargs):
        country = super().add_country(tag, techs, **kwargs)
        country["vars"] = {}
        return country

    def hold(self, country, region):
        state = super().hold(country, region)
        state.setdefault("provinces", [{"state": state}])
        return state

    def transfer(self, state, recipient):
        new = super().transfer(state, recipient)
        for province in state["provinces"]:
            province["state"] = new
        self.effect(EFFECTS["sb_diamond_check_new_owner"], new)
        return new

    def ref(self, key, scope, prev=None):
        return key if key.startswith("flag:") else super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key == "sb_diamond_owner_has_survey_technology":
                gate = scope["state_region"]["vars"]["sb_diamond_gate"]
                branch = next(body for kind, _, body in GATE if kind == "trigger_else" or gate in str(body[0]))
                passed = self.condition([node for node in branch if node[0] != "limit"], scope)
            else:
                passed = super().condition([(key, op, value)], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            body = [node for node in value if node[0] not in ("limit", "chance", "count")] if isinstance(value, list) else []
            if key in EFFECTS:
                self.effect(with_parameters(EFFECTS[key], value) if body else EFFECTS[key], scope, prev)
            elif key == "every_state_region":
                for region in self.regions.values():
                    if self.condition(fields(value)["limit"], region, scope):
                        self.effect(body, region, scope)
            elif key in ("random_scope_state", "random_province_in_southern_africa_old"):
                pool = scope["states"] if key == "random_scope_state" else [
                    province for region in self.regions.values() for state in region["states"] for province in state["provinces"]]
                chosen = next((item for item in pool if self.condition(fields(value)["limit"], item, scope)), None)
                if key == "random_scope_state":
                    self.rolls.append((self.day, scope["id"], chosen and chosen["owner"]["id"]))
                if chosen:
                    self.effect(body, chosen, scope)
            elif key == "random":
                if self.lucky:
                    self.effect(body, scope, prev)
            elif key == "set_variable":
                asked = {"name": value} if isinstance(value, str) else fields(value)
                assert asked["name"] != "sb_diamond_pending_site" or asked["name"] not in scope["vars"], "a find was overwritten"
                super().effect([(key, op, value)], scope, prev)
                if "days" in asked:
                    days = asked["days"]
                    if isinstance(days, list):
                        first, last = (int(bound) for _, _, bound in days)
                        assert first <= self.wait <= last, (first, self.wait, last)
                        days = self.wait
                    scope["timers"][asked["name"]] = int(days)
            elif key == "save_scope_value_as":
                region = scope["vars"]
                self.scopes[fields(value)["name"]] = int(evaluate(FIND_SIZE, {
                    "var:sb_diamond_reserve_size": region["sb_diamond_reserve_size"],
                    "var:sb_diamond_remaining": region["sb_diamond_remaining"],
                    "define:NEconomy|RESOURCE_DISCOVER_MIN_FRACTION": "0.2",
                    "define:NEconomy|RESOURCE_DISCOVER_MAX_FRACTION": "0.5"}, self.pick))
                self.finds.append((self.day, scope["id"], self.scopes[fields(value)["name"]]))
            elif key == "while":
                for _ in range(self.ref(fields(value)["count"], scope)):
                    self.effect(body, scope, prev)
            elif key == "change_variable":
                scope["vars"][fields(value)["name"]] -= self.ref(fields(value)["subtract"], scope)
            else:
                super().effect([(key, op, value)], scope, prev)

    def pulse(self):
        if self.day % 365 in FIRST_OF_MONTH:
            assert (PULSE, "bare", PULSE) in fields(ACTIONS["on_monthly_pulse"])["on_actions"]
            self.scopes = {"root": None}
            # Nothing but an effect, so no trigger can hold the surveys back.
            ((key, _, effect),) = ACTIONS[PULSE]
            assert key == "effect"
            self.effect(effect, None)

    def countdown(self):
        for region in self.regions.values():
            for name in list(region["timers"]):
                region["timers"][name] -= 1
                if not region["timers"][name]:
                    del region["timers"][name], region["vars"][name]

    def advance(self, days):
        for _ in range(days):
            self.day += 1
            for step in (self.pulse, self.countdown) if self.pulse_first else (self.countdown, self.pulse):
                step()


class SurveyCalendarTests(unittest.TestCase):
    """Nothing here depends on whether the game counts timers down before or after a monthly pulse."""

    def start(self, region="STATE_BOTSWANA", **dice):
        world = SurveyWorld(**dice)
        owner = world.add_country("GBR")
        state = world.hold(owner, region)
        world.effect(EFFECTS["sb_diamond_check_new_owner"], state)
        return world, state

    def test_nothing_else_is_declared_for_the_monthly_check(self):
        # The game would add a trigger from any other file to the one effect that runs here.
        declared = [name for path in (ROOT / "common/on_actions").glob("*.txt")
                    for name, _ in top_level(re.sub(r"#[^\n]*", "", path.read_text(encoding="utf-8-sig")))]
        self.assertEqual(1, declared.count(PULSE))

    def test_every_hidden_level_is_found_and_none_is_invented(self):
        for region, (_, levels) in DEPOSITS.items():
            for pick in (min, max):
                with self.subTest(region=region, pick=pick.__name__):
                    world, _ = self.start(region, pick=pick, wait=360)
                    world.advance(12 * 365)
                    self.assertEqual({(region, DIAMOND): levels}, dict(world.capacity))
                    self.assertEqual(levels, sum(size for _, _, size in world.finds))
                    self.assertEqual(0, world.regions[region]["vars"]["sb_diamond_remaining"])
                    self.assertEqual([("GBR", "sb_diamond_survey_discovery")] * len(world.finds), world.toasts)
                    # The last find ends the surveys for good.
                    surveys, finds = len(world.rolls), len(world.finds)
                    world.advance(3 * 365)
                    self.assertEqual((surveys, finds), (len(world.rolls), len(world.finds)))

    def test_one_survey_a_year_from_any_starting_day(self):
        for pulse_first in (False, True):
            for day in range(0, 365, 7):
                world, _ = self.start(lucky=False, pulse_first=pulse_first, day=day)
                world.advance(10 * 365)
                days = [when for when, _, _ in world.rolls]
                gaps = [later - earlier for earlier, later in zip(days, days[1:])]
                # The first year is a full one and ends at the next monthly check. Every later one is exactly a year.
                self.assertTrue(365 <= gaps[0] <= 396, (day, gaps[0]))
                self.assertEqual({365}, set(gaps[1:]))
                self.assertFalse(world.finds)

    def test_a_find_arrives_before_the_next_survey(self):
        for pulse_first in (False, True):
            for wait in (1, 29, 180, 329, 359, 360):
                world, _ = self.start(wait=wait, pick=min, pulse_first=pulse_first, day=165)
                world.advance(4 * 365)
                self.assertEqual(4, len(world.rolls))
                for (rolled, _, _), (found, _, _) in zip(world.rolls, world.finds):
                    self.assertTrue(wait <= found - rolled <= wait + 31, (wait, found - rolled))

    def test_surveys_outlast_the_country_that_started_them(self):
        world, state = self.start(pick=min, wait=200)
        region = world.regions["STATE_BOTSWANA"]
        self.assertIn("sb_diamond_pending_site", region["vars"])
        # Its owner is conquered by a country that cannot survey: the find lapses and the reserve stays hidden.
        newcomer = world.add_country("ZUL", ())
        state["owner"]["alive"] = False
        state = world.transfer(state, newcomer)
        world.advance(2 * 365)
        self.assertNotIn("sb_diamond_pending_site", region["vars"])
        self.assertEqual((30, {}), (region["vars"]["sb_diamond_remaining"], dict(world.capacity)))
        self.assertEqual(["GBR", None, None], [owner for _, _, owner in world.rolls])
        # Nobody holds the land for a while, and the years still pass.
        newcomer["states"].clear()
        region["states"].clear()
        world.advance(365)
        self.assertEqual(4, len(world.rolls))
        # A colony settles there. It is surveyed at the usual time and receives the find.
        world.hold(world.add_country("CAP"), "STATE_BOTSWANA")
        world.advance(2 * 365)
        self.assertEqual(["CAP", "CAP"], [owner for _, _, owner in world.rolls[4:]])
        self.assertEqual(("CAP", "sb_diamond_survey_discovery"), world.toasts[0])
        self.assertEqual({365}, {b - a for (a, _, _), (b, _, _) in zip(world.rolls[1:], world.rolls[2:])})

    def test_a_running_save_resumes_and_receives_its_lost_find(self):
        for lost in (False, True):
            world, state = self.start("STATE_VRYSTAAT", lucky=False)
            region = world.regions["STATE_VRYSTAAT"]
            # Before 0.23.14 the region had no timers, and a rolled find was never delivered.
            region["timers"].clear()
            del region["vars"]["sb_diamond_survey_year"]
            if lost:
                region["vars"]["sb_diamond_pending_site"] = state["provinces"][0]
            world.day, world.rolls = 100, []
            world.advance(31)
            self.assertEqual((1, int(lost)), (len(world.rolls), len(world.finds)))
            self.assertEqual(lost, region["vars"]["sb_diamond_remaining"] < 5)
            world.advance(2 * 365)
            self.assertEqual((3, int(lost)), (len(world.rolls), len(world.finds)))


class DiamondDiscoveryTests(unittest.TestCase):
    def test_new_campaign_seeds_eight_fixed_reserves_without_buildable_levels(self):
        mapping = object_block(SURVEYS, "sb_register_diamond_deposits")
        entries = []
        for region, _, calls in statements(mapping):
            ((effect, _, args),) = calls
            self.assertEqual(effect, "sb_register_diamond_deposit")
            fields = {key: value for key, _, value in args}
            entries.append((region.removeprefix("s:"), fields["TECH"], int(fields["LEVELS"])))
        self.assertCountEqual(entries, [(state, tech, levels) for state, (tech, levels) in DEPOSITS.items()])
        self.assertEqual(95, sum(levels for _, _, levels in entries))
        seed = object_block(SURVEYS, "sb_register_diamond_deposit")
        self.assertIn("NOT = { has_variable = sb_diamond_reserve_size }", seed)
        self.assertIn("name = sb_diamond_remaining value = $LEVELS$", seed)
        self.assertIn("name = sb_diamond_gate value = flag:$TECH$", seed)
        self.assertIn("every_scope_state = { sb_diamond_check_new_owner = yes }", seed)
        self.assertIn("sb_register_diamond_deposits = yes", object_block(HOOKS, "sb_on_mineral_discoveries_game_started"))
        states = text("map_data/state_regions/04_subsaharan_africa.txt")
        self.assertNotIn("diamond_mine", states)
        self.assertEqual(1, SURVEYS.count("change_resource_potential ="))
        self.assertNotIn("force_resource_discovery", SURVEYS)
        self.assertNotIn("create_building", SURVEYS)

    def test_only_the_territorial_owner_can_qualify_or_expand_in_a_survey_region(self):
        gate = statements(object_block(TRIGGER, "sb_diamond_owner_has_survey_technology"))
        for (_, _, branch), tech in zip(gate, ("dynamite", "pumpjacks", "pneumatic_tools")):
            self.assertEqual(branch[0][2][0][2], "flag:" + tech)
            self.assertIn(("owner", "=", [("has_technology_researched", "=", tech)]), branch)
        self.assertEqual(gate[-1], ("trigger_else", "=", [("always", "=", "no")]))
        self.assertNotIn("invest", TRIGGER.split("\n", 1)[1])
        possible = object_block(text("common/buildings/sb_diamond_mines.txt"), "possible")
        self.assertIn("limit = { state_region = { has_variable = sb_diamond_gate } }", possible)
        self.assertIn("sb_diamond_owner_has_survey_technology = yes", possible)
        owner = object_block(SURVEYS, "sb_diamond_check_new_owner")
        self.assertIn("limit = { sb_diamond_owner_has_survey_technology = yes }", owner)
        self.assertIn("state_region = { sb_start_diamond_surveys = yes }", owner)
        research = object_block(SURVEYS, "sb_diamond_check_research")
        self.assertIn("has_variable = sb_diamond_waiting_for_$TECH$ has_technology_researched = $TECH$", research)
        self.assertIn("every_scope_state", research)
        self.assertIn("var:sb_diamond_gate = flag:$TECH$", research)
        on_research = object_block(HOOKS, "sb_on_mineral_discoveries_acquired_technology")
        for tech in {tech for tech, _ in DEPOSITS.values()}:
            self.assertIn(f"sb_diamond_check_research = {{ TECH = {tech} }}", on_research)
        on_transfer = object_block(HOOKS, "sb_on_mineral_discoveries_state_owner_change")
        self.assertIn("sb_diamond_check_new_owner = yes", on_transfer)
        for state in DEPOSITS:
            self.assertIn(f"state_region = s:{state}", on_transfer)

    def test_one_rolling_window_per_region_including_misses_and_ownership_changes(self):
        start = object_block(SURVEYS, "sb_start_diamond_surveys")
        self.assertIn("NOT = { has_variable = sb_diamond_surveys_started }", start)
        self.assertLess(start.index("set_variable = sb_diamond_surveys_started"), start.index("sb_roll_diamond_survey_year = { DAYS = 365 }"))
        self.assertNotIn("remove_variable = sb_diamond_surveys_started", SURVEYS)
        year = EFFECTS["sb_roll_diamond_survey_year"]
        self.assertEqual([key for key, _, _ in year], ["set_variable", "random_scope_state"])
        self.assertEqual(year[0][2], [("name", "=", "sb_diamond_survey_year"), ("days", "=", "$DAYS$")])
        state = year[1][2]
        self.assertEqual(state[0][2], [("sb_diamond_owner_has_survey_technology", "=", "yes")])
        roll = dict((k, v) for k, _, v in state)["random"]
        self.assertEqual(roll[0], ("chance", "=", "owner.sb_diamond_annual_discovery_chance"))
        selection = [("save_scope_as", "=", "sb_diamond_survey_state"),
                     ("random_province_in_southern_africa_old", "=", [
                         ("limit", "=", [("state", "=", "scope:sb_diamond_survey_state")]),
                         ("save_scope_as", "=", "sb_diamond_survey_province"),
                     ])]
        self.assertEqual(selection, roll[1:3])
        self.assertNotIn("random_province", [k for k, _, _ in roll])
        pending = dict((k, v) for k, _, v in roll)["state_region"]
        self.assertEqual([k for k, _, _ in pending], ["set_variable", "set_variable"])
        self.assertIn(("value", "=", "scope:sb_diamond_survey_province"), pending[0][2])
        # The wait never outlasts the survey year, so the next survey cannot replace this find.
        self.assertEqual([("name", "=", "sb_diamond_find_wait"), ("days", "=", [("1", "bare", "1"), ("360", "bare", "360")])],
                         pending[1][2])

    def test_delivery_revalidates_the_same_land_and_consumes_the_receipt_once(self):
        entry = object_block(SURVEYS, "sb_advance_diamond_survey")
        self.assertIn("has_variable = sb_diamond_pending_site", entry)
        self.assertEqual(2, entry.count("var:sb_diamond_remaining > 0"))
        self.assertLess(entry.index("sb_deliver_diamond_find = yes"), entry.index("sb_roll_diamond_survey_year = { DAYS = 360 }"))
        find = object_block(SURVEYS, "sb_deliver_diamond_find")
        order = [
            "var:sb_diamond_pending_site = { save_scope_as = sb_diamond_site }",
            "remove_variable = sb_diamond_pending_site",
            "exists = scope:sb_diamond_site.state.owner",
            "scope:sb_diamond_site.state = { sb_diamond_owner_has_survey_technology = yes }",
            "name = sb_diamond_found_levels value = sb_diamond_find_size",
            "count = scope:sb_diamond_found_levels",
            "type = building_diamond_mine amount = 1",
            "name = sb_diamond_remaining subtract = scope:sb_diamond_found_levels",
            "scope:sb_diamond_site.state.owner = { post_notification = sb_diamond_survey_discovery }",
        ]
        positions = [find.index(token) for token in order]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("sb_roll_diamond_survey_year", find)

    def test_annual_chance_approximates_daily_odds_for_the_owner(self):
        # The engine rejected the former six-decimal coefficient on launch.
        self.assertNotRegex(VALUES, r"\d+\.\d{6,}")
        chance = statements(object_block(VALUES, "sb_diamond_annual_discovery_chance"))
        for bonus in (-1, -0.15, 0, 0.1, 0.25, 0.35, 0.5, 0.6, 0.75):
            with self.subTest(bonus=bonus):
                result = evaluate(chance, {
                    "modifier:country_resource_discovery_chance_mult": str(bonus),
                    "define:NEconomy|BASE_RESOURCE_DISCOVER_CHANCE": "0.02",
                })
                expected = 100 * (1 - (1 - 0.0002 * (1 + bonus)) ** 365)
                self.assertAlmostEqual(float(result), expected, delta=0.001)

    def test_province_iterator_region_covers_every_survey_deposit(self):
        region = object_block(text("common/geographic_regions/sb_geographic_regions.txt"),
                              "REPLACE:geographic_region_southern_africa_old")
        self.assertTrue(set(DEPOSITS) <= set(re.findall(r"\bSTATE_\w+", region)))

    def test_find_bounds_and_final_remainder_use_the_original_geology(self):
        size = statements(object_block(VALUES, "sb_diamond_find_size"))
        for _, total in DEPOSITS.values():
            for left in range(1, total + 1):
                limits = {
                    "var:sb_diamond_reserve_size": total, "var:sb_diamond_remaining": left,
                    "define:NEconomy|RESOURCE_DISCOVER_MIN_FRACTION": "0.2",
                    "define:NEconomy|RESOURCE_DISCOVER_MAX_FRACTION": "0.5",
                }
                minimum = max(1, int(total * 0.2 + 0.5))
                bonus = max(1, int(total * 0.5 + 0.5))
                self.assertEqual(evaluate(size, limits, min), min(left, minimum))
                self.assertEqual(evaluate(size, limits, max), min(left, minimum + bonus))

    def test_kimberley_stays_on_its_original_event_driven_building(self):
        original = object_block(text("common/buildings/sb_diamond_mines.txt"), DIAMOND)
        self.assertIn("building_group = bg_mining", original)
        self.assertIn("prospecting", original)
        effects = text("common/scripted_effects/sb_griqualand_west_effects.txt")
        initial = object_block(effects, "sb_kimberley_create_initial_diamond_mine")
        self.assertIn("building = building_diamond_mine", initial)
        self.assertIn("level = 1", initial)
        remaining = object_block(effects, "sb_kimberley_seed_remaining_potential")
        self.assertIn("add_resource_potential = building_diamond_mine", remaining)
        self.assertIn("amount = 18", remaining)
        self.assertIn("amount = 19", remaining)
        self.assertNotIn("building_sb_diamond_mine_", effects)
        kimberley = object_block(text("map_data/state_regions/04_subsaharan_africa.txt"), "STATE_GRIQUALAND_WEST")
        self.assertNotIn("building_sb_diamond_mine_", kimberley)

    def test_one_mine_for_construction_and_de_beers(self):
        mines = text("common/buildings/sb_diamond_mines.txt")
        self.assertEqual([DIAMOND], re.findall(r"^(building_\w+) = \{", mines, re.M))
        company = text("common/company_types/zz_sb_de_beers_override.txt")
        self.assertNotIn("building_sb_diamond_mine_", company)
        for key, target in (("building_types", DIAMOND), ("possible", "is_building_type = " + DIAMOND),
                            ("ai_will_do", "has_potential_resource = " + DIAMOND),
                            ("ai_construction_targets", DIAMOND + " = {")):
            self.assertIn(target, object_block(company, key))


if __name__ == "__main__":
    unittest.main()
