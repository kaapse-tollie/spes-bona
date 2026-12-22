"""The Zulu Court changes of 0.23.11, executed from the shipped scripts.

Native ruler selection, real pop-ups and engine random rolls remain DP's checks.
"""
import re
import struct
import unittest

from tests.test_zulu_court_politics import CourtRuntime, EFFECTS, ACTIONS, ROOT, TRIGGERS, character, definitions
from tests.test_zulu_court_politics import VALUES, statements
from tests.test_zulu_court_coercion import opening
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_recognition_backing import RecognitionRuntime, add


def court(ruler='ZUL_mpande_zulu'):
    rt = RecognitionRuntime()
    rt.scopes['sb_court_country'] = rt.country
    rt.country['ruler'].update(id='ruler', template=ruler)
    return rt


INTERACTIONS = definitions('common/character_interactions/sb_court_interactions.txt')
COURT_ACTIONS = definitions('common/on_actions/sb_court_on_actions.txt')
INSTITUTIONS = definitions('common/script_values/sb_institutions_values.txt')


def window(rt, event):
    """Open a pop-up as the engine does, keeping its saved scopes apart from later ones."""
    body = block('events/sb_court_politics_events.txt', event)
    rt.effect(field(body, 'immediate'), rt.country)
    return [v for k, _, v in body if k == 'option'], dict(rt.scopes)


def walk(nodes):
    for node in nodes:
        yield node
        if isinstance(node[2], list): yield from walk(node[2])


def execute(rt, opened, index):
    """The engine executes an option without evaluating its trigger again."""
    options, scopes = opened
    rt.scopes.clear(); rt.scopes.update(scopes)
    skipped = ('name', 'trigger', 'default_option', 'ai_chance', 'custom_tooltip', 'if', 'else')
    rt.effect([n for n in options[index] if n[0] not in skipped], rt.country)


def supporter(rt, name, weight, patron):
    house = add(rt, name, weight, -1)
    house['vars']['sb_court_claimant_scope'] = patron
    return house


