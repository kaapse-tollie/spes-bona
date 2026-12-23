"""The Zulu Court changes of 0.23.12, executed from the shipped scripts.

Native deaths, pop-ups, civil wars and window layout remain DP's checks.
"""
import unittest

from tests.test_zulu_court_politics import EFFECTS, ROOT, TRIGGERS, character
from tests.test_zulu_court_0_23_11 import COURT_ACTIONS, INTERACTIONS, court, supporter, walk
from tests.test_zulu_contested_crown import answer, court as contest, reserve
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_recognition_backing import add

SONS = (('Cetshwayo', 'ZUL_cetshwayo_heir', 'ZUL_mpande_zulu'), ('Mbuyazi', 'ZUL_mbuyazi_heir', 'ZUL_mpande_zulu'),
        ('Uthumbu', 'ZUL_uthumbu_claimed_son', 'ZUL_dingane'), ('newborn', 'SB_ZUL_newborn_son', 'ZUL_gqugqu_claimant'))


def claimant_family(name, template, father_template, renounced=False):
    """A living father who claims the throne, with a grown son and the son's own supporters."""
    rt = court('ZUL_dinuzulu_heir')
    father = add(rt, 'father', 45, -1, father_template)
    father['vars']['sb_court_claimant_scope'] = father
    son = add(rt, name, 40, -1, template)
    son['vars']['sb_court_claimant_scope'] = father
    if father_template != 'ZUL_mpande_zulu': father['vars']['sb_court_presented_son_scope'] = son
    if renounced: father['vars']['sb_court_claim_renounced_var'] = 1
    backer = supporter(rt, 'backer', 30, son)
    promised = add(rt, 'promised', 20, 0)
    promised['vars']['sb_court_successor_pledge_scope'] = son
    return rt, father, son, backer, promised


def release(rt, actor):
    rt.country['vars']['sb_court_action_actor_scope'] = actor
    rt.effect(EFFECTS['sb_court_release_claimant_backing'], rt.country)


def record(actor):
    return actor['vars']['sb_court_endorsement_var'], (actor['vars'].get('sb_court_claimant_scope') or {}).get('id')


