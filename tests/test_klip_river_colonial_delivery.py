"""Regression fixture: British-colony NAL, independent Nguni sponsor, no play yet.

Evaluate the actual preflight/invalidation expressions for this limited fixture.
This does not emulate play creation or tooltip execution in the engine.
"""
import re
import unittest

from tests.test_natal_zululand_gameplay_contract import object_block, nested_blocks
from tests.test_v022b_union_and_federation import SettlementRuntime
from tests.test_zulu_court_politics import definitions
from tests.test_zulu_frontier_followup import block, field

TRIGGERS = 'common/scripted_triggers/sb_klip_river_county_triggers.txt'
EFFECTS = 'common/scripted_effects/sb_klip_river_county_effects.txt'


def expression(source):
    tokens = iter(re.findall(r'\?=|>=|<=|!=|[=<>]|[{}]|[^\s{}=<>]+',
                            re.sub(r'#[^\n]*', '', source)))

    def body():
        result = []
        for key in tokens:
            if key == '}':
                return result
            operator = next(tokens)
            assert operator in ('=', '?=', '>', '<', '>=', '<=', '!=')
            if operator not in ('=', '?='):
                key += ' ' + operator
            value = next(tokens)
            result.append((key, body() if value == '{' else value))
        return result

    return body()[0][1]


SPONSORS = ('ZUL', 'SWZ', 'GZA', 'NGN')
EXCLUDED = ('NGI', 'XHO', 'MTB', 'MSK', 'ZIM')
OWNER = 'sb_klip_owner_scope'
SITE = 'p:xBBCA32.state.owner'
GATES = definitions(TRIGGERS)
EVENTS = {n: block('events/sb_klip_river_county_events.txt', f'sb_klip_river_county.{n:03}')
          for n in (1, 10, 20, 30, 90)}
FLIGHT = 'sb_klip_river_prepare_standard_boer_flight'
CLEANUP = 'sb_klip_river_cleanup_orphaned_runtime'