class CarriedCoalitionTests(unittest.TestCase):
    """While Cetshwayo stands by his father, everyone pledged to him counts for Mpande."""

    def test_supporters_present_and_future_count_for_the_reigning_father(self):
        rt = court()
        son = add(rt, 'Cetshwayo', 40, 1, 'ZUL_cetshwayo_heir')
        house = supporter(rt, 'Hlabisa', 30, son)
        rt.backing()
        self.assertEqual(1, house['vars']['sb_court_carried_endorsement_var'])
        self.assertIs(son, house['vars']['sb_court_carried_by_scope'])
        before = rt.country['vars']['sb_prerogative_cooperation_var'] if 'sb_prerogative_cooperation_var' in rt.country['vars'] else None
        self.assertGreater(rt.ref('sb_court_member_endorsement', house), 0)
        # A supporter who joins later is carried without another event.
        late = supporter(rt, 'newcomer', 20, son)
        rt.backing()
        self.assertEqual(1, late['vars']['sb_court_carried_endorsement_var'])
        self.assertGreater(rt.ref('sb_court_member_endorsement', late), 0)
        self.assertNotIn('sb_court_carried_to_scope', late['vars'])
        # The house stays Cetshwayo's own.
        for h in (house, late):
            self.assertIs(son, h['vars']['sb_court_claimant_scope'])
            self.assertEqual(-1, h['vars']['sb_court_endorsement_var'])
        if before is not None:
            self.assertGreaterEqual(rt.country['vars']['sb_prerogative_cooperation_var'], before)

    def test_houses_promised_only_to_his_succession_follow_unless_they_serve_another(self):
        rt = court()
        son = add(rt, 'Mbuyazi', 40, 1, 'ZUL_mbuyazi_heir')
        rival = add(rt, 'Gqugqu', 40, -1, 'ZUL_gqugqu_claimant')
        rival['vars']['sb_court_claimant_scope'] = rival
        promised = add(rt, 'promised', 20, 0)
        opposed = supporter(rt, 'opposed', 20, rival)
        for house in (promised, opposed): house['vars']['sb_court_successor_pledge_scope'] = son
        rt.backing()
        self.assertEqual(1, promised['vars']['sb_court_carried_endorsement_var'])
        self.assertNotIn('sb_court_carried_endorsement_var', opposed['vars'])
        self.assertLess(rt.ref('sb_court_member_endorsement', opposed), 0)

    def test_coalition_strengthens_a_claimant_father(self):
        rt = court('ZUL_dingane')
        father = add(rt, 'Mpande', 45, -1, 'ZUL_mpande_zulu')
        father['vars']['sb_court_claimant_scope'] = father
        son = add(rt, 'Cetshwayo', 40, -1, 'ZUL_cetshwayo_heir')
        son['vars']['sb_court_claimant_scope'] = father
        rt.backing()
        alone = father['vars']['sb_court_current_weight_var']
        house = supporter(rt, 'Hlabisa', 30, son)
        rt.backing()
        self.assertIs(father, house['vars']['sb_court_carried_to_scope'])
        self.assertEqual(alone + house['vars']['sb_court_represented_weight_var'],
                         father['vars']['sb_court_current_weight_var'])
        self.assertIn(house, father['sb_court_current_supporters'])
        self.assertLess(rt.ref('sb_court_member_endorsement', house), 0)

    def test_coalition_returns_to_him_when_he_breaks_away_or_his_father_dies(self):
        for change in ('breaks', 'father dies'):
            with self.subTest(change):
                # A reigning Mpande reclaims his sons' support, so a break happens under another ruler.
                rt = court('ZUL_dingane' if change == 'breaks' else 'ZUL_mpande_zulu')
                father = rt.country['ruler']
                if change == 'breaks':
                    father = add(rt, 'Mpande', 45, -1, 'ZUL_mpande_zulu')
                    father['vars']['sb_court_claimant_scope'] = father
                son = add(rt, 'Cetshwayo', 40, 1 if change != 'breaks' else -1, 'ZUL_cetshwayo_heir')
                if change == 'breaks': son['vars']['sb_court_claimant_scope'] = father
                house = supporter(rt, 'Hlabisa', 30, son)
                rt.backing()
                self.assertIs(son, house['vars']['sb_court_carried_by_scope'])
                if change == 'breaks':
                    son['vars']['sb_court_claimant_scope'] = son
                else:
                    rt.country['ruler']['alive'] = False
                    rt.country['ruler'] = add(rt, 'successor', 30, 1, 'ZUL_mbuyazi_heir')
                rt.backing()
                self.assertNotIn('sb_court_carried_endorsement_var', house['vars'])
                self.assertNotIn('sb_court_carried_by_scope', house['vars'])
                self.assertIs(son, house['vars']['sb_court_claimant_scope'])
                self.assertLess(rt.ref('sb_court_member_endorsement', house), 0)

    def test_other_princes_and_children_carry_nobody(self):
        for name, age, template in (('Gqugqu', 35, 'ZUL_gqugqu_claimant'), ('Cetshwayo', 15, 'ZUL_cetshwayo_heir')):
            with self.subTest(name, age=age):
                rt = court()
                prince = add(rt, name, 40, 1, template, age=age)
                house = supporter(rt, 'house', 30, prince)
                rt.backing()
                self.assertNotIn('sb_court_carried_endorsement_var', house['vars'])

    def test_the_king_displays_and_receives_each_carried_house_once(self):
        rt = court()
        rt.backing(); alone = rt.country['ruler']['vars']['sb_court_current_weight_var']
        son = add(rt, 'Cetshwayo', 40, 1, 'ZUL_cetshwayo_heir')
        rt.backing(); with_son = rt.country['ruler']['vars']['sb_court_current_weight_var']
        house = supporter(rt, 'Hlabisa', 30, son)
        rt.backing()
        king = rt.country['ruler']
        self.assertGreater(with_son, alone)
        self.assertEqual(with_son + house['vars']['sb_court_represented_weight_var'], king['vars']['sb_court_current_weight_var'])
        self.assertEqual(1, sum(h is house for h in king['sb_court_current_supporters']))

    def test_nobody_pays_or_bargains_for_backing_the_king_already_has(self):
        rt = court()
        son = add(rt, 'Mbuyazi', 40, 1, 'ZUL_mbuyazi_heir')
        promised, free = add(rt, 'promised', 20, 0), add(rt, 'free', 20, 0)
        promised['vars']['sb_court_successor_pledge_scope'] = son
        rt.backing()
        rt.scopes['actor'] = rt.country
        for house, carried in ((promised, True), (free, False)):
            house['vars']['sb_court_representative_var'] = 1
            for is_ai in (True, False):
                rt.country['is_ai'] = is_ai
                self.assertEqual(not (carried and is_ai), rt.condition(TRIGGERS['sb_court_pledge_target'], house), (house['id'], is_ai))
            self.assertEqual(not carried, rt.condition(TRIGGERS['sb_court_episode_neutral'], house), house['id'])