class SonsStandForThemselvesTests(unittest.TestCase):
    def assert_own_claim(self, son, *houses):
        for actor in (son, *houses):
            self.assertEqual(-1, actor['vars']['sb_court_endorsement_var'], actor['id'])
            self.assertIs(son, actor['vars']['sb_court_claimant_scope'], actor['id'])

    def test_a_father_who_renounces_leaves_the_son_his_claim_and_coalition(self):
        for name, template, father_template in SONS:
            with self.subTest(name):
                rt, father, son, backer, promised = claimant_family(name, template, father_template)
                loyal = supporter(rt, 'the father’s own man', 25, father)
                rt.backing()
                self.assertEqual(0, son['vars']['sb_court_current_weight_var'])
                release(rt, father)
                father['vars']['sb_court_claim_renounced_var'] = 1
                self.assert_own_claim(son, backer, promised)
                self.assertEqual(0, loyal['vars']['sb_court_endorsement_var'])
                rt.backing()
                self.assertEqual(sum(a['vars']['sb_court_represented_weight_var'] for a in (son, backer, promised)),
                                 son['vars']['sb_court_current_weight_var'])

    def test_a_son_who_has_himself_renounced_claims_nothing(self):
        rt, father, son, backer, _ = claimant_family(*SONS[0])
        son['vars']['sb_court_claim_renounced_var'] = 1
        release(rt, father)
        self.assertEqual(0, son['vars']['sb_court_endorsement_var'])
        self.assertNotIn('sb_court_claimant_scope', son['vars'])

    def test_another_mans_son_only_loses_his_patron(self):
        rt, father, son, *_ = claimant_family('newborn', 'SB_ZUL_newborn_son', 'ZUL_gqugqu_claimant')
        father['vars'].pop('sb_court_presented_son_scope')
        release(rt, father)
        self.assertEqual(0, son['vars']['sb_court_endorsement_var'])

    def test_the_dying_claimant_hands_the_claim_on_in_live_and_frozen_records(self):
        source = COURT_ACTIONS['sb_court_on_character_death']
        for name, template, father_template in SONS:
            with self.subTest(name):
                rt, father, son, backer, promised = claimant_family(name, template, father_template)
                for actor in (father, son):
                    actor['vars'].update(sb_court_registered_var=1, sb_court_dynastic_saved_endorsement_var=-1,
                                         sb_court_dynastic_saved_claimant_scope=father)
                rt.effect(field(source, 'effect'), father)
                self.assert_own_claim(son, backer, promised)
                self.assertIs(son, son['vars']['sb_court_dynastic_saved_claimant_scope'])
                self.assertEqual(-1, son['vars']['sb_court_dynastic_saved_endorsement_var'])
                self.assertNotIn('sb_court_dynastic_saved_claimant_scope', father['vars'])

    def test_the_fathers_own_followers_are_never_collected_by_a_son(self):
        for first in (True, False):
            rt, father, son, backer, promised = claimant_family(*SONS[0])
            brother = add(rt, 'Mbuyazi', 40, -1, 'ZUL_mbuyazi_heir')
            brother['vars']['sb_court_claimant_scope'] = father
            both = supporter(rt, 'serves the father, promised to the brother', 35, father)
            both['vars']['sb_court_successor_pledge_scope'] = brother
            if first:  # He may stand before or after the princes in the court's own list.
                rt.country['members'].remove(both); rt.country['members'].insert(1, both)
            release(rt, father)
            self.assert_own_claim(son, backer, promised); self.assert_own_claim(brother)
            self.assertEqual((0, None), record(both))
            self.assertIs(brother, both['vars']['sb_court_successor_pledge_scope'])

    def test_a_death_in_wartime_leaves_the_sons_houses_with_him_in_the_frozen_record(self):
        rt, father, son, backer, promised = claimant_family(*SONS[1])
        for actor in (father, son, backer, promised):
            v = actor['vars']; v['sb_court_registered_var'] = 1
            v['sb_court_dynastic_saved_endorsement_var'] = v['sb_court_endorsement_var']
            if 'sb_court_claimant_scope' in v: v['sb_court_dynastic_saved_claimant_scope'] = v['sb_court_claimant_scope']
            if 'sb_court_successor_pledge_scope' in v: v['sb_court_dynastic_saved_successor_pledge_scope'] = v['sb_court_successor_pledge_scope']
        rt.effect(field(COURT_ACTIONS['sb_court_on_character_death'], 'effect'), father)
        for actor in (son, backer, promised):
            self.assertEqual(-1, actor['vars']['sb_court_dynastic_saved_endorsement_var'], actor['id'])
            self.assertIs(son, actor['vars']['sb_court_dynastic_saved_claimant_scope'], actor['id'])

    def test_sons_answer_whoever_reigns_when_an_accession_closes_without_naming_a_king(self):
        for reigns, expected in (('stranger', (-1, 'Mbuyazi')), ('father', (1, None))):
            rt, father, son, *_ = claimant_family(*SONS[1])
            son['vars'].update(sb_court_endorsement_var=1, sb_court_fathers_reign_ended_var=1); son['vars'].pop('sb_court_claimant_scope')
            if reigns == 'father': rt.country['ruler'] = father
            rt.country['vars']['sb_court_accession_open_var'] = 1
            rt.effect(EFFECTS['sb_court_accession_cleanup'], rt.country)
            self.assertEqual(expected, record(son), reigns)
            self.assertNotIn('sb_court_fathers_reign_ended_var', son['vars'])

    def test_sons_of_a_dead_king_stand_for_themselves_in_the_next_reign(self):
        rt, king, heir, brother, house = contest(200, 60)
        king['template'], heir['template'], brother['template'] = 'ZUL_mpande_zulu', 'ZUL_cetshwayo_heir', 'ZUL_mbuyazi_heir'
        for son in (heir, brother):
            son['vars'].update(sb_court_endorsement_var=1); son['vars'].pop('sb_court_claimant_scope', None)
        house['vars'].update(sb_court_endorsement_var=1, sb_court_successor_pledge_scope=brother)
        rt.country['vars'].update(sb_court_recognized_heir_scope=heir)
        rt.scopes['sb_court_outgoing'] = king
        rt.run('sb_court_capture_accession')
        self.assertIn('sb_court_fathers_reign_ended_var', brother['vars'])
        rt.scopes['sb_court_successor'] = heir
        rt.run('sb_court_install_successor')
        self.assertIs(heir, rt.country['ruler'])
        self.assertIs(brother, brother['vars']['sb_court_claimant_scope'])
        self.assertEqual(-1, brother['vars']['sb_court_endorsement_var'])
        self.assertFalse(any('sb_court_fathers_reign_ended_var' in m['vars'] for m in rt.country['members']))