class Commission(SettlementRuntime):
    def __init__(self, tag):
        super().__init__()
        self.triggers.update(GATES)
        self.natal = self.scopes['root'] = self.country_for('NAL', alive=True, overlord=self.country_for('GBR'))
        self.natal['vars'].update(sb_natalia_british_colony_resolved_var=1, sb_klip_river_county_pending_var=1)
        self.sponsor = self.country_for(tag, alive=True, is_country_type='unrecognized', is_ai=True)
        self.county = self.country_for('KLR', alive=True)
        self.owners = {SITE: self.sponsor, 'p:xDE0EDE.state.owner': self.natal,
                       'p:x552449.state.owner': self.natal, 'p:x279045.state.owner': self.natal}
        self.calls = []

    def ref(self, key, scope, prev=None):
        if key in self.owners:
            return self.owners[key]
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key == 'is_subject_of':
                passed = scope.get('overlord') is self.ref(value, scope)
            elif key == 'exists' and value == 's:STATE_NATAL.region_state:NAL':
                passed = self.owners['p:x279045.state.owner'] is self.natal
            elif key in ('any_diplomatic_play', 'has_war_with'):
                passed = False
            elif key == 'aggressive_diplomatic_plays_permitted':
                passed = (scope is not self.natal) == (value == 'yes')
            elif key == 'sb_institutions_profile_country':
                passed = value == 'yes'  # Even a retagged court cannot bypass the ZUL gate.
            elif key == 'is_diplomatic_play_enemy_of':
                passed = self.ref(value, scope) is self.natal
            else:
                passed = super().condition([(key, op, value)], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == SITE:
                self.effect(value, self.owners[key], scope)
            elif key == FLIGHT:
                self.effect(block(EFFECTS, key), scope, prev)
            elif key.startswith(('sb_court_', 'sb_klip_river_')):
                self.calls.append((key, scope['id']))
            else:
                super().effect([node], scope, prev)


class KlipRiverColonialDeliveryTests(unittest.TestCase):
    def test_colonial_natal_can_reach_both_scripted_launches(self):
        for tag in SPONSORS:
            for route in ('secession', 'punitive'):
                rt = Commission(tag)
                rt.natal['vars'][OWNER] = rt.sponsor
                if route == 'secession':
                    for site in (SITE, 'p:xDE0EDE.state.owner', 'p:x552449.state.owner'):
                        rt.owners[site] = rt.county
                preflight = GATES[f'sb_klip_river_{route}_preflight']
                invalid = GATES[f'sb_klip_river_{route}_delivery_currently_permanently_invalid']
                self.assertTrue(rt.condition(preflight, rt.natal))
                self.assertFalse(rt.condition(invalid, rt.natal))
                for party in (rt.natal, rt.sponsor):
                    party['is_at_war'] = True
                    self.assertFalse(rt.condition(preflight, rt.natal))
                    self.assertFalse(rt.condition(invalid, rt.natal))
                    party['is_at_war'] = False
                rt.owners[SITE] = rt.country_for('FRA', alive=True)
                self.assertFalse(rt.condition(preflight, rt.natal))
                self.assertTrue(rt.condition(invalid, rt.natal))
                play = object_block('common/diplomatic_plays/sb_diplomatic_plays.txt',
                                    'dp_sb_klip_river_' + ('secession' if route == 'secession' else 'punitive_expedition'))
                self.assertIn('blocked_by_diplomatic_status = no', play)

    def test_setup_and_commission_require_a_living_independent_centralised_sponsor(self):
        for tag in SPONSORS + EXCLUDED:
            for gate in ('sb_klip_river_county_setup_valid', 'sb_klip_river_county_ready_for_commission'):
                with self.subTest(tag=tag, gate=gate):
                    rt = Commission(tag)
                    self.assertEqual(tag in SPONSORS, rt.condition(GATES[gate], rt.natal))
                    rt.sponsor['alive'] = False
                    self.assertFalse(rt.condition(GATES[gate], rt.natal))
                    rt.sponsor.update(alive=True, overlord=rt.natal)
                    self.assertFalse(rt.condition(GATES[gate], rt.natal))
                    del rt.sponsor['overlord']
                    rt.sponsor['is_country_type'] = 'decentralized'
                    self.assertFalse(rt.condition(GATES[gate], rt.natal))

    def test_gaza_consolidation_waits_through_delivery_and_monthly_retry(self):
        rt = Commission('GZA')
        natal = rt.natal
        rt.sponsor['journal_entries'] = {'je_sb_consolidating_gaza'}
        self.assertTrue(rt.condition(GATES['sb_klip_river_county_setup_valid'], natal))
        self.assertFalse(rt.condition(GATES['sb_klip_river_county_ready_for_commission'], natal))
        rt.effect(field(EVENTS[1], 'immediate'), natal)
        self.assertIn('sb_klip_river_county_ready_var', natal['vars'])
        pulse = block(EFFECTS, 'sb_klip_river_county_monthly_housekeeping')
        retry, = [node for node in pulse if 'sb_klip_river_county_ready_for_commission' in str(node)]
        rt.effect(block(EFFECTS, CLEANUP), natal)
        rt.effect([retry], natal)
        self.assertFalse(natal.get('events'))
        self.assertNotIn('sb_klip_river_boer_departure_pending_var', natal['vars'])
        rt.sponsor['journal_entries'].clear()
        rt.effect([retry], natal)
        self.assertEqual(['sb_klip_river_county.010'], natal['events'])
        self.assertTrue(rt.condition(field(EVENTS[10], 'trigger'), natal))

    def test_monthly_cleanup_recovers_stranded_legacy_commission_once(self):
        rt = Commission('ZUL')
        pulse = block(EFFECTS, 'sb_klip_river_county_monthly_housekeeping')
        self.assertEqual('yes', field(pulse, CLEANUP))
        cleanup = block(EFFECTS, CLEANUP)
        rt.effect(cleanup, rt.natal)
        self.assertIn('sb_klip_river_boer_departure_pending_var', rt.natal['vars'])
        rt.effect(cleanup, rt.natal)
        self.assertEqual(['sb_klip_river_county.075'], rt.natal['events'])

    def test_monthly_cleanup_preserves_scheduled_ready_and_committed_routes(self):
        cleanup = block(EFFECTS, CLEANUP)
        for marker in (
            'county_scheduled_var', 'county_ready_var', 'county_resolved_var',
            'boer_departure_pending_var', 'county_creation_lease_var', 'county_created_this_attempt_var',
            'county_original_xbb_owner_scope', 'county_created_country_scope',
            'secession_delivery_pending_var', 'punitive_delivery_pending_var',
            'secession_delivery_queued_var', 'punitive_delivery_queued_var',
            'secession_active_var', 'punitive_active_var', 'secession_play_scope', 'punitive_play_scope',
            'secession_settlement_pending_var', 'punitive_ended_var', 'timer_goal_seen_pending_var',
            'punitive_outcome_delivery_pending_var', 'punitive_outcome_delivery_queued_var',
            'county_annexation_accepted_pending_var', 'natal_demand_accepted_pending_var',
            'zulu_demand_accepted_pending_var', 'ora_appeal_pending_var', 'punitive_launch_lease_var',
        ):
            with self.subTest(marker=marker):
                rt = Commission('ZUL')
                rt.natal['vars']['sb_klip_river_' + marker] = 1
                rt.effect(cleanup, rt.natal)
                self.assertFalse(rt.natal.get('events'))

    def test_monthly_cleanup_ignores_natal_without_a_pending_commission(self):
        rt = Commission('ZUL')
        del rt.natal['vars']['sb_klip_river_county_pending_var']
        rt.effect(block(EFFECTS, CLEANUP), rt.natal)
        self.assertFalse(rt.natal.get('events'))

    def test_monthly_cleanup_requires_owner_tag_to_treat_a_stored_owner_as_lost(self):
        rt = Commission('ZUL')
        cleanup = block(EFFECTS, CLEANUP)
        rt.natal['vars'][OWNER] = rt.sponsor
        rt.sponsor['alive'] = False
        rt.effect(cleanup, rt.natal)
        self.assertFalse(rt.natal.get('events'))
        rt.natal['vars']['sb_klip_owner_tag_var'] = 1
        rt.effect(cleanup, rt.natal)
        self.assertEqual(['sb_klip_river_county.075'], rt.natal['events'])

    def test_both_plays_and_resistance_strategy_accept_exactly_the_four_sponsors(self):
        plays = definitions('common/diplomatic_plays/sb_diplomatic_plays.txt')
        ai = block('common/ai_strategies/sb_ai_strategies.txt', 'ai_strategy_sb_klip_river_secession_resistance')
        for tag in SPONSORS + EXCLUDED:
            rt = Commission(tag)
            for route, initiator, target, suffix in (('secession', rt.sponsor, rt.natal, ''),
                                                      ('punitive', rt.natal, rt.sponsor, '_expedition')):
                rt.scopes['target_country'] = target
                possible = field(plays['dp_sb_klip_river_' + route + suffix], 'possible')
                self.assertFalse(rt.condition(possible, initiator))
                for party in (initiator, target):
                    party['vars'][f'sb_klip_river_{route}_active_var'] = 1
                self.assertEqual(tag in SPONSORS, rt.condition(possible, initiator), (tag, route))
            self.assertEqual(tag in SPONSORS, rt.condition(field(ai, 'possible'), rt.sponsor))

    def test_prewar_cancellation_does_not_fabricate_a_war_result(self):
        cancel = object_block(EFFECTS, 'sb_klip_river_cancel_punitive_delivery')
        self.assertNotIn('finalize_punitive_', cancel)
        self.assertNotIn('record_punitive_final_evidence', cancel)
        self.assertNotIn('outcome_delivery', cancel)
        self.assertIn('sb_klip_river_clear_punitive_runtime = yes', cancel)

    def test_terminal_cleanup_stops_pending_launch_retries(self):
        for route in ('secession', 'punitive'):
            with self.subTest(route=route):
                cleanup = object_block(EFFECTS, f'sb_klip_river_clear_{route}_runtime')
                natal = '\n'.join(nested_blocks(cleanup, 'c:NAL ?'))
                self.assertIn(f'remove_variable = sb_klip_river_{route}_delivery_pending_var', natal)

    def test_refugee_quota_preview_waits_for_the_destination_count(self):
        effect = object_block('common/scripted_effects/sb_natalia_colony_effects.txt',
                              'sb_klip_river_distribute_boer_emigrants')
        count = 'scope:sb_natal_refugee_non_ora_count'
        guards = [b for b in nested_blocks(effect, 'if')
                  if ('exists', count) in dict(expression(b))['limit']]
        self.assertEqual(1, len(guards))
        guard = guards[0]
        self.assertIn('divide = ' + count, guard)
        self.assertNotIn(count, effect.replace(guard, ''))


if __name__ == '__main__':
    unittest.main()