class InterregnumTests(unittest.TestCase):
    def runtime(self):
        rt = court('ZUL_dingane')
        rt.country['vars'].update(sb_prerogative_var=67, sb_prerogative_last_change_var=3,
                                  sb_court_incumbent_scope=rt.country['ruler'])
        return rt

    def test_a_death_resets_and_holds_prerogative_until_the_throne_is_filled(self):
        rt = self.runtime(); v = rt.country['vars']
        rt.effect(EFFECTS['sb_court_begin_interregnum'], rt.country)
        self.assertEqual((0, 0), (v['sb_prerogative_var'], v['sb_prerogative_last_change_var']))
        self.assertIn('sb_court_interregnum_var', v)
        # A second notice of the same death must not reopen or change the case.
        rt.effect(EFFECTS['sb_court_begin_interregnum'], rt.country)
        self.assertEqual(0, v['sb_prerogative_var'])
        rt.country['ruler']['alive'] = False
        heir = add(rt, 'heir', 40, 1, 'ZUL_mpande_zulu')
        rt.country['ruler'] = heir
        rt.effect(EFFECTS['sb_court_end_interregnum'], rt.country)
        self.assertNotIn('sb_court_interregnum_var', v)
        self.assertIs(heir, v['sb_court_incumbent_scope'])

    def test_a_regent_holding_the_throne_keeps_the_standing_of_the_child_king(self):
        rt = self.runtime()
        child = add(rt, 'child', 20, 0, 'SB_ZUL_newborn_son', age=8)
        rt.country['vars'].update(sb_court_regent_scope=rt.country['ruler'], sb_court_minor_sovereign_scope=child)
        rt.effect(EFFECTS['sb_court_begin_interregnum'], rt.country)
        self.assertEqual(67, rt.country['vars']['sb_prerogative_var'])
        self.assertNotIn('sb_court_interregnum_var', rt.country['vars'])
        # A dead child no longer shields the throne, whoever still holds the regency.
        child['alive'] = False
        rt.effect(EFFECTS['sb_court_begin_interregnum'], rt.country)
        self.assertEqual(0, rt.country['vars']['sb_prerogative_var'])

    def death(self, rt, deceased):
        rt.effect(field(COURT_ACTIONS['sb_court_on_character_death'], 'effect'), deceased)

    def test_the_death_callback_resets_for_a_king_or_child_king_but_not_a_regent_or_prince(self):
        for who, want in (('king', 0), ('king at war', 0), ('child king', 0), ('regent', 67), ('prince', 67)):
            with self.subTest(who):
                rt = self.runtime(); v = rt.country['vars']
                rt.country['id'] = 'ZUL'
                deceased = rt.country['ruler']
                heir = add(rt, 'heir', 40, 1, 'ZUL_mpande_zulu')
                if who == 'king at war': v['sb_court_dynastic_crisis_var'] = 1
                if who == 'prince': deceased = heir
                if who in ('child king', 'regent'):
                    child = add(rt, 'child', 20, 0, 'SB_ZUL_newborn_son', age=8)
                    v.update(sb_court_regent_scope=rt.country['ruler'], sb_court_minor_sovereign_scope=child)
                    if who == 'child king': deceased = child
                deceased['alive'] = False
                self.death(rt, deceased)
                self.assertEqual(want, v['sb_prerogative_var'])
                self.assertEqual(who in ('king', 'king at war'), 'sb_court_interregnum_var' in v)

    def test_adopting_federated_chiefdoms_closes_an_unsettled_royal_succession(self):
        for state in ('open', 'crisis', 'war', 'still royal'):
            with self.subTest(state):
                rt = self.runtime(); v = rt.country['vars']
                v['sb_court_accession_open_var'] = 1
                rt.effect(EFFECTS['sb_court_begin_interregnum'], rt.country)
                if state != 'still royal': rt.country['laws'] = {'law_type:law_sb_federated_chiefdoms'}
                if state == 'crisis': v['sb_court_dynastic_crisis_var'] = 1
                if state == 'war': v['sb_court_dynastic_war_scope'] = rt.country
                rt.effect(EFFECTS['sb_court_close_obsolete_accession'], rt.country)
                self.assertEqual(state != 'open', 'sb_court_accession_open_var' in v)
                self.assertEqual(state != 'open', 'sb_court_interregnum_var' in v)

    def test_an_old_answered_accession_window_is_released_but_an_open_one_is_not(self):
        for rival, crisis, released in ((True, False, True), (False, False, False), (True, True, False)):
            with self.subTest(rival=rival, crisis=crisis):
                rt = self.runtime(); v = rt.country['vars']
                nominee, other = add(rt, 'nominee', 40, 1, 'ZUL_mpande_zulu'), add(rt, 'other', 40, -1, 'ZUL_gqugqu_claimant')
                v.update(sb_court_accession_open_var=1, sb_court_accession_popup_var=1, sb_court_accession_nominee_scope=nominee)
                if rival: v['sb_court_accession_rival_scope'] = other
                if crisis: v['sb_court_dynastic_crisis_var'] = 1
                body = EFFECTS['sb_court_reconcile_succession']
                release = next(n for n in body if n[0] == 'if' and ('sb_court_accession_popup_var' in str(n[2][-1])))
                rt.effect([release], rt.country)
                self.assertEqual(not released, 'sb_court_accession_popup_var' in v)

    def test_running_campaigns_reset_once_only_for_a_dead_incumbent(self):
        for open_accession, alive, war, want in ((True, False, False, 0), (True, True, False, 67),
                                                 (False, False, False, 67), (True, False, True, 67)):
            with self.subTest(open=open_accession, alive=alive, war=war):
                rt = self.runtime(); v = rt.country['vars']
                if open_accession: v['sb_court_accession_open_var'] = 1
                if war: v['sb_court_dynastic_war_scope'] = rt.country
                old = rt.country['ruler']; old['alive'] = alive
                rt.country['ruler'] = add(rt, 'Dinuzulu', 40, 1, 'ZUL_dinuzulu_heir')
                rt.effect(EFFECTS['sb_court_reconcile_vacant_throne'], rt.country)
                self.assertEqual(want, v['sb_prerogative_var'])
        self.assertEqual(rt.country['vars'].get('sb_court_incumbent_scope'), old)

    def test_both_death_callbacks_and_the_monthly_pulse_reach_the_reset(self):
        actions = (ROOT/'common/on_actions/sb_court_on_actions.txt').read_text(encoding='utf-8-sig')
        self.assertEqual(2, actions.count('sb_court_begin_interregnum = yes'))
        monthly = (ROOT/'common/scripted_effects/sb_institutions_effects.txt').read_text(encoding='utf-8-sig')
        self.assertEqual(1, monthly.count('sb_court_reconcile_vacant_throne = yes'))
        # Mpande's retirement opens an accession without a vacancy.
        retirement = str(EFFECTS['sb_court_reconcile_succession'])
        self.assertNotIn('sb_court_begin_interregnum', retirement)

    def test_a_refused_crisis_releases_its_window_so_the_monthly_check_can_retry(self):
        rt = self.runtime(); v = rt.country['vars']
        nominee, rival = add(rt, 'nominee', 40, 1, 'ZUL_mpande_zulu'), add(rt, 'rival', 40, -1, 'ZUL_gqugqu_claimant')
        rival['vars']['sb_court_claimant_scope'] = rival
        v.update(sb_court_accession_open_var=1, sb_court_accession_popup_var=1, sb_court_accession_nominee_scope=nominee,
                 sb_court_accession_rival_scope=rival)
        answer = EFFECTS['sb_court_answer_accession']
        fallback = next(n for n in walk(answer) if n[0] == 'if' and n[2][-1] == ('remove_variable', '=', 'sb_court_accession_popup_var'))
        order = [k for k, _, _ in next(b for k, _, b in walk(answer) if isinstance(b, list) and fallback in b)]
        self.assertLess(order.index('sb_court_reserve_dynastic_crisis'), order.index('if', 1))
        for reserved in (True, False):
            v['sb_court_accession_popup_var'] = 1
            if reserved: v['sb_court_dynastic_crisis_var'] = 1
            else: v.pop('sb_court_dynastic_crisis_var', None)
            rt.effect([fallback], rt.country)
            self.assertEqual(reserved, 'sb_court_accession_popup_var' in v)

    def test_nothing_moves_prerogative_while_the_throne_is_vacant(self):
        rt = self.runtime(); v = rt.country['vars']
        v['sb_prerogative_target_var'] = 60
        for vacant, monthly, granted in ((False, 4, 20), (True, 0, 0)):
            v['sb_prerogative_var'] = 0
            if vacant: v['sb_court_interregnum_var'] = 1
            self.assertEqual(monthly, rt.calc(INSTITUTIONS['sb_prerogative_monthly_change'], rt.country))
            change = definitions('common/scripted_effects/sb_institutions_effects.txt')['sb_change_prerogative']
            guard = field(field(change, 'if'), 'limit')
            self.assertEqual([('NOT', '=', [('has_variable', '=', 'sb_court_interregnum_var')])],
                             [n for n in guard if n[0] == 'NOT'])
            if rt.condition([n for n in guard if n[0] == 'NOT'], rt.country): v['sb_prerogative_var'] += 20
            self.assertEqual(granted, v['sb_prerogative_var'])


