"""The Chiefly Council and amaKhosi rules of 0.23.12, executed from the shipped scripts.

Native Activism growth, movement creation and law callbacks remain DP's checks.
"""
import unittest

from tests.test_hamu_constitutional_settlement import ConstitutionalContractRuntime
from tests.test_zulu_court_event_package import EVENTS, fields, setup, walk
from tests.test_zulu_court_0_23_11 import COURT_ACTIONS, definitions
from tests.test_zulu_court_politics import EFFECTS, ROOT, TRIGGERS
from tests.test_zulu_frontier_followup import field
from tests.test_zulu_institutions_laws import child, statements
from tools.check_override_inventory import find_object

COUNCIL = 'law_type:law_sb_chiefly_council'
ANGER = 'sb_court_council_set_aside'


def council_court():
    """Mpande reigns beside a Council: a promised chief, an amaKhosi supporter, one reached through a son, and others."""
    rt, king, rival, gqugqu, chiefs = setup()
    rt.country['members'].remove(gqugqu)
    king['template'] = 'ZUL_mpande_zulu'; rival['template'] = 'ZUL_cetshwayo_heir'
    son = rival
    son['vars'].update(sb_court_endorsement_var=1); son['vars'].pop('sb_court_claimant_scope')
    promised, direct, carried, uncommitted, royalist = chiefs
    promised['vars'].update(sb_court_endorsement_var=1, sb_court_personal_council_scope=king)
    direct['vars'].update(sb_court_endorsement_var=1, sb_court_alignment_var=2)
    carried['vars'].update(sb_court_alignment_var=2, sb_court_successor_pledge_scope=son)
    uncommitted['vars'].update(sb_court_alignment_var=2)
    royalist['vars'].update(sb_court_endorsement_var=1, sb_court_alignment_var=1)
    rt.global_vars['sb_institutions_lobby_ready_global_var'] = 1
    rt.country.update(alive=True, laws={'law_type:law_monarchy', 'law_type:law_autocracy'})
    rt.country['vars'].update(sb_institutions_initialized_var=1, sb_institutions_zulu_profile_var=1, sb_prerogative_var=20)
    rt.backing()
    return rt, king, son, chiefs


def repeal(rt, bill=True):
    """A bill passes while the Council is still law; the law's own callback comes after it has gone."""
    if bill: bill_passes(rt)
    law = find_object((ROOT/'common/laws/05_sb_chiefly_constitution.txt').read_text(encoding='utf-8-sig'), 'law_sb_chiefly_council')
    rt.effect(statements(child(law, 'on_deactivate')), rt.country)


def bill_passes(rt, council=True):
    (hook,) = [n for n, *_ in field(COURT_ACTIONS['on_law_enactment_pass'], 'on_actions')]
    rt.country['laws'].add(COUNCIL) if council else rt.country['laws'].discard(COUNCIL)
    if rt.condition(field(COURT_ACTIONS[hook], 'trigger'), rt.country):
        rt.effect(field(COURT_ACTIONS[hook], 'effect'), rt.country)
    rt.country['laws'].discard(COUNCIL)


def contest(rt):
    rt.country['journals'].add('je_sb_zululand_chiefdoms')
    rt.global_vars.update(sb_zululand_chiefdoms_open_global_var=1, sb_zululand_live_zul_scope=rt.country)
    rt.containers['sb_zululand_chiefdoms_state'] = {'vars': {'sb_chiefs_origin_scope': rt.country}}


def movement(rt, kind='movement_sb_zulu_chiefly'):
    return next(m for m in rt.country['movements'] if m['type'] == kind)


