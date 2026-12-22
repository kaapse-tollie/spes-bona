from pathlib import Path
import hashlib
import json
import re
import struct
import subprocess
import unittest

from tools import validate
from tools.check_override_inventory import find_object
from tests.test_zulu_institutions_laws import statements


ROOT = Path(__file__).resolve().parents[1]
NATAL_PROVINCES = {
    "x5B124F",
    "xFF0EF1",
    "x552449",
    "xE0EB02",
    "x85695F",
    "xDE0EDE",
    "x7ACC38",
    "xB1F868",
    "x3CED3D",
    "x11A090",
    "xCD31DB",
    "x279045",
    "xBBCA32",
}
NATAL_QWA_PROVINCES = NATAL_PROVINCES - {"x279045", "xBBCA32"}
ZULULAND_PROVINCES = {
    "xBE6FEE",
    "x1A084B",
    "xBFA16B",
    "x9E9742",
    "x88FAD4",
    "x904EBE",
    "x41C070",
    "xE882CE",
    "xE1E455",
}
EXPECTED_HUBS = {
    "STATE_NATAL": {
        "city": "x5B124F",
        "port": "x279045",
        "farm": "x7ACC38",
        "mine": "x552449",
        "wood": "x7ACC38",
    },
    "STATE_ZULULAND": {
        "city": "x41C070",
        "port": "x9E9742",
        "farm": "x88FAD4",
        "mine": "xE1E455",
        "wood": "xBE6FEE",
    },
}
SPLINE_PRE_REINDEX_SHA256 = "e9fdab54f3267538ae35f7990818166ae9581af9eac535f4e8bf4753356a5673"
SPLINE_NATAL_REINDEX_SHA256 = "9fd9d83f0b651284d5ef22066d19239fd9e1127d25c14c0763eca3bbade5ef8c"
SPLINE_ANCHOR_ID_PATCHES = (
    (0x0097DE, 25703, 121303),
    (0x009800, 25704, 121304),
    (0x128DCA, 25703, 121303),
    (0x165DDC, 25704, 121304),
    (0x16760E, 25703, 121303),
    (0x167620, 25704, 121304),
    (0x167E2C, 25704, 121304),
)


def text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8-sig")


