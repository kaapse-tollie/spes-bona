"""Execute event draws, exact-play goal eligibility and repeated mobilisation."""
from collections import Counter
from pathlib import Path
import unittest

from tests.test_zulu_court_event_package import setup, fields, EventRuntime
from tests.test_zulu_court_politics import EFFECTS, definitions, with_parameters
from tests.test_zulu_institutions_laws import GAME, statements
from tools.check_override_inventory import find_object

ROOT = Path(__file__).resolve().parents[1]
SWAZI = definitions('common/scripted_triggers/sb_swazi_triggers.txt')
NATAL_WAR = definitions('common/scripted_triggers/sb_natal_interwar_triggers.txt')['sb_natal_story_is_bound_war']
FORCES = definitions('common/scripted_effects/sb_frontier_force_effects.txt')
RULES = definitions('common/scripted_triggers/sb_game_rule_triggers.txt')
NATALIA = {'sb_ensure_ora_ai_natal_front_commitment': statements(find_object(
    (ROOT / 'common/scripted_effects/sb_natalia_effects.txt').read_text(encoding='utf-8-sig'),
    'sb_ensure_ora_ai_natal_front_commitment'))}


def pick(rt, alternate=False):
    destination = 'sb_court_episode_other_candidate_scope' if alternate else 'sb_court_episode_candidate_scope'
    rt.effect(statements('effect = { sb_court_pick_episode_prince = { DESTINATION = '
                         + destination + ' EXCLUDE_FIRST = ' + ('yes' if alternate else 'no') + ' } }'), rt.country)
    return rt.country['vars'].get(destination)


class PopularityDraws(unittest.TestCase):
    def test_integer_weight_draw_uses_relative_popularity_without_list_order_bias(self):
        for first_q, second_q, expected in ((0, 100, 1/3), (-50, 50, 1/4), (25, 0, 5/9), (0, 0, 1/2)):
            for reverse in (False, True):
                with self.subTest(popularity=(first_q, second_q), reverse=reverse):
                    rt, king, p, r, chiefs = setup()
                    p['popularity'], r['popularity'] = first_q, second_q
                    if reverse:
                        rt.country['members'].reverse()
                    picked = 0
                    # Integrate the last reservoir draw across evenly spaced quantiles.
                    for i in range(360):
                        rt.rolls = [0, (i + .5) / 360]
                        picked += pick(rt) is p
                    self.assertAlmostEqual(expected, picked / 360, delta=1/360)
                    self.assertNotIn('sb_court_episode_draw_weight_var', rt.country['vars'])
                    self.assertEqual({}, rt.scopes['root']['vars'])  # Foreign event ROOT.

    def test_zero_weights_fallback_exclusion_and_missing_candidate(self):
        rt, king, p, r, chiefs = setup()
        p['popularity'], r['popularity'] = -100, 0
        for _ in range(20):
            self.assertIs(r, pick(rt))
            self.assertIs(p, pick(rt, alternate=True))
            self.assertIs(r, rt.country['vars']['sb_court_episode_candidate_scope'])
        r['popularity'] = -100
        seen = Counter(pick(rt)['id'] for _ in range(100))
        self.assertEqual({p['id'], r['id']}, set(seen))
        p['alive'] = False
        r['age'] = 15
        self.assertIsNone(pick(rt))
        self.assertIsNone(pick(rt, alternate=True))

    def test_both_episode_destinations_are_weighted_and_preview_does_not_reroll(self):
        for card in (210, 214):
            rt, king, p, r, chiefs = setup()
            chiefs[0]['vars']['sb_court_endorsement_var'] = 1
            p['popularity'], r['popularity'] = -100, 100
            rt.country['vars'].update(sb_court_deck_card_var=card, sb_court_episode_card_var=card,
                                      sb_court_episode_open_var=1, sb_court_episode_ruler_scope=king)
            rt.effect(EFFECTS['sb_court_deck_deliver'], rt.country)
            self.assertIs(r, rt.country['vars']['sb_court_episode_candidate_scope'])
            if card == 210:
                self.assertIs(p, rt.country['vars']['sb_court_episode_other_candidate_scope'])
            rt.fire(card)
            p['popularity'], r['popularity'] = 100, -100
            if card == 214:
                loser = rt.country['vars']['sb_court_episode_other_scope']
                self.assertTrue(rt.answer(card, 'a'))
                self.assertIs(r, loser['vars']['sb_court_claimant_scope'])
            else:
                self.assertIs(r, rt.scopes['sb_court_episode_candidate'])

    def test_existing_patron_and_incumbent_episodes_do_not_choose_another_prince(self):
        rt, king, p, r, chiefs = setup()
        chiefs[0]['vars']['sb_court_endorsement_var'] = 1
        chiefs[1]['vars'].update(sb_court_endorsement_var=-1, sb_court_claimant_scope=p)
        p['popularity'], r['popularity'] = -100, 100
        for card, expected in ((212, king), (213, p)):
            rt.country['vars']['sb_court_deck_card_var'] = card
            rt.effect(EFFECTS['sb_court_deck_deliver'], rt.country)
            self.assertIs(expected, rt.country['vars']['sb_court_episode_candidate_scope'])