class RecognitionPriceTests(unittest.TestCase):
    def test_the_reigning_branch_costs_25_and_any_other_75(self):
        rt = court()
        rt.country['is_ai'] = False
        son = add(rt, 'Cetshwayo', 45, -1, 'ZUL_cetshwayo_heir')
        uncle = add(rt, 'Gqugqu', 45, -1, 'ZUL_gqugqu_claimant')
        stranger = add(rt, 'brother', 45, -1, 'SB_ZUL_distant_brother')
        text = (ROOT/'localization/english/sb_court_politics_l_english.yml').read_text(encoding='utf-8-sig')
        options = [v for k, _, v in block('events/sb_court_politics_events.txt', 'sb_court_politics.001') if k == 'option']
        for prince, price in ((son, 25), (uncle, 75), (stranger, 75)):
            with self.subTest(prince['id']):
                self.assertEqual(price, rt.ref('sb_court_recognition_price', prince))
                rt.country['vars']['sb_court_action_actor_scope'] = prince
                (quoted,) = [n[2] for n in rt.branches([n for n in options[0] if n[0] in ('if', 'else')], rt.country)]
                line = re.search(rf'^ {quoted}:0 "(.*)"$', text, re.M)[1]
                self.assertIn(f'Spend #n {price}#! Prerogative', line)
                for prerogative in (24, 25, 74, 75):
                    rt.country['vars']['sb_prerogative_var'] = prerogative
                    self.assertEqual(prerogative >= price, rt.condition(TRIGGERS['sb_court_recognition_affordable'], prince), prerogative)
                for prerogative, allowed in ((price - 1, False), (price, True)):
                    v = rt.country['vars']
                    v['sb_prerogative_var'] = prerogative
                    v.pop('sb_court_recognized_heir_scope', None)
                    rt.scopes['candidate'] = prince
                    rt.effect(statements('e = { sb_court_recognize_candidate = { CANDIDATE = scope:candidate } }'), rt.country)
                    self.assertEqual(0 if allowed else prerogative, v['sb_prerogative_var'])
                    self.assertEqual(allowed, v.get('sb_court_recognized_heir_scope') is prince)