class RepealTests(unittest.TestCase):
    def test_amakhosi_leave_the_coalition_however_they_were_counted(self):
        rt, king, son, (promised, direct, carried, uncommitted, royalist) = council_court()
        self.assertEqual(1, carried['vars']['sb_court_carried_endorsement_var'])
        before = rt.country['vars']['sb_court_incumbent_weight_var']
        repeal(rt)
        for actor in (promised, direct, carried, uncommitted):
            self.assertEqual(0, actor['vars']['sb_court_endorsement_var'], actor['id'])
            self.assertNotIn('sb_court_claimant_scope', actor['vars'])
            self.assertNotIn('sb_court_carried_endorsement_var', actor['vars'], actor['id'])
        self.assertIs(son, carried['vars']['sb_court_successor_pledge_scope'])
        self.assertEqual(1, son['vars']['sb_court_endorsement_var'])
        self.assertEqual(1, royalist['vars']['sb_court_endorsement_var'])
        self.assertEqual([promised, direct, carried], rt.country['sb_court_council_defectors'])
        self.assertEqual(before - 90, rt.country['vars']['sb_court_incumbent_weight_var'])

    def test_a_broken_promise_costs_the_chiefs_loyalty_and_the_rulers_popularity_once(self):
        rt, king, son, chiefs = council_court()
        chiefs[1]['vars']['sb_court_personal_council_scope'] = king
        repeal(rt)
        self.assertEqual(chiefs[:2], rt.country['sb_court_council_betrayed'])
        for actor in chiefs[:2]:
            self.assertIn('sb_court_broken_undertaking', actor['modifiers'])
            self.assertNotIn('sb_court_personal_council_scope', actor['vars'])
        self.assertNotIn('sb_court_broken_undertaking', chiefs[2].get('modifiers', {}))
        self.assertEqual(1, king['modifiers']['sb_court_public_discredit'])
        self.assertEqual(['sb_zulu_court.201'], rt.country['events'])

    def test_a_council_nobody_was_promised_costs_the_ruler_no_popularity(self):
        rt, king, son, chiefs = council_court()
        chiefs[0]['vars'].pop('sb_court_personal_council_scope')
        repeal(rt)
        self.assertNotIn('sb_court_public_discredit', king.get('modifiers', {}))
        self.assertEqual(1, chiefs[0]['vars']['sb_court_endorsement_var'])
        self.assertIn(ANGER, movement(rt)['modifiers'])
        self.assertEqual(['sb_zulu_court.201'], rt.country['events'])

    def test_the_movements_anger_lasts_five_years_and_survives_its_refounding(self):
        rt, *_ = council_court()
        repeal(rt)
        self.assertEqual(1825, movement(rt)['modifier_days'][ANGER])
        rt.country['game_date'] += 100
        rt.country['movements'].clear()
        rt.effect(EFFECTS['sb_court_ensure_chiefly_movement'], rt.country)
        rt.effect(EFFECTS['sb_court_sync_chiefly_concessions'], rt.country)
        self.assertEqual(1725, movement(rt)['modifier_days'][ANGER])
        modifiers = (ROOT/'common/static_modifiers/sb_court_episode_modifiers.txt').read_text(encoding='utf-8-sig')
        self.assertIn(('political_movement_radicalism_add', '=', '0.25'), statements(find_object(modifiers, ANGER)))

    def test_a_war_settlement_or_foreign_demand_blames_nobody(self):
        # None of these passes a bill, so none of them leaves the mark of a chosen repeal.
        rt, king, son, chiefs = council_court()
        repeal(rt, bill=False)
        self.assertEqual([1, 1, 0, 0, 1], [c['vars']['sb_court_endorsement_var'] for c in chiefs])
        self.assertEqual([], rt.country.get('events', []))
        self.assertEqual([], rt.country['movements'])
        self.assertNotIn('sb_court_personal_council_scope', chiefs[0]['vars'])

    def test_a_bill_passed_during_a_civil_war_is_still_a_choice(self):
        rt, king, son, chiefs = council_court()
        rt.country['vars']['sb_court_civil_war_var'] = {'id': 'rebels', 'vars': {}}
        repeal(rt)
        self.assertEqual(['sb_zulu_court.201'], rt.country['events'])
        self.assertNotIn('sb_court_council_repeal_chosen_var', rt.country['vars'])

    def test_only_a_bill_passed_under_the_council_is_marked_and_for_one_day(self):
        rt, *_ = council_court()
        bill_passes(rt, council=False)
        self.assertNotIn('sb_court_council_repeal_chosen_var', rt.country['vars'])
        effect = field(COURT_ACTIONS['sb_court_record_chosen_repeal'], 'effect')
        self.assertIn(('days', '=', '1'), field(effect, 'set_variable'))
        for path in sorted([*ROOT.glob('common/**/*.txt'), *ROOT.glob('events/*.txt')]):
            self.assertNotIn('sb_court_imposed_constitution_var', path.read_text(encoding='utf-8-sig'), path.name)

    def test_unfinished_and_unrelated_countries_are_left_alone(self):
        for change in ({'alive': False}, {'initialized': False}, {'lobby': False}):
            rt, king, son, chiefs = council_court()
            rt.country['alive'] = change.get('alive', True)
            if 'initialized' in change: rt.country['vars'].pop('sb_institutions_initialized_var')
            if 'lobby' in change: rt.global_vars.clear()
            repeal(rt)
            self.assertIs(king, chiefs[0]['vars']['sb_court_personal_council_scope'])
            self.assertEqual([], rt.country.get('events', []))

    def test_the_way_back_is_a_fresh_commitment_or_a_new_reign(self):
        rt, king, son, chiefs = council_court(); carried = chiefs[2]
        repeal(rt)
        rt.backing()
        self.assertNotIn('sb_court_carried_endorsement_var', carried['vars'])
        # The grievance is with the king who broke the Council, not with the prince's cause.
        carried['vars']['sb_court_breached_by_scope'] = chiefs[4]; rt.backing()
        self.assertEqual(1, carried['vars']['sb_court_carried_endorsement_var'])
        carried['vars']['sb_court_breached_by_scope'] = king; rt.backing()
        self.assertNotIn('sb_court_carried_endorsement_var', carried['vars'])
        rt.scopes['patron'] = king
        rt.effect([('sb_court_commit_to_patron', '=', [('PATRON', '=', 'scope:patron')])], carried)
        self.assertNotIn('sb_court_breached_by_scope', carried['vars'])
        self.assertEqual(1, carried['vars']['sb_court_endorsement_var'])

    def test_a_prince_carries_a_departed_chief_to_neither_side(self):
        rt, king, son, chiefs = council_court(); carried = chiefs[2]
        repeal(rt)
        for endorsement in (1, -1):
            son['vars']['sb_court_endorsement_var'] = endorsement
            if endorsement < 0:
                # The son now follows a rival who claims the throne in his father's place.
                rival = chiefs[4]; rival['template'] = 'ZUL_gqugqu_claimant'
                rival['vars'].update(sb_court_endorsement_var=-1, sb_court_claimant_scope=rival)
                son['vars']['sb_court_claimant_scope'] = son
            rt.backing()
            self.assertNotIn('sb_court_carried_endorsement_var', carried['vars'], endorsement)
            self.assertEqual(0, carried['vars']['sb_court_endorsement_var'])

    def test_a_repeal_before_he_is_confirmed_is_not_undone_by_the_accession(self):
        rt, king, son, chiefs = council_court(); direct, promised = chiefs[1], chiefs[2]
        promised['vars'].update(sb_court_successor_pledge_scope=king)
        for actor in (direct, promised):
            actor['vars'].update(sb_court_endorsement_var=1, sb_court_provisional_endorsement_var=-1, sb_court_provisional_claimant_scope=king)
        rt.backing(); repeal(rt)
        # Nor does the record return a man to that king's cause if somebody else is confirmed.
        for crowned, actors in ((chiefs[4], (direct,)), (king, (direct, promised))):
            rt.scopes['king'] = crowned
            for actor in actors:
                rt.effect(EFFECTS['sb_court_end_provisional_reign'], actor)
                rt.effect([('sb_court_answer_new_reign', '=', [('KING', '=', 'scope:king')])], actor)
                self.assertEqual(0, actor['vars']['sb_court_endorsement_var'], actor['id'])
                self.assertNotIn('sb_court_claimant_scope', actor['vars'])

    def test_a_war_that_restores_the_old_court_does_not_restore_the_broken_allegiance(self):
        rt, king, son, chiefs = council_court(); direct = chiefs[1]
        direct['vars'].update(sb_court_dynastic_saved_endorsement_var=1, sb_court_dynastic_saved_personal_council_scope=king,
                              sb_court_dynastic_patron_scope=king, sb_court_dynastic_saved_successor_pledge_scope=son)
        repeal(rt)
        self.assertEqual(0, direct['vars']['sb_court_dynastic_saved_endorsement_var'])
        self.assertNotIn('sb_court_dynastic_patron_scope', direct['vars'])
        self.assertNotIn('sb_court_dynastic_saved_personal_council_scope', direct['vars'])
        self.assertIs(son, direct['vars']['sb_court_dynastic_saved_successor_pledge_scope'])

    def test_the_event_names_every_loss_and_clears_its_record(self):
        rt, *_ = council_court()
        repeal(rt)
        source = repr(EVENTS['sb_zulu_court.201'])
        for key in ('defector', 'betrayed', 'ruler', 'activism'): self.assertIn(f'sb_court_council_{key}_tt', source)
        self.assertTrue(rt.answer(201, 'a'))
        self.assertEqual([[], []], [rt.country[f'sb_court_council_{k}'] for k in ('defectors', 'betrayed')])


