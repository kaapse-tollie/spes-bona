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
SOUTHERN_BANTU = {
    **dict.fromkeys("nguni zulu xhosa swazi ndebele shangaan shangaan_tsonga ngoni".split(), "nguni"),
    **dict.fromkeys("sotho_tswana sotho tswana pedi".split(), "sotho_tswana"),
    **{key: key for key in ("tsonga", "shona", "venda", "sena", "tonga")},
}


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
        cultures = dict(script_blocks(ROOT, "cultures"))
        traits = dict(script_blocks(ROOT, "discrimination_traits"))
        if GAME:
            traits = {**dict(script_blocks(GAME, "discrimination_traits")), **traits}
        self.assertIn(("type", "=", "tradition"), traits["tradition_southern_bantu"])
        languages = {"shangaan": "gaza_nguni", "shangaan_tsonga": "tsonga", "sena": "nyasa"}
        vanilla_languages = {"language_" + name for name in ("nguni", "sotho", "shona", "nyasa", "tonga")}
        for key, family in SOUTHERN_BANTU.items():
            with self.subTest(culture=key):
                fields = {k: v for k, _, v in cultures[key]}
                self.assertEqual(fields["heritage"], "heritage_" + family)
                self.assertEqual(fields["language"], "language_" + languages.get(key, key))
                for field, group in (("heritage", "heritage_group_african"), ("language", "language_group_bantu")):
                    if not GAME and fields[field] in vanilla_languages:
                        continue
                    self.assertIn(("type", "=", field), traits[fields[field]])
                    self.assertIn(("trait_group", "=", group), traits[fields[field]])
                self.assertEqual(fields["religion"], "animist")
                self.assertEqual(fields["traditions"], [("tradition_southern_bantu", "bare", "tradition_southern_bantu")])
                self.assertEqual(fields["graphics"], "african")
                self.assertEqual(fields["ethnicities"], [("1", "=", "african")])
                self.assertEqual(
                    fields["seal_and_signature_texture"],
                    '"gfx/interface/diplomatic_treaties/seal_and_signature_cultures/'
                    'diplomatic_treaties_seal_and_signature_african.dds"',
                )

    @unittest.skipUnless(GAME, "requires installed Vanilla cultures and incorporation times")
    def test_gaza_has_one_heritage_and_no_language_match_in_zambezia(self):
        states = read(ROOT / "common/history/states/00_states.txt")
        region = statements(child(states, "s:STATE_ZAMBEZIA"))
        homelands = {v.removeprefix("cu:") for k, _, v in region if k == "add_homeland"}
        cultures = {key: {k: v for k, _, v in block}
                    for root in (GAME, ROOT) for key, block in script_blocks(root, "cultures")}
        primary, = names(find_object(AFRICA, "REPLACE:GZA"), "cultures")
        self.assertNotIn(primary, homelands)
        for trait, expected in (("heritage", {"ngoni"}), ("language", set())):
            self.assertEqual(expected, {c for c in homelands if cultures[c][trait] == cultures[primary][trait]})
        defines = read(GAME / "common/defines/00_defines.txt")
        self.assertRegex(defines, r"(?m)^\s*INCORPORATION_TIME_SAME_HERITAGE_OR_LANGUAGE\s*=\s*10\b")

    @unittest.skipUnless(GAME, "requires installed Vanilla traits and laws")
    def test_established_minority_acceptance_outside_homelands(self):
        # Match the most specific trait in each category, with the state faith and no other bonuses.
        def fields(folder):
            return {key: {k: v for k, _, v in block}
                    for root in (GAME, ROOT) for key, block in script_blocks(root, folder)}

        cultures = fields("cultures")
        traits = fields("discrimination_traits")
        weights = {law: {k: int(v) for k, _, v in block.get("modifier", []) if k.startswith("country_acceptance_")}
                   for law, block in fields("laws").items()}
        laws = ("law_ethnostate", "law_national_supremacy", "law_racial_segregation", "law_cultural_exclusion")
        for primary, minority, expected in (
            ("shangaan", "ngoni", (60, 95, 100, 100)),
            ("shangaan", "tsonga", (50, 75, 100, 100)),
            ("shangaan", "shona", (50, 75, 100, 100)),
            ("shangaan", "herero", (40, 60, 90, 100)),
            ("shangaan", "san", (35, 40, 70, 85)),
            ("shangaan_tsonga", "tsonga", (60, 90, 100, 100)),
            ("shangaan_tsonga", "shona", (50, 75, 100, 100)),
            ("sotho", "pedi", (55, 90, 100, 100)),
            ("sotho", "tswana", (55, 90, 100, 100)),
        ):
            with self.subTest(primary=primary, minority=minority):
                a, b = cultures[primary], cultures[minority]
                matches = []
                for field in ("heritage", "language"):
                    if a[field] == b[field]:
                        matches.append(f"shared_{field}_trait")
                    elif traits[a[field]]["trait_group"] == traits[b[field]]["trait_group"]:
                        matches.append(f"shared_{field}_trait_group")
                    else:
                        matches.append(f"no_shared_{field}_trait")
                shared = set(a["traditions"]) & set(b["traditions"])
                matches.append("shared_tradition_trait" if shared else "no_shared_tradition_trait")
                church = "law_freedom_of_conscience" if primary == "sotho" else "law_state_religion"
                faith = weights[church]["country_acceptance_state_religion_add"]
                for law, target in zip(laws, expected):
                    score = sum(weights[law][f"country_acceptance_{key}_add"] for key in matches)
                    self.assertEqual(min(100, faith + score), target, law)

    @unittest.skipUnless(GAME, "requires installed Vanilla cultures and country definitions")
    def test_vanilla_replacements_change_only_traits_or_primary_culture(self):
        cultures = read(GAME / "common/cultures/00_cultures.txt")
        for key in ("sotho", "tswana", "xhosa", "sena", "shona", "tonga"):
            with self.subTest(culture=key):
                family = SOUTHERN_BANTU[key]
                expected = find_object(cultures, key).replace("heritage_southern_bantu", "heritage_" + family)
                expected = expected.replace("traditions = { }", "traditions = { tradition_southern_bantu }")
                if key == "tswana":
                    expected = expected.replace("language_sotho", "language_tswana")
                if key == "xhosa":
                    expected = expected.replace("language_nguni", "language_xhosa")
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
            "nguni ngoni zulu xhosa swazi ndebele shangaan shangaan_tsonga".split(),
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

    def test_ndebele_start_with_only_eastern_transvaal_as_a_homeland(self):
        states = statements(read(ROOT / "common/history/states/00_states.txt"))
        self.assertEqual(["s:STATE_EAST_TRANSVAAL"], [
            region for region, _, body in states
            for key, _, culture in body if key == "add_homeland" and culture == "cu:ndebele"
        ])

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
