"""Execute terminal receipts and outcome events; native popup delivery remains DP's check."""
import re
import unittest

from tests.test_zulu_court_event_package import EventRuntime, fields
from tests.test_zulu_court_politics import character, definitions
from tests.test_zulu_institutions_laws import statements
from tools.check_override_inventory import extract_top_level_blocks, find_object
from tools.validate import ROOT


# Container tags are search metadata, not executable clauses; this interpreter
# parses keyed script statements and deliberately omits those bare-value lists.
STORY = {key: statements(re.sub(r'\btags\s*=\s*\{[^}]*\}', '', body))
         for key, body in extract_top_level_blocks(
             (ROOT/'common/scripted_effects/sb_story_war_effects.txt').read_text(encoding='utf-8-sig')).items()}
SWAZI_SYNC = 'sb_sync_swz_east_transvaal_claim_state'
STORY[SWAZI_SYNC] = definitions('common/scripted_effects/sb_swazi_effects.txt')[SWAZI_SYNC]
DYNASTY = definitions('common/scripted_effects/sb_zulu_dynasty_effects.txt')
FIREARMS = definitions('common/scripted_effects/sb_firearms_effects.txt')
NATALIA = definitions('common/scripted_effects/sb_natalia_effects.txt')
TRIGGERS = definitions('common/scripted_triggers/sb_natal_interwar_triggers.txt')
TRIGGERS.update(definitions('common/scripted_triggers/sb_swazi_triggers.txt'))
TRIGGERS.update(definitions('common/scripted_triggers/sb_game_rule_triggers.txt'))
EVENT_TEXT = (ROOT/'events/sb_natal_crisis_events.txt').read_text(encoding='utf-8-sig')
EVENTS = {f'sb_natal_crisis.{number}': statements(find_object(EVENT_TEXT, f'sb_natal_crisis.{number}'))
          for number in ('019', '070', '080', '081', '082')}


class OutcomeRuntime(EventRuntime):
    def __init__(self):
        king = character('Dingane', 1, 50, 1, 1)
        king['template'] = 'ZUL_dingane'
        prince = character('Mpande', 0, 50, -1, 1)
        prince['template'] = 'ZUL_mpande_zulu'
        prince['vars']['sb_court_claimant_scope'] = prince
        super().__init__([king, prince] + [character(f'chief{i}', i+10, 30) for i in range(4)])
        self.country.update(alive=True)
        self.country['vars']['sb_prerogative_var'] = 15
        self.ora = {'id': 'ORA', 'alive': True, 'vars': {}, 'ruler': character('Boer ruler', 0, 50)}
        self.play = {'id': 'play', 'vars': {}, 'type': 'dp_sb_natal_crisis',
                     'initiator': self.country, 'target': self.ora}
        self.countries = {'c:ORA': self.ora, 'c:ZUL': self.country}
        self.containers = {}
        self.globals = {'sb_natal_story_war_active_global_var'}
        self.contexts = {}
        self.peace_requests = []
        self.peace_event_scopes = {}
        self.modifier_grants = []
        for actor in (self.country, self.ora):
            actor['vars']['sb_natal_story_play_scope'] = self.play
        self.scopes['root'] = self.play
        self.backing()

    def ref(self, key, scope, prev=None):
        if key.lower() == 'root': return self.scopes['root']
        if key == 'PREV': return prev
        if key.startswith(('container:', 'c:')):
            name, _, tail = key.partition('.')
            target = self.containers.get(name[10:]) if name.startswith('container:') else self.countries.get(name)
            return self.ref(tail, target, scope) if tail and target is not None else target
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        branch = None
        for node in nodes:
            key, _, value = node
            if key == 'trigger_if':
                branch = self.condition(fields(value)['limit'], scope, prev)
                if branch and not self.condition([n for n in value if n[0] != 'limit'], scope, prev): return False
                continue
            if key == 'trigger_else':
                if branch is False and not self.condition(value, scope, prev): return False
                continue
            if key == 'sb_frontier_play_has_committed_player_enemy':
                result = fields(value)['RECIPIENT'] in scope.get('player_enemies', set())
            elif key in TRIGGERS: result = self.condition(TRIGGERS[key], scope, prev) == (value == 'yes')
            elif key == 'has_game_rule': result = value in scope.get('rules', set())
            elif key == 'has_truce_with':
                target = self.ref(value, scope, prev)
                assert target and target['alive']
                result = scope.get('truce') is target
            elif key == 'container_exists': result = value in self.containers
            elif key == 'has_global_variable': result = value in self.globals
            elif key == 'is_country_alive': result = scope.get('alive', False) == (value == 'yes')
            elif key == 'country_definition': result = scope['id'] == value.removeprefix('cd:')
            elif key == 'is_war': result = scope.get('is_war', False) == (value == 'yes')
            elif key == 'is_diplomatic_play_type': result = scope.get('type') == value
            else: result = super().condition([node], scope, prev)
            if not result: return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key.startswith('sb_found_natalia_after_'):
                scope.setdefault('settlements', []).append(key)
                scope['vars']['sb_natal_path_resolved_var'] = 1
            elif key == 'sb_zulu_maybe_open_swazi_question':
                scope.setdefault('swazi_checks', []).append(self.condition(TRIGGERS['sb_zulu_swazi_question_is_due'], scope))
            elif key in ('sb_sync_firearms_progress_bar', 'sb_sync_iron_age_weapons_penalty'):
                pass  # Native modifier/bar rendering is not simulated.
            elif key in STORY or key in DYNASTY or key in FIREARMS:
                self.effect(STORY.get(key, DYNASTY.get(key, FIREARMS.get(key))), scope, prev)
            elif key in NATALIA:
                self.effect(NATALIA[key], scope, prev)
            elif key == 'add_modifier' and isinstance(value, list) and 'months' in fields(value):
                f = fields(value)
                self.modifier_grants.append((scope['id'], f['name'], f['months']))
                super().effect([node], scope, prev)
            elif key == 'create_container':
                f = fields(value)
                target = {'id': f['name'], 'vars': {}, 'parent': self.ref(f['parent'], scope, prev)}
                self.containers[f['name']] = target
                self.effect(f['on_created'], target, scope)
            elif key == 'destroy_container': self.containers.pop(scope['id'])
            elif key == 'save_temporary_scope_as': self.scopes[value] = scope
            elif key in ('initiator', 'target') or key.startswith(('container:', 'c:')):
                target = self.ref(key, scope, prev)
                if target is not None: self.effect(value, target, scope)
            elif key == 'set_global_variable':
                if isinstance(value, list):
                    f = fields(value)
                    self.global_vars[f['name']] = self.ref(f['value'], scope, prev)
                    self.globals.add(f['name'])
                else:
                    self.globals.add(value)
            elif key == 'remove_global_variable':
                self.globals.discard(value)
                self.global_vars.pop(value, None)
            elif key == 'trigger_event' and fields(value).get('id') == 'sb_natal_crisis.097':
                assert fields(value)['days'] == '1'
                self.peace_event_scopes[scope['id']] = dict(self.scopes)
                super().effect([node], scope, prev)
            elif key == 'resolve_play_for':
                self.peace_requests.append((scope, self.ref(value, scope, prev)))
            elif key == 'clamp_variable':
                f = fields(value)
                scope['vars'][f['name']] = max(float(f['min']), min(float(f['max']), scope['vars'][f['name']]))
            else: super().effect([node], scope, prev)

    def resolve(self, accepted=(), backdown=None):
        self.scopes['root'] = self.play
        if backdown:
            self.scopes['actor'] = backdown
            self.effect(STORY['sb_story_humiliation_record_back_down'], self.play)
        else:
            for side in accepted: self.globals.add(f'sb_natal_story_{side}_demand_accepted_global_var')
        self.effect(STORY['sb_story_humiliation_resolve'], self.play)

    def open(self, number, actor):
        event = fields(EVENTS[f'sb_natal_crisis.{number}'])
        self.scopes['root'] = actor
        if not self.condition(event['trigger'], actor): return False
        self.effect(event['immediate'], actor)
        self.contexts[number] = dict(self.scopes)
        return True

    def answer(self, number, actor):
        self.scopes = dict(self.contexts[number])
        option = next(v for k, _, v in EVENTS[f'sb_natal_crisis.{number}']
                      if k == 'option' and fields(v).get('default_option') == 'yes')
        if not self.condition(fields(option)['trigger'], actor): return False
        self.effect([n for n in option if n[0] not in ('name', 'default_option', 'trigger', 'ai_chance')], actor)
        return True