class RewardTests(unittest.TestCase):
    def test_every_bargain_founds_its_movement_and_runs_its_full_term(self):
        retief = statements(find_object((ROOT/'events/sb_natal_crisis_events.txt').read_text(encoding='utf-8-sig'), 'sb_natal_crisis.020'))
        grants = {n[2][0][2]: {k: v for k, _, v in n[2]} for source in (*EFFECTS.values(), *EVENTS.values(), retief) if isinstance(source, list)
                  for n in walk(source) if n[0] == 'sb_court_grant_chiefly_concession'}
        synced = {n[2][0][2]: n[2][1][2] for n in walk(EFFECTS['sb_court_sync_chiefly_concessions']) if n[0] == 'sb_court_sync_chiefly_concession'}
        self.assertEqual({'sb_court_privileges_until_var': 3650, 'sb_court_guns_until_var': 1825, 'sb_court_retief_guns_until_var': 3650,
                          'sb_court_council_anger_until_var': 1825}, {k: int(v['DAYS']) for k, v in grants.items()})
        self.assertEqual(synced, {k: v['MODIFIER'] for k, v in grants.items()})
        for receipt, grant in grants.items():
            for left in (None, 8):
                with self.subTest(receipt=receipt, left=left):
                    rt, *_ = council_court()
                    if left:
                        rt.country['vars'][receipt] = rt.country['game_date'] + left
                        rt.effect(EFFECTS['sb_court_ensure_chiefly_movement'], rt.country)
                        rt.effect(EFFECTS['sb_court_sync_chiefly_concessions'], rt.country)
                        self.assertEqual(8, movement(rt)['modifier_days'][grant['MODIFIER']])
                    rt.effect([('sb_court_grant_chiefly_concession', '=', list(('%s' % k, '=', v) for k, v in grant.items()))], rt.country)
                    self.assertEqual(int(grant['DAYS']), movement(rt)['modifier_days'][grant['MODIFIER']])
                    self.assertEqual(1, len(rt.country['movements']))

    def test_the_chiefs_only_name_their_terms_below_zero(self):
        rt, *_ = setup()
        for prerogative, eligible in ((-100, True), (-.1, True), (0, False), (42.3, False)):
            rt.country['vars']['sb_prerogative_var'] = prerogative
            self.assertEqual(eligible, rt.condition(TRIGGERS['sb_court_card_212_eligible'], rt.country), prerogative)

    def test_a_card_reserved_above_zero_is_redrawn(self):
        rt, *_ = setup()
        rt.country['vars'].update(sb_prerogative_var=42.3, sb_court_deck_started_var=1, sb_court_deck_card_var=212)
        rt.effect(EFFECTS['sb_court_deck_monthly'], rt.country)
        self.assertNotIn('sb_zulu_court.212', rt.country.get('events', []))
        self.assertNotEqual(212, rt.country['vars'].get('sb_court_episode_card_var'))

    def test_the_scene_matches_the_terms_on_offer(self):
        texts = [n[2] for n in walk(EVENTS['sb_zulu_court.212']) if n[0] == 'desc' and isinstance(n[2], str)]
        self.assertEqual(['sb_zulu_court.212.d', 'sb_zulu_court.212.d.council', 'sb_zulu_court.212.d.privileges'], texts)
        council = next(o for o in EVENTS['sb_zulu_court.212'] if o[0] == 'option' and fields(o[2])['name'].endswith('.b'))
        self.assertEqual(['sb_court_current_council_tt', 'sb_court_council_terms_tt', 'sb_court_council_repeal_tt'],
                         [n[2] for n in council[2] if n[0] == 'custom_tooltip'])


