"""Evaluate Cape movement eligibility. Native recruitment remains a runtime check."""
import unittest

from tests.test_not_grouping import definition, field, walk
from tests.test_performance_precision import PulseRuntime
from tests.test_zulu_court_politics import CourtRuntime, ROOT
from tests.test_zulu_institutions_laws import GAME, child, statements
from tools.check_override_inventory import find_object


SOURCE = (ROOT/'common/political_movements/sb_political_movements.txt').read_text(encoding='utf-8-sig')
CREATION = statements(child(find_object(SOURCE, 'movement_sb_cape_liberal'), 'creation_trigger'))
MOVEMENTS = {
    'movement_sb_eastern_cape_separatist': {
        'ideology_ethno_nationalist': 1250,
        'ideology_sb_settler_colonialist_leader': 1250,
        'ideology_sb_smallholder_agrarian_leader': 250,
    },
    'movement_sb_cape_liberal': {
        'ideology_sb_cape_liberal_leader': 600,
        'ideology_humanitarian': 600,
        'ideology_reformer': 200,
    },
}
SHARED_GROUPS = ('ig_trade_unions', 'ig_industrialists', 'ig_petty_bourgeoisie')


class CapeMovementPressure(unittest.TestCase):
    def test_both_movements_admit_shared_groups_with_matching_agitators(self):
        rt = CourtRuntime([])
        for name, weights in MOVEMENTS.items():
            movement = statements(find_object(SOURCE, name))
            self.assertCountEqual(weights, [k for k, _, _ in field(movement, 'character_ideologies')])
            pressure = field(movement, 'can_pressure_interest_group')
            support = field(movement, 'character_support_trigger')
            weight = field(movement, 'character_support_weight')
            for group in SHARED_GROUPS:
                with self.subTest(movement=name, group=group):
                    rt.scopes['interest_group'] = {'type': group}
                    self.assertTrue(rt.condition(pressure, rt.scopes['interest_group']))
                    for ideology, expected in weights.items():
                        self.assertTrue(rt.condition(support, {'ideology': ideology}), ideology)
                        self.assertEqual(expected, rt.calc(weight, {'ideology': ideology}), ideology)
                    for old in ('ideology_jingoist_leader', 'ideology_traditionalist', 'ideology_liberal_leader'):
                        self.assertFalse(rt.condition(support, {'ideology': old}), old)

    def test_local_leaders_mirror_laws_and_use_leader_badges(self):
        class RegionalRuntime(PulseRuntime):
            def ref(self, key, scope, prev=None):
                if key.startswith('sr:'):
                    return key
                return super().ref(key, scope, prev)

        source = 'common/ideologies/sb_ideologies.txt'
        rt = RegionalRuntime()
        for leader, profile in (('settler_colonialist', 'settler_separatist'),
                                ('smallholder_agrarian', 'kleinboer_agrarianism'),
                                ('cape_liberal', 'cape_liberal')):
            with self.subTest(leader=leader):
                character = definition(source, f'ideology_sb_{leader}_leader')
                original = definition(source, 'ideology_sb_' + profile)
                self.assertEqual('yes', field(character, 'character_ideology'))
                self.assertEqual([n for n in original if n[0].startswith('lawgroup_')],
                                 [n for n in character if n[0].startswith('lawgroup_')])
                icon = field(character, 'icon').strip('"')
                self.assertIn('/ideology_leader/', icon)
                if leader == 'cape_liberal':
                    self.assertEqual('gfx/interface/icons/ideology_icons/ideology_leader/ideology_leader_liberal.dds', icon)
                    if GAME:
                        self.assertTrue((GAME / icon).is_file(), icon)
                else:
                    badge = (ROOT / icon).read_bytes()
                    template = (ROOT / 'gfx/interface/icons/ideology_icons/sb_ideology_leader_background.dds').read_bytes()
                    self.assertEqual(template[:128], badge[:128])  # BGRA8, dimensions, mip count and flags
                    self.assertEqual(128 + 4 * sum(n*n for n in (220, 110, 55, 27, 13, 6, 3, 1)), len(badge))
                    self.assertNotEqual(template[128:], badge[128:])
                gate = field(character, 'country_trigger')
                for tag, culture, local in [('CAP', 'anglo_african', True), ('TRN', 'boer', True),
                                            ('ZUL', 'zulu', True), ('GBR', 'anglo_african', False),
                                            ('JAP', 'japanese', False)]:
                    country = dict(id=tag, primary_cultures={'cu:' + culture},
                                   capital={'region': 'sr:region_southern_africa' if local else 'sr:other'})
                    expected = tag == 'CAP' or (tag == 'TRN' and leader != 'cape_liberal')
                    self.assertEqual(expected, rt.condition(gate, country), tag)

    def test_ecsl_uprisings_admit_the_same_groups_as_pressure(self):
        movement = statements(find_object(SOURCE, 'movement_sb_eastern_cape_separatist'))
        pressure = field(movement, 'can_pressure_interest_group')
        for mode in ('revolution', 'secession'):
            join = field(field(movement, mode), 'interest_group_can_join')
            self.assertCountEqual(field(pressure, 'OR'), field(join, 'OR'), mode)

    def test_ecsl_traders_get_occupation_and_frontier_weight_with_existing_exclusions(self):
        movement = statements(find_object(SOURCE, 'movement_sb_eastern_cape_separatist'))
        eligible = field(movement, 'pop_support_trigger')
        weight = field(movement, 'pop_support_weight')
        rt = PulseRuntime()
        rt.cultures['cu:xhosa']['traits'].add('tradition_southern_bantu')
        rt.cultures['cu:san']['traits'].add('heritage_khoisan')
        for job in ('shopkeepers', 'capitalists'):
            with self.subTest(job=job):
                pop = dict(is_pop_type=job, culture='cu:british', owner={}, pop_radical_fraction=0,
                           literacy_rate=.90, state=dict(state_region='s:STATE_EASTERN_CAPE', state_urbanization_rate=0))
                self.assertTrue(rt.condition(eligible, pop))
                self.assertEqual(52, rt.calc(weight, pop))  # (11 base + 15 occupation) × 2
                self.assertIn((f'"POP_{job.upper()}"', 15), rt.breakdown)
                self.assertIn(f'movement_support_{job}', [k for k, _, _ in field(movement, 'pop_support_factors')])
                pop['state']['state_region'] = 's:STATE_CAPE_COLONY'
                self.assertEqual(26, rt.calc(weight, pop))
                for culture in ('cu:xhosa', 'cu:san'):
                    self.assertFalse(rt.condition(eligible, dict(pop, culture=culture)))
                    self.assertEqual(0, rt.calc(weight, dict(pop, culture=culture)))
                self.assertFalse(rt.condition(eligible, dict(pop, is_pop_type='clerks')))

    def test_startup_creates_unassigned_movements(self):
        history = definition('common/history/political_movements/sb_movements.txt', 'POLITICAL_MOVEMENTS')
        self.assertCountEqual(
            [('create_political_movement', '=', [('type', '=', name)]) for name in MOVEMENTS],
            field(history, 'c:CAP'),
        )
        for name in MOVEMENTS:
            movement = statements(find_object(SOURCE, name))
            self.assertEqual([('add_movement_enthusiasm_modifier', '=', 'yes')], field(movement, 'on_created'))
        country = definition('common/history/countries/cap - cape colony.txt', 'COUNTRIES')
        startup = definition('common/on_actions/sb_startup_on_action_handlers.txt', 'sb_on_game_started')
        for key, _, nodes in walk(country + startup):
            if key == 'c:CAP':
                for effect, _, value in walk(nodes):
                    self.assertNotIn(effect, ('ig:'+group for group in SHARED_GROUPS))
                    self.assertNotIn(value, (*MOVEMENTS, *SHARED_GROUPS))


