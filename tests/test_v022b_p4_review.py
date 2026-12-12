"""Execute the five guerrilla review regressions through their shipped callbacks."""
import unittest

from tests.test_v022b_guerrilla_war import ConstitutionRuntime, parcel_definitions
from tests.test_zulu_frontier_followup import field
from tests.test_zulu_institutions_laws import GAME, ROOT, statements
from tools.check_override_inventory import find_object


HOOK_PATH = 'common/on_actions/sb_boer_guerrilla_on_actions.txt'
HOOKS = parcel_definitions(HOOK_PATH)


class EpisodeRuntime(ConstitutionRuntime):
    def __init__(self):
        super().__init__()
        self.temporary_lists = {}
        self.reject_handoff = False
        self.refs['c:CAP'].update(country_type='colonial', primaries={'cu:anglo_african'}, overlord=self.gbr)

    @staticmethod
    def is_subject_of(actor, overlord):
        while actor.get('overlord') is not None:
            actor = actor['overlord']
            if actor is overlord:
                return True
        return False

    def subjects(self, overlord):
        return [actor for name, actor in self.refs.items()
                if name.startswith('c:') and actor['alive'] and self.is_subject_of(actor, overlord)]

    def condition(self, nodes, scope, prev=None):
        for key, op, val in nodes:
            if key == 'any_subject_or_below':
                passed = any(self.condition(val, subject, scope) for subject in self.subjects(scope))
            elif key == 'is_subject_of':
                passed = self.is_subject_of(scope, self.ref(val, scope, prev))
            elif key == 'any_scope_front':
                passed = any(self.condition(val, front, scope) for front in scope['fronts'])
            elif key == 'is_in_list':
                passed = any(item is scope for item in self.temporary_lists.get(val, []))
            else:
                passed = super().condition([(key, op, val)], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, val in self.branches(nodes, scope, prev):
            if key == 'add_to_temporary_list':
                self.temporary_lists.setdefault(val, []).append(scope)
            elif key == 'every_scope_state':
                for split in self.splits.values():
                    if split['num_provinces'] and split['state_region'] is scope:
                        self.effect(val, split, scope)
            elif key in ('random_subject_or_below', 'random_in_list') or (
                    key == 'every_in_list' and any(k == 'list' for k, _, _ in val)):
                fields = {k: v for k, _, v in val}
                entries = (self.subjects(scope) if key == 'random_subject_or_below' else
                           self.temporary_lists.get(fields['list'], []) if 'list' in fields else
                           scope.get(fields['variable'], []))
                selected = [item for item in entries if self.condition(fields.get('limit', []), item, scope)]
                for item in selected if key == 'every_in_list' else selected[:1]:
                    self.effect([n for n in val if n[0] not in ('list', 'variable', 'limit')], item, scope)
            elif key == 'clamp_variable':
                name = field(val, 'name')
                scope['vars'][name] = max(float(field(val, 'min')), min(scope['vars'][name], float(field(val, 'max'))))
            elif key.startswith('je:') and op == '?=':
                pass  # Fixture has no progress-bar observer.
            elif key == 'play_as' and (self.reject_handoff is True or self.reject_handoff == self.ref(val, scope)['id']):
                self.trace.append(('blocked handoff', scope['id']))
            else:
                super().effect([(key, op, val)], scope, prev)

    def dispatch(self, hook, country):
        self.temporary_lists.clear()
        self.scopes['root'] = country
        handler = HOOKS[hook]
        if self.condition(field(handler, 'trigger'), country):
            self.effect(field(handler, 'effect'), country)


class GuerrillaReview(unittest.TestCase):
    def test_empty_and_contested_battles_score_once_on_the_bound_front(self):
        source = (ROOT / HOOK_PATH).read_text(encoding='utf-8-sig')
        rt = EpisodeRuntime()
        bcm = rt.refs['c:BCM'] = dict(id='BCM', alive=True, vars={})
        front, other = {'id': 'bound'}, {'id': 'other'}
        rt.scopes.update(battle={'front': front}, state={'state_region': rt.refs['s:STATE_TRANSVAAL']})
        rt.global_vars.update(sb_bg_skirmish_var=1, sb_bg_play_scope=dict(
            war={'fronts': [front]}, initiator=bcm, target=rt.gbr, initiator_ally=[], target_ally=[]))
        rt.gbr['vars'].update(sb_bg_active=1, sb_bg_resistance_var=50)
        for name in ('on_battle_won', 'on_empty_battle_won'):
            handlers = field(statements(find_object(source, name)), 'on_actions')
            self.assertEqual([row[0] for row in handlers], ['sb_bg_won_battle'])
            if GAME:
                native = (GAME / 'common/on_actions/00_code_on_actions.txt').read_text(encoding='utf-8-sig')
                self.assertIn('carlist_war_battle_score', find_object(native, name))
            for winner, expected in [(bcm, 55), (rt.gbr, 50)]:
                rt.dispatch(handlers[0][0], winner)
                self.assertEqual(expected, rt.gbr['vars']['sb_bg_resistance_var'])
            rt.scopes['battle']['front'] = other
            rt.dispatch(handlers[0][0], bcm)
            self.assertEqual(50, rt.gbr['vars']['sb_bg_resistance_var'])
            rt.scopes['battle']['front'] = front

    def test_liberation_reconciles_each_law_instance_and_sponsor(self):
        rt = EpisodeRuntime()
        boer = rt.refs['c:TRN']
        laws = [{'type': law, 'amendments': [{'type': 'concession', 'sponsor': sponsor}]}
                for law, sponsor in [('army/militia', 'farmers'), ('trade/free', 'merchants')]]
        laws.append({'type': 'tax/land', 'amendments': []})
        boer.update(country_type='recognized', primaries={'cu:boer'},
                    modifiers={'sb_boer_blossoming_nationhood': 1}, active_laws=laws)
        play = dict(initiator=rt.gbr, target=boer, target_ally=[])
        rt.effect(rt.effects['sb_bg_observe_prewar_play'], play)
        lasting = laws[1]['amendments'][0]
        laws[0]['amendments'][0]['sponsor'] = 'landowners'
        laws[2]['amendments'].extend([{'type': 'concession', 'sponsor': 'farmers'},
                                      {'type': 'occupation', 'sponsor': 'army'}])
        rt.effect(rt.effects['sb_bg_restore_republic'], boer)
        self.assertEqual([[{'type': 'concession', 'sponsor': 'farmers'}], [lasting], []],
                         [law['amendments'] for law in laws])
        self.assertIs(laws[1]['amendments'][0], lasting)
        rt.effect(rt.effects['sb_bg_clear_snapshot'], boer)
        laws[2]['amendments'].append({'type': 'later', 'sponsor': 'army'})
        rt.effect(rt.effects['sb_bg_restore_republic'], boer)
        self.assertEqual('later', laws[2]['amendments'][0]['type'])

    def test_legacy_constitution_snapshot_restores_its_recorded_sponsor(self):
        rt = EpisodeRuntime()
        boer = rt.refs['c:ORA']
        law = {'type': 'trade/free', 'amendments': [{'type': 'concession', 'sponsor': 'army'}]}
        boer.update(active_laws=[law], sb_bg_prewar_laws=['trade/free'], sb_bg_prewar_amendments=['concession'],
                    sb_bg_parent_laws={'concession': 'trade/free'}, sb_bg_sponsors={'concession': 'farmers'})
        rt.effect(rt.effects['sb_bg_restore_republic'], boer)
        self.assertEqual([{'type': 'concession', 'sponsor': 'farmers'}], law['amendments'])

    def test_council_requires_nationhood_at_subject_acquisition_and_recovers_lost_dispatch(self):
        rt = EpisodeRuntime()
        boer = rt.refs['c:TRN']
        boer.update(country_type='recognized', primaries={'cu:boer'}, modifiers={}, overlord=rt.gbr)
        rt.dispatch('sb_bg_became_subject', boer)
        boer['modifiers']['sb_boer_blossoming_nationhood'] = 1
        rt.run('sb_bg_monthly')
        self.assertNotIn('events', rt.gbr)
        boer.pop('overlord')
        rt.dispatch('sb_bg_left_britain', boer)
        boer['overlord'] = rt.refs['c:VND']
        rt.dispatch('sb_bg_became_subject', boer)
        self.assertNotIn('sb_bg_subject_acquired', boer['vars'])
        boer['overlord'] = rt.gbr  # SAW subject peace, already holding the modifier
        rt.dispatch('sb_bg_became_subject', boer)
        self.assertEqual(['sb_boer_guerrilla.101'], rt.gbr.pop('events'))
        rt.gbr['vars'].pop('sb_bg_council_queued')  # lost delayed delivery
        rt.run('sb_bg_monthly')
        self.assertEqual(['sb_boer_guerrilla.101'], rt.gbr['events'])
        rt.run('sb_bg_convene_council')
        self.assertEqual(['sb_boer_guerrilla.001'], boer['events'])
        self.assertTrue(rt.condition(rt.triggers['sb_bg_can_answer_council'], boer))
        boer.pop('overlord')
        rt.dispatch('sb_bg_left_britain', boer)
        self.assertFalse(rt.condition(rt.triggers['sb_bg_can_answer_council'], boer))

    def test_confederation_failure_records_an_existing_protectorate_and_allows_later_reacquisition(self):
        rt = EpisodeRuntime()
        boer = rt.refs['c:TRN']
        boer.update(country_type='recognized', primaries={'cu:boer'}, subject_type='subject_type_protectorate',
                    overlord=rt.gbr, modifiers={})
        failure = parcel_definitions('common/scripted_effects/sb_eastern_sphere_effects.txt')['sb_imperial_confederation_fail_scheme']
        grant = next(body for key, _, body in field(failure, 'if') if key == 'every_country'
                     and any(k == 'add_modifier' and field(v, 'name') == 'sb_boer_blossoming_nationhood' for k, _, v in body))
        rt.effect([n for n in grant if n[0] != 'limit'], boer)
        self.assertIn('sb_bg_answered_under_britain', boer['vars'])
        rt.dispatch('sb_bg_became_subject', boer)
        rt.run('sb_bg_monthly')
        self.assertNotIn('events', rt.gbr)
        boer['modifiers'].clear()
        boer['overlord'] = rt.refs['c:VND']
        rt.dispatch('sb_bg_became_subject', boer)
        self.assertNotIn('sb_bg_answered_under_britain', boer['vars'])
        boer['modifiers']['sb_boer_blossoming_nationhood'] = 1
        boer['overlord'] = rt.refs['c:CAP']  # enters Britain's sphere through a direct Cape pact
        rt.dispatch('sb_bg_became_subject', boer)
        self.assertEqual(['sb_boer_guerrilla.101'], rt.gbr['events'])

    def settlement(self, result):
        rt = EpisodeRuntime()
        for parcel in ('xA84679', 'x04FA29'):
            rt.move(parcel, rt.refs['c:TRN'])
        rt.run('sb_bg_create_parcels')
        for member in rt.gbr['sb_bg_members']:
            member.update(overlord=rt.gbr, country_type='recognized', subject_type='subject_type_puppet',
                          modifiers={'sb_boer_blossoming_nationhood': 1}, active_laws=[])
        rt.gbr['vars']['sb_bg_active'] = 1
        if result:
            rt.gbr['vars']['sb_bg_' + result] = 1
        rt.fail_transfer = ('x0A09B9', 'ORA')
        rt.run('sb_bg_finish_episode')
        self.assertEqual('BCM', rt.owners()['x0A09B9'])
        self.assertIs(rt.gbr['vars']['sb_bg_owner_x0A09B9'], rt.refs['c:ORA'])
        return rt

    def test_failed_parcel_return_retries_without_replaying_settlement(self):
        for result in (None, 'liberating', 'pacifying'):
            with self.subTest(result=result):
                rt = self.settlement(result)
                self.assertEqual(1, rt.gbr['vars']['sb_bg_last_result'])
                notices = list(rt.gbr.get('events', []))
                self.assertEqual(['sb_boer_guerrilla.010'] if result == 'pacifying' else [], notices)
                self.assertEqual(['sb_boer_guerrilla.011'] if result == 'liberating' else [],
                                 rt.refs['c:ORA'].get('events', []))
                rt.run('sb_bg_finish_episode')  # duplicate war-end event is inert
                self.assertEqual(0, rt.gbr['vars']['sb_bg_return_attempts'])
                rt.fail_transfer = None
                rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
                self.assertEqual('ORA', rt.owners()['x0A09B9'])
                self.assertNotIn('c:BCM', rt.refs)
                self.assertNotIn('sb_bg_owner_x0A09B9', rt.gbr['vars'])
                self.assertNotIn('sb_bg_active', rt.gbr['vars'])
                self.assertIn('sb_bg_last_result', rt.gbr['vars'])
                self.assertEqual(notices, rt.gbr.get('events', []))

    def test_permanent_failure_reaches_cap_and_foreign_acquisition_survives(self):
        for result, fallback in [('liberating', 'TRN'), ('pacifying', 'GBR')]:
            rt = self.settlement(result)
            for month in (1, 2):
                rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
                self.assertEqual(month, rt.gbr['vars']['sb_bg_return_attempts'])
                self.assertIn('c:BCM', rt.refs)
            rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
            self.assertEqual(fallback, rt.owners()['x0A09B9'])
            self.assertEqual('TRN', rt.owners()['xA84679'])
            self.assertNotIn('sb_bg_active', rt.gbr['vars'])
            self.assertNotIn('c:BCM', rt.refs)
        rt = self.settlement('pacifying')
        rt.move('x0A09B9', rt.refs['c:CAP'])
        rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
        self.assertEqual('CAP', rt.owners()['x0A09B9'])

    def test_player_taking_over_bcm_returns_to_live_free_country_before_annexation(self):
        for expected in ('ORA', 'TRN', 'GBR', 'CAP'):
            with self.subTest(expected=expected):
                rt = self.settlement(None)
                bcm = rt.refs['c:BCM']
                bcm['player'] = True   # an AI founded this shell
                if expected == 'ORA':
                    rt.gbr['vars']['sb_bg_player_home'] = rt.refs['c:ORA']
                elif expected != 'TRN':
                    rt.gbr['vars']['sb_bg_player_home'] = {'id': 'gone', 'alive': False}
                if expected in ('GBR', 'CAP'):
                    for member in rt.gbr['sb_bg_members']:
                        member['player'] = True
                if expected == 'CAP':
                    rt.gbr['player'] = True
                rt.fail_transfer = None
                rt.reject_handoff = True
                rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
                self.assertTrue(bcm['player'])
                self.assertEqual(expected != 'TRN', 'sb_bg_player_home' in rt.gbr['vars'])
                self.assertIn('c:BCM', rt.refs)
                rt.reject_handoff = False
                rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
                self.assertEqual(('switch', 'BCM', expected), rt.trace[-2])
                self.assertEqual('annex', rt.trace[-1][0])
                self.assertNotIn('c:BCM', rt.refs)
                self.assertNotIn('sb_bg_player_home', rt.gbr['vars'])

    def test_unavailable_player_seats_preserve_shell_and_unclaimed_land_goes_to_britain(self):
        rt = self.settlement('pacifying')
        bcm = rt.refs['c:BCM']
        bcm['player'] = rt.gbr['player'] = True
        for member in rt.gbr['sb_bg_members']:
            member['player'] = True
        cape = rt.refs['c:CAP']
        cape.pop('overlord')  # a foreign Cape government cannot receive the player
        rt.fail_transfer = None
        rt.move('x91CA59', bcm)  # an additional acquisition outside the parcel receipt
        for _ in range(3):
            rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
            self.assertTrue(bcm['player'])
            self.assertIs(rt.refs['c:BCM'], bcm)
        cape['overlord'] = rt.gbr
        rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
        self.assertEqual(('switch', 'BCM', 'CAP'), rt.trace[-2])
        self.assertEqual('GBR', rt.owners()['x91CA59'])
        self.assertEqual('ORA', rt.owners()['x0A09B9'])
        self.assertNotIn('c:BCM', rt.refs)

    def test_refused_home_handoff_tries_anchor(self):
        rt = self.settlement(None)
        bcm = rt.refs['c:BCM']
        bcm['player'] = True
        rt.gbr['vars']['sb_bg_player_home'] = rt.refs['c:ORA']
        rt.reject_handoff, rt.fail_transfer = 'ORA', None
        rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
        self.assertIn(('switch', 'BCM', 'TRN'), rt.trace)
        self.assertNotIn('c:BCM', rt.refs)

    def test_disappearance_of_britain_recovers_player_and_parcels_on_the_world_pulse(self):
        for destination in ('TRN', 'CAP'):
            with self.subTest(destination=destination):
                rt = self.settlement(None)
                bcm = rt.refs['c:BCM']
                self.assertIs(bcm, rt.global_vars['sb_bg_return_shell'])
                self.assertIs(rt.refs['c:ORA'], bcm['vars']['sb_bg_owner_x0A09B9'])
                bcm['player'] = True
                rt.refs.pop('c:GBR')['alive'] = False
                rt.refs['c:CAP'].pop('overlord')
                for boer in bcm['sb_bg_members']:
                    boer.pop('overlord')
                    if destination == 'CAP':
                        boer['alive'] = False
                rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
                if destination == 'TRN':
                    self.assertIn('c:BCM', rt.refs)
                    keeper = bcm['vars']['sb_bg_return_authority']
                    self.assertIs(rt.refs['c:ORA'], keeper['vars']['sb_bg_owner_x0A09B9'])
                    rt.fail_transfer = None
                    rt.dispatch('sb_bg_monthly_pulse', rt.scopes['root'])
                self.assertIn(('switch', 'BCM', destination), rt.trace)
                self.assertEqual('CAP' if destination == 'CAP' else 'ORA', rt.owners()['x0A09B9'])
                self.assertNotIn('c:BCM', rt.refs)
                self.assertNotIn('sb_bg_return_shell', rt.global_vars)
