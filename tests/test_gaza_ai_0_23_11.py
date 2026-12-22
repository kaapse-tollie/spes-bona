"""Gaza's AI rules while it consolidates. Native strategy scoring and law odds need DP replay."""
import re
import unittest

from tests.test_gaza_consolidation_bc_and_succession import (
    BUTTONS, EVENTS, GATES, GazaRuntime, GazaTestCase, HELPERS, JE, JOURNAL, NORTH, PULSE)
from tests.je_outcomes import outcome_nodes
from tests.test_v022b_pillars_1_to_3 import direct
from tests.test_zulu_court_politics import definitions
from tests.test_zulu_frontier_followup import field
from tests.test_zulu_institutions_laws import GAME

STRATEGIES = definitions('common/ai_strategies/sb_ai_strategies.txt')
ADMIN, POLITICAL = 'ai_strategy_sb_gaza_consolidation', 'ai_strategy_sb_gaza_institutions'
FALLBACK = {ADMIN: 'ai_strategy_agricultural_expansion', POLITICAL: 'ai_strategy_conservative_agenda'}
SLOT = {**{k: 'administrative' for k in (ADMIN, FALLBACK[ADMIN])}, **{k: 'political' for k in (POLITICAL, FALLBACK[POLITICAL])}}
HOSPITALS, POLICE, LOCAL = 'law_type:law_charitable_health_system', 'law_type:law_dedicated_police', 'law_type:law_local_police'
COMPARE = {'>=': lambda a, b: a >= b, '>': lambda a, b: a > b, '<': lambda a, b: a < b, '=': lambda a, b: a == b}


class GazaAIRuntime(GazaRuntime):
    NUMBERS = ('authority', 'net_total_income', 'government_legitimacy', 'scaled_gold_reserves')
    FLAGS = ('enacting_any_law', 'is_at_war', 'is_being_suppressed')

    def __init__(self):
        super().__init__()
        self.country.update(is_ai=True, authority=0, net_total_income=0, government_legitimacy=50, scaled_gold_reserves=0,
                            enacting_any_law=False, is_at_war=False, strategies={}, techs=set(), buildings=[],
                            laws={'law_type:law_no_health_system', 'law_type:law_no_police'}, chances={}, enacting=[])

    def movement(self, *args, **kwargs):
        movement = super().movement(*args, **kwargs)
        movement['is_being_suppressed'] = False
        return movement

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key in self.NUMBERS:
                ok = COMPARE[op](scope[key], float(value))
            elif key in self.FLAGS:
                ok = scope[key] == (value == 'yes')
            elif key == 'has_strategy':
                ok = value in scope['strategies'].values()
            elif key == 'has_technology_researched':
                ok = value in scope['techs']
            elif key == 'has_law' and value in ('law_type:law_no_health_system', 'law_type:law_no_police', LOCAL):
                ok = value in scope['laws']
            elif key == 'is_enacting_law':
                ok = scope['enacting_any_law'] and scope['enacting'][-1:] == [value]
            elif key.startswith('"enactment_chance_for_law('):
                ok = COMPARE[op](scope['chances'].get(key[key.index('(') + 1:key.index(')')], 0), float(value))
            elif key == 'is_building_type':
                ok = scope['type'] == value
            elif key == 'gold_reserves' and value == 'sb_gaza_royal_hearings_price':
                ok = COMPARE[op](scope[key], scope['gold_reserves_limit'] * .25)
            else:
                ok = super().condition([(key, op, value)], scope, prev)
            if not ok:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == 'set_strategy':
                scope['strategies'][SLOT[value]] = value
                self.trace.append(key)
            elif key == 'set_suppression':
                assert scope['is_being_suppressed'] != (value == 'yes')
                scope['is_being_suppressed'] = value == 'yes'
            elif key == 'start_enactment':
                assert not scope['enacting_any_law']
                scope['enacting_any_law'] = True
                scope['enacting'].append(value)
            elif key == 'every_political_movement':
                for movement in scope['movements']:
                    if self.condition(field(value, 'limit'), movement, scope):
                        self.effect([n for n in value if n[0] != 'limit'], movement, scope)
            else:
                super().effect([node], scope, prev)

    def score(self, button):
        chance = field(BUTTONS[button], 'ai_chance')
        total = float(field(chance, 'value'))
        for branch in direct(chance, 'if'):
            if self.condition(field(branch, 'limit'), self.country):
                total += float(field(branch, 'add'))
        return total


