"""Exercise the shipped appeal and play-start branches with either defensive leader."""
import unittest
from unittest.mock import patch

from tests import test_klip_punitive_protectorate as settlement
from tests.test_blood_river_launch import LaunchContext, field
from tests.test_klip_river_colonial_delivery import EFFECTS, RESISTANCE, TRIGGERS
from tests.test_natal_zululand_gameplay_contract import (
    named_option, object_block, shortest_named_block_containing,
)
from tests.test_zulu_institutions_laws import statements

EVENTS = 'events/sb_klip_river_county_events.txt'
PREFIX = 'sb_klip_river_'
APPEAL = PREFIX + 'ora_appeal_pending_var'
PLEDGE = PREFIX + 'ora_backed_var'
PENDING = PREFIX + 'secession_delivery_pending_var'
LEASE = PREFIX + 'secession_launch_lease_var'
SETTLEMENT = settlement.SETTLEMENT
OWNER = settlement.OWNER
SPONSORS = ('ZUL', 'SWZ', 'GZA', 'NGN')


def settlement_world(sponsor='ZUL'):
    state = settlement.world(sponsor)
    settlement.variables(state, 'NAL')[SETTLEMENT] = sponsor
    return state


def script(path, name):
    return statements(object_block(path, name))


def natal_monthly_settlement(state):
    settlement.run_effect(PREFIX + 'cleanup_orphaned_runtime', state)
    settlement.run_effect('sb_natal_schedule_zulu_settlement', state)


