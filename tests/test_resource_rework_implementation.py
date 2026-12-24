from collections import defaultdict
from pathlib import Path
import re
import unittest

from tests.test_zulu_court_politics import with_parameters
from tests.test_zulu_institutions_laws import statements
from tools import validate
from tools.check_override_inventory import find_object


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "map_data/state_regions/04_subsaharan_africa.txt"
GATE_PATH = ROOT / "common/scripted_effects/sb_resource_technology_gates_effects.txt"
SURVEY_PATH = ROOT / "common/scripted_effects/sb_diamond_surveys.txt"
ON_ACTION_PATH = ROOT / "common/on_actions/sb_mineral_discoveries_on_actions.txt"
DISCOVERY_TRIGGER_PATH = ROOT / "common/scripted_triggers/sb_mineral_discoveries_triggers.txt"
KIMBERLEY_PATH = ROOT / "common/scripted_effects/sb_griqualand_west_effects.txt"
MESSAGE_PATH = ROOT / "common/messages/sb_resource_gate_messages.txt"
GUIDE_PATH = ROOT / "Docs/resource_update_guide.md"
DESIGN_PATH = ROOT / "Docs/resource_gameplay_overrides.md"
SUMMARY_PATH = ROOT / "Docs/resource_balance_summary.md"

ARABLE = "arable_land"
WOOD = "building_logging_camp"
COAL = "building_coal_mine"
FISH = "building_fishing_wharf"
IRON = "building_iron_mine"
LEAD = "building_lead_mine"
COPPER = "building_copper_mine"
SULFUR = "building_sulfur_mine"
WHALE = "building_whaling_station"
GOLD = "building_gold_field"
DIAMOND = "building_diamond_mine"
RUBBER = "building_rubber_plantation"
OIL = "building_oil_rig"

RESOURCE_ORDER = (
    ARABLE, WOOD, COAL, FISH, IRON, LEAD, COPPER, SULFUR, WHALE,
    GOLD, DIAMOND, RUBBER, OIL,
)

EXPECTED_CONFIGURED = {
    "STATE_CAPE_COLONY": {ARABLE: 33, WOOD: 4, FISH: 12, WHALE: 4},
    "STATE_NORTHERN_CAPE": {ARABLE: 6, WOOD: 1, FISH: 2, DIAMOND: 4},
    "STATE_GRIQUALAND_WEST": {ARABLE: 4, IRON: 20, DIAMOND: 20},
    "STATE_BECHUANALAND": {ARABLE: 4, GOLD: 2},
    "STATE_EASTERN_CAPE": {ARABLE: 28, WOOD: 6, COAL: 2, FISH: 2, WHALE: 2},
    "STATE_TRANSVAAL": {ARABLE: 26, WOOD: 1, COAL: 5, IRON: 2, GOLD: 75, DIAMOND: 20},
    "STATE_EAST_TRANSVAAL": {ARABLE: 35, WOOD: 6, COAL: 104, IRON: 6, GOLD: 4},
    "STATE_NORTHERN_TRANSVAAL": {ARABLE: 24, WOOD: 2, COAL: 9, IRON: 6, GOLD: 1, DIAMOND: 6},
    "STATE_VRYSTAAT": {ARABLE: 56, WOOD: 8, COAL: 5, IRON: 1, GOLD: 4, DIAMOND: 5},
    "STATE_NATAL": {ARABLE: 24, WOOD: 4, COAL: 2, FISH: 1, IRON: 2, WHALE: 4},
    "STATE_ZULULAND": {ARABLE: 12, WOOD: 4, COAL: 4, FISH: 1},
    "STATE_DRAKENSBERG": {ARABLE: 8, WOOD: 1, COAL: 1, DIAMOND: 6},
    "STATE_BOTSWANA": {ARABLE: 8, WOOD: 5, COAL: 10, GOLD: 1, DIAMOND: 30},
    "STATE_LOURENCO_MARQUES": {ARABLE: 35, WOOD: 10, FISH: 2, WHALE: 4, RUBBER: 16, OIL: 6},
    "STATE_ZAMBEZI": {ARABLE: 60, WOOD: 11, COAL: 7, IRON: 9, SULFUR: 1, GOLD: 5, DIAMOND: 10, RUBBER: 16},
    "STATE_ZAMBEZIA": {ARABLE: 55, WOOD: 10, COAL: 6, FISH: 3, IRON: 2, GOLD: 1, RUBBER: 14},
    "STATE_HEREROLAND": {ARABLE: 18, WOOD: 2, FISH: 6, LEAD: 10},
    "STATE_NAMAQUALAND": {ARABLE: 5, FISH: 7, LEAD: 2, COPPER: 9, WHALE: 3, DIAMOND: 14},
}