class FirstFruitsTests(unittest.TestCase):
    def supported(self, royal, chiefly):
        rt, king, prince, rival, chiefs = setup()
        rt.country['movements'] = [{'type': f'movement_sb_zulu_{k}', 'vars': {}, 'owner': rt.country, 'political_movement_support': v}
                                   for k, v in (('royal', royal), ('chiefly', chiefly))]
        return rt, king, prince, rival, chiefs

    def test_each_movements_support_is_its_share_of_the_uncommitted_houses(self):
        for royal, chiefly in ((.2, .1), (.2, .005), (0, 0), (.6, .4)):
            rt, *_ , chiefs = self.supported(royal, chiefly)
            rt.effect(EFFECTS['sb_court_annual_alignment'], rt.country)
            for weights in rt.choices:
                for expected, weight in zip((royal, chiefly, 1 - royal - chiefly), weights):
                    self.assertAlmostEqual(expected, weight / sum(weights), places=5)
            self.assertEqual(len(chiefs), len(rt.choices))

    def test_claimants_and_the_ruler_never_roll_for_a_cause(self):
        rt, king, prince, rival, chiefs = self.supported(0, 1)
        # During the partition even a prince whose interest group is normally neutral may declare for a side.
        for dynast in (king, prince, rival):
            dynast['vars']['sb_court_alignment_var'] = 0
            dynast['interest_group'] = {'type': 'ig_industrialists'}
        contest(rt)
        self.assertTrue(all(rt.condition(TRIGGERS['sb_court_alignment_eligible'], d) for d in (king, prince, rival)))
        rt.effect(EFFECTS['sb_court_annual_alignment'], rt.country)
        self.assertEqual([0, 0, 0], [d['vars']['sb_court_alignment_var'] for d in (king, prince, rival)])
        self.assertEqual(chiefs, rt.country['sb_court_annual_chiefly_joined'])
        self.assertTrue(all(c['vars']['sb_court_alignment_var'] == 2 for c in chiefs))

    def test_a_year_of_new_causes_alone_is_still_reported(self):
        for joined in ((0, 1), (1, 0), (0, 0)):
            rt, king, prince, rival, chiefs = self.supported(*joined)
            for actor in (king, prince, rival): actor['popularity'] = -100  # Nobody attracts a new following.
            rt.effect(EFFECTS['sb_court_annual_allegiances'], rt.country)
            self.assertEqual([], rt.country['sb_court_annual_current_changes'])
            self.assertEqual(['sb_zulu_court.200'] if any(joined) else [], rt.country.get('events', []))
            self.assertEqual(chiefs if joined[0] else [], rt.country['sb_court_annual_royal_joined'])

    def test_the_partition_route_clears_an_old_report_and_sends_its_own(self):
        source = (ROOT/'common/scripted_effects/sb_institutions_effects.txt').read_text(encoding='utf-8-sig')
        self.assertIn('sb_court_annual_alignment = yes\n   sb_court_report_annual_gathering = yes', source)
        rt, *_ = self.supported(0, 0)
        stale = ('sb_court_annual_current_changes', 'sb_court_annual_future_changes', 'sb_court_annual_royal_joined', 'sb_court_annual_chiefly_joined')
        for name in stale: rt.country[name] = [rt.country['ruler']]
        rt.effect(EFFECTS['sb_court_annual_alignment'], rt.country)
        rt.effect(EFFECTS['sb_court_report_annual_gathering'], rt.country)
        self.assertEqual([], rt.country.get('events', []))
        self.assertTrue(all(rt.country[name] == [] for name in stale))