class Secession(LaunchContext):
    def __init__(self, sponsor='ZUL'):
        self.sponsor = self.root = sponsor
        self.variables = {tag: {} for tag in (*SPONSORS, 'NAL', 'GBR', 'KLR', 'ORA')}
        self.variables['NAL'][OWNER] = sponsor
        self.owners = {'x279045': 'NAL', 'xBBCA32': 'KLR', 'xDE0EDE': 'KLR', 'x552449': 'KLR'}
        self.overlords = {'NAL': 'GBR'}
        self.natal_can_protect_zul = True
        self.wars = {tag: set() for tag in self.variables}
        self.scopes = {}
        self.plays = []
        self.truces = set()
        self.events = []
        self.ai = set()
        self.strategies = []
        self.backers_at_roll = []

    def reference(self, name, actor):
        if '.var:' in name:
            tag, key = name.split('.', 1)
            return self.reference(key, super().reference(tag, actor))
        return super().reference(name, actor)

    def evaluate(self, nodes, actor):
        for key, op, value in nodes:
            if key == 'sb_institutions_profile_country':
                result = value == 'yes'
            elif key.startswith(PREFIX) or key == 'sb_is_klip_river_nguni_owner':
                result = self.evaluate(script(TRIGGERS, key), actor) == (value == 'yes')
            elif key in ('initiator_is', 'target_is'):
                result = actor[key.removesuffix('_is')] == self.reference(value, actor)
            elif key in ('any_scope_target_ally', 'any_scope_initiator_ally'):
                side = key.split('_')[2]
                result = any(self.evaluate(value, tag) for tag in actor[side + '_allies'])
            elif key == 'play_participant_has_war_goal_of_type_against':
                goal = (actor, field(value, 'type'), self.reference(field(value, 'target'), actor))
                result = any(goal in play['goals'] for play in self.plays)
            elif key == 'is_subject':
                result = (actor in self.overlords) == (value == 'yes')
            elif key in ('is_direct_subject_of', 'is_subject_of'):
                result = self.overlords.get(actor) == self.reference(value, actor)
            elif key == 'can_have_as_subject':
                assert actor == 'NAL' and self.reference(field(value, 'who'), actor) == self.sponsor
                assert field(value, 'type') == 'subject_type_protectorate'
                result = self.natal_can_protect_zul
            elif key == 'this':
                result = actor == self.reference(value, actor)
            elif key.endswith('.state.owner'):
                owner = self.owners[key[2:].split('.')[0]]
                result = self.evaluate(value, owner) if isinstance(value, list) else owner == self.reference(value, actor)
            elif key == 'is_country_alive':
                result = (actor in self.variables) == (value == 'yes')
            elif key == 'is_country_type':
                result = value == 'unrecognized'
            elif key == 'is_ai':
                result = (actor in self.ai) == (value == 'yes')
            elif key == 'exists' and value == 's:STATE_NATAL.region_state:NAL':
                result = 'NAL' in self.owners.values()
            elif key == 'has_claim':
                result = actor == self.sponsor and value == 's:STATE_NATAL'
            else:
                result = super().evaluate([(key, op, value)], actor)
            if not result:
                return False
        return True

    def can_receive(self, event_id, recipient):
        with patch.object(self, 'root', recipient):
            return self.evaluate(field(script(EVENTS, event_id), 'trigger'), recipient)

    def apply(self, nodes, actor):
        taken = False
        for key, _, value in nodes:
            if key in ('if', 'else_if', 'else'):
                if key == 'if':
                    taken = False
                if not taken and (key == 'else' or self.evaluate(field(value, 'limit'), actor)):
                    self.apply([n for n in value if n[0] != 'limit'], actor)
                    taken = True
            elif key.startswith(('c:', 'scope:', 'var:')):
                target = self.reference(key, actor)
                if target is not None:
                    self.apply(value, target)
            elif key == 'set_variable':
                if isinstance(value, str):
                    self.variables[actor][value] = True
                else:
                    data = {k: v for k, _, v in value}
                    self.variables[actor][data['name']] = self.reference(data['value'], actor) if 'value' in data else True
            elif key == 'remove_variable':
                self.variables[actor].pop(value, None)
            elif key in ('save_scope_as', 'save_temporary_scope_as'):
                self.scopes[value] = actor
            elif key == 's:STATE_NATAL.region_state:NAL':
                self.apply(value, 'Natal state')
            elif key == 'p:xBBCA32.state':
                self.apply(value, 'Sponsor state')
            elif key == 'set_strategy':
                self.strategies.append((actor, value))
            elif key == 'trigger_event':
                event_id = field(value, 'id')
                if self.can_receive(event_id, actor):
                    self.events.append((actor, event_id, int(field(value, 'days'))))
            elif key in ('add_initiator_backers', 'add_target_backers'):
                side = key.split('_')[1]
                for tag, _, _ in value:
                    backer = self.reference(tag, actor)
                    assert backer != actor[side]
                    if self.overlords.get(actor[side]) == backer:
                        backer, actor[side] = actor[side], backer
                    actor[side + '_allies'].add(backer)
            elif key == 'create_diplomatic_pact':
                assert field(value, 'type') == 'protectorate'
                self.overlords[self.reference(field(value, 'country'), actor)] = actor
            elif key == 'add_war_goal':
                goal = (self.reference(field(value, 'holder'), actor), field(value, 'type'),
                        self.reference(field(value, 'target_country'), actor))
                actor['goals'].append(goal)
                if ('primary_demand', '=', 'yes') in value:
                    actor['primary_goals'].add(goal)
            elif key == PREFIX + 'create_county':
                # Start at verified creation. Province splitting and the muster have separate tests.
                self.owners.update(xBBCA32='KLR', xDE0EDE='KLR', x552449='KLR')
                creation = object_block(EFFECTS, key)
                success = statements(shortest_named_block_containing(creation, 'if', 'effect_starting_politics_conservative'))
                county_setup = next(i for i, entry in enumerate(success) if entry[0] == 'c:KLR')
                self.apply(success[county_setup + 1:], actor)
            elif key in ('sb_shelter_punitive_andries', PREFIX + 'select_punitive_refugee_receiver'):
                assert actor == 'NAL' and self.root['type'] == 'dp_sb_klip_river_punitive_expedition'
            elif key in (PREFIX + 'roll_coalition_boost', PREFIX + 'roll_punitive_zulu_boost'):
                assert self.scopes['sb_klip_assistance_play'] is self.scopes['sb_dated_frontier_play'] is self.root
                if key == PREFIX + 'roll_punitive_zulu_boost':
                    assert actor == 'NAL' and self.root['type'] == 'dp_sb_klip_river_punitive_expedition'
                self.backers_at_roll.append((self.root['initiator'], self.root['initiator_allies'].copy(), self.root['target']))
            elif key != 'sb_court_klip_broker':
                self.apply(script(EFFECTS, key), actor)

    def recognise_county(self):
        event = object_block(EVENTS, 'sb_klip_river_county.020')
        option = named_option(event, 'sb_klip_river_county.020.b')
        self.variables['NAL'].update(sb_natalia_british_colony_resolved_var=True, sb_klip_river_county_pending_var=True)
        self.scopes.update(sb_klip_natal_scope='NAL', sb_klip_owner_scope=self.sponsor)
        self.owners.update(xBBCA32=self.sponsor, xDE0EDE='NAL', x552449='NAL')
        self.apply(field(statements(option), 'hidden_effect'), self.sponsor)

    def answer(self, support):
        self.root = 'ORA'
        event = object_block(EVENTS, 'sb_klip_river_county.004')
        option = named_option(event, 'sb_klip_river_county.004.' + ('a' if support else 'b'))
        for key, _, nodes in statements(option):
            if key == 'hidden_effect':
                self.apply(nodes, 'ORA')
        self.apply(field(statements(event), 'after'), 'ORA')

    def opening(self, leader):
        play = dict(type='dp_sb_klip_river_secession', initiator=self.sponsor, target=leader, initiator_allies=set(),
                    target_allies={'NAL'} if leader == 'GBR' else set(), goals=[(self.sponsor, 'annex_country', 'NAL')],
                    primary_goals={(self.sponsor, 'annex_country', 'NAL')})
        self.plays.append(play)
        self.root = play
        self.scopes.update(initiator=self.sponsor, target=leader)
        self.variables[self.sponsor][LEASE] = True
        return play


