"""Evaluate Cape movement eligibility. Native recruitment remains a runtime check."""
import unittest

from tests.test_not_grouping import definition, field, walk
from tests.test_performance_precision import PulseRuntime
from tests.test_zulu_court_politics import CourtRuntime, ROOT
from tests.test_zulu_institutions_laws import child, statements
from tools.check_override_inventory import find_object


SOURCE = (ROOT/'common/political_movements/sb_political_movements.txt').read_text(encoding='utf-8-sig')
CREATION = statements(child(find_object(SOURCE, 'movement_sb_cape_liberal'), 'creation_trigger'))
MOVEMENTS = {
    'movement_sb_eastern_cape_separatist': 'ideology_jingoist_leader',
    'movement_sb_cape_liberal': 'ideology_liberal_leader',
}
SHARED_GROUPS = ('ig_trade_unions', 'ig_industrialists', 'ig_petty_bourgeoisie')


class CapeMovementPressure(unittest.TestCase):
    def test_both_movements_admit_shared_groups_with_matching_agitators(self):
        rt = CourtRuntime([])
        for name, ideology in MOVEMENTS.items():
            movement = statements(find_object(SOURCE, name))
            pressure = field(movement, 'can_pressure_interest_group')
            support = field(movement, 'character_support_trigger')
            for group in SHARED_GROUPS:
                with self.subTest(movement=name, group=group):
                    rt.scopes['interest_group'] = {'type': group}
                    self.assertTrue(rt.condition(pressure, rt.scopes['interest_group']))
                    self.assertTrue(rt.condition(support, {'ideology': ideology}))
                    self.assertFalse(rt.condition(support, {'ideology': 'ideology_royalist'}))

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
        rt.cultures['cu:xhosa']['traits'].add('heritage_southern_bantu')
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
