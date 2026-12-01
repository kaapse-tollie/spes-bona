import unittest

from tests.test_zulu_institutions_laws import GAME, ROOT, read, statements
from tools.check_override_inventory import extract_top_level_blocks, find_object
from tools.validate import object_values, parse_state_blocks


CREATION = "common/country_creation/sb_releasable_countries.txt"
TAGS = {"BST", "SWZ", "ZUL"}


class ReleasableCountryTests(unittest.TestCase):
    def test_split_country_releases_match_only_their_starting_provinces(self):
        history = statements(find_object(read(ROOT, "common/history/states/00_states.txt"), "STATES"))
        regions = parse_state_blocks(ROOT / "map_data/state_regions/04_subsaharan_africa.txt")
        holdings = {tag: {} for tag in TAGS}
        for state, _, entries in history:
            for key, _, block in entries:
                if key != "create_state":
                    continue
                fields = {name: value for name, _, value in block}
                tag = fields["country"].removeprefix("c:")
                if tag in TAGS:
                    provinces = {p.strip('"') for p, _, _ in fields["owned_provinces"]}
                    region = state.removeprefix("s:")
                    self.assertLessEqual(provinces, object_values(regions[region], "provinces"))
                    holdings[tag][region] = provinces

        for tag, sizes in (("BST", {"STATE_VRYSTAAT": 8, "STATE_DRAKENSBERG": 7}),
                           ("SWZ", {"STATE_EAST_TRANSVAAL": 7})):
            with self.subTest(tag=tag):
                self.assertEqual(sizes, {state: len(p) for state, p in holdings[tag].items()})
                block = find_object(read(ROOT, CREATION), tag)
                self.assertEqual(set.union(*holdings[tag].values()), object_values(block, "provinces"))
                self.assertEqual(["provinces", "ai_will_do"], [key for key, _, _ in statements(block)])

        zul = dict((key, value) for key, _, value in statements(find_object(read(ROOT, CREATION), "ZUL")))
        self.assertEqual({"states", "required_num_states", "ai_will_do"}, set(zul))
        self.assertEqual("1", zul["required_num_states"])
        self.assertEqual({"STATE_NATAL", "STATE_ZULULAND"}, set(holdings["ZUL"]))
        self.assertCountEqual(holdings["ZUL"], [state for state, _, _ in zul["states"]])

    @unittest.skipUnless(GAME, "installed Victoria 3 sources required")
    def test_native_release_and_liberation_share_unrestricted_creation_entries(self):
        native = GAME / "common/country_creation"
        for path in native.glob("*.txt"):
            self.assertTrue(TAGS.isdisjoint(extract_top_level_blocks(path.read_text(encoding="utf-8-sig"))))
        gui = read(GAME, "gui/diplomatic_overview.gui")
        self.assertIn('datamodel = "[AccessPlayer.AccessReleasableCountries]"', gui)
        goal = statements(find_object(read(GAME, "common/war_goal_types/13_liberate_country.txt"), "liberate_country"))
        settings = next(value for key, _, value in goal if key == "settings")
        self.assertIn(("country_creation", "bare", "country_creation"), settings)
        for tag in TAGS:
            fields = dict((key, value) for key, _, value in statements(find_object(read(ROOT, CREATION), tag)))
            self.assertNotIn("possible", fields)
            self.assertEqual([("always", "=", "no")], fields["ai_will_do"])