class CapeLiberalCreation(unittest.TestCase):
    def test_open_contest_admits_starting_subjecthood_and_racial_segregation(self):
        rt = CourtRuntime([])
        rt.country.update(id='CAP', journal_entries={'je_sb_cape_politics'})
        for law in ('law_subjecthood', 'law_racial_segregation'):
            rt.country['laws'] = {'law_type:'+law}
            self.assertTrue(rt.condition(CREATION, rt.country), law)
            rt.country['vars']['sb_cape_liberal_resolved_var'] = 1
            self.assertFalse(rt.condition(CREATION, rt.country), law)
            rt.country['vars'].clear()
            rt.country['journal_entries'].clear()
            self.assertFalse(rt.condition(CREATION, rt.country), law)
            rt.country['journal_entries'].add('je_sb_cape_politics')

    def test_other_countries_and_citizenship_laws_stay_ineligible(self):
        rt = CourtRuntime([])
        rt.country.update(id='NAL', laws={'law_type:law_subjecthood'}, journal_entries={'je_sb_cape_politics'})
        self.assertFalse(rt.condition(CREATION, rt.country))
        rt.country['id'] = 'CAP'
        for law in ('law_cultural_exclusion', 'law_multicultural', 'law_ethnostate'):
            rt.country['laws'] = {'law_type:'+law}
            self.assertFalse(rt.condition(CREATION, rt.country), law)


if __name__ == '__main__':
    unittest.main()
