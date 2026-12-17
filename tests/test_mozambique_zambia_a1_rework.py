"""1836 A1 population ledger, Z1 redistribution and the associated map and history contracts."""
from collections import Counter, defaultdict
from codecs import BOM_UTF8
import hashlib
import json
import unittest

from tests.test_1_15_3_compatibility import history_blocks
from tests.test_southern_africa_slavery_and_cultures import POPS
from tests.test_zulu_court_politics import definitions
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import GAME, ROOT, statements
from tools.check_override_inventory import localization_keys
from tools.validate import parse_state_blocks


# Scenario A1 including free and enslaved people and the Zambezia Ngoni redistribution.
A1 = {
    ('LOURENCO_MARQUES', 'POR'): {'portuguese': 40, 'tsonga': 11960},
    ('LOURENCO_MARQUES', 'GZA'): {'shangaan': 8000, 'tsonga': 492656, 'shona': 72344},
    ('ZAMBEZIA', 'POR'): {'portuguese': 500, 'sena': 302542, 'ngoni': 1000, 'cuwabo': 176764, 'chewa': 12721,
                          'shona': 7192, 'lomwe': 6630, 'tonga': 2651},
    ('ZAMBEZIA', 'MSK'): {'chewa': 65967, 'sena': 24033, 'ngoni': 27000},
    ('ZAMBEZIA', 'MNC'): {'ngoni': 5000, 'shona': 53521, 'sena': 28479},
    ('ZAMBEZIA', 'GZA'): {'shona': 68814, 'sena': 20186, 'ngoni': 2000},
    ('ZAMBEZIA', 'MTP'): {'shona': 16500, 'tonga': 6000, 'sena': 7500},
    ('MOCAMBIQUE', 'POR'): {'makua': 77220, 'lomwe': 25740, 'swahili': 15444, 'sena': 6435,
                            'cuwabo': 3861, 'portuguese': 300},
    ('MOCAMBIQUE', 'MRV'): {'makua': 728750, 'lomwe': 343750, 'yao': 165000, 'chewa': 110000,
                            'sena': 13750, 'cuwabo': 13750, 'ngoni': 2000},
    ('MOCAMBIQUE', 'TGI'): {'makua': 33550, 'swahili': 21350, 'yao': 6100},
    ('MOCAMBIQUE', 'AGC'): {'makua': 107250, 'swahili': 28600, 'lomwe': 7150},
    ('ZAMBIA', 'LZO'): {'kavango_bantu': 152320, 'tonga': 190400, 'lunda': 109480, 'chewa': 23800, 'sotho': 3000},
    ('ZAMBIA', 'BMB'): {'lacustrine_bantu': 16500, 'chewa': 9900, 'tonga': 4950, 'lunda': 1650, 'ngoni': 3000},
    ('KAZEMBE', 'BMB'): {'lacustrine_bantu': 217350, 'chewa': 103500, 'lunda': 24150, 'ngoni': 4000},
    ('KAZEMBE', 'KZM'): {'lunda': 65700, 'lacustrine_bantu': 80300},
    ('KAZEMBE', 'MRV'): {'chewa': 61750, 'lacustrine_bantu': 3250, 'ngoni': 6000},
}
TOTALS = {'LOURENCO_MARQUES': 585000, 'ZAMBEZIA': 835000, 'MOCAMBIQUE': 1710000,
          'ZAMBIA': 515000, 'KAZEMBE': 566000}


def populations():
    for region, _, states in POPS:
        for owner, _, state in states:
            for key, _, fields in state:
                if key == 'create_pop':
                    pop = {k: v for k, _, v in fields}
                    yield (region.removeprefix('s:STATE_'), owner.removeprefix('region_state:'),
                           pop['culture'], int(pop['size']), pop.get('pop_type'))


class PopulationLedgerTests(unittest.TestCase):
    def test_a1_matches_every_partition_and_culture_with_positive_pops(self):
        ledger = defaultdict(Counter)
        totals = Counter()
        for region, tag, culture, size, _ in populations():
            self.assertGreater(size, 0, (region, tag, culture))
            if region in TOTALS:
                ledger[region, tag][culture] += size
                totals[region] += size
        self.assertEqual(A1, ledger)
        self.assertEqual(TOTALS, totals)
        self.assertEqual(4_211_000, sum(totals.values()))

    def test_z1_redistributes_shona_within_zambezi(self):
        owners = Counter()
        shona = Counter()
        for region, tag, culture, size, _ in populations():
            if region == 'ZAMBEZI':
                owners[tag] += size
                if culture == 'shona':
                    shona[tag] += size
        self.assertEqual({'MSH': 525000, 'MTP': 185000, 'MNC': 165000}, owners)
        self.assertEqual({'MSH': 470000, 'MTP': 175000, 'MNC': 165000}, shona)
        self.assertEqual(875000, sum(owners.values()))

    def test_all_static_ngoni_are_in_the_eight_partitions(self):
        ngoni = Counter()
        for region, tag, culture, size, _ in populations():
            if culture == 'ngoni':
                ngoni[region, tag] += size
        self.assertEqual({
            ('ZAMBEZIA', 'MSK'): 27000, ('ZAMBEZIA', 'MNC'): 5000, ('MOCAMBIQUE', 'MRV'): 2000,
            ('ZAMBEZIA', 'GZA'): 2000, ('ZAMBEZIA', 'POR'): 1000,
            ('ZAMBIA', 'BMB'): 3000, ('KAZEMBE', 'BMB'): 4000, ('KAZEMBE', 'MRV'): 6000,
        }, ngoni)
        self.assertEqual(50000, sum(ngoni.values()))

    def test_enslaved_cohorts_are_preserved_and_lzo_stays_free(self):
        slaves = Counter()
        for region, tag, culture, size, job in populations():
            if job == 'slaves':
                self.assertNotEqual('LZO', tag)
                if region in TOTALS:
                    slaves[region, tag, culture] += size
        self.assertEqual({
            ('ZAMBIA', 'BMB', 'chewa'): 3000, ('KAZEMBE', 'BMB', 'chewa'): 10000,
            ('KAZEMBE', 'KZM', 'lacustrine_bantu'): 6000, ('KAZEMBE', 'MRV', 'chewa'): 5000,
        }, slaves)
        self.assertEqual(24000, sum(slaves.values()))


class MapAndHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history = history_blocks(ROOT)

    def test_arable_caps_and_prime_provinces_by_opening_owner(self):
        states = parse_state_blocks(ROOT / 'map_data/state_regions/04_subsaharan_africa.txt')
        for name, cap, primes in (
            ('LOURENCO_MARQUES', 35, {'x54CDC5': 'POR'}),
            ('ZAMBEZIA', 55, {'xD7451D': 'POR', 'x357FEE': 'MTP', 'x667225': 'POR',
                              'x598E16': 'GZA', 'x6EDE1E': 'POR', 'xF0ABE1': 'POR'}),
            ('MOCAMBIQUE', 86, {'x02EB92': 'MRV', 'x694CF9': 'MRV'}),
            ('ZAMBIA', 30, {'x55D19D': 'LZO', 'x6FBDD5': 'LZO'}),
            ('KAZEMBE', 32, {'xD2E030': 'BMB', 'x99BE2B': 'KZM'}),
        ):
            with self.subTest(region=name):
                region = 'STATE_' + name
                fields = statements(states[region])
                self.assertEqual(str(cap), field(fields, 'arable_land'))
                self.assertCountEqual(primes.keys(), [p.strip('"') for p, _, _ in field(fields, 'prime_land')])
                self.assertLessEqual(primes.keys(), {p.strip('"') for p, _, _ in field(fields, 'provinces')})
                assigned = [(p, field(state, 'country')) for key, _, state in statements(self.history[region])
                            if key == 'create_state' for p, _, _ in field(state, 'owned_provinces') if p in primes]
                self.assertCountEqual([(p, 'c:' + tag) for p, tag in primes.items()], assigned)

    def test_homelands_follow_the_a1_settlement(self):
        def homelands(region):
            return {v for k, _, v in statements(self.history['STATE_' + region]) if k == 'add_homeland'}

        self.assertLessEqual({'cu:cuwabo', 'cu:chewa', 'cu:ngoni'}, homelands('ZAMBEZIA'))
        self.assertIn('cu:swahili', homelands('MOCAMBIQUE'))
        self.assertIn('cu:tonga', homelands('ZAMBIA'))
        self.assertNotIn('cu:lacustrine_bantu', homelands('MOCAMBIQUE') | homelands('ZAMBEZIA'))
        self.assertIn('cu:lacustrine_bantu', homelands('KAZEMBE'))

    def test_cuwabo_culture_names_and_generated_modifiers(self):
        culture = block('common/cultures/sb_southern_african_cultures.txt', 'cuwabo')
        self.assertEqual(('heritage_eastern_bantu', 'language_makua', 'animist'),
                         tuple(field(culture, k) for k in ('heritage', 'language', 'religion')))
        names = {k for pool in ('noble_last_names', 'common_last_names') for k, _, _ in field(culture, pool)}
        new = {'Bala', 'Voabil', 'Coroa', 'Tadeliua'}
        self.assertLessEqual(new, names)
        self.assertLessEqual(new | {'cuwabo'}, localization_keys(ROOT / 'localization/english/sb_cultures_l_english.yml'))
        effects = {
            'standard_of_living': 'state_cuwabo_standard_of_living_add',
            'cultural_acceptance': 'country_cuwabo_cultural_acceptance_add',
            'fervor_target': 'country_fervor_target_cuwabo_add',
        }
        types = definitions('common/modifier_type_definitions/sb_culture_generated_modifier_types.txt')
        modifiers = definitions('common/static_modifiers/sb_culture_generated_modifiers.txt')
        self.assertEqual(set(effects.values()), {k for k in types if 'cuwabo' in k})
        expected = {f'cuwabo_{effect}_modifier_{sign}': modifier for effect, modifier in effects.items()
                    for sign in ('positive', 'negative')}
        self.assertEqual(expected.keys(), {k for k in modifiers if k.startswith('cuwabo_')})
        for key, modifier in expected.items():
            self.assertIn((modifier, '=', '1'), modifiers[key], key)

    def test_kazembe_population_shadow_corrects_only_the_country(self):
        path = 'common/history/population/kzm - kazembe.txt'
        data = (ROOT / path).read_bytes()
        self.assertTrue(data.startswith(BOM_UTF8))
        self.assertEqual(['c:KZM'], [k for k, _, _ in statements(data.decode('utf-8-sig'))])
        self.assertNotIn(b'c:MSK', data)
        if GAME:
            self.assertEqual((GAME / path).read_bytes().replace(b'c:MSK', b'c:KZM'), data)
        inventory = json.loads((ROOT / 'Docs/compatibility/override_inventory.json').read_bytes())
        entry, = [e for e in inventory['same_path_files'] if e['path'] == path]
        self.assertEqual('country:KZM', entry['scope'])
        self.assertEqual(hashlib.sha256(data).hexdigest(), entry['mod_sha256'])