class VictoriousKingTests(unittest.TestCase):
    def test_a_king_who_beats_the_chiefs_keeps_his_throne(self):
        rt = ConstitutionalContractRuntime(contest=False)
        king = rt.royal['ruler']
        rt.royal['vars']['sb_court_restoration_claimant_scope'] = rt.cetshwayo
        rt.cetshwayo['prominence'] = king['prominence'] + 500
        rt.win()
        self.assertIs(king, rt.royal['ruler'])

    def test_a_royal_cause_without_a_royal_ruler_still_installs_its_claimant(self):
        rt = ConstitutionalContractRuntime(contest=False)
        commoner = dict(rt.hamu, id='a councillor', template='none', vars={}, owner=rt.royal)
        rt.royal['ruler'] = commoner
        rt.royal['vars']['sb_court_restoration_claimant_scope'] = rt.cetshwayo
        rt.win()
        self.assertIs(rt.cetshwayo, rt.royal['ruler'])

    def test_a_child_king_keeps_his_throne_through_his_regent(self):
        for child_lives in (True, False):
            with self.subTest(child_lives=child_lives):
                rt = ConstitutionalContractRuntime(contest=False)
                regent = dict(rt.hamu, id='regent', template='none', vars={}, owner=rt.royal)
                child = dict(rt.hamu, id='child king', vars={}, owner=rt.royal, alive=child_lives)
                rt.royal['ruler'] = regent
                rt.royal['vars'].update(sb_court_regent_scope=regent, sb_court_minor_sovereign_scope=child,
                                        sb_court_restoration_claimant_scope=rt.cetshwayo)
                rt.win()
                self.assertIs(regent if child_lives else rt.cetshwayo, rt.royal['ruler'])

    def test_a_republic_that_beats_the_chiefs_stays_a_republic(self):
        rt = ConstitutionalContractRuntime(contest=False)
        president = dict(rt.hamu, id='president', template='none', vars={}, owner=rt.royal)
        rt.royal.update(ruler=president, laws={'law_type:law_presidential_republic', 'law_type:law_wealth_voting'})
        rt.royal['vars'].update(sb_court_war_alignment_var=3, sb_court_restoration_claimant_scope=rt.cetshwayo)
        rt.win()
        self.assertIs(president, rt.royal['ruler'])
        self.assertEqual({'law_type:law_presidential_republic', 'law_type:law_wealth_voting'}, rt.royal['laws'])
        self.assertNotIn('sb_court_war_alignment_var', rt.royal['vars'])

    def test_each_government_enters_the_war_under_its_own_cause(self):
        body = definitions('common/scripted_effects/sb_court_constitutional_war_effects.txt')['sb_court_track_revolution']
        crown = ('set_variable', '=', [('name', '=', 'sb_court_war_alignment_var'), ('value', '=', '1')])
        parent = next(v for _, _, v in walk(body) if isinstance(v, list) and crown in v)
        chain = parent[parent.index(crown):][:3]
        self.assertEqual(['set_variable', 'if', 'else_if'], [n[0] for n in chain])
        for laws, cause in (({'law_type:law_monarchy'}, 1), ({'law_type:law_sb_federated_chiefdoms'}, 2), ({'law_type:law_presidential_republic'}, 3)):
            rt, *_ = council_court()
            rt.country['laws'] = laws
            rt.effect(chain, rt.country)
            self.assertEqual(cause, rt.country['vars']['sb_court_war_alignment_var'], laws)


