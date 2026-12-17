"""Southern African culture, starting history and Ndebele retreat contracts."""
from collections import Counter
import json
import unittest
from unittest.mock import patch

from tests.test_1_15_journal_entries import script_blocks
from tests.test_chiefdoms_refinement import Contest, E as EFFECTS
from tests.test_zulu_institutions_laws import child, statements
from tests.test_zulu_names import GAME, POOLS, ROOT, names, read
from tools.check_override_inventory import find_object, localization_keys


CULTURES = read(ROOT / "common/cultures/sb_southern_african_cultures.txt")
OVERRIDES = read(ROOT / "common/cultures/sb_culture_overrides.txt")
COUNTRIES = read(ROOT / "common/country_definitions/sb_countries.txt")
AFRICA = read(ROOT / "common/country_definitions/zz_sb_southern_africa_country_definition_overrides.txt")
POPS = statements(read(ROOT / "common/history/pops/04_subsaharan_africa.txt"))
HISTORIES = ROOT / "common/history/countries"
INHERITED = "MSH PDI VND HRO NAM OVB SAN LZO".split()


def seeded_pops(tag):
    for region, _, states in POPS:
        for owner, _, state in states:
            if owner != "region_state:" + tag:
                continue
            for key, _, fields in state:
                if key == "create_pop":
                    yield region, {k: v for k, _, v in fields}


class SouthernAfricanCultures(unittest.TestCase):
    def test_all_sb_cultures_have_generated_modifiers_and_types(self):
        # script_blocks strips REPLACE: and INJECT: so only known Vanilla keys are excluded.
        if GAME:
            vanilla = {key for key, _ in script_blocks(GAME, "cultures")}
        else:
            inventory = json.loads(read(ROOT / "Docs/compatibility/override_inventory.json"))
            vanilla = {entry["key"] for entry in inventory["keyed_overrides"]
                       if entry["mod_path"].startswith("common/cultures/")}
        cultures = {key for key, _ in script_blocks(ROOT, "cultures")} - vanilla
        modifiers = dict(script_blocks(ROOT, "static_modifiers"))
        types = {key for key, _ in script_blocks(ROOT, "modifier_type_definitions")}
        self.assertTrue(cultures)
        for culture in sorted(cultures):
            for effect, modifier_type in (
                ("standard_of_living", f"state_{culture}_standard_of_living_add"),
                ("cultural_acceptance", f"country_{culture}_cultural_acceptance_add"),
                ("fervor_target", f"country_fervor_target_{culture}_add"),
            ):
                with self.subTest(culture=culture, effect=effect):
                    self.assertIn(modifier_type, types)
                    for sign in ("positive", "negative"):
                        key = f"{culture}_{effect}_modifier_{sign}"
                        self.assertIn((modifier_type, "=", "1"), modifiers.get(key, []), key)

    def test_southern_bantu_cultures_and_languages(self):
        for source, key, language in (
            (CULTURES, "sotho_tswana", "language_sotho_tswana"),
            (CULTURES, "ngoni", "language_nguni"),
            (OVERRIDES, "REPLACE:nguni", "language_nguni"),
            (OVERRIDES, "REPLACE:sotho", "language_sotho_tswana"),
            (OVERRIDES, "REPLACE:tswana", "language_sotho_tswana"),
        ):
            with self.subTest(culture=key):
                fields = {k: v for k, _, v in statements(find_object(source, key))}
                self.assertEqual(fields["heritage"], "heritage_southern_bantu")
                self.assertEqual(fields["language"], language)
                self.assertEqual(fields["religion"], "animist")
                self.assertEqual(fields["traditions"], [])
                self.assertEqual(fields["graphics"], "african")
                self.assertEqual(fields["ethnicities"], [("1", "=", "african")])
                self.assertEqual(
                    fields["seal_and_signature_texture"],
                    '"gfx/interface/diplomatic_treaties/seal_and_signature_cultures/'
                    'diplomatic_treaties_seal_and_signature_african.dds"',
                )

    @unittest.skipUnless(GAME, "requires installed Vanilla cultures and country definitions")
    def test_vanilla_replacements_change_only_language_or_primary_culture(self):
        cultures = read(GAME / "common/cultures/00_cultures.txt")
        for key in ("sotho", "tswana"):
            expected = find_object(cultures, key).replace("language_sotho", "language_sotho_tswana")
            self.assertEqual(find_object(OVERRIDES, "REPLACE:" + key), "REPLACE:" + expected)
        maseko = find_object(read(GAME / "common/country_definitions/01_africa.txt"), "MSK")
        self.assertEqual(find_object(AFRICA, "REPLACE:MSK"), "REPLACE:" + maseko.replace("nguni", "ngoni"))

    @unittest.skipUnless(GAME, "requires installed Vanilla names and localisation")
    def test_pooled_names_are_localised_and_represent_each_constituent(self):
        vanilla = read(GAME / "common/cultures/00_cultures.txt")
        keys = set()
        for root in (GAME, ROOT):
            for path in (root / "localization/english").rglob("*.yml"):
                keys.update(localization_keys(path))
        cultures = {
            key: find_object(CULTURES, key)
            for key in ("sotho_tswana", "pedi", "swazi", "ndebele", "shangaan", "ngoni")
        }
        for key in ("sotho", "tswana", "nguni"):
            cultures[key] = find_object(OVERRIDES, "REPLACE:" + key)
        cultures["zulu"] = find_object(read(ROOT / "common/cultures/sb_zulu_names.txt"), "REPLACE:zulu")
        cultures["xhosa"] = find_object(vanilla, "xhosa")
        for key, constituents in (
            ("sotho_tswana", ("pedi", "sotho", "tswana")),
            ("nguni", ("zulu", "swazi", "xhosa", "ndebele", "shangaan", "ngoni")),
        ):
            for pool in POOLS:
                with self.subTest(culture=key, pool=pool):
                    tokens = names(cultures[key], pool)
                    self.assertEqual(len(tokens), len(set(tokens)))
                    donors = [set(names(cultures[k], pool)) for k in constituents]
                    self.assertFalse(set(tokens) - set.union(*donors))
                    for donor in donors:
                        self.assertTrue(donor.intersection(tokens), donor)
        for key in ("sotho_tswana", "ngoni", "nguni", "sotho", "tswana"):
            wanted = {name for pool in POOLS for name in names(cultures[key], pool)}
            self.assertFalse(wanted - keys, (key, wanted - keys))

    def test_formation_primaries_and_maseko_population(self):
        self.assertEqual(names(find_object(AFRICA, "REPLACE:MSK"), "cultures"), ["ngoni"])
        self.assertEqual(
            names(find_object(COUNTRIES, "NGN"), "cultures"),
            "nguni ngoni zulu xhosa swazi ndebele shangaan".split(),
        )
        self.assertEqual(names(find_object(COUNTRIES, "STA"), "cultures"), ["sotho", "pedi", "tswana"])
        self.assertCountEqual(
            [(region, pop["culture"], int(pop["size"])) for region, pop in seeded_pops("MSK")],
            [("s:STATE_ZAMBEZIA", "ngoni", 27000), ("s:STATE_ZAMBEZIA", "chewa", 65967),
             ("s:STATE_ZAMBEZIA", "sena", 24033)],
        )