class ComingOfAgeTests(unittest.TestCase):
    def pulse(self, rt): rt.effect(EFFECTS['sb_court_sons_come_of_age'], rt.country)

    def test_a_renounced_father_is_never_revived_by_his_son(self):
        for name, template, father_template in SONS:
            with self.subTest(name):
                rt, father, son, _, promised = claimant_family(name, template, father_template, renounced=True)
                son['vars'].update(sb_court_endorsement_var=0); son['vars'].pop('sb_court_claimant_scope')
                father['vars'].update(sb_court_endorsement_var=0); father['vars'].pop('sb_court_claimant_scope')
                self.pulse(rt)
                self.assertNotIn('events', rt.country)
                self.assertIs(son, son['vars']['sb_court_claimant_scope'])
                self.assertIs(son, promised['vars']['sb_court_claimant_scope'])
                self.assertEqual(0, father['vars']['sb_court_endorsement_var'])
                self.assertEqual(0, father['vars'].get('sb_court_current_weight_var', 0))

    def test_a_presented_son_backs_a_father_who_rules_or_still_claims(self):
        for rules in (True, False):
            for name, template, father_template in SONS[2:]:
                with self.subTest(name, rules=rules):
                    rt, father, son, *_ = claimant_family(name, template, father_template)
                    son['vars'].update(sb_court_endorsement_var=0); son['vars'].pop('sb_court_claimant_scope')
                    if rules: rt.country['ruler'] = father
                    son['age'] = 15
                    self.pulse(rt)
                    self.assertNotIn('sb_court_adulthood_checked_var', son['vars'])
                    son['age'] = 16
                    self.pulse(rt)
                    self.assertEqual(1 if rules else -1, son['vars']['sb_court_endorsement_var'])
                    self.assertIs(None if rules else father, son['vars'].get('sb_court_claimant_scope'))
                    # His Father's Son names Mpande, so other fathers hear it from the court alone.
                    self.assertNotIn('events', rt.country)

    def test_a_birthday_waits_for_a_settled_throne(self):
        for name in ('sb_court_accession_open_var', 'sb_court_dynastic_crisis_var', 'sb_court_civil_war_var'):
            with self.subTest(name):
                rt, father, son, *_ = claimant_family(*SONS[2])
                son['vars'].update(sb_court_endorsement_var=0); son['vars'].pop('sb_court_claimant_scope')
                rt.country['vars'][name] = 1
                self.pulse(rt)
                self.assertEqual((0, None), record(son)); self.assertNotIn('sb_court_adulthood_checked_var', son['vars'])
                rt.country['vars'].pop(name)
                self.pulse(rt)
                self.assertEqual((-1, 'father'), record(son)); self.assertIn('sb_court_adulthood_checked_var', son['vars'])

    def test_a_son_with_no_father_at_court_claims_for_himself_even_as_recognised_heir(self):
        for absence in ('dead', 'exiled', 'in the void'):
            for heir in (True, False):
                with self.subTest(absence, heir=heir):
                    rt, father, son, *_ = claimant_family(*SONS[2])
                    son['vars'].update(sb_court_endorsement_var=0); son['vars'].pop('sb_court_claimant_scope')
                    father.update({'dead': {'alive': False}, 'exiled': {'is_in_exile_pool': True}, 'in the void': {'is_in_void': True}}[absence])
                    if heir: rt.country['vars']['sb_court_recognized_heir_scope'] = son
                    # The one-time repair cannot tell an heir who chose to wait, so it leaves him alone.
                    self.assertEqual(not heir, rt.condition(TRIGGERS['sb_court_stands_for_himself'], son))
                    self.pulse(rt)
                    self.assertEqual((-1, son['id']), record(son))

    def test_a_scripted_descendant_is_not_a_presented_son(self):
        rt, father, son, *_ = claimant_family('Dinuzulu', 'ZUL_dinuzulu_heir', 'ZUL_cetshwayo_heir')
        self.assertFalse(rt.condition(TRIGGERS['sb_court_filial_prince'], son))