class FrontierRuntime(EventRuntime):
    collections = {
        'any_scope_play_involved': 'involved', 'any_scope_initiator_ally': 'initiator_allies',
        'any_scope_target_ally': 'target_allies', 'any_war_participant': 'participants',
        'any_scope_war': 'wars', 'any_diplomatic_play': 'plays',
    }

    def ref(self, key, scope, prev=None):
        if key in ('root', 'ROOT'):
            return self.scopes['root']
        if key == 'c:' + self.country['id']:
            return self.country
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        results = []
        for key, op, value in nodes:
            if key in RULES:
                body = with_parameters(RULES[key], value) if isinstance(value, list) else RULES[key]
                results.append(self.condition(body, scope, prev) == (value != 'no'))
            elif key == 'save_temporary_scope_as':
                self.scopes[value] = scope
            elif key == 'has_game_rule':
                results.append(value in self.country.get('rules', set()))
            elif key in self.collections:
                results.append(any(self.condition(value, actor, scope)
                                   for actor in scope.get(self.collections[key], [])))
            elif key == 'is_war_participant':
                results.append(any(actor is self.ref(value, scope, prev) for actor in scope['participants']))
            elif key in ('is_diplomatic_play_enemy_of', 'has_war_with'):
                results.append(scope.get('enemy') is self.ref(value, scope, prev))
            elif key == 'is_building_type':
                results.append(scope['type'] == value)
            elif key in ('is_army', 'is_mobilized', 'is_at_war', 'is_busy', 'is_war',
                         'is_diplomatic_play_committed_participant'):
                results.append(scope.get(key, False) == (value == 'yes'))
            elif key in ('any_combat_unit', 'any_scope_general'):
                group = 'units' if key == 'any_combat_unit' else 'generals'
                results.append(any(self.condition(value, item, scope) for item in scope[group]))
            elif key == 'sb_natal_story_is_bound_war':
                results.append(self.condition(NATAL_WAR, scope, prev) == (value == 'yes'))
            elif key in ('initiator_is', 'target_is'):
                results.append(scope[key.removesuffix('_is')] is self.ref(value, scope, prev))
            elif key == 'is_diplomatic_play_type':
                results.append(scope['type'] == value)
            else:
                results.append(super().condition([(key, op, value)], scope, prev))
        return all(results)

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, op, value = node
            if key in FORCES:
                self.effect(FORCES[key], scope, prev)
            elif key == 'save_temporary_scope_as':
                self.scopes[value] = scope
            elif key == 'create_military_formation':
                units = [{'manpower': 1} for k, _, v in value if k == 'combat_unit'
                         for _ in range(int(fields(v)['count']))]
                scope['formations'].append(dict(is_army=fields(value)['type'] == 'army',
                                                is_mobilized=False, calls=0, units=units, generals=[]))
            elif key == 'every_military_formation':
                for formation in scope['formations']:
                    if self.condition(fields(value)['limit'], formation, scope):
                        self.effect([n for n in value if n[0] != 'limit'], formation, scope)
            elif key == 'fully_mobilize_army':
                if not scope['is_army'] or scope['is_mobilized']:
                    raise AssertionError('formation cannot be mobilised')
                scope['calls'] += 1
                scope['is_mobilized'] = True
            else:
                super().effect([node], scope, prev)


