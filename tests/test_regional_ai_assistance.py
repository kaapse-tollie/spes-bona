"""Run regional packages and the shared reconciliation from foreign roots."""
import unittest

from tests.test_blood_river_outcome_events import EVENTS
from tests.test_court_swazi_followup import FrontierRuntime
from tests.test_zulu_court_event_package import fields
from tests.test_zulu_court_politics import definitions, with_parameters

EFFECTS = {}
for name in ('ai_history', 'frontier_ai_deployment', 'natalia', 'firearms', 'swazi', 'bst', 'klip_river_county'):
    EFFECTS.update(definitions(f'common/scripted_effects/sb_{name}_effects.txt'))

CHALLENGE = 'sb_frontier_player_challenge_enabled'
INVOLVED = 'sb_ai_history_player_involved_var'
LAAGER = 'sb_laager_defence_ai'
MUSTER = 'sb_swazi_frontier_muster'
DISARRAY = 'sb_zulu_swazi_frontier_disarray'
GUN = 'sb_bst_gun_war_defensive_muster'
KLIP = 'sb_klip_river_zulu_muster'


class RegionalRuntime(FrontierRuntime):
    def __init__(self, kind, initiator, target):
        super().__init__([])
        self.country['rules'] = {'sb_frontier_ai_behavior_strict_historical'}
        self.actors = {tag: dict(id=tag, vars={}, alive=True, is_ai=True, modifiers={}, gold_reserves=0)
                       for tag in ('ZUL', 'ORA', 'CAP', 'BST', 'KLR', 'SWZ', 'NAL', 'GBR')}
        self.player = dict(id='GZA', vars={}, is_player=True)
        self.play = dict(type=kind, vars={}, initiator=self.actors[initiator], target=self.actors[target],
                         initiator_allies=[], target_allies=[], involved=[self.player])
        self.rolls = [0]

    def ref(self, key, scope, prev=None):
        if key.startswith('c:'):
            name, _, tail = key[2:].partition('.')
            actor = self.actors.get(name)
            return self.ref(tail, actor, scope) if tail and actor else actor
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        return all(value == 'yes' if key == 'sb_klip_river_zulu_war_advantage'
                   else super(RegionalRuntime, self).condition([(key, op, value)], scope, prev)
                   for key, op, value in nodes)

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key in EFFECTS:
                body = EFFECTS[key]
                self.effect(with_parameters(body, value) if isinstance(value, list) else body, scope, prev)
            elif key.startswith('every_'):
                items = scope.get(self.collections[key.replace('every_', 'any_')], [])
                for actor in items:
                    if self.condition(fields(value).get('limit', []), actor, scope):
                        self.effect([n for n in value if n[0] != 'limit'], actor, scope)
            elif key == 'trigger_event' and 'on_action' in fields(value):
                scope.setdefault('callbacks', []).append(fields(value))
            elif key in ('war', 'diplomatic_play'):
                if key in scope:
                    self.effect(value, scope[key], scope)
            elif key.startswith('c:') or key in ('initiator', 'target'):
                actor = self.ref(key, scope, prev)
                if actor is not None:
                    self.effect(value, actor, scope)
            else:
                super().effect([node], scope, prev)

    def reconcile(self):
        self.scopes = {'root': self.player}
        self.effect(EFFECTS['sb_reconcile_ai_history_for_play'], self.play)
        assert not self.player['vars']