class SonsAreNotRivalsTests(unittest.TestCase):
    def available(self, rt, actor):
        rt.scopes['actor'] = rt.country
        (guard,) = [n for n in field(INTERACTIONS['sb_court_confront_rival'], 'possible')
                    if n[0] == 'custom_tooltip' and ('text', '=', 'sb_court_coercion_backs_father_tt') in n[2]]
        # The interaction supplies only scope:actor.
        rt.scopes.pop('sb_court_country', None)
        return rt.condition([n for n in guard[2] if n[0] != 'text'], actor)

    def test_a_loyal_son_cannot_be_confronted_until_he_stands_alone(self):
        for rules in (True, False):
            rt, father, son, *_ = claimant_family(*SONS[1])
            if rules:
                rt.country['ruler'] = father
                son['vars']['sb_court_endorsement_var'] = 1; son['vars'].pop('sb_court_claimant_scope')
            self.assertFalse(self.available(rt, son))
            self.assertTrue(self.available(rt, father))
            rt.country['ruler'] = rt.country['members'][0]
            son['vars'].update(sb_court_endorsement_var=-1, sb_court_claimant_scope=son)
            self.assertTrue(self.available(rt, son))
        rt, father, son, *_ = claimant_family(*SONS[1], renounced=True)
        self.assertTrue(self.available(rt, son))

    def test_an_open_confrontation_is_withdrawn_when_the_target_joins_his_father(self):
        source = str(TRIGGERS['sb_court_coercion_session_valid'])
        self.assertIn("('NOT', '=', [('sb_court_backs_father', '=', 'yes')])", source)
        # Dunn's shipments share the underlying target test and keep their own exclusions.
        self.assertNotIn('sb_court_backs_father', str(TRIGGERS['sb_court_coercion_target_valid']))

    def test_the_consequences_mention_a_son_only_when_one_backs_the_target(self):
        for loyal in (True, False):
            rt, father, son, *_ = claimant_family(*SONS[0])
            if not loyal: son['vars']['sb_court_claimant_scope'] = son
            rt.scopes['sb_court_actor'] = father
            self.assertEqual(loyal, rt.condition(TRIGGERS['sb_court_rival_backed_by_son'], rt.country))