class SingleUseOfferTests(unittest.TestCase):
    def mark(self, rt):
        rt.effect([('sb_court_mark_offer', '=', 'yes')], rt.country)
        return rt.scopes.get('sb_court_offer_id')

    def current(self, rt): return rt.condition(TRIGGERS['sb_court_offer_is_current'], rt.country)

    def test_an_old_copy_cannot_answer_a_newer_request(self):
        rt = court()
        rt.effect(ACTIONS['sb_court_open_offer'], rt.country)
        first = self.mark(rt)
        self.assertTrue(self.current(rt))
        rt.effect(ACTIONS['sb_court_open_offer'], rt.country)
        self.assertFalse(self.current(rt))
        # Declining the stale copy leaves the newer negotiation open.
        rt.effect(ACTIONS['sb_court_dismiss_offer'], rt.country)
        self.assertIn('sb_court_action_open_var', rt.country['vars'])
        self.assertNotEqual(first, self.mark(rt))
        self.assertTrue(self.current(rt))
        rt.effect(ACTIONS['sb_court_dismiss_offer'], rt.country)
        self.assertNotIn('sb_court_action_open_var', rt.country['vars'])
        self.assertFalse(self.current(rt))

    def test_pop_ups_queued_before_the_update_answer_once(self):
        rt = court()
        rt.scopes.pop('sb_court_offer_id', None)
        rt.country['vars']['sb_court_action_open_var'] = 1
        self.assertTrue(self.current(rt))
        rt.effect(ACTIONS['sb_court_dismiss_offer'], rt.country)
        self.assertFalse(self.current(rt))
        # Two different rivals confronted before the update: each window answers for its own.
        first, second = add(rt, 'first', 30, -1), add(rt, 'second', 30, -1)
        rt.country['vars'].update(sb_court_action_open_var=1, sb_court_action_actor_scope=second)
        for actor, want in ((first, False), (second, True)):
            rt.scopes['sb_court_actor'] = actor
            self.assertEqual(want, self.current(rt), actor['id'])
        rt.scopes.pop('sb_court_actor')
        self.assertFalse(self.current(rt))

    def confronted(self):
        rt, king, prince, rival, _ = opening()
        rt.scopes['actor'] = rt.country
        rt.country['ruler'] = king
        rt.roll = 0
        return rt, prince, rival

    def test_two_clicks_open_one_confrontation(self):
        rt, prince, rival = self.confronted()
        click = field(INTERACTIONS['sb_court_confront_rival'], 'effect')
        rt.effect(click, prince)
        opened = dict(rt.country['vars'])
        for target in (prince, rival): rt.effect(click, target)
        self.assertEqual(opened, rt.country['vars'])
        self.assertEqual(['sb_court_politics.003'], rt.country['events'])

    def test_two_clicks_open_one_pledge_quote_and_one_succession_choice(self):
        rt, prince, _ = self.confronted()
        house = next(m for m in rt.country['members'] if m['id'] == 'Dambuza')
        rt.country['gold_reserves_limit'] = 1000
        for _ in range(2): rt.effect(field(INTERACTIONS['sb_court_secure_pledge'], 'effect'), house)
        self.assertEqual(['sb_court_politics.002'], rt.country['events'])
        rt, prince, _ = self.confronted()
        button = field(definitions('common/scripted_buttons/sb_court_buttons.txt')['sb_court_recognize_successor_button'], 'effect')
        for _ in range(2): rt.effect(button, rt.country)
        self.assertEqual(['sb_court_politics.001'], rt.country['events'])

    def test_a_stale_answer_neither_charges_nor_closes_the_replacement(self):
        rt, prince, _ = self.confronted()
        rt.effect(field(INTERACTIONS['sb_court_confront_rival'], 'effect'), prince)
        first = window(rt, 'sb_court_politics.003')
        # Backing changes while the window is open, so its answer produces a new quote instead.
        prince['vars']['sb_court_following_var'] = 0
        rt.ref('ruler', rt.country)['prominence'] = 60
        execute(rt, first, 0)
        self.assertEqual(2, rt.country['events'].count('sb_court_politics.003'))
        self.assertEqual(100, rt.country['vars']['sb_prerogative_var'])
        second = window(rt, 'sb_court_politics.003')
        offer = rt.country['vars']['sb_court_offer_id_var']
        for index in (0, 1, 2):
            execute(rt, first, index)
            self.assertEqual((100, offer), (rt.country['vars']['sb_prerogative_var'], rt.country['vars'].get('sb_court_offer_id_var')), index)
        execute(rt, second, 0)
        self.assertEqual(75, rt.country['vars']['sb_prerogative_var'])
        execute(rt, second, 0)
        self.assertEqual(75, rt.country['vars']['sb_prerogative_var'])

    def test_every_court_request_marks_its_offer_and_checks_it(self):
        source = 'events/sb_court_politics_events.txt'
        for event in ('001', '002', '003'):
            body = block(source, f'sb_court_politics.{event}')
            self.assertIn('sb_court_mark_offer', str(field(body, 'immediate')), event)
            options = [v for k, _, v in body if k == 'option']
            self.assertTrue(options)
            for option in options[:-1]:
                self.assertIn(('sb_court_offer_is_current', '=', 'yes'), field(option, 'trigger'), event)
                (guarded,) = field(option, 'hidden_effect')
                self.assertEqual(('if', [('sb_court_offer_is_current', '=', 'yes')]), (guarded[0], field(guarded[2], 'limit')), event)
            self.assertIn('sb_court_dismiss_offer', str(options[-1]), event)


