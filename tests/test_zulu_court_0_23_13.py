"""The Zulu Court changes of 0.23.13, executed from the shipped scripts."""
import re
import unittest

from tests.test_zulu_contested_crown import answer, court as contest, reserve
from tests.test_zulu_court_0_23_11 import COURT_ACTIONS, court
from tests.test_zulu_court_0_23_12 import SONS, ContestedAccessionTests, claimant_family, record, release
from tests.test_zulu_court_event_package import setup as harvest
from tests.test_zulu_court_politics import EFFECTS, ROOT, VALUES, character, definitions
from tests.test_zulu_court_rework import court as accession
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import GAME
from tests.test_zulu_recognition_backing import add

STANDING = 'sb_court_recognised_heir'
HEIR = 'sb_court_recognized_heir_scope'
DIES = field(COURT_ACTIONS['sb_court_on_character_death'], 'effect')
CROWNED = field(COURT_ACTIONS['sb_court_on_ruler_selected'], 'effect')


def standing(*actors):
    return [STANDING in a.get('modifiers', {}) for a in actors]


class RecognisedHeirTests(unittest.TestCase):
    def setUp(self):
        self.rt = court()
        self.first = add(self.rt, 'Cetshwayo', 40, 0, 'ZUL_cetshwayo_heir')
        self.second = add(self.rt, 'Mbuyazi', 40, 0, 'ZUL_mbuyazi_heir')
        self.recognise(self.first)

    def recognise(self, prince):
        self.rt.country['vars'][HEIR] = prince
        self.rt.backing()

    def test_twenty_popularity_follows_the_recognition(self):
        modifier = definitions('common/static_modifiers/sb_court_modifiers.txt')[STANDING]
        self.assertIn(('character_popularity_add', '=', '20'), modifier)
        self.assertEqual([True, False], standing(self.first, self.second))
        self.rt.backing()  # Granted once, however often the court is counted.
        self.assertEqual(1, self.first['modifiers'][STANDING])
        self.recognise(self.second)
        self.assertEqual([False, True], standing(self.first, self.second))
        del self.rt.country['vars'][HEIR]
        self.rt.backing()
        self.assertEqual([False, False], standing(self.first, self.second))

    def test_a_child_heir_has_it_and_a_foreign_courts_heir_does_not(self):
        self.first['age'] = 3
        self.rt.backing()
        self.assertEqual([True], standing(self.first))
        self.first['vars']['sb_court_home_scope'] = {'id': 'rebels', 'vars': {}}
        self.recognise(self.second)
        self.assertEqual([True, True], standing(self.first, self.second))  # His own court decides.

    def test_it_ends_on_taking_the_throne(self):
        rt, king, prince, _ = accession()
        rt.country['vars'][HEIR] = prince
        rt.backing()
        self.assertEqual([False, True], standing(king, prince))
        rt.country['ruler'] = prince  # The game crowns him before the record is cleared.
        rt.backing()
        self.assertEqual([False], standing(prince))
        rt.country['ruler'] = king
        rt.backing()
        rt.scopes['sb_court_successor'] = prince
        rt.effect(EFFECTS['sb_court_install_successor'], rt.country)
        self.assertIs(prince, rt.country['ruler'])
        self.assertNotIn(HEIR, rt.country['vars'])
        self.assertEqual([False, False], standing(king, prince))

    def test_a_prince_who_flees_or_settles_abroad_loses_it(self):
        # A failed purge exiles him without ending the recognition, and another country may take him in.
        for change in ({'is_in_exile_pool': True}, {'owner': {'id': 'GBR', 'vars': {}}}):
            with self.subTest(change):
                self.setUp()
                self.first.update(change)
                self.rt.backing()
                self.assertIs(self.first, self.rt.country['vars'][HEIR])
                self.assertEqual([False], standing(self.first))

    def test_a_child_who_reigns_under_a_regent_does_not_keep_it(self):
        self.first['age'] = 3
        self.rt.country['vars']['sb_court_minor_sovereign_scope'] = self.first
        self.rt.backing()
        self.assertIs(self.first, self.rt.country['vars'][HEIR])
        self.assertEqual([False], standing(self.first))

    def test_an_heir_crowned_while_the_old_king_lives_is_no_longer_the_heir(self):
        rt, king, prince, other, _ = contest(100, 100)
        rt.country['vars'][HEIR] = prince
        for crowned, kept in ((other, True), (prince, False)):
            rt.country['ruler'] = crowned
            rt.scopes['previous'] = king
            rt.effect(CROWNED, crowned)
            self.assertIs(crowned, rt.country['vars']['sb_court_incumbent_scope'])
            self.assertEqual(kept, HEIR in rt.country['vars'])

    def test_it_ends_with_the_royal_institutions(self):
        self.rt.country['vars'].pop('sb_institutions_active_var')
        self.rt.backing()
        self.assertEqual([False], standing(self.first))

    def test_exile_strips_it_and_a_native_heir_joins_the_roster(self):
        source = (ROOT/'common/scripted_effects/sb_chiefs_royal_house_effects.txt').read_text(encoding='utf-8-sig')
        self.assertRegex(source, r'sb_chiefs_leave_court = \{\s+if = \{ limit = \{ has_modifier = sb_court_recognised_heir \} '
                                 r'remove_modifier = sb_court_recognised_heir \}')
        roster = str(EFFECTS['sb_court_ensure_roster'])
        self.assertLess(roster.index("('heir', '?='"), roster.index(HEIR))
        enrolled = roster[roster.index("('heir', '?='"):roster.index(HEIR)]
        self.assertIn('sb_court_register_character', enrolled)

    def test_popularity_raises_the_pull_on_uncommitted_houses(self):
        pull = lambda p: self.rt.calc(VALUES['sb_court_patron_attraction'], {'vars': {}, 'popularity': p})
        for popularity in (-100, -10, 0, 45, 80):
            self.assertAlmostEqual(.1, pull(popularity + 20) - pull(popularity))


