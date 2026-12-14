"""WP-A1 population, identity and handoff contracts executed against the shipped scripts."""
from collections import Counter
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from tests.test_colonial_government_and_bst_raids import PatchRuntime
from tests.test_performance_precision import PulseRuntime
from tests.test_zulu_court_politics import EFFECTS, TRIGGERS, definitions
from tests.test_zulu_frontier_followup import ROOT, block, field

CAPE, BOER, AFR = 'cu:cape_dutch', 'cu:boer', 'cu:afrikaner'
MARKER, RECEIPT = 'cu:sb_raid_transfer', 'sb_afrikaner_merger_done'
TREK = 'common/scripted_effects/sb_trek_migration.txt'
MOVE = 'sb_move_cape_dutch_trek_slice'
MERGER = 'sb_apply_afrikaner_merger'
SCRIPTS = {}
for filename in (TREK, 'common/scripted_effects/sb_afrikaner_merger_effects.txt',
                 'common/scripted_effects/sb_cape_politics_effects.txt'):
    SCRIPTS.update(definitions(filename))


def descendants(nodes, name):
    for key, _, value in nodes:
        if key == name:
            yield value
        if isinstance(value, list):
            yield from descendants(value, name)


def totals(state):
    result = Counter()
    for pop in state['pops']:
        result[pop['culture']] += pop['total_size']
    return result


class SettlerRuntime(PatchRuntime):
    """Use the raid fixture's merging pop operations and a foreign event root."""
    def __init__(self):
        super().__init__([])
        self.countries = {}
        self.characters = []
        self.regions = []
        self.missing = set()

    def ref(self, key, scope, prev=None):
        if key in self.missing:
            return None
        if key.startswith('c:'):
            return self.countries.get(key[2:])
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key in ('country_has_primary_culture', 'is_homeland'):
                result = self.ref(value, scope) in scope['cultures']
            elif key == 'any_primary_culture':
                count, = value
                assert count[:2] == ('count', '=')
                result = len(scope['cultures']) == int(count[2])
            elif key == 'has_variable' and isinstance(scope, str):
                result = False   # No amendment-granted obsession in this fixture.
            elif key in ('sb_is_imperial_confederation_participant',
                         'sb_is_imperial_confederation_level_1_british_subject'):
                result = scope[key]
            else:
                result = super().condition([node], scope, prev)
            if not result:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == 'move_partial_pop':
                dest = self.ref(field(value, 'state'), scope)
                moved = int(scope['total_size'] * float(field(value, 'population_ratio')))
                self.add_pop(dest, moved, scope['culture'], scope['is_pop_type'])
                scope['total_size'] -= moved
            elif key in ('every_country', 'every_state_region', 'every_character', 'every_scope_culture'):
                items = {'every_country': self.countries.values(), 'every_state_region': self.regions,
                         'every_character': self.characters, 'every_scope_culture': scope.get('cultures', ())}[key]
                for item in items:
                    if self.condition(field(value, 'limit'), item, scope):
                        self.effect([n for n in value if n[0] != 'limit'], item, scope)
            elif key in ('add_primary_culture', 'remove_primary_culture', 'add_homeland', 'remove_homeland'):
                culture = self.ref(value, scope)
                if key.startswith('add'):
                    scope['cultures'].add(culture)
                else:
                    scope['cultures'].remove(culture)
                    if key == 'remove_primary_culture':
                        assert scope['cultures'], 'removed the last primary'
            elif key == 'change_character_culture':
                scope['culture'] = value
            else:
                super().effect([node], scope, prev)