class StartingAttractionTests(unittest.TestCase):
    def test_customary_traditionalists_keep_their_opening_appeal(self):
        # DP asked for this to be confirmed; the 1836 save already carried the enthusiasm modifier.
        movement = block('common/political_movements/sb_zulu_constitutional_movements.txt', 'movement_sb_zulu_traditionalist')
        self.assertIn(('add_movement_enthusiasm_modifier', '=', 'yes'), field(movement, 'on_created'))


class DistantBrotherTests(unittest.TestCase):
    def lacks(self, rt): return rt.condition(TRIGGERS['sb_court_lacks_grown_claimant'], rt.country)

    def test_only_a_grown_claimant_closes_the_door(self):
        for name, setup, want in (
            ('nobody', lambda rt: None, True),
            ('adult son', lambda rt: add(rt, 'son', 30, 1, 'ZUL_cetshwayo_heir'), False),
            ('child', lambda rt: add(rt, 'son', 30, 1, 'ZUL_cetshwayo_heir', age=15), True),
            ('exile', lambda rt: add(rt, 'exile', 30, -1, 'ZUL_gqugqu_claimant').update(is_in_exile_pool=True), False),
            ('dead', lambda rt: add(rt, 'dead', 30, -1, 'ZUL_gqugqu_claimant').update(alive=False), True),
            ('ordinary chief', lambda rt: add(rt, 'chief', 30), True),
            ('earlier brother', lambda rt: add(rt, 'brother', 30, -1, 'SB_ZUL_distant_brother'), False),
        ):
            with self.subTest(name):
                rt = court(); setup(rt)
                self.assertEqual(want, self.lacks(rt))

    def test_a_settled_regency_leaves_room_for_him(self):
        for regent, child, want in ((True, True, True), (False, True, False), (True, False, False)):
            with self.subTest(regent=regent, child=child):
                rt = court()
                prince = add(rt, 'child king', 20, 0, 'SB_ZUL_newborn_son', age=8)
                prince['alive'] = child
                rt.country['vars']['sb_court_minor_sovereign_scope'] = prince
                if regent: rt.country['vars']['sb_court_regent_scope'] = rt.country['ruler']
                self.assertEqual(want, self.lacks(rt))
        immediate = str(field(block('events/sb_court_succession_events.txt', 'sb_court_succession.008'), 'immediate'))
        self.assertLess(immediate.index("'ruler'"), immediate.index('sb_court_minor_sovereign_scope'))
        self.assertIn('sb_court_introduce_distant_brother', immediate)

    def test_an_unsettled_throne_postpones_him(self):
        for variable in ('sb_court_accession_open_var', 'sb_court_dynastic_crisis_var', 'sb_court_civil_war_var',
                         'sb_court_brothers_choice_var'):
            rt = court(); rt.country['vars'][variable] = 1
            self.assertFalse(self.lacks(rt), variable)

    def test_he_claims_for_himself_and_the_check_is_yearly(self):
        source = (ROOT/'common/scripted_effects/sb_court_later_princes_effects.txt').read_text(encoding='utf-8-sig')
        yearly = str(EFFECTS['sb_court_distant_brother_yearly'])
        self.assertIn("('chance', '=', '10')", yearly)
        self.assertIn("('month', '=', '1')", yearly)
        self.assertIn("('months', '=', '11')", yearly)
        self.assertIn('sb_court_succession.008', yearly)
        self.assertRegex(source, r'sb_court_register_character = \{ FOLLOWING = 0 ALIGNMENT = 1 ENDORSEMENT = -1 \}\s+'
                                 r'set_variable = \{ name = sb_court_claimant_scope value = this \}')
        politics = (ROOT/'common/scripted_effects/sb_court_politics_effects.txt').read_text(encoding='utf-8-sig')
        self.assertEqual(1, politics.count('sb_court_distant_brother_yearly = yes'))