class KingDiesBeforeTheWarTests(unittest.TestCase):
    """The choice between two contenders is still open, or its uprising still gathering."""
    def bury(self, rt, king, native):
        king['alive'] = False
        rt.country['events'] = []
        rt.effect(DIES, king)
        rt.country['ruler'] = native
        rt.scopes['previous'] = king
        rt.effect(CROWNED, native)
        rt.run('sb_court_reconcile_dynastic_record')
        rt.run('sb_court_reconcile_succession')

    def assert_his_own_succession(self, rt, king):
        v = rt.country['vars']
        for name in ('sb_court_dynastic_crisis_var', 'sb_court_accession_deferred_var', 'sb_court_accession_grace_var'):
            self.assertNotIn(name, v)
        for name in ('sb_court_accession_open_var', 'sb_court_interregnum_var'):
            self.assertIn(name, v)
        self.assertIs(king, v['sb_court_predecessor_scope'])
        self.assertNotIn(king, rt.country['sb_court_accession_candidates'])
        self.assertIsNot(king, v['sb_court_accession_nominee_scope'])
        self.assertIn('sb_court_succession.001', rt.country['events'])

    def test_a_challenged_king_who_dies_leaves_a_succession_and_not_just_the_native_heir(self):
        for reason in (1, 3):
            for answered in (False, True):
                with self.subTest(reason=reason, answered=answered):
                    rt, king, prince, third, _ = contest(100, 100)
                    rt.country['vars']['sb_court_incumbent_scope'] = king
                    reserve(rt, king, prince, reason)
                    if answered:
                        answer(rt)
                    self.bury(rt, king, third)
                    self.assert_his_own_succession(rt, king)
                    self.assertCountEqual([prince, third], rt.country['sb_court_accession_candidates'])

    def test_it_makes_no_difference_which_contender_held_the_throne(self):
        rt, king, prince, third, _ = contest(100, 100)
        rt.country['vars']['sb_court_incumbent_scope'] = king
        reserve(rt, prince, king, 2)
        self.bury(rt, king, third)
        self.assert_his_own_succession(rt, king)

    def test_a_king_who_dies_once_his_waiting_accession_is_contested_does_not_leave_the_old_one(self):
        rt, king, rival, house, v = ContestedAccessionTests().deferred()
        rt.country['wars'] = []
        v['sb_court_accession_grace_var'] = 'one month left'
        grown = character('came of age meanwhile', 30, 20, -1, 1, age=17)
        grown.update(owner=rt.country, template='ZUL_mbuyazi_heir')
        grown['vars']['sb_court_home_scope'] = rt.country
        rt.country['members'].append(grown)
        rt.run('sb_court_reconcile_succession')
        self.assertIn('sb_court_dynastic_crisis_var', v)
        self.bury(rt, king, house)
        self.assert_his_own_succession(rt, king)
        self.assertCountEqual([rival, grown], rt.country['sb_court_accession_candidates'])

    def test_a_war_already_begun_is_left_to_its_own_ending(self):
        rt, king, prince, third, _ = contest(100, 100)
        rt.country['vars']['sb_court_incumbent_scope'] = king
        reserve(rt, king, prince)
        rt.country['vars']['sb_court_dynastic_war_scope'] = {'id': 'war', 'vars': {}}
        king['alive'] = False
        rt.effect(DIES, king)
        self.assertIn('sb_court_dynastic_crisis_var', rt.country['vars'])
        self.assertNotIn('sb_court_predecessor_scope', rt.country['vars'])

    def test_the_window_closes_when_the_game_has_forgotten_a_contender(self):
        rt, king, prince, *_ = contest(100, 100)
        reserve(rt, king, prince)
        closes = field(block('events/sb_court_succession_events.txt', 'sb_court_succession.004'), 'cancellation_trigger')
        self.assertFalse(rt.condition(closes, rt.country))
        both = field(field(closes, 'NOT'), 'AND')
        for forgotten in ('sb_court_nominee', 'sb_court_rival'):
            # The game logs an error for a comparison with somebody it has forgotten, so ask first.
            first_use = next(node for node in both if f'scope:{forgotten}' in str(node))
            self.assertEqual(('exists', '=', 'scope:' + forgotten), first_use)
            kept = rt.scopes.pop(forgotten)
            self.assertTrue(rt.condition(closes, rt.country), forgotten)
            rt.scopes[forgotten] = kept