class RegionalAssistanceTests(unittest.TestCase):
    def test_join_then_withdrawal_before_the_war_list_updates(self):
        actions = definitions('common/on_actions/sb_diplomatic_play_on_action_handlers.txt')
        for callback, party in [('sb_on_spes_bona_diplo_play_join_side', 'actor'),
                                ('sb_on_spes_bona_diplo_play_abandon_side', 'actor'),
                                ('sb_on_ai_history_membership_changed', 'recipient')]:
            rt = RegionalRuntime('dp_return_state', 'ORA', 'BST')
            rt.scopes = {'root': rt.play, party: rt.player}
            # Exercise membership and stop before the unrelated join handlers.
            for step in fields(actions[callback])['effect']:
                rt.effect([step], rt.play)
                if step[0] == 'sb_check_ai_history_membership':
                    break
            self.assertIn(INVOLVED, rt.play['vars'])
            self.assertFalse(rt.condition([('sb_play_allows_ai_history', '=', 'yes')], rt.play))

    def test_late_call_in_rechecks_original_war_once_and_cancels_the_train(self):
        actions = definitions('common/on_actions/sb_diplomatic_play_on_action_handlers.txt')
        rt = RegionalRuntime('dp_return_state', 'ORA', 'BST')
        ora, bst = rt.play['initiator'], rt.play['target']
        train = 'sb_trn_frontier_deployment_train_active_var'
        rt.play['vars'][train] = 1
        rt.play.update(is_war=True, war=dict(participants=[ora, bst]))
        # Multiple accepted-sway notifications can precede an updated war list.
        for _ in range(2):
            rt.effect(fields(actions['sb_on_ai_history_membership_changed'])['effect'], rt.play)
        self.assertNotIn(INVOLVED, rt.play['vars'])
        self.assertIn(train, rt.play['vars'])
        self.assertEqual([dict(on_action='sb_on_ai_history_recheck', days='1')], ora['callbacks'])
        callback = fields(actions[ora['callbacks'][0]['on_action']])
        rt.play['war']['participants'].append(rt.player)
        # A play that ended overnight withdraws the request, or no longer exists.
        self.assertEqual([('scope:sb_ai_history_recheck_play', '?=')], [node[:2] for node in callback['effect']])
        pending = 'sb_ai_history_recheck_pending_var'
        self.assertIn(pending, rt.play['vars'])
        for scopes in (dict(root=ora), dict(root=ora, sb_ai_history_recheck_play=dict(rt.play, vars={}))):
            rt.scopes = dict(scopes)
            rt.effect(callback['effect'], ora)
            self.assertFalse(scopes.get('sb_ai_history_recheck_play', rt.scopes).get('vars'))
        rt.scopes = dict(root=ora, sb_ai_history_recheck_play=rt.play)
        rt.effect(callback['effect'], ora)
        self.assertNotIn(pending, rt.play['vars'])
        self.assertIn(INVOLVED, rt.play['vars'])
        self.assertNotIn(train, rt.play['vars'])
        rt.play['war']['participants'].remove(rt.player)
        self.assertFalse(rt.condition([('sb_play_allows_ai_history', '=', 'yes')], rt.play))
        self.assertFalse(ora['vars'])

    def test_history_waits_for_war_before_creating_permanent_force_floors(self):
        for commitment in ('none', 'friendly', 'enemy', 'withdrawn'):
            rt = RegionalRuntime('dp_return_state', 'ORA', 'BST')
            bst, ora = rt.play['target'], rt.play['initiator']
            gate = [('sb_frontier_artificial_assistance_enabled', '=', 'yes')]
            bst['plays'] = [rt.play]
            self.assertFalse(rt.condition(gate, bst))
            if commitment != 'none':
                side = 'initiator_allies' if commitment == 'enemy' else 'target_allies'
                rt.play[side].append(rt.player)
                rt.reconcile()
                self.assertFalse(rt.condition(gate, bst))
                if commitment == 'withdrawn':
                    rt.play[side].clear()
            participants = [ora, bst, *rt.play['initiator_allies'], *rt.play['target_allies']]
            rt.play.update(is_war=True, war=dict(participants=participants, diplomatic_play=rt.play))
            bst.update(plays=[], wars=[rt.play['war']])
            rt.reconcile()
            self.assertEqual(commitment == 'none', rt.condition(gate, bst))
            rt.country['rules'].add(CHALLENGE)
            rt.player['enemy'] = bst if commitment == 'enemy' else ora
            self.assertEqual(commitment in ('none', 'enemy'), rt.condition(gate, bst))

    def test_second_conflict_invokes_owner_cleanup_without_disqualifying_the_first(self):
        for war in (False, True):
            rt = RegionalRuntime('dp_return_state', 'ORA', 'BST')
            bst, ora = rt.play['target'], rt.play['initiator']
            rt.scopes['sb_dated_frontier_play'] = rt.play
            for actor, modifier in ((bst, 'sb_bst_scripted_frontier_edge'), (ora, 'sb_ora_bst_surprise_disarray')):
                rt.effect([('sb_add_dated_frontier_modifier', '=', [
                    ('MODIFIER', '=', modifier), ('MONTHS', '=', '12')])], actor)
                self.assertIn(modifier, actor['modifiers'])
            bst['modifiers']['sb_new_tactics'] = 1
            other = dict(type='dp_annex_war', initiator=rt.player, target=bst, vars={})
            if war:
                for play in (rt.play, other):
                    play.update(is_war=True, war=dict(participants=[play['initiator'], bst], diplomatic_play=play))
                bst['wars'] = [rt.play['war'], other['war']]
            else:
                bst['plays'] = [rt.play, other]
            rt.scopes = dict(root=other)
            rt.effect(EFFECTS['sb_check_ai_history_membership'], other)
            self.assertIn(INVOLVED, other['vars'])
            self.assertNotIn(INVOLVED, rt.play['vars'])
            self.assertEqual({'sb_new_tactics': 1}, bst['modifiers'])
            self.assertIn('sb_ora_bst_surprise_disarray', ora['modifiers'])
            self.assertFalse(rt.condition([('sb_frontier_artificial_assistance_enabled', '=', 'yes')], bst))
            bst.update(plays=[rt.play] if not war else [], wars=[rt.play['war']] if war else [])
            self.assertEqual(war, rt.condition([('sb_frontier_artificial_assistance_enabled', '=', 'yes')], bst))

    def blood_river(self):
        rt = RegionalRuntime('dp_sb_natal_crisis', 'ZUL', 'ORA')
        for tag in ('ZUL', 'ORA'):
            rt.actors[tag]['vars']['sb_natal_story_play_scope'] = rt.play
        rt.actors['ORA']['vars']['sb_ora_blood_river_force_floor_created_var'] = 1
        return rt

    def test_blood_river_admission_rewards_only_ai_plays_and_rechecks_both_sides(self):
        for side in ('initiator_allies', 'target_allies'):
            for early in (True, False):
                with self.subTest(side=side, early=early):
                    rt = self.blood_river()
                    rt.country['rules'].add(CHALLENGE)
                    zul, ora = rt.actors['ZUL'], rt.actors['ORA']
                    if early:
                        rt.play[side].append(rt.player)
                    rt.effect(fields(EVENTS['sb_natal_crisis.019'])['immediate'], zul)
                    rt.reconcile()
                    if not early:
                        self.assertIn(LAAGER, ora['modifiers'])
                        self.assertIn('sb_blood_river_zulu_no_relief', zul['modifiers'])
                        rt.play[side].append(rt.player)
                        rt.reconcile()
                    self.assertNotIn(LAAGER, ora['modifiers'])
                    self.assertNotIn('sb_blood_river_zulu_no_relief', zul['modifiers'])
                    self.assertEqual(side == 'initiator_allies', 'sb_laager_defence' in ora['modifiers'])
                    self.assertEqual(side == 'target_allies', 'sb_blood_river_zulu_relief_mobilization' in zul['modifiers'])
                    rt.play[side].clear()
                    rt.reconcile()
                    self.assertFalse(ora['modifiers'] or zul['modifiers'])

    def test_undecided_player_trn_neither_blocks_ai_nor_receives_challenge(self):
        rt = self.blood_river()
        rt.actors['TRN'] = rt.player
        rt.country['rules'].add(CHALLENGE)
        rt.effect(fields(EVENTS['sb_natal_crisis.019'])['immediate'], rt.actors['ZUL'])
        rt.reconcile()
        zul, ora = rt.actors['ZUL'], rt.actors['ORA']
        self.assertIn(LAAGER, ora['modifiers'])
        self.assertEqual({'sb_blood_river_zulu_no_relief': 1}, zul['modifiers'])
        # Simulate both 15-month expiries while the 24-month roll still exists.
        ora['vars'].pop('sb_ora_blood_river_ai_laager_active_var')
        ora['modifiers'].clear()
        zul['modifiers'].clear()
        rt.reconcile()
        self.assertFalse(ora['modifiers'] or zul['modifiers'])

    def test_blood_river_cannot_remove_another_play_laager(self):
        rt = self.blood_river()
        ora = rt.actors['ORA']
        ora['modifiers'][LAAGER] = 1
        rt.effect(fields(EVENTS['sb_natal_crisis.019'])['immediate'], rt.actors['ZUL'])
        rt.reconcile()
        rt.country['rules'].add(CHALLENGE)
        rt.play['initiator_allies'].append(rt.player)
        rt.reconcile()
        rt.play['initiator_allies'].clear()
        rt.reconcile()
        self.assertEqual({LAAGER: 1}, ora['modifiers'])

    def swazi(self):
        rt = RegionalRuntime('dp_conquer_state', 'ZUL', 'SWZ')
        rt.actors['ZUL']['vars']['sb_zulu_swazi_play_scope'] = rt.play
        rt.actors['SWZ']['vars']['sb_swazi_ai_history_muster_selected_var'] = 1
        rt.reconcile()
        return rt

    def gun_war(self):
        rt = RegionalRuntime('dp_sb_basotho_gun_war', 'CAP', 'BST')
        rt.actors['BST']['vars']['sb_bst_gun_war_play_scope'] = rt.play
        rt.scopes['root'] = rt.play
        rt.effect(EFFECTS['sb_initialize_bst_gun_war_defence_for_play'], rt.play)
        rt.reconcile()
        return rt

    def test_musters_follow_challenge_then_never_restore_an_ai_roll(self):
        for opening, tag, modifier in ((self.swazi, 'SWZ', MUSTER), (self.gun_war, 'BST', GUN)):
            for side in ('target_allies', 'initiator_allies'):
                for challenge in (False, True):
                    with self.subTest(tag=tag, side=side, challenge=challenge):
                        rt = opening()
                        if challenge:
                            rt.country['rules'].add(CHALLENGE)
                        defender = rt.actors[tag]
                        self.assertIn(modifier, defender['modifiers'])
                        self.assertNotIn(INVOLVED, rt.play['vars'])
                        rt.play[side].append(rt.player)
                        for _ in range(2):
                            rt.reconcile()
                        keep = challenge and side == 'initiator_allies'
                        self.assertEqual(keep, modifier in defender['modifiers'])
                        if tag == 'SWZ':
                            self.assertEqual(keep, DISARRAY in rt.actors['ZUL']['modifiers'])
                            self.assertEqual(10000 if keep else 0, defender['gold_reserves'])
                        rt.play[side].clear()
                        rt.reconcile()
                        self.assertIn(INVOLVED, rt.play['vars'])
                        self.assertNotIn(modifier, defender['modifiers'])
                        self.assertEqual(0, defender['gold_reserves'])
                        rt.play['initiator_allies'].append(rt.player)
                        rt.reconcile()
                        self.assertEqual(challenge, modifier in defender['modifiers'])
                        if challenge:
                            defender['modifiers'].clear()
                            rt.reconcile()
                            self.assertFalse(defender['modifiers'])

    def test_concurrent_war_strips_only_its_recipient(self):
        for tag in ('ZUL', 'SWZ'):
            rt = self.swazi()
            rt.actors[tag]['wars'] = [dict(participants=[rt.actors[tag], rt.player])]
            rt.reconcile()
            self.assertNotIn(INVOLVED, rt.play['vars'])
            self.assertEqual(tag != 'SWZ', MUSTER in rt.actors['SWZ']['modifiers'])
            self.assertEqual(tag != 'ZUL', DISARRAY in rt.actors['ZUL']['modifiers'])

    def test_klip_late_intervention_removes_tracked_grants_but_not_challenge(self):
        for punitive in (True, False):
            for backer in (None, 'friendly', 'enemy'):
                with self.subTest(punitive=punitive, backer=backer):
                    if punitive:
                        rt = RegionalRuntime('dp_sb_klip_river_punitive_expedition', 'NAL', 'ZUL')
                        rt.play['initiator_allies'] = [rt.actors['GBR']]
                        roll = 'sb_klip_river_roll_punitive_zulu_boost'
                    else:
                        rt = RegionalRuntime('dp_sb_klip_river_secession', 'ZUL', 'GBR')
                        rt.play['initiator_allies'] = [rt.actors['KLR'], rt.actors['ORA']]
                        rt.play['target_allies'] = [rt.actors['NAL']]
                        roll = 'sb_klip_river_roll_coalition_boost'
                    if backer == 'enemy':
                        rt.actors['GBR'].update(is_player=True, is_ai=False)
                    elif backer == 'friendly':
                        rt.play['target_allies' if punitive else 'initiator_allies'].append(rt.player)
                    rt.country['rules'].add(CHALLENGE)
                    zul, klr = rt.actors['ZUL'], rt.actors['KLR']
                    rt.actors['NAL']['vars']['sb_klip_owner_scope'] = zul
                    rt.scopes.update(sb_klip_assistance_play=rt.play, sb_dated_frontier_play=rt.play)
                    rt.effect(EFFECTS[roll], rt.actors['NAL'] if punitive else rt.play)
                    self.assertEqual(backer != 'friendly', KLIP in zul['modifiers'])
                    self.assertEqual(not punitive and backer is None, LAAGER in klr['modifiers'])
                    rt.play['initiator_allies'].append(rt.player)
                    rt.reconcile()
                    self.assertNotIn(LAAGER, klr['modifiers'])
                    self.assertEqual(backer == 'enemy', KLIP in zul['modifiers'])
                    self.assertEqual(not punitive and backer == 'enemy', 'sb_laager_defence' in klr['modifiers'])