class OwnCoalitionTests(unittest.TestCase):
    def test_each_carried_house_is_listed_with_the_prince_and_counted_once_for_the_father(self):
        for rules in (True, False):
            with self.subTest(rules=rules):
                rt, father, son, backer, promised = claimant_family(*SONS[1])
                if rules:
                    rt.country['ruler'] = father
                    son['vars']['sb_court_endorsement_var'] = 1; son['vars'].pop('sb_court_claimant_scope')
                rival = add(rt, 'rival', 40, -1, 'ZUL_gqugqu_claimant')
                rival['vars']['sb_court_claimant_scope'] = rival
                elsewhere = supporter(rt, 'serves the rival', 65, rival)
                elsewhere['vars']['sb_court_successor_pledge_scope'] = son
                rt.backing()
                weight = lambda *a: sum(x['vars']['sb_court_represented_weight_var'] for x in a)
                self.assertEqual(weight(son, backer, promised), son['vars']['sb_court_own_weight_var'])
                self.assertCountEqual([backer, promised], son['sb_court_own_supporters'])
                self.assertEqual(0, son['vars']['sb_court_current_weight_var'])
                self.assertGreaterEqual(father['vars']['sb_court_current_weight_var'], weight(father, son, backer, promised))
                self.assertAlmostEqual(rt.country['vars']['sb_court_weight_var'],
                    rt.country['vars']['sb_court_current_unpledged_weight_var'] +
                    sum(m['vars']['sb_court_current_weight_var'] for m in rt.country['members']))
                # The promise alone still appears among his succession pledges.
                self.assertIn(elsewhere, son['sb_court_supporters'])
                son['vars'].update(sb_court_endorsement_var=-1, sb_court_claimant_scope=son)
                rt.country['ruler'] = rt.country['members'][0]
                rt.backing()
                self.assertEqual(0, son['vars']['sb_court_own_weight_var'])
                self.assertEqual([], son['sb_court_own_supporters'])

    def test_the_court_window_reads_the_new_record(self):
        gui = (ROOT/'gui/sb_prerogative_progress_bars.gui').read_text(encoding='utf-8-sig')
        self.assertEqual(1, gui.count("GetList('sb_court_own_supporters')"))
        self.assertEqual(1, gui.count("GetCustom('sb_court_current_coalition_text')"))
        self.assertEqual(gui.count('{'), gui.count('}'))


def open_accession(rt, nominee, rival, reigning=True):
    """The 1874 record: the heir already rules, and his accession is still open."""
    v = rt.country['vars']
    old = rt.country['ruler']; old['alive'] = not reigning
    if reigning: rt.country['ruler'] = nominee
    v.update(sb_court_accession_open_var=1, sb_court_interregnum_var=1, sb_court_accession_nominee_scope=nominee,
             sb_court_incumbent_scope=old, sb_court_predecessor_scope=old, sb_prerogative_var=0)
    rt.country['sb_court_accession_candidates'] = [nominee, rival]
    return v