class ClaimsThroughAFathersDeathTests(unittest.TestCase):
    def test_a_son_keeps_his_claim_when_the_waiting_king_is_confirmed(self):
        for name, template, father_template in SONS:
            with self.subTest(name):
                rt, father, son, backer, promised = claimant_family(name, template, father_template)
                king = rt.country['ruler']
                rt.effect(EFFECTS['sb_court_begin_provisional_reign'], rt.country)
                self.assertIs(father, son['vars']['sb_court_provisional_claimant_scope'])
                father['alive'] = False
                rt.effect(DIES, father)
                # Confirming the king first restores the record kept before his reign.
                rt.scopes['sb_court_successor'] = king
                for actor in (son, backer, promised):
                    rt.effect(EFFECTS['sb_court_end_provisional_reign'], actor)
                    rt.effect([('sb_court_answer_new_reign', '=', [('KING', '=', 'scope:sb_court_successor')])], actor)
                self.assertEqual([(-1, son['id'])] * 3, [record(a) for a in (son, backer, promised)])

    def test_a_chief_who_left_over_the_council_does_not_follow_a_prince_against_the_ruler(self):
        for ending in ('death', 'renunciation'):
            with self.subTest(ending):
                rt, father, son, backer, chief = claimant_family(*SONS[0])
                chief['vars']['sb_court_breached_by_scope'] = rt.country['ruler']
                if ending == 'death':
                    father['alive'] = False
                    rt.effect(DIES, father)
                else:
                    release(rt, father)
                self.assertEqual([(-1, son['id'])] * 2, [record(a) for a in (son, backer)])
                self.assertEqual((0, None), record(chief))
                self.assertIs(son, chief['vars']['sb_court_successor_pledge_scope'])

    def test_the_record_a_war_restores_knows_both_kings_a_chief_can_have_left(self):
        for left in ('king', 'rebel', None):
            for died_among in ('king', 'rebel'):
                with self.subTest(left=left, died_among=died_among):
                    rt, father, son, _, chief = claimant_family(*SONS[0])
                    kings = {'king': rt.country['ruler'], 'rebel': add(rt, 'rebel', 30, -1)}
                    for actor in (son, chief):
                        actor['vars']['sb_court_dynastic_saved_endorsement_var'] = actor['vars']['sb_court_endorsement_var']
                    son['vars']['sb_court_dynastic_saved_claimant_scope'] = father
                    chief['vars']['sb_court_dynastic_saved_successor_pledge_scope'] = son
                    if left:
                        chief['vars']['sb_court_breached_by_scope'] = kings[left]
                    rt.country['vars'].update(sb_court_dynastic_crisis_var=1, sb_court_dynastic_war_scope={'id': 'war', 'vars': {}},
                                              sb_court_dynastic_nominee_scope=kings['king'], sb_court_dynastic_rival_scope=kings['rebel'])
                    if died_among == 'rebel':  # Each side keeps the whole record under its own king.
                        father['vars']['sb_court_home_scope'] = dict(rt.country, id='REB', ruler=kings['rebel'], vars=dict(
                            rt.country['vars'], sb_court_incumbent_scope=kings['rebel']))
                    father['alive'] = False
                    rt.effect(DIES, father)
                    saved = lambda a: (a['vars']['sb_court_dynastic_saved_endorsement_var'],
                                       a['vars'].get('sb_court_dynastic_saved_claimant_scope'))
                    self.assertEqual((-1, son), saved(son))
                    self.assertEqual((0, None) if left else (-1, son), saved(chief))