class TradeReachTests(unittest.TestCase):
    def test_opening_trade_lowers_institutional_reach(self):
        values = definitions('common/script_values/sb_institutions_values.txt')
        self.assertIn('sb_ir_trade_deduction', str(values['sb_institutional_reach']))
        for law, want in (('law_isolationism', 0), ('law_mercantilism', 5), ('law_protectionism', 10), ('law_free_trade', 15)):
            rt = court(); rt.country['laws'] = {'law_type:' + law}
            self.assertEqual(want, rt.calc(values['sb_ir_trade_deduction'], rt.country), law)
        body = values['sb_institutional_reach']
        self.assertEqual(('value', '=', '50'), body[0])
        self.assertIn(('subtract', '=', 'sb_ir_trade_deduction'), body)


class CourtIconTests(unittest.TestCase):
    def test_both_icons_exist_with_full_mip_chains_and_are_used(self):
        folder = 'gfx/interface/icons/'
        for path, size, levels, user in (
                (folder + 'generic_icons/sb_secure_pledge.dds', 120, 7,
                 'common/character_interactions/sb_court_interactions.txt'),
                (folder + 'ideology_icons/ideology_leader/ideology_leader_sb_chiefist.dds', 220, 8,
                 'common/ideologies/sb_court_character_ideologies.txt')):
            data = (ROOT/path).read_bytes()
            height, width = struct.unpack_from('<II', data, 12)
            self.assertEqual((b'DDS ', size, size, levels),
                             (data[:4], width, height, struct.unpack_from('<I', data, 28)[0]), path)
            self.assertEqual(128 + 4 * sum(max(1, size >> i) ** 2 for i in range(levels)), len(data), path)
            owner = {'generic_icons': 'sb_court_secure_pledge', 'ideology_icons': 'ideology_sb_chiefist'}[path.split('/')[3]]
            self.assertEqual(path, field(definitions(user)[owner], 'icon').strip('"'))


if __name__ == '__main__':
    unittest.main()