def scoped_block(path: str, name: str) -> str:
    source = text(path)
    match = re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{", source, re.MULTILINE)
    if match is None:
        raise AssertionError(f"missing {name} in {path}")
    return validate.extract_braced(source, match.start())


def nested_blocks(source: str, name: str) -> list[str]:
    return [
        validate.extract_braced(source, match.start())
        for match in re.finditer(rf"^\s*{re.escape(name)}\s*=\s*\{{", source, re.MULTILINE)
    ]


def startup_owners(state_block: str) -> dict[str, set[str]]:
    owners = {}
    for block in nested_blocks(state_block, "create_state"):
        country = re.search(r"\bcountry\s*=\s*c:([A-Z0-9_]+)", block)
        if country is None:
            continue
        owners[country.group(1)] = {
            province.upper().replace("X", "x", 1)
            for province in validate.PROVINCE_RE.findall(block)
        }
    return owners


class NatalZululandStateSplitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state_path = ROOT / "map_data/state_regions/04_subsaharan_africa.txt"
        cls.states = validate.parse_state_blocks(cls.state_path)

    def test_state_ids_membership_hubs_traits_and_coastal_exit(self):
        natal = self.states["STATE_NATAL"]
        zululand = self.states["STATE_ZULULAND"]
        self.assertEqual(NATAL_PROVINCES, validate.object_values(natal, "provinces"))
        self.assertEqual(ZULULAND_PROVINCES, validate.object_values(zululand, "provinces"))
        self.assertTrue(NATAL_PROVINCES.isdisjoint(ZULULAND_PROVINCES))
        self.assertEqual(1213, int(validate.STATE_ID_RE.search(natal).group(1)))
        self.assertEqual(257, int(validate.STATE_ID_RE.search(zululand).group(1)))
        self.assertNotIn("state_trait_malaria", natal)
        self.assertIn('traits = { "state_trait_malaria" }', zululand)
        self.assertEqual(
            {"x279045", "xBBCA32"}, validate.object_values(natal, "prime_land")
        )
        self.assertEqual(
            {"xE882CE"}, validate.object_values(zululand, "prime_land")
        )
        self.assertEqual(1, natal.count("naval_exit_id = 3106"))
        self.assertEqual(1, zululand.count("naval_exit_id = 3106"))

        ids = [
            int(validate.STATE_ID_RE.search(block).group(1))
            for block in self.states.values()
        ]
        self.assertEqual(len(ids), len(set(ids)))
        for state, expected in EXPECTED_HUBS.items():
            actual = {
                kind: province.upper().replace("X", "x", 1)
                for kind, province in validate.HUB_RE.findall(self.states[state])
            }
            self.assertEqual(expected, actual)
            self.assertTrue(set(actual.values()) <= validate.object_values(self.states[state], "provinces"))

    def test_live_resources_match_the_authoritative_split_audit(self):
        expected = {
            "STATE_NATAL": {
                "arable": 24,
                "crops": {
                    "building_livestock_ranch",
                    "building_tea_plantation",
                    "building_maize_farm",
                    "building_sugar_plantation",
                    "building_tobacco_plantation",
                    "building_banana_plantation",
                    "building_coffee_plantation",
                },
                "capped": {
                    "building_coal_mine": 2,
                    "building_fishing_wharf": 1,
                    "building_iron_mine": 2,
                    "building_whaling_station": 4,
                    "building_logging_camp": 4,
                },
            },
            "STATE_ZULULAND": {
                "arable": 12,
                "crops": {
                    "building_livestock_ranch",
                    "building_tea_plantation",
                    "building_maize_farm",
                    "building_sugar_plantation",
                    "building_banana_plantation",
                    "building_cotton_plantation",
                },
                "capped": {
                    "building_coal_mine": 4,
                    "building_fishing_wharf": 1,
                    "building_logging_camp": 4,
                },
            },
        }
        for state, contract in expected.items():
            block = self.states[state]
            arable = re.search(r"^\s*arable_land\s*=\s*(\d+)", block, re.MULTILINE)
            self.assertIsNotNone(arable, state)
            self.assertEqual(contract["arable"], int(arable.group(1)), state)
            crops = scoped_block_from_source(block, "arable_resources")
            self.assertEqual(
                contract["crops"],
                set(re.findall(r'"(building_[A-Za-z0-9_]+)"', crops)),
                state,
            )
            capped = scoped_block_from_source(block, "capped_resources")
            self.assertEqual(
                contract["capped"],
                {
                    resource: int(value)
                    for resource, value in re.findall(
                        r"^\s*(building_[A-Za-z0-9_]+)\s*=\s*(\d+)",
                        capped,
                        re.MULTILINE,
                    )
                },
                state,
            )

    def test_connectivity_and_all_ten_hub_locators_are_contract_locked(self):
        manifest = json.loads(text("tools/map_connectivity_manifest.json"))
        samples = {
            (sample["state"], sample["kind"])
            for sample in manifest["locator_samples"]
        }
        for state, provinces in (
            ("STATE_NATAL", NATAL_PROVINCES),
            ("STATE_ZULULAND", ZULULAND_PROVINCES),
        ):
            contract = manifest["states"][state]
            self.assertEqual(provinces, set(contract["adjacency"]))
            self.assertEqual(
                1,
                len(validate.connected_components(provinces, contract["adjacency"])),
            )
            self.assertEqual([], contract["allowed_isolated_components"])
            for kind in EXPECTED_HUBS[state]:
                self.assertIn((state, kind), samples)

        for kind, path in manifest["locator_files"].items():
            instances, duplicates = validate.parse_locator_instances(ROOT / path)
            self.assertEqual([], duplicates)
            self.assertIn(257, instances, kind)
            self.assertIn(1213, instances, kind)

    def test_vryheid_border_has_no_stray_old_province_pixel(self):
        # The reviewed boundary redraw once left a one-pixel xBE6FEE island at
        # this point. Lock the corrected continuous xE882CE side of the border.
        _, _, _, samples = validate.decode_rgb_png(
            ROOT / "map_data/provinces.png", {(4813, 2743)}
        )
        self.assertEqual("xE882CE", samples[(4813, 2743)])

    def test_spline_anchor_reindex_is_semantically_locked_and_pinned(self):
        spline_path = "gfx/map/spline_network/spline_network.splnet"
        spline = subprocess.check_output(["git", "show",
            "9f77cac7696d3ba8f2d899e8928301a6f52ddd8c:" + spline_path], cwd=ROOT)
        digest = hashlib.sha256(spline).hexdigest()
        self.assertEqual(SPLINE_NATAL_REINDEX_SHA256, digest)

        reconstructed = bytearray(spline)
        for offset, old_id, new_id in SPLINE_ANCHOR_ID_PATCHES:
            self.assertEqual(struct.pack("<I", new_id), spline[offset : offset + 4])
            reconstructed[offset : offset + 4] = struct.pack("<I", old_id)

        changed_bytes = {
            index
            for index, (current, previous) in enumerate(zip(spline, reconstructed))
            if current != previous
        }
        self.assertEqual(
            {
                offset + byte
                for offset, _, _ in SPLINE_ANCHOR_ID_PATCHES
                for byte in range(3)
            },
            changed_bytes,
        )
        self.assertEqual(21, len(changed_bytes))
        self.assertEqual(
            SPLINE_PRE_REINDEX_SHA256,
            hashlib.sha256(reconstructed).hexdigest(),
        )

        for old_id in (25703, 25704):
            self.assertEqual(0, spline.count(b"\x14\x00" + struct.pack("<I", old_id)))
        self.assertEqual(3, spline.count(b"\x14\x00" + struct.pack("<I", 121303)))
        self.assertEqual(4, spline.count(b"\x14\x00" + struct.pack("<I", 121304)))

        expected_anchors = {
            121303: (4797.912109, 804.828796),
            121304: (4785.460938, 816.476562),
        }
        for anchor_id, expected_position in expected_anchors.items():
            marker = (
                b"\x14\x00"
                + struct.pack("<I", anchor_id)
                + b"\x4c\x00\x01\x00\x03\x00\x0d\x00"
            )
            start = spline.index(marker) + len(marker)
            position = (
                struct.unpack_from("<f", spline, start)[0],
                struct.unpack_from("<f", spline, start + 6)[0],
            )
            self.assertEqual(b"\x0d\x00", spline[start + 4 : start + 6])
            for actual, expected in zip(position, expected_position):
                self.assertAlmostEqual(expected, actual, places=5)

        strips = []
        strip_pattern = re.compile(
            rb"\xf7\x05\x01\x00\x03\x00((?:\x14\x00.{4})+?)"
            rb"\x04\x00\x04\x00\x03\x00\x0b\x00\x01\x00",
            re.DOTALL,
        )
        for match in strip_pattern.finditer(spline):
            values = match.group(1)
            ids = [
                struct.unpack_from("<I", values, offset + 2)[0]
                for offset in range(0, len(values), 6)
            ]
            if ids[0] in (121303, 121304) or ids[-1] in (121303, 121304):
                strips.append((ids[0], ids[-1], len(ids)))
        self.assertEqual(4282, len(list(strip_pattern.finditer(spline))))
        self.assertCountEqual(
            [
                (121303, 26003, 16),
                (121304, 25804, 12),
                (121303, 121304, 4),
                (25700, 121304, 9),
            ],
            strips,
        )

        connectivity = json.loads(text("tools/map_connectivity_manifest.json"))
        inventory = json.loads(text("Docs/compatibility/override_inventory.json"))
        gates = {
            gate["id"]: gate
            for gate in json.loads(text("tools/deferred_release_gates.json"))["gates"]
        }

        current_digest = hashlib.sha256((ROOT / spline_path).read_bytes()).hexdigest()
        self.assertEqual(current_digest, connectivity["pinned_files"][spline_path])
        matching_inventory = [
            entry
            for entry in inventory["same_path_files"]
            if entry["path"] == spline_path
        ]
        self.assertEqual(1, len(matching_inventory))
        self.assertEqual(current_digest, matching_inventory[0]["mod_sha256"])

        spline_gate = gates["SUP-05"]
        self.assertEqual("blocked", spline_gate["status"])
        self.assertEqual(spline_path, spline_gate["artifact"])
        for token in ("STATE_NATAL", "STATE_ZULULAND", "travel", "fresh launch"):
            self.assertIn(token, spline_gate["acceptance_test"])

    def test_fresh_1836_ownership_population_and_building_history(self):
        states_path = "common/history/states/00_states.txt"
        natal = scoped_block(states_path, "s:STATE_NATAL")
        zululand = scoped_block(states_path, "s:STATE_ZULULAND")
        self.assertEqual(
            {
                "NGI": NATAL_QWA_PROVINCES,
                "CAP": {"x279045"},
                "ZUL": {"xBBCA32"},
            },
            startup_owners(natal),
        )
        self.assertEqual({"ZUL": ZULULAND_PROVINCES}, startup_owners(zululand))
        for block in (natal, zululand):
            self.assertIn("add_homeland = cu:zulu", block)
            self.assertIn("add_claim = c:ZUL", block)

        pop_path = "common/history/pops/04_subsaharan_africa.txt"
        natal_pops = scoped_block(pop_path, "s:STATE_NATAL")
        zulu_pops = scoped_block(pop_path, "s:STATE_ZULULAND")
        natal_zul_pops = scoped_block_from_source(natal_pops, "region_state:ZUL")
        self.assertEqual(
            ["2000"], re.findall(r"\bsize\s*=\s*(\d+)", natal_zul_pops)
        )
        self.assertIn("culture = zulu", natal_zul_pops)
        self.assertNotIn("pop_type = slaves", natal_zul_pops)
        self.assertEqual(
            ["84945"],
            re.findall(
                r"\bsize\s*=\s*(\d+)",
                scoped_block_from_source(natal_pops, "region_state:NGI"),
            ),
        )
        self.assertEqual(
            ["55"],
            re.findall(
                r"\bsize\s*=\s*(\d+)",
                scoped_block_from_source(natal_pops, "region_state:CAP"),
            ),
        )
        zululand = scoped_block_from_source(zulu_pops, "region_state:ZUL")
        cohorts = [{k: v for k, _, v in fields} for key, _, fields in statements(zululand) if key == "create_pop"]
        self.assertEqual(
            [("zulu", None, 258000), ("tsonga", None, 8000), ("tsonga", "slaves", 2000)],
            [(p["culture"], p.get("pop_type"), int(p["size"])) for p in cohorts],
        )
        self.assertEqual(268000, sum(int(p["size"]) for p in cohorts))
        self.assertEqual(
            270000,
            sum(
                int(size)
                for size in re.findall(
                    r"\bsize\s*=\s*(\d+)", natal_zul_pops + zulu_pops
                )
            ),
        )

        buildings_path = "common/history/buildings/04_subsaharan_africa.txt"
        natal_buildings = scoped_block(buildings_path, "s:STATE_NATAL")
        zulu_buildings = scoped_block(buildings_path, "s:STATE_ZULULAND")
        ngi_buildings = scoped_block_from_source(natal_buildings, "region_state:NGI")
        cap_buildings = scoped_block_from_source(natal_buildings, "region_state:CAP")
        self.assertIn("region_state:NGI", natal_buildings)
        self.assertIn("sb_purge_starting_buildings_effect = yes", ngi_buildings)
        self.assertNotIn("create_building", ngi_buildings)
        self.assertNotIn("building_livestock_ranch", ngi_buildings)
        self.assertIn("region_state:CAP", natal_buildings)
        self.assertNotIn("region_state:ZUL", natal_buildings)
        self.assertIn('building = "building_port"', cap_buildings)
        self.assertIn('country = "c:CAP"', cap_buildings)
        self.assertIn("region_state:ZUL", zulu_buildings)
        self.assertNotIn("region_state:NGI", zulu_buildings)
        self.assertNotIn("region_state:CAP", zulu_buildings)
        self.assertEqual(1, zulu_buildings.count('building="building_logging_camp"'))
        self.assertEqual(1, zulu_buildings.count('building="building_livestock_ranch"'))

    def test_traits_capitals_regions_formation_and_localization(self):
        traits = text("common/history/global/sb_state_traits.txt")
        sugar = re.search(
            r"s:STATE_NATAL\s*=\s*\{[^}]*state_trait_sb_natal_sugar_country[^}]*\}",
            traits,
            re.DOTALL,
        )
        self.assertIsNotNone(sugar)
        self.assertIsNone(
            re.search(
                r"s:STATE_ZULULAND\s*=\s*\{[^}]*state_trait_sb_natal_sugar_country",
                traits,
                re.DOTALL,
            )
        )

        countries = text("common/country_definitions/sb_countries.txt") + text(
            "common/country_definitions/zz_sb_southern_africa_country_definition_overrides.txt"
        )
        for country in ("NGI", "KLR", "REPLACE:NAL"):
            self.assertIn("capital = STATE_NATAL", scoped_block_from_source(countries, country))
        for country in ("NGN", "REPLACE:ZUL"):
            self.assertIn("capital = STATE_ZULULAND", scoped_block_from_source(countries, country))

        characters = text("common/character_templates/sb_cape_and_colonial_characters.txt")
        for character in ("NAL_martin_west", "KLR_andries_theodorus_spies"):
            self.assertIn(
                "home_region = STATE_NATAL",
                scoped_block_from_source(characters, character),
            )

        for path in (
            "common/strategic_regions/sb_african_strategic_regions.txt",
            "common/geographic_regions/sb_geographic_regions.txt",
            "common/country_formation/sb_formable_countries.txt",
        ):
            source = text(path)
            self.assertIn("STATE_NATAL", source)
            self.assertIn("STATE_ZULULAND", source)

        base_states = text("localization/english/replace/sb_states_l_english.yml")
        base_hubs = text("localization/english/replace/sb_hub_names_l_english.yml")
        dynamic = text("localization/english/replace/dynamic_state_and_hub_names_l_english.yml")
        self.assertIn('STATE_NATAL:0 "Natal"', base_states)
        self.assertIn('STATE_NATAL_boer:0 "Natalia"', dynamic)
        self.assertIn('STATE_NATAL_british:0 "Natal"', dynamic)
        self.assertIn('STATE_ZULULAND_zulu:0 "KwaZulu"', dynamic)
        self.assertIn('STATE_ZULULAND_boer:0 "Zululand"', dynamic)
        self.assertIn('STATE_ZULULAND_british:0 "Zululand"', dynamic)
        for state in EXPECTED_HUBS:
            for kind in EXPECTED_HUBS[state]:
                self.assertIn(f"HUB_NAME_{state}_{kind}", base_hubs + dynamic)

        names_path = "common/scripted_effects/zz_sb_dynamic_state_names_southern_africa.txt"
        dispatch = scoped_block(names_path, "REPLACE:assign_state_name_region_southern_africa")
        natal_names = scoped_block(names_path, "STATE_NATAL_state_name_assign")
        zululand_names = scoped_block(names_path, "REPLACE:STATE_ZULULAND_state_name_assign")
        self.assertIn("STATE_NATAL_state_name_assign = yes", dispatch)
        self.assertIn("STATE_ZULULAND_state_name_assign = yes", dispatch)
        for key in ("STATE_NATAL_zulu", "STATE_NATAL_boer", "STATE_NATAL_british"):
            self.assertIn(key, natal_names)
        self.assertIn("sb_natal_is_british_colony = yes", natal_names)
        self.assertLess(
            natal_names.index("sb_natal_is_british_colony = yes"),
            natal_names.index("has_discrimination_trait = language_dutch"),
        )
        for key in (
            "STATE_ZULULAND_zulu",
            "STATE_ZULULAND_boer",
            "STATE_ZULULAND_british",
        ):
            self.assertIn(key, zululand_names)

    def test_split_states_reach_dynamic_name_router_and_mashishing_is_african(self):
        legacy_region = scoped_block(
            "common/geographic_regions/sb_geographic_regions.txt",
            "REPLACE:geographic_region_southern_africa_old",
        )
        names_path = "common/scripted_effects/zz_sb_dynamic_state_names_southern_africa.txt"
        dispatch = scoped_block(names_path, "REPLACE:assign_state_name_region_southern_africa")
        dispatched_states = set(
            re.findall(r"\b(STATE_[A-Z0-9_]+)_state_name_assign\s*=\s*yes", dispatch)
        )
        for state in dispatched_states:
            self.assertIn(state, legacy_region)
        # A naming helper without a call here never runs for these states.
        helpers = set(re.findall(r"^(?:REPLACE:)?(STATE_[A-Z0-9_]+)_state_name_assign\s*=", text(names_path), re.M))
        self.assertEqual(helpers & set(re.findall(r"STATE_[A-Z0-9_]+", legacy_region)), dispatched_states)

        east_transvaal = scoped_block(
            names_path, "STATE_EAST_TRANSVAAL_state_name_assign"
        )
        self.assertIn(
            "has_discrimination_trait_group = heritage_group_african",
            east_transvaal,
        )
        self.assertIn("set_hub_names = southern_bantu", east_transvaal)
        self.assertIn("set_hub_names = boer", east_transvaal)
        self.assertIn("set_hub_names = british", east_transvaal)

        dynamic = text(
            "localization/english/replace/dynamic_state_and_hub_names_l_english.yml"
        )
        base = text("localization/english/sb_l_english.yml")
        self.assertIn(
            'HUB_NAME_STATE_EAST_TRANSVAAL_city_southern_bantu:0 "Mashishing"',
            dynamic,
        )
        self.assertIn(
            'HUB_NAME_STATE_EAST_TRANSVAAL_city_boer:0 "Lydenburg"', dynamic
        )
        self.assertIn(
            'HUB_NAME_STATE_EAST_TRANSVAAL_city_british:0 "Lydenburg"', dynamic
        )
        self.assertIn('HUB_NAME_STATE_EAST_TRANSVAAL_city:0 "Lydenburg"', base)

    def test_krakatoa_tsunami_zone_includes_both_coastal_split_states(self):
        zone = scoped_block(
            "common/geographic_regions/sb_geographic_regions.txt",
            "REPLACE:geographic_region_krakatoa_tsunami_zone",
        )
        self.assertIn('short_key = "krakatoa_tsunami_zone"', zone)
        self.assertEqual(1, zone.count("STATE_NATAL"))
        self.assertEqual(1, zone.count("STATE_ZULULAND"))
        for preserved_region in (
            "STATE_WEST_JAVA",
            "STATE_MOCAMBIQUE",
            "STATE_EASTERN_CAPE",
            "STATE_MADRAS",
        ):
            self.assertIn(preserved_region, zone)

    def test_krakatoa_halves_only_southern_african_devastation(self):
        key = "krakatoa_tsunami_effect"
        override = scoped_block("common/scripted_effects/zz_sb_krakatoa_effects.txt", "REPLACE:" + key)
        southern = "sr:region_southern_africa"
        low = [("tsunami_effect", "=", [("value", "=", "5")])]
        medium = [("tsunami_effect", "=", [("value", "=", "krakatoa_medium_devastation")])]
        calls = statements(override)
        self.assertIn((southern, "=", low), calls)
        self.assertIn(("sr:region_east_africa", "=", medium), calls)
        self.assertEqual(9, len(calls))
        game = validate.find_game_root(None)
        if game:
            upstream = (game / "common/scripted_effects/00_krakatoa_effects.txt").read_text(encoding="utf-8-sig")
            expected = statements(find_object(upstream, key))
            self.assertIn((southern, "=", medium), expected)
            expected[expected.index((southern, "=", medium))] = (southern, "=", low)
            self.assertEqual(expected, calls)
            values = (game / "common/script_values/krakatoa_values.txt").read_text(encoding="utf-8-sig")
            self.assertRegex(values, r"(?m)^krakatoa_medium_devastation\s*=\s*10\s*$")


def scoped_block_from_source(source: str, name: str) -> str:
    match = re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{", source, re.MULTILINE)
    if match is None:
        raise AssertionError(f"missing {name}")
    return validate.extract_braced(source, match.start())


if __name__ == "__main__":
    unittest.main()