class LoyalSonTests(unittest.TestCase):
    def test_a_rebuked_son_loses_standing_but_not_his_place_beside_his_father(self):
        for son_of_king in (True, False):
            rt, king, son, chiefs = council_court()
            if not son_of_king: king['template'] = 'ZUL_dingane'
            rt.country['vars'].update(sb_court_episode_actor_scope=son, sb_court_episode_card_var=211)
            option = next(o for k, _, o in EVENTS['sb_zulu_court.211'] if k == 'option' and fields(o)['name'].endswith('.b'))
            withdrawal = [n for n in walk(option) if n[0] == 'custom_tooltip' and n[2] == 'sb_court_discredit_withdrawal_tt']
            self.assertEqual(1, len(withdrawal))
            shown = next(v for k, _, v in walk(option) if k == 'if' and withdrawal[0] in v)
            rt.scopes['sb_court_episode_actor'] = son
            self.assertEqual(not son_of_king, rt.condition(fields(shown)['limit'], rt.country))
            hidden = next(v for k, _, v in walk(option) if k == 'hidden_effect')
            leaves = next(v for k, _, v in walk(hidden) if k == 'if' and any(n[0] == 'sb_court_withdraw_personal' for n in v))
            self.assertEqual(not son_of_king, rt.condition(fields(leaves)['limit'], son))


if __name__ == '__main__':
    unittest.main()