class KlipRiverSecessionTests(unittest.TestCase):
    def test_play_start_sets_resistance_only_on_the_ai_sponsor_on_either_side(self):
        configure = script(EFFECTS, PREFIX + 'configure_started_play')
        for route, leader in (('secession', 'NAL'), ('secession', 'GBR'), ('punitive', 'NAL')):
            for ai in (True, False):
                world = Secession('GZA')
                world.ai = {world.sponsor} if ai else {'NAL', 'GBR'}
                world.variables['NAL'][PREFIX + route + '_delivery_pending_var'] = True
                if route == 'secession':
                    play = world.opening(leader)
                else:
                    world.owners['xBBCA32'] = world.sponsor
                    world.variables['NAL'][PREFIX + 'punitive_launch_lease_var'] = True
                    world.scopes.update(initiator='NAL', target=world.sponsor)
                    play = world.root = dict(type='dp_sb_klip_river_punitive_expedition', **world.scopes,
                                             initiator_allies=set(), goals=[], primary_goals=set())
                    world.plays.append(play)
                world.apply(configure, play)
                self.assertIn(PREFIX + route + '_active_var', world.variables[world.sponsor])
                self.assertEqual([(world.sponsor, RESISTANCE)] if ai else [], world.strategies, (route, leader, ai))
                world.apply(configure, play)
                self.assertEqual(int(ai), len(world.strategies))
                sides = ('GBR', {'NAL'}, world.sponsor) if route == 'punitive' else (world.sponsor, {'KLR'}, 'GBR')
                self.assertEqual([sides], world.backers_at_roll)

    def test_play_binds_the_actual_sponsor_through_late_british_handoff(self):
        configure = field(script(EFFECTS, PREFIX + 'configure_started_play'), 'if')
        for tag in SPONSORS:
            world = Secession(tag)
            world.recognise_county()
            world.answer(False)
            play = world.opening('GBR')
            world.apply([('if', '=', configure)], play)
            self.assertEqual(tag, world.variables['KLR'][OWNER])
            self.assertIs(play, world.variables['KLR'][PREFIX + 'secession_play_scope'])
            self.assertEqual(tag, world.variables['NAL'][SETTLEMENT])
            self.assertIn(('NAL', 'make_protectorate', tag), play['primary_goals'])
            state = settlement_world(tag)
            state.update(flags={SETTLEMENT}, war=False, play=False)
            state['owners']['xBBCA32'] = 'NAL'
            settlement.subjugate(state, 'GBR')
            natal_monthly_settlement(state)
            self.assertEqual('NAL', state['overlord'])
            self.assertNotIn(SETTLEMENT, state['flags'])
            expected = ['sb_natal_interwar.030'] if tag == 'ZUL' else []
            self.assertEqual(expected, [event for event, _, _ in state['events']])

    def test_appeal_controls_ora_but_klip_always_joins(self):
        configure = field(script(EFFECTS, PREFIX + 'configure_started_play'), 'if')
        settlement = object_block(EFFECTS, PREFIX + 'finalize_reduced_natalia')
        protectorate = statements(shortest_named_block_containing(settlement, 'if', 'create_diplomatic_pact'))
        for leader in ('NAL', 'GBR'):
            for decision in ('accept', 'decline', 'unavailable', 'subjugated_after_acceptance'):
                with self.subTest(leader=leader, decision=decision):
                    world = Secession()
                    if decision == 'unavailable':
                        del world.variables['ORA']
                    world.recognise_county()
                    if decision != 'unavailable':
                        self.assertEqual([('ORA', 'sb_klip_river_county.004', 6)], world.events)
                        self.assertTrue(world.can_receive('sb_klip_river_county.004', 'ORA'))
                        world.apply(script(EFFECTS, PREFIX + 'queue_secession_delivery'), 'NAL')
                        self.assertEqual(1, len(world.events))
                        world.answer(decision in ('accept', 'subjugated_after_acceptance'))
                    if decision == 'subjugated_after_acceptance':
                        world.overlords['ORA'] = 'GBR'
                    self.assertEqual([('NAL', 'sb_klip_river_county.050', 1)],
                                     [event for event in world.events if event[0] == 'NAL'])
                    self.assertNotIn(APPEAL, world.variables['NAL'])
                    play = world.opening(leader)
                    self.assertTrue(world.evaluate(field(configure, 'limit'), play))
                    world.apply([n for n in configure if n[0] != 'limit'], play)
                    self.assertEqual({'KLR', 'ORA'} if decision == 'accept' else {'KLR'}, play['initiator_allies'])
                    self.assertEqual('GBR', play['target'])
                    self.assertEqual([(world.sponsor, play['initiator_allies'], 'GBR')], world.backers_at_roll)
                    self.assertEqual({'NAL'}, play['target_allies'])
                    self.assertEqual('ORA' if decision == 'accept' else None, world.overlords.get('KLR'))
                    self.assertEqual(decision == 'accept', PLEDGE in world.variables['KLR'])
                    self.assertEqual([('ZUL', 'annex_country', 'NAL'), ('NAL', 'annex_country', 'KLR'),
                                      ('NAL', 'make_protectorate', 'ZUL')], play['goals'])
                    self.assertIn(('NAL', 'make_protectorate', 'ZUL'), play['primary_goals'])
                    self.assertIn(SETTLEMENT, world.variables['NAL'])
                    self.assertIs(play, world.variables['NAL'][PREFIX + 'secession_play_scope'])
                    self.assertEqual('NAL', world.variables['NAL'][PREFIX + 'secession_target_scope'])
                    self.assertNotIn(PENDING, world.variables['NAL'])
                    self.assertFalse(world.evaluate(field(configure, 'limit'), play))
                    # If the wartime pact lapses, victory only restores it for an actual backer.
                    world.overlords.pop('KLR', None)
                    world.overlords.pop('ORA', None)
                    self.assertEqual(decision == 'accept', world.evaluate(field(protectorate, 'limit'), 'KLR'))

    def test_britain_presses_only_the_protectorate_if_natal_cannot_hold_it(self):
        configure = field(script(EFFECTS, PREFIX + 'configure_started_play'), 'if')
        for leader in ('NAL', 'GBR'):
            with self.subTest(leader=leader):
                world = Secession()
                world.variables['NAL'][PENDING] = True
                world.natal_can_protect_zul = False
                play = world.opening(leader)
                world.apply([('if', '=', configure)], play)
                self.assertEqual([('ZUL', 'annex_country', 'NAL'), ('NAL', 'annex_country', 'KLR'),
                                  ('GBR', 'make_protectorate', 'ZUL')], play['goals'])
                self.assertIn(('GBR', 'make_protectorate', 'ZUL'), play['primary_goals'])

    def test_government_choice_follows_the_settled_secession_terms(self):
        government = 'sb_natal_interwar.030'
        event = dict(settlement.expression(object_block('events/sb_natal_interwar_events.txt', government)))
        for holder in ('NAL', 'GBR', 'FRA', None):
            for county in ('annexed', 'independent', 'missing_province', 'survives_elsewhere'):
                with self.subTest(holder=holder, county=county):
                    state = settlement_world()
                    active = PREFIX + 'secession_active_var'
                    state['flags'] = {active, SETTLEMENT}
                    state['county_alive'] = county in ('independent', 'survives_elsewhere')
                    state['owners']['xBBCA32'] = {'independent': 'KLR', 'missing_province': 'ORA'}.get(county, 'NAL')
                    if holder:
                        settlement.subjugate(state, holder)

                    natal_monthly_settlement(state)
                    self.assertEqual([], state['events'])
                    self.assertEqual(holder, state['overlord'])
                    state['flags'].remove(active)  # Exact play's terminal cleanup.
                    state.update(war=False, play=False)
                    natal_monthly_settlement(state)
                    natal_monthly_settlement(state)
                    won = holder in ('NAL', 'GBR') and county == 'annexed'
                    self.assertEqual('NAL' if won else holder, state['overlord'])
                    self.assertEqual([(government, 'NAL')] if won else [],
                                     [(event_id, tag) for event_id, tag, _ in state['events']])
                    self.assertEqual(won, settlement.evaluate(event['trigger'], state))
                    self.assertNotIn(SETTLEMENT, state['flags'])

    def test_british_handoff_waits_for_klip_and_a_partial_peace_cannot_claim_a_later_conquest(self):
        british = object_block(settlement.ZUL, 'sb_zululand_under_british_postwar_control')
        natal_gate = dict(settlement.expression(british))['c:NAL']
        state = settlement_world()
        state['flags'] = {SETTLEMENT, 'sb_natalia_british_colony_resolved_var'}
        settlement.subjugate(state, 'GBR')
        state.update(county_alive=True, war=False, play=False)
        self.assertFalse(settlement.evaluate(natal_gate, state, actor='NAL', root='GBR'))
        natal_monthly_settlement(state)
        self.assertTrue(settlement.evaluate(natal_gate, state, actor='NAL', root='GBR'))
        state['county_alive'] = False
        state['owners']['xBBCA32'] = 'NAL'
        natal_monthly_settlement(state)
        self.assertEqual('GBR', state['overlord'])
        self.assertEqual([], state['events'])

    def test_exact_war_end_and_late_peace_terms_reach_the_same_natal_event(self):
        end = field(script(EFFECTS, PREFIX + 'handle_war_end'), 'else_if')
        world = Secession()
        play = world.opening('GBR')
        world.variables['NAL'].update({PREFIX + 'secession_play_scope': play, PREFIX + 'secession_active_var': True})
        guard = field(end, 'limit')
        for actor in ('ZUL', 'ORA'):
            world.scopes['actor'] = actor
            self.assertTrue(world.evaluate(guard, play))
        world.root = 'unrelated_play'
        self.assertFalse(world.evaluate(guard, play))

        # Run the actual country-scoped settlement call with the play as foreign ROOT.
        reconcile = PREFIX + 'reconcile_secession_settlement'
        end_call = next(nodes for key, _, nodes in end if key == 'c:NAL' and nodes[0][0] == reconcile)
        for last in ('county', 'protectorate', 'neither'):
            state = settlement_world()
            state['flags'] = {SETTLEMENT}
            state['county_alive'] = last == 'county'
            state['owners']['xBBCA32'] = 'KLR' if state['county_alive'] else 'NAL'
            if last != 'protectorate':
                settlement.subjugate(state, 'GBR')
            settlement.run_effect(reconcile, state, root='secession play',
                                  nodes=[(key, value) for key, _, value in end_call])
            self.assertEqual(last == 'neither', bool(state['events']))
            state['owners']['xBBCA32'] = 'NAL'
            state['county_alive'] = False
            if last == 'protectorate':
                settlement.subjugate(state, 'GBR')
            natal_monthly_settlement(state)
            self.assertEqual('NAL', state['overlord'])
            self.assertEqual([('sb_natal_interwar.030', 'NAL')], [(e[0], e[1]) for e in state['events']])

    def test_a_delayed_british_transfer_keeps_the_earned_settlement(self):
        state = settlement_world()
        state['flags'] = {SETTLEMENT}
        state['owners']['xBBCA32'] = 'NAL'
        settlement.subjugate(state, 'GBR')
        state.update(war=False, play=False, transfer_succeeds=False)
        natal_monthly_settlement(state)
        self.assertIn(SETTLEMENT, state['flags'])
        self.assertEqual([], state['events'])
        state['transfer_succeeds'] = True
        natal_monthly_settlement(state)
        self.assertEqual('NAL', state['overlord'])
        self.assertEqual([('sb_natal_interwar.030', 'NAL')], [(e[0], e[1]) for e in state['events']])

    def test_a_late_flag_cannot_recover_an_unqueued_appeal(self):
        event_id = 'sb_klip_river_county.004'
        creation = object_block(EFFECTS, PREFIX + 'create_county')
        dispatch = statements(shortest_named_block_containing(creation, 'c:ORA', event_id))
        for present, missing in ((APPEAL, PENDING), (PENDING, APPEAL)):
            with self.subTest(missing=missing):
                world = Secession()
                natal = world.variables['NAL']
                natal[present] = True
                world.apply(dispatch, 'ORA')
                natal[missing] = True
                self.assertTrue(world.can_receive(event_id, 'ORA'))
                self.assertEqual([], world.events)

    def test_duplicate_guard_and_callback_agree_on_defenders(self):
        preflight = script(TRIGGERS, PREFIX + 'secession_preflight')
        duplicates = next(value for key, _, value in preflight if key == 'NOT' and value[0][0] == 'any_diplomatic_play')
        configure = field(field(script(EFFECTS, PREFIX + 'configure_started_play'), 'if'), 'limit')
        for leader, allies, parent, expected in (
            ('NAL', set(), 'GBR', True), ('GBR', {'NAL'}, 'GBR', True),
            ('GBR', set(), 'GBR', False), ('GBR', {'NAL'}, 'FRA', False), ('FRA', {'NAL'}, 'GBR', False),
        ):
            with self.subTest(leader=leader, allies=allies, parent=parent):
                world = Secession()
                world.variables['NAL'][PENDING] = True
                world.overlords['NAL'] = parent
                play = world.opening(leader)
                play['target_allies'] = allies
                self.assertEqual(expected, world.evaluate(duplicates, 'NAL'))
                self.assertEqual(expected, world.evaluate(configure, play))
                play['goals'] = [('ZUL', 'annex_country', 'GBR')]
                self.assertFalse(world.evaluate(duplicates, 'NAL'))
                self.assertFalse(world.evaluate(configure, play))
                play['goals'] = [('ZUL', 'annex_country', 'NAL')]
                play['type'] = 'dp_annex_war'
                self.assertFalse(world.evaluate(duplicates, 'NAL'))

    def test_held_appeal_cannot_pledge_or_restart_after_ora_becomes_ineligible(self):
        world = Secession()
        world.recognise_county()
        self.assertEqual([('ORA', 'sb_klip_river_county.004', 6)], world.events)
        world.overlords['ORA'] = 'GBR'
        self.assertFalse(world.can_receive('sb_klip_river_county.004', 'ORA'))
        world.apply(script(EFFECTS, PREFIX + 'queue_secession_delivery'), 'NAL')
        self.assertNotIn(APPEAL, world.variables['NAL'])
        self.assertEqual(('NAL', 'sb_klip_river_county.050', 1), world.events[-1])
        before = list(world.events)
        world.answer(True)
        self.assertNotIn(PLEDGE, world.variables['ORA'])
        self.assertEqual(before, world.events)

    def test_launch_lease_belongs_to_zul_and_backdown_belongs_to_the_tracked_play(self):
        world = Secession()
        world.variables['NAL'][PENDING] = True
        launch = field(field(script(EFFECTS, PREFIX + 'start_secession_play'), 'if'), 'limit')
        self.assertTrue(world.evaluate(launch, 'NAL'))
        world.variables['ZUL'][LEASE] = True
        self.assertFalse(world.evaluate(launch, 'NAL'))

        defence = field(field(script(EFFECTS, PREFIX + 'handle_backdown'), 'else_if'), 'limit')
        play = world.opening('GBR')
        world.variables['NAL'][PREFIX + 'secession_play_scope'] = play
        world.scopes['actor'] = 'GBR'
        self.assertTrue(world.evaluate(defence, play))
        world.scopes['actor'] = 'ORA'
        self.assertFalse(world.evaluate(defence, play))
        world.scopes['actor'] = 'GBR'
        world.root = 'unrelated_play'
        self.assertFalse(world.evaluate(defence, play))
