from pathlib import Path
import re
import unittest

from tests.test_not_grouping import field, walk
from tests.test_zulu_institutions_laws import GAME, statements
from tools.check_override_inventory import find_object


ROOT = Path(__file__).resolve().parents[1]
COUNTRY_HISTORY = ROOT / "common/history/countries"


def history(tag: str) -> str:
    path = next(COUNTRY_HISTORY.glob(f"{tag.lower()} -*.txt"))
    return path.read_text(encoding="utf-8-sig")


def technology_package(tag: str) -> tuple[int, set[str]]:
    source = history(tag)
    tier_match = re.search(
        r"^\s*effect_starting_technology_tier_(\d+)_tech\s*=\s*yes\s*$",
        source,
        re.MULTILINE,
    )
    if tier_match is None:
        raise AssertionError(f"{tag} has no starting technology tier")
    additions = re.findall(
        r"^\s*add_technology_researched\s*=\s*([a-z0-9_]+)\s*$",
        source,
        re.MULTILINE,
    )
    if len(additions) != len(set(additions)):
        raise AssertionError(f"{tag} repeats a starting technology")
    return int(tier_match.group(1)), set(additions)


class StartingTechnologyPackageTests(unittest.TestCase):
    def test_eight_tag_approved_package_is_implemented_exactly(self):
        expected = {
            "CAP": (2, set()),
            "ORA": (
                6,
                {
                    "mandatory_service",
                    "military_drill",
                    "line_infantry",
                    "rationalism",
                    "tech_bureaucracy",
                    "democracy",
                    "romanticism",
                    "international_trade",
                    "navigation",
                    "international_relations",
                    "colonization",
                    "urban_planning",
                },
            ),
            "ZUL": (6, set()),
            "GZA": (6, set()),
            "SWZ": (6, set()),
            "BST": (6, {"international_trade", "rationalism"}),
            "PHL": (
                6,
                {"international_trade", "rationalism", "tech_bureaucracy"},
            ),
            "WBL": (
                6,
                {"international_trade", "rationalism", "tech_bureaucracy"},
            ),
        }
        self.assertEqual(expected, {tag: technology_package(tag) for tag in expected})

        preset_counts = {2: 44, 6: 3}
        total = sum(
            preset_counts[tier] + len(additions)
            for tier, additions in expected.values()
        )
        self.assertEqual(85, total)

    def test_only_the_three_nguni_kingdoms_override_traditional_trade_policy(self):
        trade_laws = {"law_type:law_" + law for law in
                      ("mercantilism", "isolationism", "free_trade", "protectionism")}
        isolation = ("activate_law", "=", "law_type:law_isolationism")
        for tag in ("ZUL", "GZA", "SWZ", "BST"):
            with self.subTest(tag=tag):
                setup = field(statements(history(tag)), "c:" + tag)
                index = setup.index(("effect_starting_politics_traditional", "=", "yes"))
                self.assertEqual([] if tag == "BST" else [isolation],
                                 [n for n in walk(setup) if n[0] == "activate_law" and n[2] in trade_laws])
                if tag != "BST":
                    self.assertEqual(isolation, setup[index + 1])
                    self.assertNotIn(("add_technology_researched", "=", "international_trade"), list(walk(setup)))

    def test_bst_keeps_its_drakensberg_trade_centre(self):
        source = (ROOT / "common/history/buildings/04_subsaharan_africa.txt").read_text(encoding="utf-8-sig")
        bst = field(field(statements(source), "s:STATE_DRAKENSBERG"), "region_state:BST")
        centre, = (v for k, _, v in bst if k == "create_building" and field(v, "building") == '"building_trade_center"')
        owner = field(field(centre, "add_ownership"), "building")
        self.assertEqual(('"c:BST"', "1"), (field(owner, "country"), field(owner, "levels")))

    @unittest.skipUnless(GAME, "Vanilla starting effects unavailable")
    def test_vanilla_tier_six_and_bst_traditional_trade_defaults(self):
        def vanilla(path, name):
            return statements(find_object((GAME / "common" / path).read_text(encoding="utf-8-sig"), name))

        tier = vanilla("scripted_effects/00_starting_inventions.txt", "effect_starting_technology_tier_6_tech")
        self.assertEqual(3, len(tier))
        self.assertNotIn(("add_technology_researched", "=", "international_trade"), tier)
        bst = vanilla("country_definitions/01_africa.txt", "BST")
        self.assertEqual("unrecognized", field(bst, "country_type"))
        traditional = vanilla("scripted_effects/00_political_setup.txt", "effect_starting_politics_traditional")
        index, = (i for i, (k, _, v) in enumerate(traditional)
                  if k == "if" and field(v, "limit") == [("is_country_type", "=", "decentralized")])
        self.assertEqual("else", traditional[index + 1][0])
        self.assertIn(("activate_law", "=", "law_type:law_mercantilism"), traditional[index + 1][2])


if __name__ == "__main__":
    unittest.main()