class FirstFruitsTests(unittest.TestCase):
    def test_the_gathering_meets_in_january_once_a_year(self):
        for month in range(12):
            rt, *_ = harvest()
            rt.country['month'] = month
            rt.effect(EFFECTS['sb_court_annual_allegiances'], rt.country)
            self.assertEqual(month == 0, 'sb_court_first_fruits_held_var' in rt.country['vars'], month)

    def test_vanilla_counts_january_as_month_zero_and_every_yearly_check_agrees(self):
        names = (GAME/'common/customizable_localization/ip4_custom_loc.txt').read_text(encoding='utf-8-sig')
        self.assertRegex(names, r'month = 0\s+\}\s+localization_key = JANUARY')
        found = [(p.name, m) for folder in ('common', 'events') for p in (ROOT/folder).rglob('*.txt')
                 for m in re.findall(r'(?<![\w.])month [<>=]+ (\S+)', p.read_text(encoding='utf-8-sig'))]
        self.assertEqual([('sb_court_allegiance_effects.txt', '0'), ('sb_court_later_princes_effects.txt', '0'),
                          ('sb_institutions_effects.txt', '0')], sorted(found))

    def test_a_receipt_left_by_a_february_gathering_cannot_hold_up_january(self):
        rt, *_ = harvest()
        rt.country['vars']['sb_court_annual_checked_var'] = 1  # Written by 0.23.12.
        rt.effect(EFFECTS['sb_court_annual_allegiances'], rt.country)
        self.assertIn('sb_court_first_fruits_held_var', rt.country['vars'])


class FirearmsIconTests(unittest.TestCase):
    def test_both_firearms_bargains_show_a_rifle(self):
        modifiers = definitions('common/static_modifiers/sb_court_episode_modifiers.txt')
        for name in ('sb_court_chiefly_gun_contacts', 'sb_court_chiefly_retief_contacts'):
            fields = {k: v for k, _, v in modifiers[name]}
            self.assertTrue(fields['icon'].endswith('/modifier_rifle_positive.dds"'), name)
            self.assertTrue((GAME/fields['icon'].strip('"')).is_file())
            self.assertEqual('0.2', fields['political_movement_pop_attraction_mult'])


if __name__ == '__main__':
    unittest.main()