def frontier():
    rt = FrontierRuntime([])
    swz = {'id': 'SWZ', 'vars': {}}
    zul = {'id': 'ZUL', 'vars': {'sb_zulu_swazi_war_active_var': 1}}
    play = {'type': 'dp_conquer_state', 'initiator': zul, 'target': swz}
    swazi_state, zulu_state = {'id': 'SWZ state'}, {'id': 'ZUL state'}
    zul['vars'].update(sb_zulu_swazi_play_scope=play, sb_zulu_swazi_target_state_scope=swazi_state)
    rt.scopes.update(root=swz, diplomatic_play=play, target_country=zul, target_state=zulu_state)
    return rt, swz, zul, play, swazi_state


class SwaziGoalSelection(unittest.TestCase):
    def allowed(self, rt, holder):
        return rt.condition(SWAZI['sb_swazi_conquest_target_allowed'], holder)

    def test_blocks_added_conquest_but_preserves_native_territorial_recovery(self):
        for launch in (False, True):
            rt, swz, zul, play, swazi_state = frontier()
            if launch:
                zul['vars'].pop('sb_zulu_swazi_play_scope')
                zul['vars']['sb_zulu_swazi_launch_lease_var'] = 1
            self.assertFalse(self.allowed(rt, swz))
            rt.scopes['target_state'] = swazi_state
            self.assertTrue(self.allowed(rt, swz))

    def test_unrelated_plays_holders_targets_and_missing_scopes_remain_allowed(self):
        for case in ('other_play', 'other_holder', 'other_target', 'no_play', 'no_target', 'finished', 'no_markers'):
            with self.subTest(case=case):
                rt, swz, zul, play, state = frontier()
                holder = swz
                if case == 'other_play': rt.scopes['diplomatic_play'] = dict(play)
                elif case == 'other_holder': holder = {'id': 'GBR', 'vars': {}}
                elif case == 'other_target': rt.scopes['target_country'] = {'id': 'ORA', 'vars': {}}
                elif case == 'no_play': rt.scopes.pop('diplomatic_play')
                elif case == 'no_target': rt.scopes.pop('target_country')
                elif case == 'finished': zul['vars'].pop('sb_zulu_swazi_war_active_var')
                else: zul['vars'].clear()
                self.assertTrue(self.allowed(rt, holder))
        rt, swz, zul, play, state = frontier()
        rt.scopes.update(root=zul, target_country=swz, target_state=state)
        self.assertTrue(self.allowed(rt, zul))  # Zulu's primary conquest.

    def test_launch_lease_does_not_match_a_different_play(self):
        for field, value in (('type', 'dp_humiliation'), ('initiator', {'id': 'ORA'}), ('target', {'id': 'NAL'})):
            rt, swz, zul, play, state = frontier()
            zul['vars'].pop('sb_zulu_swazi_play_scope')
            zul['vars']['sb_zulu_swazi_launch_lease_var'] = 1
            play[field] = value
            self.assertTrue(self.allowed(rt, swz))

    def test_override_preserves_native_definition_apart_from_scoped_guards(self):
        self.assertIsNotNone(GAME)
        self.assertFalse((ROOT.parent / 'Community Mod Framework/common/war_goal_types/03_conquer_state.txt').exists())
        source = (GAME / 'common/war_goal_types/03_conquer_state.txt').read_text(encoding='utf-8-sig')
        override = find_object((ROOT / 'common/war_goal_types/zz_sb_swazi_conquest_override.txt').read_text(encoding='utf-8-sig'), 'conquer_state', directive='REPLACE')
        self.assertEqual(2, override.count('sb_swazi_conquest_target_allowed = yes'))
        stripped = override.replace('REPLACE:conquer_state', 'conquer_state', 1).replace('\n\t\tsb_swazi_conquest_target_allowed = yes', '')
        self.assertEqual(find_object(source, 'conquer_state'), stripped)