EXPECTED_TOTALS = {
    ARABLE: 441,
    WOOD: 75,
    COAL: 155,
    FISH: 36,
    IRON: 48,
    LEAD: 12,
    COPPER: 9,
    SULFUR: 1,
    WHALE: 17,
    GOLD: 93,
    DIAMOND: 115,
    RUBBER: 46,
    OIL: 6,
}

DOCUMENTED_RESOURCE_NAMES = {
    ARABLE: "Arable",
    WOOD: "Wood",
    COAL: "Coal",
    FISH: "Fishing",
    IRON: "Iron",
    LEAD: "Lead",
    COPPER: "Copper",
    SULFUR: "Sulfur",
    WHALE: "Whaling",
    GOLD: "Gold potential",
    DIAMOND: "Diamonds",
    RUBBER: "Rubber",
    OIL: "Oil potential",
}


def nested_blocks(source: str, name: str) -> list[str]:
    return [
        validate.extract_braced(source, match.start())
        for match in re.finditer(rf"^\s*{re.escape(name)}\s*=\s*\{{", source, re.MULTILINE)
    ]


def object_block(source: str, name: str) -> str:
    match = re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{", source, re.MULTILINE)
    if match is None:
        raise AssertionError(f"missing {name}")
    return validate.extract_braced(source, match.start())


def fields(nodes):
    return {key: value for key, _, value in nodes}


def static_resources(state_block: str) -> dict[str, int]:
    result = {ARABLE: int(re.search(r"^\s*arable_land\s*=\s*(\d+)", state_block, re.MULTILINE).group(1))}
    capped_match = re.search(r"^\s*capped_resources\s*=\s*\{", state_block, re.MULTILINE)
    if capped_match:
        capped = validate.extract_braced(state_block, capped_match.start())
        for resource, value in re.findall(
            r"^\s*(building_[A-Za-z0-9_]+)\s*=\s*(\d+)", capped, re.MULTILINE
        ):
            result[resource] = int(value)
    for block in nested_blocks(state_block, "resource"):
        resource = re.search(r"\btype\s*=\s*\"?(building_[A-Za-z0-9_]+)\"?", block).group(1)
        amounts = re.findall(r"\b(?:undiscovered_amount|discovered_amount)\s*=\s*(\d+)", block)
        result[resource] = result.get(resource, 0) + sum(map(int, amounts))
    return result


class ResourceReworkImplementationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.states = validate.parse_state_blocks(STATE_PATH)
        cls.gates = GATE_PATH.read_text(encoding="utf-8-sig")
        cls.on_actions = ON_ACTION_PATH.read_text(encoding="utf-8-sig")
        cls.messages = MESSAGE_PATH.read_text(encoding="utf-8-sig")

    def gate_stages(self):
        router = statements(find_object(self.gates, "sb_apply_resource_technology_gates"))
        self.assertIn(("sb_apply_gold_technology_gates", "=", "yes"), router)
        stages = [body for key, _, body in router if key == "if"]
        gold = statements(find_object(self.gates, "sb_apply_gold_technology_gates"))
        for helper, _, arguments in gold:
            definition = statements(find_object(self.gates, helper))
            ((key, _, stage),) = with_parameters(definition, arguments)
            self.assertEqual("if", key)
            stages.append(stage)
        self.assertEqual(16, len(stages))
        return stages

    def configured_resources(self) -> dict[str, dict[str, int]]:
        configured = {
            state: defaultdict(int, static_resources(self.states[state]))
            for state in EXPECTED_CONFIGURED
        }
        for stage in self.gate_stages():
            ((region, _, effects),) = [node for node in stage if node[0].startswith("s:")]
            change = fields(fields(effects)["change_resource_potential"])
            resource = change["type"]
            amount = int(change["amount"]) + (fields(effects).get("add_resource_potential") == resource)
            configured[region.removeprefix("s:")][resource] += amount

        deposits = object_block(SURVEY_PATH.read_text(encoding="utf-8-sig"), "sb_register_diamond_deposits")
        for state, levels in re.findall(r"s:(STATE_\w+)\s*=\s*\{\s*sb_register_diamond_deposit\s*=\s*\{\s*LEVELS = (\d+)", deposits):
            configured[state][DIAMOND] += int(levels)

        # The established Kimberley event creates one mine and adds 19 remaining levels.
        kimberley = KIMBERLEY_PATH.read_text(encoding="utf-8-sig")
        self.assertIn("level = 1", object_block(kimberley, "sb_kimberley_create_initial_diamond_mine"))
        remaining = object_block(kimberley, "sb_kimberley_seed_remaining_potential")
        self.assertIn("amount = 18", remaining)
        self.assertIn("amount = 19", remaining)
        configured["STATE_GRIQUALAND_WEST"][DIAMOND] += 20
        return configured

    def test_state_caps_match_the_approved_gameplay_design(self):
        configured = self.configured_resources()
        for state, expected_nonzero in EXPECTED_CONFIGURED.items():
            expected = {resource: expected_nonzero.get(resource, 0) for resource in RESOURCE_ORDER}
            actual = {resource: configured[state].get(resource, 0) for resource in RESOURCE_ORDER}
            self.assertEqual(expected, actual, state)

    def test_configured_totals_match_the_approved_scenario(self):
        configured = self.configured_resources()
        actual = {
            resource: sum(state.get(resource, 0) for state in configured.values())
            for resource in RESOURCE_ORDER
        }
        self.assertEqual(EXPECTED_TOTALS, actual)

    def test_gate_lifecycle_and_notification_contract(self):
        for hook in (
            "sb_on_mineral_discoveries_game_started",
            "sb_on_mineral_discoveries_acquired_technology",
            "sb_on_mineral_discoveries_state_owner_change",
        ):
            self.assertIn("sb_apply_resource_technology_gates = yes", object_block(self.on_actions, hook))

        stages = self.gate_stages()
        self.assertEqual(16, len({fields(stage)["set_global_variable"] for stage in stages}))
        self.assertNotIn("force_resource_discovery", self.gates)
        posted = set()
        for stage in stages:
            branch = fields(stage)
            receipt = branch["set_global_variable"]
            self.assertIn(("NOT", "=", [("has_global_variable", "=", receipt)]), branch["limit"])
            if receipt == "sb_resource_lourenco_marques_oil_pumpjacks_added_var":
                self.assertNotIn("post_notification", branch)
            else:
                posted.add(branch["post_notification"])
        self.assertEqual(9, len(posted))  # One shared gold toast and eight iron/coal messages.
        registered = set(re.findall(r"^(sb_resource_[A-Za-z0-9_]+)\s*=\s*\{", self.messages, re.MULTILINE))
        self.assertEqual(posted, registered)
        for message in registered:
            block = object_block(self.messages, message)
            self.assertRegex(block, r"\btype\s*=\s*country\b")
            self.assertRegex(block, r'\bgroup\s*=\s*"resource_discovery_notification_group"')
            self.assertRegex(block, r"\bnotification_type\s*=\s*toast\b")
            self.assertRegex(block, r"\bcolor\s*=\s*good\b")
            self.assertRegex(block, r'\btexture\s*=\s*"gfx/interface/icons/notification_icons/resource\.dds"')

    def test_oranje_can_open_kimberley_at_nitroglycerin(self):
        source = DISCOVERY_TRIGGER_PATH.read_text(encoding="utf-8-sig")
        trigger = object_block(source, "sb_can_discover_kimberley_diamonds")
        match = re.search(r"\bc:ORA\s+\?=\s*\{", trigger)
        self.assertIsNotNone(match)
        oranje = validate.extract_braced(trigger, match.start())
        self.assertIn("has_technology_researched = nitroglycerin", oranje)
        self.assertNotIn("has_technology_researched = dynamite", oranje)

    def test_crop_slot_design_changes_only_the_two_approved_grains(self):
        griqualand = self.states["STATE_GRIQUALAND_WEST"]
        bechuanaland = self.states["STATE_BECHUANALAND"]
        self.assertIn('"building_maize_farm"', griqualand)
        self.assertNotIn('"building_wheat_farm"', griqualand)
        self.assertIn('"building_maize_farm"', bechuanaland)
        self.assertNotIn('"building_millet_farm"', bechuanaland)
        for state, retained in (
            ("STATE_NATAL", "building_coffee_plantation"),
            ("STATE_ZULULAND", "building_cotton_plantation"),
            ("STATE_LOURENCO_MARQUES", "building_cotton_plantation"),
        ):
            self.assertIn(f'"{retained}"', self.states[state])

    def test_zambezia_opens_with_its_known_gold_and_ore_but_grows_no_tea(self):
        block = self.states["STATE_ZAMBEZIA"]
        self.assertNotIn("building_tea_plantation", block)
        self.assertEqual(1, block.count('"building_millet_farm"'))
        self.assertNotIn('"building_maize_farm"', block)
        static = static_resources(block)
        self.assertEqual((1, 2), (static[COAL], static[IRON]))
        gold = next(b for b in nested_blocks(block, "resource") if GOLD in b)
        self.assertIn("discovered_amount = 1", gold)
        self.assertNotIn("undiscovered_amount", gold)
        self.assertIn('depleted_type = "building_gold_mine"', gold)

    def test_live_documentation_matches_the_executable_totals(self):
        guide = GUIDE_PATH.read_text(encoding="utf-8-sig").lower()
        summary = SUMMARY_PATH.read_text(encoding="utf-8-sig").lower()
        design = DESIGN_PATH.read_text(encoding="utf-8-sig")
        for resource, value in EXPECTED_TOTALS.items():
            label = DOCUMENTED_RESOURCE_NAMES[resource]
            label_pattern = r"\s+".join(map(re.escape, label.lower().split()))
            prose_pattern = rf"\b{value}\s+{label_pattern}\b"
            if resource in {LEAD, COPPER}:
                current_policy = design.split("## 1.15.1 compatibility update", 1)[1].split("## Decision rule", 1)[0]
                self.assertRegex(current_policy.lower(), prose_pattern)
                for linked in (guide, summary):
                    self.assertIn("resource_gameplay_overrides.md#1151-compatibility-update--11-november-2026", linked)
                continue
            self.assertRegex(guide, prose_pattern)
            self.assertRegex(summary, prose_pattern)
            self.assertRegex(
                design,
                rf"(?m)^\| {re.escape(label)} \|.*\| \*\*{value}\*\* \|",
            )
        self.assertIn("## Active playtesting checks", design)
        self.assertIn("Drakensberg `8`", design)
        self.assertIn("Namaqualand `5`", design)


if __name__ == "__main__":
    unittest.main()