class GazaAITest(GazaTestCase):
    def setUp(self):
        self.rt = GazaAIRuntime()
        self.gaza = self.rt.country
        self.rt.open_journal()
        # The opening event launches its own movements. Each test names the ones it needs.
        self.gaza['movements'].clear()

    def run_helper(self, name):
        self.rt.effect(HELPERS[name], self.gaza)

    def suppressed(self):
        return [m['culture'] for m in self.gaza['movements'] if m['is_being_suppressed']]

    def test_strategies_apply_in_running_saves_return_after_a_reroll_and_never_touch_a_player(self):
        g = self.gaza
        self.rt.effect(PULSE, g)
        self.assertEqual({'administrative': ADMIN, 'political': POLITICAL}, g['strategies'])
        self.rt.trace.clear()
        self.rt.effect(PULSE, g)
        self.assertNotIn('set_strategy', self.rt.trace)
        g['strategies']['administrative'] = FALLBACK[ADMIN]
        self.rt.effect(PULSE, g)
        self.assertEqual(ADMIN, g['strategies']['administrative'])
        g.update(is_ai=False, strategies={}, authority=900)
        self.rt.movement('cu:tsonga')
        self.rt.effect(PULSE, g)
        self.assertEqual({}, g['strategies'])
        self.assertEqual([], self.suppressed())

    def test_every_journal_ending_hands_back_strategies_and_suppression(self):
        for ending in ('complete', 'fail', 'invalid'):
            with self.subTest(ending=ending):
                self.setUp()
                g = self.gaza
                g['authority'] = 900
                mine, native = self.rt.movement('cu:tsonga'), self.rt.movement('cu:sena')
                native['is_being_suppressed'] = True
                self.rt.effect(PULSE, g)
                self.assertTrue(mine['is_being_suppressed'])
                self.rt.effect(field(outcome_nodes(JE, ending), 'effect'), g)
                self.assertEqual({SLOT[k]: v for k, v in FALLBACK.items()}, g['strategies'])
                self.assertFalse(mine['is_being_suppressed'])
                self.assertTrue(native['is_being_suppressed'])
                self.assertNotIn('sb_gaza_ai_suppressed_var', mine['vars'])

    def test_both_openings_install_the_strategies_before_the_first_pulse(self):
        for is_ai in (True, False):
            g = self.gaza
            g.update(is_ai=is_ai, strategies={})
            g['journal_entries'].discard(JOURNAL)
            self.run_helper('sb_gaza_start_consolidation')
            self.assertEqual({'administrative': ADMIN, 'political': POLITICAL} if is_ai else {}, g['strategies'])
        lobby = definitions('common/on_actions/sb_startup_on_action_handlers.txt')['sb_on_game_started_after_lobby']
        adopt, = [v for key, _, body in field(lobby, 'effect') if key == 'c:GZA' for k, _, v in body if k == 'if']
        g['journal_entries'].add(JOURNAL)
        for is_ai in (False, True):
            g.update(is_ai=is_ai, strategies={})
            self.rt.effect([('if', '=', adopt)], g)
            self.assertEqual({'administrative': ADMIN, 'political': POLITICAL} if is_ai else {}, g['strategies'])

    @unittest.skipUnless(GAME, 'requires installed Vanilla strategies')
    def test_fallback_strategies_are_vanilla_ones_of_the_same_kind(self):
        vanilla = {}
        for name in ('01_admin_strategies', '03_political_strategies'):
            text = (GAME / f'common/ai_strategies/{name}.txt').read_text(encoding='utf-8-sig')
            for key in FALLBACK.values():
                found = re.search(rf'^{key} = \{{.*?^\ttype = (\w+)', text, re.S | re.M)
                if found:
                    vanilla[key] = found[1]
        self.assertEqual({v: SLOT[v] for v in FALLBACK.values()}, vanilla)

    def test_tsonga_first_then_shona_with_authority_to_spare(self):
        g = self.gaza
        for culture in ('cu:shona', 'cu:sena', 'cu:tsonga'):
            self.rt.movement(culture)
        self.rt.movement('cu:tsonga', 'other')
        g['authority'] = 199
        self.run_helper('sb_gaza_ai_manage_movements')
        self.assertEqual([], self.suppressed())
        g['authority'] = 600
        self.run_helper('sb_gaza_ai_manage_movements')
        self.assertEqual(['cu:tsonga'], self.suppressed())
        g['authority'] = 299
        self.run_helper('sb_gaza_ai_manage_movements')
        self.assertEqual(['cu:tsonga'], self.suppressed())
        g['authority'] = 300
        self.run_helper('sb_gaza_ai_manage_movements')
        self.assertEqual(['cu:shona', 'cu:tsonga'], self.suppressed())
        g['authority'] = -1
        self.run_helper('sb_gaza_ai_manage_movements')
        self.assertEqual(['cu:tsonga'], self.suppressed())
        self.run_helper('sb_gaza_ai_manage_movements')
        self.assertEqual([], self.suppressed())

    def test_other_suppressions_give_way_when_the_tsonga_or_shona_need_the_authority(self):
        g = self.gaza
        shona, sena = self.rt.movement('cu:shona'), self.rt.movement('cu:sena')
        g['authority'] = 300
        self.run_helper('sb_gaza_ai_manage_movements')
        self.assertEqual(['cu:shona'], self.suppressed())
        # The game suppresses the Sena by itself, then a Tsonga movement appears.
        sena['is_being_suppressed'] = True
        self.rt.movement('cu:tsonga')
        for authority, expected in ((50, ['cu:shona']), (199, []), (399, ['cu:tsonga']), (199, ['cu:tsonga'])):
            g['authority'] = authority
            self.run_helper('sb_gaza_ai_manage_movements')
            self.assertEqual(expected, self.suppressed(), authority)
        self.assertNotIn('sb_gaza_ai_suppressed_var', shona['vars'])
        # The Shona come before the Sena, once enough can be freed for them.
        for authority, before, expected in ((99, True, ['cu:sena', 'cu:tsonga']), (100, True, ['cu:tsonga']),
                                            (300, False, ['cu:shona', 'cu:tsonga'])):
            g['authority'], sena['is_being_suppressed'] = authority, before
            self.run_helper('sb_gaza_ai_manage_movements')
            self.assertEqual(expected, sorted(self.suppressed()), authority)

    def test_shona_may_be_suppressed_when_no_tsonga_movement_exists(self):
        self.rt.movement('cu:shona')
        self.gaza['authority'] = 299
        self.run_helper('sb_gaza_ai_manage_movements')
        self.assertEqual([], self.suppressed())
        self.gaza['authority'] = 300
        self.run_helper('sb_gaza_ai_manage_movements')
        self.assertEqual(['cu:shona'], self.suppressed())

    def test_reforms_come_in_order_at_ordinary_odds(self):
        g = self.gaza

        def attempt(**change):
            g.update(enacting_any_law=False, enacting=[])
            g.update(change)
            self.run_helper('sb_gaza_ai_start_reform')
            return g['enacting']

        self.assertEqual([], attempt(chances={HOSPITALS: .5, POLICE: .5, LOCAL: .5}))
        self.assertEqual([LOCAL], attempt(techs={'tech_bureaucracy'}))
        self.assertEqual([POLICE], attempt(techs={'tech_bureaucracy', 'law_enforcement'}))
        self.assertEqual([HOSPITALS], attempt(techs={'tech_bureaucracy', 'law_enforcement', 'medical_degrees'}))
        self.assertEqual([POLICE], attempt(laws={HOSPITALS, LOCAL}))
        self.assertEqual([], attempt(laws={HOSPITALS, POLICE}))
        self.assertEqual([], attempt(laws={HOSPITALS, LOCAL}, chances={POLICE: .1}))
        for blocker in (dict(is_at_war=True), dict(government_legitimacy=24)):
            self.assertEqual([], attempt(chances={POLICE: .5}, **blocker))
            g.update(is_at_war=False, government_legitimacy=50)
        self.assertEqual([POLICE], attempt())
        self.run_helper('sb_gaza_ai_start_reform')
        self.assertEqual([POLICE], g['enacting'])
        self.assertEqual([POLICE], g['enacting'])

    def test_a_failed_bill_waits_two_years_from_its_end_while_another_reform_may_start(self):
        g = self.gaza
        g.update(techs={'law_enforcement', 'medical_degrees'}, chances={HOSPITALS: .5, POLICE: .5})
        ended = definitions('common/on_actions/sb_cape_law_on_actions.txt')
        self.assertIn('sb_on_gaza_law_enactment_ended', [k for k, _, _ in field(ended['on_law_enactment_ended'], 'on_actions')])
        for bill, wait in ((HOSPITALS, 'sb_gaza_ai_hospital_wait_var'), (POLICE, 'sb_gaza_ai_police_wait_var')):
            self.run_helper('sb_gaza_ai_start_reform')
            self.assertEqual(bill, g['enacting'][-1])
            self.assertTrue(self.rt.condition(field(ended['sb_on_gaza_law_enactment_ended'], 'trigger'), g))
            self.rt.effect(field(ended['sb_on_gaza_law_enactment_ended'], 'effect'), g)
            self.assertIn(wait, g['vars'])
            g['enacting_any_law'] = False
        self.run_helper('sb_gaza_ai_start_reform')
        self.assertEqual([HOSPITALS, POLICE], g['enacting'])
        record = str(HELPERS['sb_gaza_ai_record_reform_attempt'])
        self.assertEqual(3, record.count("('days', '=', '730')"))
        del g['vars']['sb_gaza_ai_hospital_wait_var']
        self.run_helper('sb_gaza_ai_start_reform')
        self.assertEqual([HOSPITALS, POLICE, HOSPITALS], g['enacting'])

    def test_settlements_need_the_weekly_income_and_lourenco_marques_goes_first(self):
        g, south, north = (self.gaza, 'sb_gaza_izinduna_settlement_lm_button', 'sb_gaza_izinduna_settlement_zambezia_button')
        self.rt.lm['turmoil'] = self.rt.north['turmoil'] = .5
        for income, expected in ((-1, 0), (500, 0), (501, 50)):
            g['net_total_income'] = income
            self.assertEqual((expected, 0), (self.rt.score(south), self.rt.score(north)), income)
        self.rt.effect(field(BUTTONS[south], 'effect'), g)
        self.assertEqual(0, self.rt.score(north), 'both settlements were bought against one balance')
        g['vars'].pop('sb_gaza_settlement_recent_var')
        self.assertEqual(50, self.rt.score(north))
        g['net_total_income'] = 500
        self.assertEqual(0, self.rt.score(north))
        g['net_total_income'] = 501
        self.rt.north['turmoil'] = 0
        self.assertEqual(0, self.rt.score(north))

    def test_zambezia_need_not_wait_for_a_lost_lourenco_marques(self):
        g = self.gaza
        g['net_total_income'] = 501
        self.rt.north['turmoil'] = .5
        self.assertEqual(0, self.rt.score('sb_gaza_izinduna_settlement_zambezia_button'))
        self.rt.transfer(self.rt.lm, self.rt.por)
        self.assertEqual(50, self.rt.score('sb_gaza_izinduna_settlement_zambezia_button'))

    def test_hearings_answer_only_tsonga_or_shona_at_seventy_five(self):
        g, button = self.gaza, 'sb_gaza_royal_hearings_button'
        sena = self.rt.movement('cu:sena', activism=.95)
        self.assertEqual(0, self.rt.score(button))
        for culture in ('cu:tsonga', 'cu:shona'):
            movement = self.rt.movement(culture, activism=.7499)
            self.assertEqual(0, self.rt.score(button), culture)
            movement['political_movement_radicalism'] = .75
            self.assertEqual(50, self.rt.score(button), culture)
            g['movements'].remove(movement)
        self.rt.movement('cu:tsonga', activism=.9)
        g['gold_reserves'] = 9999
        self.assertEqual(0, self.rt.score(button))
        g['movements'].remove(sena)

    def test_event_weights(self):
        expected = {10: [70, 30], 20: [40, 60], 30: [10, 90], 40: [80, 20]}
        self.assertEqual(expected, {n: [int(field(field(o, 'ai_chance'), 'base')) for o in direct(EVENTS[n], 'option')]
                                    for n in expected})

    def test_administrative_strategy_keeps_taxes_low_and_builds_within_its_means(self):
        g, plan = self.gaza, STRATEGIES[ADMIN]
        self.assertEqual(['low', 'low', 'very_low'],
                         [field(plan, k) for k in ('desired_tax_level', 'max_tax_level', 'min_tax_level')])
        self.assertEqual('0', field(field(plan, 'building_group_weights'), 'bg_construction'))
        self.assertEqual([('scope:target_state', '=', [('state_region', '=', NORTH)])], field(plan, 'will_incorporate_state'))

        def limit(key):
            return self.rt.condition(field(field(field(plan, key), 'if'), 'limit'), g)

        # No centre: never want one, and spend normally on ordinary buildings.
        g['scaled_gold_reserves'] = 1
        self.assertEqual((True, False), (limit('wanted_construction_output'), limit('economic_vs_government_spending_balance')))
        g['buildings'] = [dict(type='building_construction_sector')]
        self.assertEqual((False, True), (limit('wanted_construction_output'), limit('economic_vs_government_spending_balance')))
        self.assertEqual(['-10000', '-0.4'], [field(field(field(plan, k), 'if'), 'add')
                                              for k in ('wanted_construction_output', 'economic_vs_government_spending_balance')])
        g['scaled_gold_reserves'] = .49
        self.assertEqual((True, True), (limit('wanted_construction_output'), limit('economic_vs_government_spending_balance')))
        g.update(scaled_gold_reserves=1, in_default=True)
        self.assertTrue(limit('wanted_construction_output'))

    def test_political_strategy_funds_both_institutions_and_keeps_the_frontier_floor(self):
        plan, frontier = STRATEGIES[POLITICAL], STRATEGIES['ai_strategy_sb_frontier_levy_preservation']
        scores = {k: float(field(v, 'value')) for k, _, v in field(plan, 'institution_scores')}
        self.assertEqual({'institution_health_system', 'institution_police'}, set(scores))
        self.assertTrue(all(score > 0 for score in scores.values()))
        # The reforms start at odds above 10%; the game must not then abandon them.
        self.assertEqual('10', field(field(plan, 'min_law_chance_to_pass'), 'value'))
        self.assertEqual(['movement_cultural_minority'], [k for k, _, _ in field(plan, 'anti_movements')])
        for key in ('wanted_army_size', 'conscript_battalion_ratio'):
            branch = field(field(plan, key), 'if')
            self.assertEqual([('sb_frontier_ai_force_floor_eligible', '=', 'yes')], field(branch, 'limit'))
            self.assertEqual(field(field(frontier, key), 'value'), field(branch, 'add'))
        for name in (ADMIN, POLITICAL):
            self.assertEqual([('is_ai', '=', 'yes'), ('has_journal_entry', '=', JOURNAL)], field(STRATEGIES[name], 'possible'))
            self.assertEqual(SLOT[name], field(STRATEGIES[name], 'type'))
            self.assertGreater(int(field(field(STRATEGIES[name], 'weight'), 'value')),
                               int(field(field(frontier, 'weight'), 'value')))

    def test_new_gates_are_loaded_by_this_runtime(self):
        for gate in ('sb_gaza_ai_has_construction_centre', 'sb_gaza_ai_can_fund_construction',
                     'sb_gaza_ai_can_fund_settlement', 'sb_gaza_ai_can_start_reform'):
            self.assertIn(gate, GATES)


if __name__ == '__main__':
    unittest.main()