class NataliaRuntime(OutcomeRuntime):
    """Run the founding helpers with NAL in place. Omit land, army and character setup."""
    def __init__(self):
        super().__init__()
        self.nal = self.countries['c:NAL'] = dict(id='NAL', alive=True, vars={})
        self.truces = []

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key.startswith('sb_found_natalia_'):
                self.effect(NATALIA[key], scope, prev)
            elif key == 'create_bidirectional_truce':
                target = self.ref(fields(value)['country'], scope, prev)
                self.truces.append((scope, target, fields(value)['months']))
            elif key in ('sb_assign_natalia_republic_territory', 'sb_assign_natalia_frontier_territory',
                         'sb_apply_natalia_blood_river_military_setup', 'sb_apply_natalia_boer_republic_setup',
                         'sb_ensure_boer_republic_compacts_for_root', 'sb_receive_boer_founder', 'change_relations',
                         'random_scope_character', 'create_character', 'create_military_formation'):
                continue
            else:
                super().effect([node], scope, prev)


class BloodRiverOutcomeEvents(unittest.TestCase):
    def test_dynamic_support_recruits_three_rival_backers_and_one_neutral_by_prominence_once(self):
        for case, count, expected, gain in (
            ('no_neutral', 4, [1, 2, 3], 40), ('full', 3, [0, 1, 2, 3], 40),
            ('two', 2, [0, 1, 3], 40), ('one', 1, [0, 3], 40), ('no_rivals', 0, [3], 40),
            ('other_ruler', 2, [], 20), ('no_relief', 2, [], 0), ('player', 2, [], 0),
        ):
            with self.subTest(case=case):
                rt = OutcomeRuntime()
                zul = rt.country
                zul.update(is_ai=case != 'player', is_player=case == 'player',
                           rules={'sb_frontier_ai_behavior_dynamic_historical'})
                rt.ora.update(is_ai=True)
                zul['vars']['sb_prerogative_var'] = 0
                king, prince, *chiefs = zul['members']
                if case == 'other_ruler':
                    king['template'] = 'ZUL_cetshwayo_heir'
                chiefs[0]['template'] = 'ZUL_ndlela_kasompisi'
                for i, chief in enumerate(chiefs):
                    chief['prominence'] = (40, 65, 50, 95)[i]
                    if i < count:
                        chief['vars'].update(sb_court_endorsement_var=-1, sb_court_claimant_scope=prince,
                                             sb_court_successor_pledge_scope=prince)
                if case == 'no_neutral':
                    # The weakest rival backer represents a larger house than the third-ranked backer.
                    junior = character('junior', chiefs[0]['vars']['sb_court_following_var'], 35)
                    junior['owner'] = zul
                    junior['vars']['sb_court_home_scope'] = zul
                    zul['members'].append(junior)
                rt.rolls = [0.30 if case == 'no_relief' else 0]
                rt.open('019', zul)
                rt.open('019', zul)
                self.assertEqual([] if case == 'player' else [[30, 70]], rt.choices)
                self.assertEqual(gain, zul['vars']['sb_prerogative_var'])
                self.assertEqual(bool(gain), 'sb_blood_river_zulu_limited_support' in zul.get('modifiers', {}))
                self.assertNotIn('sb_blood_river_dingane_popularity', king.get('modifiers', {}))
                self.assertEqual(26 if gain else 0, zul['vars'].get('sb_firearms_supply_weeks_var', 0))
                rt.backing()
                self.assertCountEqual([chiefs[i]['id'] for i in expected],
                                      [c['id'] for c in king['sb_court_current_supporters']])
                self.assertIs(prince, prince['vars']['sb_court_claimant_scope'])
                for i, chief in enumerate(chiefs[:count]):
                    self.assertIs(prince, chief['vars']['sb_court_successor_pledge_scope'])
                    self.assertIs(None if i in expected else prince, chief['vars'].get('sb_court_claimant_scope'))

    def test_zulu_war_readiness_tracks_participants_without_stacking(self):
        support = 'sb_blood_river_zulu_limited_support'
        for challenge in (False, True):
            with self.subTest(challenge=challenge):
                rt = OutcomeRuntime()
                zul = rt.country
                zul.update(is_ai=True, is_player=False, rules={'sb_frontier_ai_behavior_dynamic_historical'})
                zul['vars']['sb_prerogative_var'] = 0
                rt.ora.update(is_ai=True)
                rt.ora['vars']['sb_ora_blood_river_force_floor_created_var'] = 1
                rt.rolls = [0]
                # Chiefdom absorption grants its separate award before the support roll.
                rt.effect(DYNASTY['sb_zulu_add_dynastic_stability_10'], zul)
                self.assertTrue(rt.open('019', zul))
                self.assertEqual(50, zul['vars']['sb_prerogative_var'])
                rt.scopes['root'] = rt.play
                if challenge:
                    rt.play['rules'] = {'sb_frontier_player_challenge_enabled'}
                reconcile = NATALIA['sb_reconcile_blood_river_assistance_for_play']
                rt.effect(reconcile, rt.play)
                self.assertEqual([('ZUL', support, '15')], rt.modifier_grants)
                rt.play['player_enemies'] = {'c:ZUL'}
                # The shared membership callback records the join before routing this package.
                rt.play['vars']['sb_ai_history_player_involved_var'] = 1
                rt.effect(reconcile, rt.play)
                self.assertNotIn(support, zul['modifiers'])
                self.assertEqual(challenge, 'sb_blood_river_zulu_relief_mobilization' in zul['modifiers'])
                rt.play['player_enemies'].clear()
                rt.effect(reconcile, rt.play)
                self.assertNotIn(support, zul['modifiers'])
                self.assertNotIn('sb_blood_river_zulu_relief_mobilization', zul['modifiers'])
                self.assertEqual(1, rt.modifier_grants.count(('ZUL', support, '15')))
                self.assertEqual([[30, 70]], rt.choices)
                self.assertEqual(50, zul['vars']['sb_prerogative_var'])
                for _ in range(2):
                    rt.effect(NATALIA['sb_cleanup_blood_river_assistance_for_play'], rt.play)
                self.assertNotIn(support, zul['modifiers'])

    def stranded_play(self, route='guns', accepted=('initiator',)):
        rt = OutcomeRuntime(); z = rt.country; ora = rt.ora
        prefix = 'sb_natal_guns_bargain' if route == 'guns' else 'sb_natal_refusal'
        actor,counterparty = (z,ora) if route == 'guns' else (ora,z)
        receipt = {'id': prefix+'_generation_state', 'vars': {
            prefix+'_generation_actor_scope': actor,
            prefix+'_generation_counterparty_scope': counterparty}}
        rt.containers[receipt['id']] = receipt
        for country in (z,ora):
            # A dead handle retains the variable in the save, but has no object.
            country['vars'].update(sb_natal_story_play_scope=None,sb_natal_war_active_var=1)
            country['vars'][prefix+'_generation_scope'] = receipt
        for side in accepted:rt.globals.add(f'sb_natal_story_{side}_demand_accepted_global_var')
        rt.scopes['root'] = {'id':'unrelated-monthly-country','vars':{}}
        return rt

    def test_deleted_play_recovers_recorded_outcomes_once_from_either_route(self):
        for route in ('guns','refusal'):
            for accepted,event in ((('initiator',),'080'),(('target',),'070'),(('initiator','target'),'081')):
                with self.subTest(route=route,accepted=accepted):
                    rt=self.stranded_play(route,accepted)
                    recipient=rt.ora if event=='070' else rt.country
                    rt.effect(STORY['sb_natal_story_recover_generation'],rt.scopes['root'])
                    self.assertEqual(1,recipient.get('events',[]).count('sb_natal_crisis.'+event))
                    self.assertIs(recipient,rt.containers['sb_natal_terminal_outcome_state']['parent'])
                    self.assertNotIn('sb_court_blood_river_result_var',rt.country['vars'])
                    self.assertNotIn('sb_firearms_supply_weeks_var',rt.country['vars'])
                    for actor in (rt.country,rt.ora):
                        self.assertNotIn('sb_natal_story_play_scope',actor['vars'])
                        self.assertNotIn('sb_natal_war_active_var',actor['vars'])
                    self.assertNotIn('sb_natal_story_war_active_global_var',rt.globals)
                    self.assertEqual({'sb_natal_terminal_outcome_state'},set(rt.containers))
                    rt.effect(STORY['sb_natal_story_recover_generation'],rt.scopes['root'])
                    self.assertEqual(1,recipient['events'].count('sb_natal_crisis.'+event))
                    self.assertEqual({},rt.scopes['root']['vars'])

    def test_recovery_requires_an_ended_play_and_accepted_demands(self):
        for invalid in ('live-zulu','live-boer','missing-play-variable','no-accepted-demand','no-generation','finished'):
            with self.subTest(invalid=invalid):
                rt=self.stranded_play()
                if invalid=='live-zulu':rt.country['vars']['sb_natal_story_play_scope']=rt.play
                if invalid=='live-boer':rt.ora['vars']['sb_natal_story_play_scope']=rt.play
                if invalid=='missing-play-variable':rt.country['vars'].pop('sb_natal_story_play_scope')
                if invalid=='no-accepted-demand':rt.globals.discard('sb_natal_story_initiator_demand_accepted_global_var')
                if invalid=='no-generation':rt.containers.clear()
                if invalid=='finished':rt.globals.add('sb_natal_story_war_resolved_global_var')
                rt.effect(STORY['sb_natal_story_recover_generation'],rt.scopes['root'])
                self.assertNotIn('sb_natal_terminal_outcome_state',rt.containers)
                self.assertNotIn('sb_court_blood_river_result_var',rt.country['vars'])

    def test_deleted_play_recovery_uses_original_participants_after_retag_and_during_other_wars(self):
        rt=self.stranded_play();z=rt.country;ora=rt.ora
        rt.effect(NATALIA['sb_apply_zul_blood_river_dynamic_support'],z)
        self.assertIn('sb_blood_river_zulu_limited_support',z['modifiers'])
        z['id']='NGN';ora['id']='SAF'
        z['is_at_war']=True;ora['is_at_war']=True
        rt.countries={'c:ZUL':{'id':'replacement-ZUL','vars':{}},'c:ORA':{'id':'replacement-ORA','vars':{}}}
        rt.effect(STORY['sb_natal_story_recover_generation'],rt.scopes['root'])
        self.assertNotIn('sb_blood_river_zulu_limited_support',z['modifiers'])
        self.assertIn('sb_natal_crisis.080',z['events'])
        self.assertTrue(rt.open('080',z))
        self.assertTrue(rt.answer('080',z))
        self.assertFalse(rt.answer('080',z))
        self.assertIn('sb_court_blood_river_victory',z['ruler']['modifiers'])
        self.assertAlmostEqual(26,z['vars']['sb_firearms_supply_weeks_var'])
        for replacement in rt.countries.values():self.assertEqual({},replacement['vars'])

    def test_accepted_demand_preserves_the_sovereign_before_delayed_recovery(self):
        rt=self.stranded_play();z=rt.country;king,prince=z['members'][:2]
        # Record the actual enforcement while its play still exists.
        rt.globals.discard('sb_natal_story_initiator_demand_accepted_global_var')
        for actor in (z,rt.ora):actor['vars']['sb_natal_story_play_scope']=rt.play
        rt.scopes.update(root=z,diplomatic_play=rt.play,target_country=rt.ora)
        rt.effect(STORY['sb_natal_story_record_objective'],z)
        self.assertIs(king,z['vars']['sb_court_blood_river_ruler_scope'])
        z['ruler']=prince
        for actor in (z,rt.ora):actor['vars']['sb_natal_story_play_scope']=None
        rt.scopes['root']={'id':'foreign-watchdog','vars':{}}
        rt.effect(STORY['sb_natal_story_recover_generation'],rt.scopes['root'])
        self.assertTrue(rt.open('080',z))
        self.assertNotIn('sb_court_blood_river_victory',king.get('modifiers',{}))
        self.assertTrue(rt.answer('080',z))
        self.assertIn('sb_court_blood_river_victory',king['modifiers'])
        self.assertNotIn('sb_court_blood_river_victory',prince.get('modifiers',{}))

    def live_war(self, route='guns'):
        rt = self.stranded_play(route, accepted=())
        rt.play['is_war'] = True
        for actor in (rt.country, rt.ora):
            actor['vars']['sb_natal_story_play_scope'] = rt.play
        return rt

    def record_goal(self, rt, holder, opponent, goal=None):
        if goal is None:
            goal = 'sb_natal_defend' if holder is rt.country else 'sb_natal_control'
        source = (ROOT / 'common/war_goal_types/sb_story_war_goals.txt').read_text(encoding='utf-8-sig')
        rt.scopes.update(root=holder, diplomatic_play=rt.play, target_country=opponent)
        rt.effect(fields(statements(find_object(source, goal)))['on_enforced'], holder)

    def timer_notice(self, rt, holder, opponent, play):
        source = (ROOT / 'common/on_actions/sb_diplomatic_play_on_action_handlers.txt').read_text(encoding='utf-8-sig')
        adapter = fields(statements(find_object(source, 'sb_on_spes_bona_wargoal_enforced_by_timer')))['effect']
        rt.scopes.update(root=holder, actor=holder, target=opponent, diplomatic_play=play)
        # The other two handlers govern separate frontier wars.
        adapter.remove(('scope:actor', '?=', [('sb_klip_river_handle_wargoal_enforced', '=', 'yes')]))
        adapter.remove(('sb_bechuanaland_track_crisis_wargoal_enforcement', '=', 'yes'))
        rt.effect(adapter, holder)

    def deliver_timed_peace(self, rt, holder):
        event = fields(statements(find_object(EVENT_TEXT, 'sb_natal_crisis.097')))
        rt.scopes = dict(rt.peace_event_scopes[holder['id']], root=holder)
        rt.scopes.pop('diplomatic_play', None)  # Only the explicitly saved play is needed next day.
        if rt.condition(event['trigger'], holder):
            rt.effect(event['immediate'], holder)

    def test_either_blood_river_timer_requests_real_peace_then_waits_for_war_end(self):
        for side, number in (('initiator', '080'), ('target', '070')):
            for route in ('guns', 'refusal'):
                for notice_first in (True, False):
                    with self.subTest(side=side, route=route, notice_first=notice_first):
                        rt = self.live_war(route)
                        winner = rt.play[side]
                        opponent = rt.ora if winner is rt.country else rt.country
                        if notice_first:
                            self.timer_notice(rt, winner, opponent, rt.play)
                        self.record_goal(rt, winner, opponent)
                        if not notice_first:
                            self.timer_notice(rt, winner, opponent, rt.play)
                        self.timer_notice(rt, winner, opponent, rt.play)
                        self.assertEqual(['sb_natal_crisis.097'], winner.get('events', []))
                        self.assertEqual([], rt.peace_requests)
                        self.deliver_timed_peace(rt, winner)
                        self.assertEqual([(rt.play, winner)], rt.peace_requests)
                        self.assertNotIn('sb_natal_terminal_outcome_state', rt.containers)
                        rt.resolve()
                        self.deliver_timed_peace(rt, winner)
                        rt.resolve()
                        self.assertEqual(1, len(rt.peace_requests))
                        self.assertEqual(1, winner['events'].count('sb_natal_crisis.' + number))

    def test_first_timer_survives_opposing_final_enforcement(self):
        for side in ('initiator', 'target'):
            rt = self.live_war()
            winner = rt.play[side]
            other = rt.ora if winner is rt.country else rt.country
            self.record_goal(rt, winner, other)
            self.timer_notice(rt, winner, other, rt.play)
            self.record_goal(rt, other, winner)
            self.timer_notice(rt, other, winner, rt.play)
            self.assertNotIn('sb_natal_crisis.097', other.get('events', []))
            self.deliver_timed_peace(rt, winner)
            self.assertEqual([(rt.play, winner)], rt.peace_requests)
            rt.resolve()
            self.assertIn('sb_natal_crisis.' + ('080' if side == 'initiator' else '070'), winner['events'])
            self.assertNotIn('sb_natal_crisis.082', rt.country.get('events', []))

    def test_enforced_goal_belongs_to_the_original_actors_after_a_retag(self):
        rt = self.live_war()
        rt.ora['id'] = 'SAF'
        rt.countries['c:ORA'] = {'id': 'replacement-ORA', 'vars': {}}
        self.record_goal(rt, rt.ora, rt.country)
        self.timer_notice(rt, rt.ora, rt.country, rt.play)
        self.deliver_timed_peace(rt, rt.ora)
        self.assertEqual([(rt.play, rt.ora)], rt.peace_requests)
        self.assertEqual({}, rt.countries['c:ORA']['vars'])

    def test_timer_requires_exact_play_opposed_leaders_and_an_enforced_natal_goal(self):
        for invalid in ('another war', 'wrong play type', 'third party', 'same side', 'pre-war', 'broken link', 'no receipt', 'stale event'):
            with self.subTest(invalid=invalid):
                rt = self.live_war()
                play = rt.play
                holder, opponent = rt.ora, rt.country
                if invalid == 'another war': play = dict(rt.play, id='other play')
                if invalid == 'wrong play type': play['type'] = 'dp_annex_war'
                if invalid == 'third party': holder = {'id':'TRN', 'vars':{}}
                if invalid == 'same side': opponent = holder
                if invalid == 'pre-war': play['is_war'] = False
                if invalid == 'broken link': opponent['vars']['sb_natal_story_play_scope'] = None
                self.timer_notice(rt, holder, opponent, play)
                if invalid in ('no receipt', 'stale event'):
                    self.assertIn('sb_natal_crisis.097', holder['events'])
                    if invalid == 'no receipt':
                        self.record_goal(rt, holder, opponent, 'sb_story_humiliation')
                    else:
                        self.record_goal(rt, holder, opponent)
                        holder['vars']['sb_natal_story_play_scope'] = dict(rt.play, id='later play')
                    self.deliver_timed_peace(rt, holder)
                else:
                    self.assertNotIn('sb_natal_crisis.097', holder.get('events', []))
                self.assertEqual([], rt.peace_requests)

    def test_monthly_recovers_one_already_enforced_goal_in_a_live_save(self):
        source = (ROOT / 'common/on_actions/sb_regional_on_action_handlers.txt').read_text(encoding='utf-8-sig')
        monthly = fields(statements(find_object(source, 'sb_on_natal_story_orphan_monthly')))
        for accepted in ((), ('target',), ('initiator',), ('initiator','target')):
            rt = self.live_war()
            for side in accepted:
                rt.globals.add(f'sb_natal_story_{side}_demand_accepted_global_var')
            rt.scopes['root'] = rt.country
            if rt.condition(monthly['trigger'], rt.country):
                rt.effect(monthly['effect'], rt.country)
            expected = [(rt.play, rt.play[accepted[0]])] if len(accepted) == 1 else []
            self.assertEqual(expected, rt.peace_requests, accepted)
            self.assertNotIn('sb_natal_terminal_outcome_state', rt.containers)

    def test_unrelated_timer_cannot_supply_a_natal_victory(self):
        for changed in ('play', 'holder', 'target'):
            rt = self.stranded_play(accepted=())
            z = rt.country
            for actor in (z, rt.ora): actor['vars']['sb_natal_story_play_scope'] = rt.play
            rt.scopes.update(root=z, diplomatic_play=rt.play, target_country=rt.ora, enforced_by_timer=True)
            if changed == 'play': rt.scopes['diplomatic_play'] = {**rt.play, 'id': 'unrelated'}
            elif changed == 'holder': rt.scopes['root'] = {'id': 'GBR', 'vars': {}}
            else: rt.scopes['target_country'] = {'id': 'SWZ', 'vars': {}}
            rt.effect(STORY['sb_natal_story_record_objective'], rt.scopes['root'])
            self.assertNotIn('sb_natal_story_initiator_demand_accepted_global_var', rt.globals)
            self.assertNotIn('sb_natal_story_target_demand_accepted_global_var', rt.globals)

    def test_monthly_hook_recovers_the_stranded_play_without_a_second_queue(self):
        rt=self.stranded_play();z=rt.country
        handler=fields(statements(find_object(
            (ROOT/'common/on_actions/sb_regional_on_action_handlers.txt').read_text(encoding='utf-8-sig'),
            'sb_on_natal_story_orphan_monthly')))
        self.assertTrue(rt.condition(handler['trigger'],z))
        rt.effect(handler['effect'],z)
        self.assertEqual(1,z['events'].count('sb_natal_crisis.080'))
        for actor in (z,rt.ora):self.assertFalse(rt.condition(handler['trigger'],actor))

    def test_backdown_and_enforced_defeat_wait_for_the_zulu_event(self):
        for backdown in (True, False):
            with self.subTest(backdown=backdown):
                rt = OutcomeRuntime(); z = rt.country; king = z['ruler']
                rt.resolve(backdown=z if backdown else None, accepted=('target',))
                self.assertNotIn('sb_court_blood_river_result_var', z['vars'])
                self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])
                self.assertEqual(15, z['vars']['sb_prerogative_var'])
                self.assertTrue(rt.open('070', rt.ora))
                self.assertTrue(rt.answer('070', rt.ora))
                self.assertFalse(rt.answer('070', rt.ora))
                self.assertEqual(['sb_found_natalia_after_blood_river'], rt.ora['settlements'])
                self.assertNotIn('sb_court_blood_river_result_var', z['vars'])
                self.assertFalse(rt.condition(TRIGGERS['sb_zulu_swazi_question_is_due'], z))
                self.assertTrue(rt.open('082', z))
                self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])
                self.assertNotIn('sb_court_blood_river_defeat', king.get('modifiers', {}))
                self.assertNotIn('sb_zulu_blood_river_defeat_var', z['vars'])
                self.assertEqual(15, z['vars']['sb_prerogative_var'])
                self.assertEqual(1, len(z['sb_court_blood_river_changes']))
                self.assertFalse(rt.open('082', z))
                self.assertTrue(rt.answer('082', z))
                self.assertIn('sb_court_blood_river_defeat', king['modifiers'])
                self.assertIn('sb_zulu_blood_river_defeat_var', z['vars'])
                self.assertEqual(-10, z['vars']['sb_prerogative_var'])
                self.assertAlmostEqual(26, z['vars']['sb_firearms_supply_weeks_var'])
                self.assertEqual(6, z['vars']['sb_firearms_progress_months_var'])
                self.assertEqual([True], z['swazi_checks'])
                self.assertFalse(rt.answer('082', z))
                self.assertEqual({}, rt.containers)
                for actor in (z, rt.ora): self.assertNotIn('sb_natal_terminal_outcome_scope', actor['vars'])
                self.assertEqual({}, rt.play['vars'])
                self.assertNotIn('sb_firearms_supply_weeks_var', rt.ora['vars'])

    def test_victory_waits_for_event_and_preserves_the_result_sovereign(self):
        for backdown in (True, False):
            rt = OutcomeRuntime(); z = rt.country; king, prince = z['members'][:2]
            rt.resolve(backdown=rt.ora if backdown else None, accepted=('initiator',))
            self.assertNotIn('sb_court_blood_river_result_var', z['vars'])
            self.assertIs(king, z['vars']['sb_court_blood_river_ruler_scope'])
            z['ruler'] = prince
            self.assertTrue(rt.open('080', z))
            self.assertNotIn('sb_court_blood_river_victory', king.get('modifiers', {}))
            self.assertNotIn('sb_court_blood_river_victory', prince.get('modifiers', {}))
            self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])
            self.assertTrue(rt.answer('080', z))
            self.assertIn('sb_court_blood_river_victory', king['modifiers'])
            self.assertNotIn('sb_court_blood_river_victory', prince.get('modifiers', {}))
            self.assertFalse(rt.answer('080', z))
            self.assertAlmostEqual(26, z['vars']['sb_firearms_supply_weeks_var'])

    def test_white_peace_and_mutual_settlement_learn_firearms_without_political_rewards(self):
        for accepted in ((), ('initiator', 'target')):
            rt = OutcomeRuntime(); z = rt.country
            rt.resolve(accepted)
            self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])
            self.assertTrue(rt.open('081', z))
            self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])
            self.assertFalse(rt.open('081', z))
            self.assertTrue(rt.answer('081', z))
            self.assertFalse(rt.answer('081', z))
            rt.effect(DYNASTY['sb_zulu_apply_blood_river_neutral'], z)
            self.assertAlmostEqual(26, z['vars']['sb_firearms_supply_weeks_var'])
            self.assertIn('sb_court_blood_river_result_var', z['vars'])
            self.assertNotIn('sb_zulu_blood_river_victory_var', z['vars'])
            self.assertNotIn('sb_court_blood_river_changes', z)
            self.assertNotIn('sb_court_blood_river_victory', z['ruler'].get('modifiers', {}))
            self.assertNotIn('sb_court_blood_river_defeat', z['ruler'].get('modifiers', {}))
            self.assertEqual(15, z['vars']['sb_prerogative_var'])
            self.assertNotIn('sb_firearms_supply_weeks_var', rt.ora['vars'])

    def test_neutral_firearms_progress_caps_and_requires_an_active_programme(self):
        for active, modernized in ((True, False), (False, False), (True, True)):
            with self.subTest(active=active, modernized=modernized):
                rt = OutcomeRuntime(); z = rt.country
                z['vars']['sb_firearms_supply_weeks_var'] = 259
                rt.resolve()
                self.assertTrue(rt.open('081', z))
                self.assertEqual(259, z['vars']['sb_firearms_supply_weeks_var'])
                # Eligibility is evaluated when the option executes, not frozen on opening.
                if not active: z['journals'].clear()
                if modernized: z['vars']['sb_firearms_modernized_var'] = 1
                self.assertTrue(rt.answer('081', z))
                self.assertEqual(260 if active and not modernized else 259,
                                 z['vars']['sb_firearms_supply_weeks_var'])

    def test_swazi_defeat_applies_thirty_once(self):
        rt = OutcomeRuntime(); z = rt.country
        succession = definitions('common/scripted_effects/sb_zulu_dynasty_succession_effects.txt')
        rt.effect(succession['sb_zulu_apply_swazi_campaign_defeat'], z)
        self.assertEqual(-15, z['vars']['sb_prerogative_var'])
        rt.effect(succession['sb_zulu_apply_swazi_campaign_defeat'], z)
        self.assertEqual(-15, z['vars']['sb_prerogative_var'])

    def test_retry_and_duplicate_callbacks_do_not_grant_or_repeat_a_settlement(self):
        rt = OutcomeRuntime(); z = rt.country
        z['vars']['sb_natal_guns_bargain_war_var'] = 1
        rt.resolve(('target',)); rt.resolve(('target',))
        self.assertEqual(1, rt.ora['events'].count('sb_natal_crisis.070'))
        rt.open('070', rt.ora); rt.answer('070', rt.ora)
        self.assertEqual(['sb_found_natalia_after_guns_bargain_rejection'], rt.ora['settlements'])
        # An undelivered popup can be retried by the other country's watchdog.
        z['vars'].pop('sb_natal_terminal_outcome_delivery_queued_var')
        rt.scopes['root'] = rt.ora
        rt.effect(STORY['sb_natal_story_recover_terminal_outcome'], rt.ora)
        self.assertEqual(2, z['events'].count('sb_natal_crisis.082'))
        self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])
        rt.open('082', z)
        self.assertEqual(15, z['vars']['sb_prerogative_var'])
        self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])
        self.assertTrue(rt.answer('082', z))
        self.assertFalse(rt.answer('082', z))
        self.assertAlmostEqual(26, z['vars']['sb_firearms_supply_weeks_var'])
        self.assertEqual(-10, z['vars']['sb_prerogative_var'])

    def assert_natalia_truce(self, rt, counterparty):
        self.assertEqual(1, len(rt.truces))
        source, target, months = rt.truces[0]
        self.assertIs(rt.nal, source)
        self.assertIs(counterparty, target)
        self.assertEqual('120', months)

    def test_070_truce_and_cleanup_follow_only_the_living_saved_counterparty(self):
        for guns in (False, True):
            marker = 'sb_natal_guns_bargain_war_var' if guns else 'sb_natal_war_active_var'
            for case in ('retagged', 'dead', 'dead and replaced', 'lost reference'):
                with self.subTest(guns=guns, case=case):
                    rt = NataliaRuntime()
                    original = rt.country
                    original['vars'][marker] = 1
                    rt.resolve(('target',))
                    rt.scopes = {'root': rt.ora}
                    self.assertTrue(rt.open('070', rt.ora))
                    # Preserve a stale marker after war-end cleanup to exercise the option itself.
                    original['vars'][marker] = 1
                    original['alive'] = case == 'retagged'
                    if case == 'retagged':
                        original['id'] = 'NGN'
                        rt.countries['c:NGN'] = original
                    if case != 'dead':
                        rt.countries['c:ZUL'] = dict(id='ZUL', alive=True, vars={marker: 1})
                    if case == 'lost reference':
                        del rt.contexts['070']['sb_natal_terminal_counterparty_scope']
                    self.assertTrue(rt.answer('070', rt.ora))
                    self.assertIn('sb_natal_path_resolved_var', rt.ora['vars'])
                    self.assertIn(marker, rt.countries['c:ZUL']['vars'])
                    if case == 'retagged':
                        self.assert_natalia_truce(rt, original)
                        self.assertNotIn(marker, original['vars'])
                    else:
                        self.assertEqual([], rt.truces)
                        self.assertIn(marker, original['vars'])

    def test_highveld_nonterminal_callers_keep_zul_as_natalias_counterparty(self):
        source_text = (ROOT/'events/iberia_events/struggle_for_the_highveld_events.txt').read_text(encoding='utf-8-sig')
        for suffix, actor, existing in (('4.c', 'oranje', False), ('4.c', 'oranje', True),
                                        ('5.a', 'natalia_progenitor', False)):
            rt = NataliaRuntime()
            rt.scopes = {'root': rt.country, actor: rt.ora}
            rt.country['vars']['sb_natal_war_active_var'] = 1
            if existing:
                rt.nal['truce'] = rt.country
            event = statements(find_object(source_text, 'struggle_for_the_highveld.' + suffix[0]))
            option, = [v for k, _, v in event if k == 'option' and fields(v)['name'].endswith('.' + suffix)]
            rt.effect([n for n in option if n[0] == 'scope:' + actor], rt.country)
            self.assertIn('sb_natal_path_resolved_var', rt.ora['vars'])
            self.assertEqual(suffix == '4.c', 'sb_natal_war_active_var' in rt.country['vars'])
            if existing:
                self.assertEqual([], rt.truces)
            else:
                self.assert_natalia_truce(rt, rt.country)

    def test_dead_recipient_is_cleared_without_defeat_rewards(self):
        rt = OutcomeRuntime(); z = rt.country
        rt.resolve(('target',)); z['alive'] = False
        rt.open('070', rt.ora); rt.answer('070', rt.ora)
        self.assertEqual({}, rt.containers)
        self.assertNotIn('sb_court_blood_river_result_var', z['vars'])
        self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])

    def test_dead_sovereign_and_completed_firearms_do_not_reward_replacements(self):
        rt = OutcomeRuntime(); z = rt.country; king, prince = z['members'][:2]
        rt.resolve(('initiator',))
        king['alive'] = False
        z['ruler'] = prince
        z['journals'].clear()
        z['vars']['sb_firearms_modernized_var'] = 1
        rt.open('080', z)
        self.assertNotIn('sb_court_blood_river_victory', prince.get('modifiers', {}))
        self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])
        self.assertEqual([], z['sb_court_blood_river_changes'])
        self.assertTrue(rt.answer('080', z))
        self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])

    def test_expired_outcome_options_cannot_grant_firearms(self):
        for number, accepted in (('080', ('initiator',)), ('081', ()), ('082', ('target',))):
            with self.subTest(event=number):
                rt = OutcomeRuntime(); z = rt.country
                rt.resolve(accepted)
                if number == '082':
                    rt.open('070', rt.ora); rt.answer('070', rt.ora)
                self.assertTrue(rt.open(number, z))
                z['vars'].pop('sb_natal_terminal_outcome_popup_receipt_var')
                self.assertFalse(rt.answer(number, z))
                self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])
                self.assertNotIn('sb_court_blood_river_result_var', z['vars'])
                self.assertEqual(15, z['vars']['sb_prerogative_var'])
                self.assertNotIn('sb_court_blood_river_defeat', z['ruler'].get('modifiers', {}))
                self.assertNotIn('sb_court_blood_river_victory', z['ruler'].get('modifiers', {}))

    def test_firearms_tooltip_preview_without_an_initial_counter(self):
        rt = OutcomeRuntime(); z = rt.country
        rt.preview = True
        rt.effect(DYNASTY['sb_boost_firearms_progress_minor'], z)
        self.assertNotIn('sb_firearms_supply_weeks_var', z['vars'])
        self.assertNotIn('sb_firearms_progress_months_var', z['vars'])

    def test_open_popup_reserves_houses_but_only_click_changes_them(self):
        for number, accepted, count in (('080', ('initiator',), 2), ('082', ('target',), 1)):
            with self.subTest(event=number):
                rt = OutcomeRuntime(); z = rt.country
                rt.resolve(accepted)
                if number == '082': rt.open('070', rt.ora); rt.answer('070', rt.ora)
                self.assertTrue(rt.open(number, z))
                planned = list(z['sb_court_blood_river_changes'])
                self.assertEqual(count, len(planned))
                self.assertEqual(count, len({c['id'] for c in planned}))
                self.assertTrue(all(c['vars']['sb_court_endorsement_var'] == 0 for c in planned))
                # A stale house is skipped, without substituting a different unpreviewed house.
                planned[0]['alive'] = False
                self.assertTrue(rt.answer(number, z))
                self.assertEqual(0, planned[0]['vars']['sb_court_endorsement_var'])
                for actor in z['members'][2:]:
                    if not any(actor is target for target in planned):
                        self.assertEqual(0, actor['vars']['sb_court_endorsement_var'])

    def test_patron_death_during_popup_does_not_redirect_the_coalition(self):
        rt = OutcomeRuntime(); z = rt.country
        rt.resolve(('target',)); rt.open('070', rt.ora); rt.answer('070', rt.ora)
        rt.open('082', z)
        z['vars']['sb_court_blood_river_patron_scope']['alive'] = False
        self.assertTrue(rt.answer('082', z))
        self.assertEqual(-10, z['vars']['sb_prerogative_var'])
        self.assertTrue(all(c['vars']['sb_court_endorsement_var'] == 0 for c in z['members'][2:]))


if __name__ == '__main__': unittest.main()