class MobilisationAndWarnings(unittest.TestCase):
    def test_monthly_retry_mobilises_only_available_armies_in_the_bound_war(self):
        rt = FrontierRuntime([])
        country = rt.country
        country.update(id='ORA', alive=True, is_ai=True, is_player=False, is_at_war=True,
                       is_diplomatic_play_committed_participant=True)
        zul = dict(id='ZUL', vars={}, enemy=country, is_diplomatic_play_committed_participant=True)
        play = dict(type='dp_sb_natal_crisis', initiator=zul, target=country, is_war=True, vars={},
                    involved=[zul, country], war=dict(participants=[zul, country]))
        rt.global_vars['sb_natal_story_war_active_global_var'] = 1
        zul['vars']['sb_natal_story_play_scope'] = play
        country['vars'].update(sb_natal_war_active_var=1, sb_natal_story_play_scope=play)
        army = dict(is_army=True, is_mobilized=False, calls=0, units=[{'manpower': 1000}], generals=[])
        busy = {'is_busy': True}
        country['formations'] = [dict(army, is_mobilized=True), army, dict(army, is_army=False),
                                 dict(army, units=[], generals=[{}]), dict(army, generals=[busy]),
                                 dict(army, generals=[busy, {}]), dict(army, units=[{'manpower': 0}])]
        commit = NATALIA['sb_ensure_ora_ai_natal_front_commitment']
        rt.scopes['root'] = play
        rt.effect(commit, country)
        # Even if the new commando already exposes battalions, leave it out of its creation pass.
        self.assertEqual(2, len(country['formations'][-1]['units']))
        self.assertEqual([0, 1, 0, 0, 0, 1, 0, 0], [f['calls'] for f in country['formations']])
        rt.scopes['root'] = country
        country['formations'][-2]['units'][0]['manpower'] = 1
        for _ in range(2):
            rt.effect(commit, country)
        self.assertEqual([0, 1, 0, 0, 0, 1, 1, 1], [f['calls'] for f in country['formations']])
        army['is_mobilized'] = False
        for field, value in (('id', 'NAL'), ('is_ai', False), ('is_at_war', False)):
            old = country[field]
            country[field] = value
            rt.effect(commit, country)
            self.assertFalse(army['is_mobilized'])
            country[field] = old
        play['is_war'] = False  # ORA is at war elsewhere.
        rt.effect(commit, country)
        self.assertFalse(army['is_mobilized'])
        play['is_war'] = True
        zul['is_player'] = True  # Player Challenge is off for this play.
        rt.effect(commit, country)
        self.assertFalse(army['is_mobilized'])
        zul['is_player'] = False
        zul['vars'].clear()
        rt.effect(commit, country)
        self.assertFalse(army['is_mobilized'])

    def test_war_start_keeps_unraised_conscripts_but_skips_unavailable_armies(self):
        muster = FORCES['sb_mobilize_ai_frontier_historical_formation']
        for tag in ('ZUL', 'SWZ', 'GZA', 'BST', 'XHO'):
            with self.subTest(tag=tag):
                rt = FrontierRuntime([])
                army = dict(is_army=True, is_mobilized=False, calls=0, units=[{'manpower': 500}], generals=[])
                conscript = dict(manpower=0, building={'type': 'building_conscription_center'})
                armies = [army, dict(army, units=[conscript]), dict(army, units=[]),
                          dict(army, generals=[{'is_busy': True}]), dict(army, is_mobilized=True)]
                rt.country.update(id=tag, alive=True, is_ai=False, formations=armies)
                rt.effect(muster, rt.country)
                self.assertFalse(any(f['calls'] for f in armies))
                rt.country['is_ai'] = True
                rt.effect(muster, rt.country)
                rt.effect(muster, rt.country)
                self.assertEqual([1, 1, 0, 0, 0], [f['calls'] for f in armies])

    def test_trn_retries_recheck_the_saved_play_and_mobilise_once_for_multiple_enemies(self):
        event = fields(statements(find_object(
            (ROOT/'events/sb_frontier_ai_wars_events.txt').read_text(encoding='utf-8-sig'), 'sb_frontier_ai_wars.900')))
        rt = FrontierRuntime([])
        trn = rt.country
        army = dict(is_army=True, is_mobilized=False, calls=0, units=[{'manpower': 500}], generals=[])
        trn.update(id='TRN', alive=True, is_ai=True, is_player=False, is_at_war=True,
                   is_diplomatic_play_committed_participant=True, formations=[army])
        opponents = [dict(id=tag, enemy=trn, is_diplomatic_play_committed_participant=True)
                     for tag in ('PHL', 'BST', 'SWZ', 'ZUL')]
        play = dict(is_war=True, vars={'sb_trn_frontier_deployment_train_active_var': 1},
                    involved=[trn], war=dict(participants=[trn]))
        rt.scopes.update(root=trn, sb_trn_frontier_deployment_play_scope=play)
        self.assertFalse(rt.condition(event['trigger'], trn))
        for actor in opponents:
            play['involved'] = play['war']['participants'] = [trn, actor]
            self.assertTrue(rt.condition(event['trigger'], trn))
            actor['is_diplomatic_play_committed_participant'] = False
            play['war']['participants'] = [trn]
            self.assertFalse(rt.condition(event['trigger'], trn))
            actor['is_diplomatic_play_committed_participant'] = True
        play['involved'] = play['war']['participants'] = [trn, *opponents]
        opponents[0]['is_player'] = True
        self.assertFalse(rt.condition(event['trigger'], trn))
        trn['rules'] = {'sb_frontier_player_challenge_enabled'}
        self.assertFalse(rt.condition(event['trigger'], trn))
        opponents[0]['is_player'] = False
        play['war']['participants'].append(dict(id='GZA', is_player=True))  # Friendly backer.
        self.assertFalse(rt.condition(event['trigger'], trn))
        play['war']['participants'].pop()
        play['vars']['sb_ai_history_player_involved_var'] = 1
        self.assertFalse(rt.condition(event['trigger'], trn))
        play['vars'].pop('sb_ai_history_player_involved_var')
        trn['wars'] = [dict(participants=[trn, dict(id='GZA', is_player=True)])]
        self.assertFalse(rt.condition(event['trigger'], trn))
        trn['wars'].clear()
        for _ in range(2):
            self.assertTrue(rt.condition(event['trigger'], trn))
            rt.effect(event['immediate'], trn)
        self.assertEqual(1, army['calls'])
        play['vars'].clear()
        self.assertFalse(rt.condition(event['trigger'], trn))

    def test_ui_snapshots_remain_and_dead_cleanup_is_removed(self):
        self.assertNotIn('sb_court_play_rebels_var', (ROOT / 'common/scripted_effects/sb_court_actions_effects.txt').read_text())
        for variable, path in (('sb_court_annual_weight_var', 'sb_zulu_court_l_english.yml'), ('sb_court_pledged_share_var', 'sb_court_politics_l_english.yml')):
            self.assertIn("Var('" + variable + "')", (ROOT / 'localization/english' / path).read_text())


if __name__ == '__main__':
    unittest.main()