@patch.dict(EFFECTS, SCRIPTS)
@patch.dict(TRIGGERS, definitions('common/scripted_triggers/sb_afrikaner_bond_triggers.txt'))
class ThreeCultureSplit(TestCase):
    def test_starting_records_and_effective_homelands(self):
        pops = definitions('common/history/pops/04_subsaharan_africa.txt')['POPS']
        settlers = Counter()
        for region, _, states in pops:
            for owner, _, state in states:
                for creation in descendants(state, 'create_pop'):
                    culture = field(creation, 'culture')
                    if 'cu:' + culture in (BOER, CAPE, AFR):
                        settlers[region, owner, culture] += int(field(creation, 'size'))
        self.assertEqual(settlers, {
            ('s:STATE_EASTERN_CAPE', 'region_state:CAP', 'cape_dutch'): 12500,
            ('s:STATE_CAPE_COLONY', 'region_state:CAP', 'cape_dutch'): 33500,
            ('s:STATE_NORTHERN_CAPE', 'region_state:CAP', 'cape_dutch'): 5000,
            ('s:STATE_VRYSTAAT', 'region_state:ORA', 'boer'): 3000,
        })
        states = definitions('common/history/states/00_states.txt')['STATES']
        capes = {r for r, _, body in states if CAPE in descendants(body, 'add_homeland')}
        self.assertEqual(capes, {r for (r, _, culture) in settlers if culture == 'cape_dutch'})
        self.assertNotIn(AFR, list(descendants(states, 'add_homeland')))
        startup = block('common/on_actions/sb_startup_on_action_handlers.txt', 'sb_on_game_started')
        for region in ('VRYSTAAT', 'TRANSVAAL', 'EAST_TRANSVAAL', 'NORTHERN_TRANSVAAL'):
            self.assertTrue(any(BOER in descendants(body, 'remove_homeland')
                                for body in descendants(startup, 's:STATE_' + region)))

    def test_transfer_conserves_each_cohort_even_when_native_moves_merge_pops(self):
        for merged, occupied in product((False, True), (False, True)):
            with self.subTest(merged=merged, occupied=occupied):
                rt = SettlerRuntime()
                donor, dest = ({'owner': tag, 'pops': []} for tag in ('CAP', 'ORA'))
                for culture, size, job in ((CAPE, 800, 'farmers'), (CAPE, 400, 'clerks'),
                                           (BOER, 200, 'farmers'), (AFR, 600, 'clerks')):
                    rt.add_pop(donor, size, culture, job)
                for culture, size in ((CAPE, 190), (BOER, 97), (AFR, 31)):
                    rt.add_pop(dest, size, culture, 'farmers')
                if occupied:
                    rt.add_pop(dest, 63, MARKER, 'farmers')
                if merged:
                    rt.global_vars[RECEIPT] = 1
                population_before = sum(totals(donor).values()) + sum(totals(dest).values())
                rt.scopes['destination'] = dest
                rt.effect([(MOVE, '=', [('DEST', '=', 'scope:destination'), ('RATIO', '=', '0.025')])], donor)
                self.assertEqual(totals(donor), {CAPE: 1200 if merged else 1170,
                                                 BOER: 200 if merged else 195, AFR: 585 if merged else 600})
                self.assertEqual(totals(dest), Counter({CAPE: 190, BOER: 97 if merged else 132,
                                                AFR: 46 if merged else 31, MARKER: 63 if occupied else 0}))
                self.assertEqual(population_before, sum(totals(donor).values()) + sum(totals(dest).values()))

    def test_transfer_rejects_same_missing_and_fully_occupied_destinations(self):
        rt = SettlerRuntime()
        donor = {'owner': 'CAP', 'pops': []}
        dest = {'owner': 'ORA', 'pops': []}
        rt.add_pop(donor, 1000, CAPE, 'farmers')
        for culture in (CAPE, MARKER, 'cu:promethean', AFR):
            rt.add_pop(dest, 100, culture, 'farmers')
        for target in (None, donor, dest):
            rt.scopes.update(destination=target, sb_trek_resident_marker=MARKER)
            rt.effect([(MOVE, '=', [('DEST', '=', 'scope:destination'), ('RATIO', '=', '0.05')])], donor)
            self.assertEqual({CAPE: 1000}, totals(donor))
            self.assertEqual(400, sum(totals(dest).values()))

        # When the preferred markers are occupied, a culture represented elsewhere
        # can stage the residents. It must be absent locally, and cannot be Boer.
        rt.countries['FRA'] = {'cultures': [BOER, 'cu:french']}
        rt.effect([(MOVE, '=', [('DEST', '=', 'scope:destination'), ('RATIO', '=', '0.05')])], donor)
        self.assertEqual(totals(dest), {CAPE: 100, MARKER: 100, 'cu:promethean': 100, AFR: 100, BOER: 50})
        self.assertEqual(totals(donor), {CAPE: 950})

    def test_transvaal_founding_adds_one_boer_seed_alongside_cape_transfers(self):
        spawn = SCRIPTS['sb_spawn_transvaal_republic_v2']
        package = 'sb_seed_trn_v2_start_package'
        self.assertEqual(['yes'], list(descendants(spawn, package)))
        country = field(SCRIPTS[package], 'c:TRN')
        target = field(country, 'random_scope_state')
        self.assertEqual([('state_region', '=', 's:STATE_TRANSVAAL')], field(target, 'limit'))
        seeds = [v for k, _, v in target if k == 'create_pop']
        self.assertEqual([{'culture': 'boer', 'religion': 'protestant', 'size': '1000'}],
                         [{k: v for k, _, v in seed} for seed in seeds])
        self.assertEqual(seeds, list(descendants(SCRIPTS[package], 'create_pop')))
        self.assertEqual('yes', field(country, 'sb_move_trn_v2_cape_trekkers_to_transvaal'))

    def test_all_cape_transfers_keep_donor_regions_and_ratios(self):
        natal = 'common/scripted_effects/sb_natalia_effects.txt'
        cases = (
            (TREK, 'sb_move_great_trek_completion_cape_boer_slice', [('every_scope_state', .05)]),
            (TREK, 'sb_seed_zpb_initial_trekker_arrivals', [('s:STATE_EASTERN_CAPE', .06), ('s:STATE_NORTHERN_CAPE', .04)]),
            (TREK, 'sb_move_mtb_defeat_cape_ec_trekkers_to_vrystaat', [('s:STATE_EASTERN_CAPE', .075), ('s:STATE_CAPE_COLONY', .05)]),
            (TREK, 'sb_move_trn_v2_cape_trekkers_to_transvaal', [('s:STATE_CAPE_COLONY', .1), ('s:STATE_NORTHERN_CAPE', .05), ('s:STATE_EASTERN_CAPE', .05)]),
            (natal, 'sb_create_natalia_republic_if_missing', [('s:STATE_CAPE_COLONY', .05)]),
            (natal, 'sb_create_natalia_frontier_republic_if_missing', [('s:STATE_CAPE_COLONY', .05)]),
            ('common/scripted_effects/sb_bechuanaland_corridor_effects.txt', 'sb_bechuanaland_move_cape_boers_to_sgo',
             [(r, .025) for r in ('s:STATE_CAPE_COLONY', 's:STATE_EASTERN_CAPE', 's:STATE_NORTHERN_CAPE')]),
            ('events/sb_bst_frontier_events.txt', 'sb_bst_frontier.300', [('s:STATE_EASTERN_CAPE', .05)]),
        )
        for path, name, sources in cases:
            nodes = block(path, name)
            with self.subTest(name=name):
                self.assertEqual(len(sources), len(list(descendants(nodes, MOVE))))
                for region, ratio in sources:
                    scopes = descendants(nodes, region)
                    donors = scopes if region == 'every_scope_state' else (
                        d for s in scopes for d in descendants(s, 'region_state:CAP'))
                    self.assertEqual([ratio], [float(field(args, 'RATIO')) for d in donors for args in descendants(d, MOVE)])
                if path == natal:
                    self.assertLess(str(nodes).index(MOVE), str(nodes).index('create_country'))

    def test_cape_settler_and_albany_recognition_and_annual_assimilation(self):
        events = 'events/sb_cape_events.txt'
        grant = 'sb_add_cape_settler_primary'
        for event in ('sb_cape.101', 'sb_cape.125'):
            award, = [body for body in descendants(block(events, event), 'if') if (grant, '=', 'yes') in body]
            self.assertEqual(set(descendants(field(award, 'limit'), 'has_law')),
                             {'law_type:law_racial_segregation', 'law_type:law_national_supremacy'})
        self.assertTrue(any(list(descendants(albany, grant)) for albany in descendants(block(events, 'sb_cape.200'), 'c:ABY')))
        handler = block('common/on_actions/sb_cape_on_action_handlers.txt', 'sb_on_cape_yearly_pulse_country')
        for merged, tag in product((False, True), ('CAP', 'ABY')):
            rt, yearly = SettlerRuntime(), PulseRuntime()
            if merged:
                rt.global_vars[RECEIPT] = yearly.global_vars[RECEIPT] = 1
            actor = {'id': tag, 'cultures': {'cu:anglo_african'}}
            rt.effect([(grant, '=', 'yes')] * 2, actor)
            target = AFR if merged else CAPE
            self.assertEqual(actor['cultures'], {'cu:anglo_african', target})
            pops = [dict(id=c, culture=c, religion='rel:protestant') for c in (CAPE, BOER, AFR, 'cu:german', 'cu:british')]
            yearly.execute(field(handler, 'effect'), {'id': 'CAP', 'states': [{'state_region': 's:STATE_CAPE_COLONY', 'pops': pops}]})
            self.assertEqual(yearly.operations, [('change_pop_culture', 'cu:german', target, '0.02')])

    def test_blossoming_nationhood_and_mixed_state_shares(self):
        fail = block('common/scripted_effects/sb_eastern_sphere_effects.txt', 'sb_imperial_confederation_fail_scheme')
        award, = (b for b in descendants(fail, 'every_country') if list(descendants(b, 'name')) == ['sb_boer_blossoming_nationhood'])
        rt = SettlerRuntime()
        for tag, cultures in product(('TRN', 'CAP', 'ABY'), ({BOER}, {AFR}, {CAPE}, {AFR, 'cu:british'}, {BOER, 'cu:anglo_african'})):
            actor = dict(id=tag, alive=True, cultures=cultures, sb_is_imperial_confederation_participant=True,
                         sb_is_imperial_confederation_level_1_british_subject=False)
            self.assertEqual(rt.condition(field(award, 'limit'), actor), tag == 'TRN' and cultures in ({BOER}, {AFR}))
        value = block('common/script_values/sb_dutch_settler_values.txt', 'sb_republican_settler_share')
        for size, expected in ((0, 0), (2000, .055), (1000, .11)):
            state = {'state_population': size, 'pops': [{'culture': c, 'total_size': n} for c, n in ((BOER, 60), (AFR, 50), (CAPE, 20))]}
            self.assertEqual(rt.calc(value, state), expected)

    def test_merger_guard_and_worldwide_replacement(self):
        rt = SettlerRuntime()
        foreign_root = rt.scopes['root']
        def apply():
            rt.effect(SCRIPTS[MERGER], foreign_root)
        apply()
        self.assertNotIn(RECEIPT, rt.global_vars)
        saf = rt.countries['SAF'] = dict(id='SAF', alive=False, vars={}, cultures={'cu:british'}, pops=[])
        apply()
        self.assertNotIn(RECEIPT, rt.global_vars)
        saf['alive'] = True
        for missing in (CAPE, AFR):
            rt.missing = {missing}
            apply()
            self.assertNotIn(RECEIPT, rt.global_vars)
        rt.missing.clear()
        for tag, cultures in (('ORA', {BOER}), ('ABY', {CAPE, 'cu:british'}), ('FRA', {'cu:french'})):
            country = rt.countries[tag] = dict(id=tag, alive=True, vars={}, cultures=cultures, pops=[])
            state = dict(owner=tag, pops=country['pops'])
            for c in (BOER, CAPE, 'cu:griqua'):
                rt.add_pop(state, 1000, c, 'farmers')
        rt.regions = [dict(cultures={BOER, CAPE, 'cu:sotho'}), dict(cultures={'cu:french'})]
        exile = dict(culture=CAPE, alive=True)
        dead = dict(culture=BOER, alive=False)
        rt.characters = [exile, dead]
        apply()
        self.assertIn(RECEIPT, rt.global_vars)
        self.assertEqual([saf['cultures'], rt.countries['ORA']['cultures'], rt.countries['ABY']['cultures'],
                          rt.countries['FRA']['cultures']], [{AFR, 'cu:british'}, {AFR}, {AFR, 'cu:british'}, {'cu:french'}])
        for tag in ('ORA', 'ABY', 'FRA'):
            self.assertEqual(totals(rt.countries[tag]), {AFR: 2000, 'cu:griqua': 1000})
        self.assertEqual([r['cultures'] for r in rt.regions], [{AFR, 'cu:sotho'}, {'cu:french'}])
        self.assertEqual((exile['culture'], dead['culture']), (AFR, BOER))
        exile['culture'] = BOER
        apply()
        self.assertEqual(exile['culture'], BOER)
        for path in [*ROOT.glob('common/on_actions/*.txt'), ROOT/'common/scripted_effects/sb_eastern_sphere_effects.txt']:
            self.assertNotIn(MERGER + ' = yes', path.read_text(encoding='utf-8-sig'), path.name)

    def test_formation_and_release_normalise_installed_primaries_in_both_phases(self):
        actions = definitions('common/on_actions/sb_afrikaner_culture_on_actions.txt')
        actions['on_country_formed'] = block('common/on_actions/sb_cap_subject_cleanup_on_actions.txt', 'on_country_formed')
        releases = ['on_country_released_as_' + mode for mode in ('independent', 'own_subject', 'company_subject', 'overlord_subject')]
        definition = block('common/country_definitions/zz_sb_southern_africa_country_definition_overrides.txt', 'REPLACE:SAF')
        installed = {'cu:' + name for name, _, _ in field(definition, 'cultures')}
        anglo = 'cu:anglo_african'
        self.assertEqual({anglo, CAPE, BOER, AFR}, installed)
        cases = [('SAF', installed, {anglo, CAPE, BOER}, {anglo, AFR}),
                 ('SAF', {'cu:british'}, {'cu:british'}, {'cu:british', AFR}),
                 ('TRN', {BOER}, {BOER}, {AFR}),
                 ('D01', {AFR}, {BOER}, {AFR}),
                 ('D01', {AFR, 'cu:french'}, {'cu:french'}, {AFR, 'cu:french'})]
        for route, merged, (tag, primaries, before, after) in product(['on_country_formed', *releases], (False, True), cases):
            with self.subTest(route=route, merged=merged, tag=tag, primaries=primaries):
                rt = SettlerRuntime()
                country = {'id': tag, 'cultures': primaries.copy()}
                releaser = {'id': 'ABY', 'cultures': {AFR, CAPE}}
                actor = country
                if route in releases:
                    actor = releaser
                    rt.scopes['target'] = country
                rt.scopes['root'] = actor
                if merged:
                    rt.global_vars[RECEIPT] = 1
                for name, _, _ in field(actions[route], 'on_actions'):
                    if name in actions:
                        guard = next((v for k, _, v in actions[name] if k == 'trigger'), [])
                        if rt.condition(guard, actor):
                            rt.effect(field(actions[name], 'effect'), actor)
                self.assertEqual(country['cultures'], after if merged else before)
                self.assertEqual(releaser['cultures'], {AFR, CAPE})
                self.assertEqual(RECEIPT in rt.global_vars, merged)

    def test_character_creation_only_normalises_after_merger(self):
        handler = block('common/on_actions/sb_afrikaner_culture_on_actions.txt', 'sb_on_afrikaner_character_creation')
        rt = SettlerRuntime()
        newborn = {'culture': BOER}
        for merged in (False, True):
            if merged:
                rt.global_vars[RECEIPT] = 1
            if rt.condition(field(handler, 'trigger'), newborn):
                rt.effect(field(handler, 'effect'), newborn)
            self.assertEqual(newborn['culture'], AFR if merged else BOER)