class ContestedAccessionTests(unittest.TestCase):
    def court(self, nominee_weight=100, rival_weight=187, pledged=114, recognised=True):
        rt, king, nominee, rival, house = contest(100, nominee_weight + 25)  # He loses the claimant's bonus once he rules.
        rival['prominence'] = rival_weight - 25
        nominee['template'], rival['template'] = 'ZUL_uthumbu_claimed_son', 'SB_ZUL_hamu'
        house['vars'].update(sb_court_endorsement_var=0, sb_court_successor_pledge_scope=nominee)
        rt.backing(); house['prominence'] += pledged - house['vars']['sb_court_represented_weight_var']
        v = open_accession(rt, nominee, rival)
        if recognised: v['sb_court_recognized_heir_scope'] = nominee
        return rt, nominee, rival, house, v

    def test_the_new_king_and_his_pledged_houses_count_while_his_accession_is_open(self):
        rt, nominee, rival, house, v = self.court()
        rt.backing()
        total = sum(a['vars']['sb_court_represented_weight_var'] for a in (nominee, rival, house))
        self.assertEqual(total, v['sb_court_pledged_weight_var'])
        # The 1874 checkpoint: 187 against 214, not 187 against nothing.
        self.assertEqual((187, 401), (rival['vars']['sb_court_represented_weight_var'], total))
        self.assertAlmostEqual(18700 / 401, rival['vars']['sb_court_pledged_share_var'])
        self.assertIn(house, nominee['sb_court_supporters'])
        v.pop('sb_court_accession_open_var')
        rt.backing()
        self.assertEqual(0, nominee['vars']['sb_court_coalition_weight_var'])
        self.assertEqual([], nominee['sb_court_supporters'])

    def test_a_refused_crisis_frees_prerogative_at_once_and_settles_after_six_months(self):
        rt, nominee, rival, house, v = self.court()
        rt.country['wars'].append({'id': 'brewing uprising', 'type': 'revolution', 'vars': {}, 'progress': .77})
        rt.run('sb_court_reconcile_succession')
        self.assertNotIn('sb_court_dynastic_crisis_var', v)
        self.assertNotIn('sb_court_interregnum_var', v)
        self.assertIs(nominee, v['sb_court_incumbent_scope'])
        self.assertIn('sb_court_accession_open_var', v)
        # The monthly check neither freezes him again nor extends the term.
        first = v['sb_court_accession_grace_var']
        rt.run('sb_court_reconcile_vacant_throne'); rt.run('sb_court_reconcile_succession')
        self.assertNotIn('sb_court_interregnum_var', v)
        self.assertEqual(first, v['sb_court_accession_grace_var'])
        self.assertIn('sb_court_accession_open_var', v)
        v.pop('sb_court_accession_grace_var')
        rt.run('sb_court_reconcile_succession')
        for name in ('open', 'deferred', 'nominee', 'rival'):
            self.assertFalse([k for k in v if k.startswith('sb_court_accession_'+name)], name)
        self.assertIs(nominee, rt.country['ruler'])
        self.assertEqual(-1, rival['vars']['sb_court_endorsement_var'])
        self.assertIs(rival, rival['vars']['sb_court_claimant_scope'])

    def deferred(self, **weights):
        rt, nominee, rival, house, v = self.court(**weights)
        rt.country['wars'].append({'id': 'brewing uprising', 'type': 'revolution', 'vars': {}, 'progress': .77})
        rt.run('sb_court_reconcile_succession')
        self.assertIn('sb_court_accession_deferred_var', v)
        return rt, nominee, rival, house, v

    def test_the_court_answers_to_the_king_in_office_while_his_accession_waits(self):
        rt, nominee, rival, house, v = self.deferred()
        self.assertEqual([(1, None), (1, None), (-1, rival['id'])], [record(a) for a in (nominee, house, rival)])
        self.assertIs(nominee, house['vars']['sb_court_successor_pledge_scope'])
        self.assertEqual(0, house['vars']['sb_court_provisional_endorsement_var'])
        rt.backing()
        self.assertGreaterEqual(v['sb_court_incumbent_weight_var'], house['vars']['sb_court_represented_weight_var'])
        # Confirmation starts from the record kept at his father's death, then clears it.
        v.pop('sb_court_accession_grace_var')
        rt.run('sb_court_reconcile_succession')
        self.assertEqual([(1, None), (1, None), (-1, rival['id'])], [record(a) for a in (nominee, house, rival)])
        self.assertNotIn('sb_court_successor_pledge_scope', house['vars'])
        for actor in rt.country['members']: self.assertFalse([k for k in actor['vars'] if 'provisional' in k], actor['id'])
        self.assertEqual(['sb_court_succession_settled'], rt.country['notifications'])

    def test_another_king_confirmed_after_the_wait_meets_the_court_as_it_first_stood(self):
        rt, nominee, rival, house, v = self.court()
        follower = character('follows the nominee without a promise', 9, 20, -1)
        follower['owner'] = rt.country
        follower['vars'].update(sb_court_home_scope=rt.country, sb_court_claimant_scope=nominee)
        rt.country['members'].append(follower); rt.backing()
        rt.country['wars'].append({'id': 'brewing uprising', 'type': 'revolution', 'vars': {}, 'progress': .77})
        rt.run('sb_court_reconcile_succession')
        self.assertEqual((1, None), record(follower))
        rt.scopes['sb_court_successor'] = rival
        rt.run('sb_court_install_successor')
        self.assertIs(rival, rt.country['ruler'])
        self.assertEqual((1, None), record(rival))
        for actor in (house, follower): self.assertEqual((-1, nominee['id']), record(actor))

    def test_the_kings_death_during_the_wait_opens_a_fresh_succession(self):
        rt, nominee, rival, house, v = self.deferred()
        v['sb_court_accession_grace_var'] = 'nearly over'
        nominee['alive'] = False
        rt.scopes['sb_court_outgoing'] = nominee
        rt.run('sb_court_capture_accession')
        self.assertIn('sb_court_accession_open_var', v)
        self.assertIs(nominee, v['sb_court_predecessor_scope'])
        self.assertNotIn(nominee, rt.country['sb_court_accession_candidates'])
        self.assertIsNot(nominee, v['sb_court_accession_nominee_scope'])
        for name in ('sb_court_accession_deferred_var', 'sb_court_accession_grace_var'): self.assertNotIn(name, v)
        for actor in rt.country['members']: self.assertFalse([k for k in actor['vars'] if 'provisional' in k], actor['id'])

    def test_a_rival_who_dies_before_the_choice_leaves_the_succession_to_be_judged_again(self):
        for reason in (2, 1):
            with self.subTest(reason=reason):
                rt, nominee, rival, house, v = self.court()
                reserve(rt, nominee, rival, reason=reason)
                rival['alive'] = False
                rt.country['events'] = []
                rt.run('sb_court_reconcile_dynastic_record')
                self.assertNotIn('sb_court_dynastic_crisis_var', v)
                self.assertNotIn('sb_court_accession_continues_var', v)
                self.assertNotIn('coup_event_active', v)
                if reason == 1:  # A challenge to a living king ends with the challenger.
                    self.assertNotIn('sb_court_accession_open_var', v)
                    self.assertEqual([], rt.country['events'])
                    continue
                self.assertIn('sb_court_accession_open_var', v)
                self.assertIs(nominee, v['sb_court_accession_nominee_scope'])
                self.assertNotIn('sb_court_accession_rival_scope', v)
                self.assertEqual(['sb_court_succession.001'], rt.country['events'])

    def test_the_old_window_closes_and_its_receipt_expires_by_itself(self):
        events = {e: block('events/sb_court_succession_events.txt', f'sb_court_succession.{e}') for e in ('003', '004')}
        rt, nominee, rival, house, v = self.court()
        reserve(rt, nominee, rival, reason=2)
        closes = field(events['004'], 'cancellation_trigger')
        self.assertFalse(rt.condition(closes, rt.country))
        rt.run('sb_court_cancel_dynastic_crisis')
        self.assertTrue(rt.condition(closes, rt.country))
        self.assertIn('sb_court_dynastic_selection_open_var', v)
        timed = [n for n in walk(EFFECTS['sb_court_clear_dynastic_record']) if n[0] == 'set_variable'
                 and ('name', '=', 'sb_court_dynastic_selection_open_var') in n[2]]
        self.assertEqual([[('name', '=', 'sb_court_dynastic_selection_open_var'), ('days', '=', '30')]], [n[2] for n in timed])
        rt, father, son, *_ = claimant_family(*SONS[1])
        rt.scopes.update(sb_court_adult_son=son, sb_court_father=father)
        closes = field(events['003'], 'cancellation_trigger')
        self.assertFalse(rt.condition(closes, rt.country))
        son['vars']['sb_court_claimant_scope'] = son
        self.assertTrue(rt.condition(closes, rt.country))

    def test_only_a_king_who_took_the_throne_is_announced(self):
        report = EFFECTS['sb_court_report_settled_succession']
        guard = field(field(report, 'if'), 'limit')
        rt, nominee, rival, house, v = self.court()
        rt.scopes['sb_court_successor'] = nominee
        self.assertTrue(rt.condition(guard, rt.country))
        rt.scopes['sb_court_successor'] = rival
        self.assertFalse(rt.condition(guard, rt.country))
        v.update(sb_court_minor_sovereign_scope=rival, sb_court_regent_scope=nominee)
        self.assertTrue(rt.condition(guard, rt.country))

    def unanswered(self, rival_weight, old_save=True, recognised=True):
        """The November 1880 record: a frozen choice with recruitment not yet begun."""
        rt, nominee, rival, house, v = self.court(rival_weight=rival_weight, pledged=100, recognised=recognised)
        reserve(rt, nominee, rival, reason=2)
        self.assertIn('sb_court_dynastic_crisis_var', v)
        if old_save: v.pop('sb_court_dynastic_threshold_checked_var')
        rt.country['events'] = []
        return rt, nominee, rival, v

    def test_an_obsolete_choice_is_withdrawn_whether_or_not_it_is_answered_first(self):
        for answered in (False, True):
            for side in (False, True) if answered else (False,):
                with self.subTest(answered=answered, side=side):
                    rt, nominee, rival, v = self.unanswered(103)
                    if answered: answer(rt, side)
                    else: rt.run('sb_court_repair_records')
                    if not answered:
                        # The open window still owns its receipt, and closing it starts nothing.
                        self.assertIn('sb_court_dynastic_selection_open_var', v)
                        answer(rt, side)
                    self.assertFalse([k for k in v if k.startswith(('sb_court_dynastic_', 'sb_court_accession_'))])
                    self.assertNotIn('sb_court_interregnum_var', v)
                    self.assertNotIn('coup_event_active', v)
                    self.assertIs(nominee, rt.country['ruler'])
                    self.assertIs(rival, rival['vars']['sb_court_claimant_scope'])
                    self.assertEqual([], rt.country.get('movements', []))

    def test_a_choice_that_meets_the_present_rule_is_left_alone(self):
        for weight, old_save, recognised in ((150, True, True), (103, True, False), (103, False, True)):
            with self.subTest(weight, old_save=old_save, recognised=recognised):
                rt, nominee, rival, v = self.unanswered(weight, old_save, recognised)
                rt.run('sb_court_repair_records'); rt.run('sb_court_repair_records')
                self.assertIn('sb_court_dynastic_crisis_var', v)
                self.assertIs(rival, v['sb_court_dynastic_rival_scope'])
                self.assertNotIn('sb_court_records_repaired_var', v)