class SouthernAfricanHistory(unittest.TestCase):
    def test_legacy_slavery_laws(self):
        for tag in [*INHERITED, "MTB", "XHO", "TSW", "NGI", "TSO", "ORL", "GZA"]:
            with self.subTest(tag=tag):
                path, = HISTORIES.glob(tag.lower() + " - *.txt")
                country, = [v for k, _, v in statements(read(path)) if k == "c:" + tag]
                laws = [v for k, _, v in country if k == "activate_law"]
                self.assertIn("law_type:law_legacy_slavery", laws)
                self.assertNotIn("law_type:law_debt_slavery", laws)
                self.assertNotIn("law_type:law_slave_trade", laws)

    @unittest.skipUnless(GAME, "requires installed Vanilla histories")
    def test_new_history_shadows_change_only_slavery(self):
        for tag in INHERITED:
            with self.subTest(tag=tag):
                path, = (GAME / "common/history/countries").glob(tag.lower() + " - *.txt")
                expected = path.read_bytes().replace(b"law_debt_slavery", b"law_legacy_slavery")
                self.assertEqual((HISTORIES / path.name).read_bytes(), expected)

    def test_freed_pops_keep_their_culture_and_size(self):
        totals = Counter()
        for tag in ("CAP", "LZO"):
            for region, pop in seeded_pops(tag):
                self.assertNotEqual(pop.get("pop_type"), "slaves", (tag, region, pop))
                totals[tag, region, pop["culture"]] += int(pop["size"])
        self.assertEqual(totals["CAP", "s:STATE_EASTERN_CAPE", "cape_creole"], 7000)
        self.assertEqual(totals["LZO", "s:STATE_ZAMBIA", "lunda"], 109480)
        self.assertEqual(totals["LZO", "s:STATE_ZAMBIA", "chewa"], 23800)

    def test_transvaal_redistribution_preserves_each_partition_and_enslaved_cohort(self):
        for region, owner, expected in (
            ("EAST_TRANSVAAL", "MTB", [("ndebele", 6000), ("pedi", 10000), ("swazi", 2000)]),
            ("EAST_TRANSVAAL", "SWZ", [("swazi", 45500), ("zulu", 2000), ("tsonga", 2500)]),
            ("NORTHERN_TRANSVAAL", "MTB", [("pedi", 37500), ("ndebele", 2000), ("tswana", 5000), ("venda", 1750)]),
            ("NORTHERN_TRANSVAAL", "VND", [("venda", 33100), ("ndebele", 1000), ("tsonga", 600)]),
        ):
            with self.subTest(region=region, owner=owner):
                pops = [p for state, p in seeded_pops(owner) if state == "s:STATE_" + region]
                self.assertCountEqual(expected, [(p["culture"], int(p["size"])) for p in pops])
                self.assertEqual(["tsonga"] if owner == "SWZ" else [],
                                 [p["culture"] for p in pops if p.get("pop_type") == "slaves"])

    def test_ndebele_homeland_requires_an_mtb_destination_in_zambezi(self):
        states = read(ROOT / "common/history/states/00_states.txt")
        initial = [v for k, _, v in statements(child(states, "s:STATE_ZAMBEZI")) if k == "add_homeland"]
        self.assertEqual(["cu:shona", "cu:tonga"], initial)
        effect = find_object(read(ROOT / "common/scripted_effects/sb_trek_migration.txt"),
                             "sb_move_mzilikazi_ndebele_to_zimbabwe")
        region = {"homelands": initial.copy(), "region_state:MSH": {"pops": []}}
        mtb = {"s:STATE_ZAMBEZI": region, "states": []}
        Contest().effect(statements(effect), mtb)
        self.assertEqual(initial, region["homelands"])
        region["region_state:MTB"] = {"pops": []}
        mtb["states"].append(region["region_state:MTB"])
        for _ in range(2):
            Contest().effect(statements(effect), mtb)
            self.assertEqual(initial + ["cu:ndebele"], region["homelands"])

    def test_retreat_moves_sixty_per_cent_of_mtb_ndebele_from_oranje_event(self):
        key = "sb_move_mzilikazi_ndebele_to_zimbabwe"
        effect = find_object(read(ROOT / "common/scripted_effects/sb_trek_migration.txt"), key)
        self.assertIn(("population_ratio", "=", "0.6"), statements(child(effect, "move_partial_pop")))
        event = find_object(read(ROOT / "events/sb_great_trek_events.txt"), "sb_great_trek.002")
        hidden = statements(child(child(event, "option"), "hidden_effect"))
        call, = [node for node in hidden if node[0] == "c:MTB" and (key, "=", "yes") in node[2]]
        ndebele = {"culture": "cu:ndebele", "total_size": 1000}
        tswana = {"culture": "cu:tswana", "total_size": 300}
        resident = {"culture": "cu:ndebele", "total_size": 200}
        destination = {"pops": [resident]}
        mtb = {
            "states": [{"pops": [ndebele, tswana]}, destination],
            "s:STATE_ZAMBEZI": {"region_state:MTB": destination},
        }
        foreign = {"culture": "cu:ndebele", "total_size": 500}
        oranje = {"id": "ORA", "c:MTB": mtb, "states": [{"pops": [foreign]}]}
        with patch.dict(EFFECTS, {key: statements(effect)}):
            Contest().effect([call], oranje)
        self.assertEqual(destination["arrivals"], 600)
        self.assertEqual(["cu:ndebele"], mtb["s:STATE_ZAMBEZI"]["homelands"])
        self.assertEqual(ndebele["total_size"], 400)
        self.assertEqual(tswana["total_size"], 300)
        self.assertEqual(resident["total_size"], 200)
        self.assertEqual(foreign["total_size"], 500)