class RunningSaveTests(unittest.TestCase):
    def test_sons_left_neutral_or_behind_a_renounced_father_claim_once(self):
        for state in ('neutral', 'still behind him'):
            with self.subTest(state):
                rt, father, son, *_ = claimant_family(*SONS[0 if state == 'neutral' else 1], renounced=True)
                son['vars']['sb_court_adulthood_checked_var'] = 1
                if state == 'neutral':
                    son['vars']['sb_court_endorsement_var'] = 0; son['vars'].pop('sb_court_claimant_scope')
                rt.backing()
                rt.effect(EFFECTS['sb_court_repair_records'], rt.country)
                self.assertIs(son, son['vars']['sb_court_claimant_scope'])
                self.assertIn('sb_court_records_repaired_var', rt.country['vars'])
                # A later change of heart is his own.
                son['vars']['sb_court_endorsement_var'] = 0; son['vars'].pop('sb_court_claimant_scope')
                rt.effect(EFFECTS['sb_court_repair_records'], rt.country)
                self.assertEqual(0, son['vars']['sb_court_endorsement_var'])

    def test_the_repair_waits_for_a_frozen_record(self):
        for name in ('sb_court_dynastic_war_scope', 'sb_court_civil_war_var', 'sb_court_accession_open_var'):
            rt, father, son, *_ = claimant_family(*SONS[0], renounced=True)
            son['vars'].update(sb_court_adulthood_checked_var=1, sb_court_endorsement_var=0)
            son['vars'].pop('sb_court_claimant_scope')
            rt.country['vars'][name] = rt.country
            rt.effect(EFFECTS['sb_court_repair_records'], rt.country)
            self.assertEqual(0, son['vars']['sb_court_endorsement_var'], name)
            self.assertNotIn('sb_court_records_repaired_var', rt.country['vars'])


if __name__ == '__main__':
    unittest.main()
