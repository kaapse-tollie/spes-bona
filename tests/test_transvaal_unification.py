"""Run unity gates with the policy, relations and 36-month requirements met."""
import unittest

from tests.je_outcomes import outcome_field
from tests.test_bechuanaland_invalidation_and_power_bloc import Country, TriggerEvaluator, World
from tests.test_klip_river_colonial_delivery import expression
from tests.test_natal_zululand_gameplay_contract import object_block, shortest_named_block_containing
from tests.test_zulu_institutions_laws import child

JOURNALS = 'common/journal_entries/1-05_sb_transvaal_unity.txt'
TRIGGERS = 'common/scripted_triggers/sb_great_trek_triggers.txt'
EVENTS = 'events/sb_boer_conventions_events.txt'
UNITY_PATH = 'sb_open_trn_zpb_frontier_unity_path'


class UnityConditions(TriggerEvaluator):
    def _eval_item(self, key, value, world, scope, prev_scope=None):
        if key == 'sb_transvaal_unity_readiness':
            return self._eval_list(expression(object_block(TRIGGERS, key)), world, scope)
        if key == 'has_journal_entry':
            return False  # Direct addition to a country with no active unity entry.
        if key == 'has_modifier' and value == 'sb_boer_convention_slavery_moratorium':
            return False  # This unity fixture is after expiry. WP2 tests the active restriction.
        if key == 'has_law' and value == 'law_type:law_slave_trade':
            return False  # TRN banned slavery at Sand River.
        if key in ('government_legitimacy >=', 'ig:ig_intelligentsia', 'ig:ig_trade_unions',
                   'has_law', 'has_law_or_variant', 'sb_has_expanded_inboekstelsel_amendment',
                   'active_law:lawgroup_army_model', 'relations:root >=', 'root.gdp >',
                   'var:sb_transvaal_unity_progress >=', 'var:sb_zpb_unity_progress >='):
            return True
        return super()._eval_item(key, value, world, scope, prev_scope)

    def effects(self, nodes, world, scope):
        """Trace reachable effects, including hidden ones, without applying them."""
        for key, value in nodes:
            if key == 'if':
                if self._eval_list(dict(value)['limit'], world, scope):
                    yield from self.effects(value, world, scope)
            elif key == 'hidden_effect':
                yield from self.effects(value, world, scope)
            elif key.startswith('c:'):
                yield from self.effects(value, world, world.countries[key[2:]])
            elif key not in ('limit', 'name', 'default_option', 'custom_tooltip', 'ai_chance'):
                yield scope.tag, key, value


class TransvaalUnityTests(unittest.TestCase):
    def test_held_frontier_choice_rechecks_before_law_and_british_response(self):
        event = object_block(EVENTS, 'sb_boer_conventions.143')
        choice = expression(shortest_named_block_containing(event, 'option', 'sb_boer_conventions.143.b'))
        path = expression(object_block('common/scripted_effects/sb_treaty_effects.txt', UNITY_PATH))
        evaluator = UnityConditions()
        for subject in (None, 'TRN', 'ZPB'):
            with self.subTest(subject=subject):
                world = World({tag: Country(tag) for tag in ('TRN', 'ZPB', 'GBR')})
                trn = world.countries['TRN']
                if subject:
                    world.countries[subject].overlord = 'GBR'
                answer = list(evaluator.effects(choice, world, trn))
                effects = list(evaluator.effects(path, world, trn))
                cleanup = ('TRN', 'remove_variable', 'sb_zpb_lawlessness_pending_var')
                if subject:
                    self.assertEqual([cleanup], answer)
                    self.assertEqual([], effects)
                else:
                    self.assertIn(cleanup, answer)
                    self.assertIn(('TRN', UNITY_PATH, 'yes'), answer)
                    self.assertIn(('TRN', 'activate_law', 'law_type:law_discrete_inboekstelsel'), effects)
                    self.assertIn(('TRN', 'sb_queue_gbr_highveld_slavery_response', 'yes'), effects)
                    self.assertIn(('TRN', 'add_journal_entry', [('type', 'je_sb_zpb_unity')]), effects)
                    self.assertEqual([('TRN', 'sb_boer_conventions.145'), ('ZPB', 'sb_boer_conventions.146')],
                                     [(tag, dict(v)['id']) for tag, k, v in answer + effects if k == 'trigger_event'])

    def test_northern_compact_rechecks_at_delivery_and_answer(self):
        event = object_block(EVENTS, 'sb_boer_conventions.146')
        trigger = expression(child(event, 'trigger'))
        option = expression(child(event, 'option'))
        evaluator = UnityConditions()
        for subject in (None, 'TRN', 'ZPB'):
            with self.subTest(subject=subject):
                world = World({tag: Country(tag) for tag in ('TRN', 'ZPB', 'GBR')})
                zpb = world.countries['ZPB']
                self.assertTrue(evaluator._eval_list(trigger, world, zpb))
                if subject:
                    world.countries[subject].overlord = 'GBR'
                self.assertEqual(subject is None, evaluator._eval_list(trigger, world, zpb))
                effects = list(evaluator.effects(option, world, zpb))
                self.assertEqual([] if subject else [
                    ('ZPB', 'sb_ensure_live_boer_republic_compacts', 'yes'),
                    ('ZPB', 'change_relations', [('country', 'c:TRN'), ('value', '20')]),
                    ('TRN', 'change_relations', [('country', 'root'), ('value', '20')]),
                ], effects)

    def test_direct_additions_recheck_independence_even_when_possible_is_bypassed(self):
        for file, effect, route, partner in (
            ('sb_trek_migration', 'sb_found_lydenburg_republic', 'transvaal', 'LYD'),
            ('sb_treaty_effects', 'sb_open_trn_zpb_frontier_unity_path', 'zpb', 'ZPB'),
        ):
            source = object_block(f'common/scripted_effects/{file}.txt', effect)
            addition = shortest_named_block_containing(source, 'if', f'add_journal_entry = {{ type = je_sb_{route}_unity }}')
            gate = expression(child(addition, 'limit'))
            for subject in (None, 'TRN', partner):
                with self.subTest(route=route, subject=subject):
                    world = World({tag: Country(tag) for tag in ('TRN', partner, 'GBR')})
                    if subject:
                        world.countries[subject].overlord = 'GBR'
                    result = UnityConditions()._eval_list(gate, world, world.countries['TRN'])
                    self.assertEqual(subject is None, result)

    def test_only_independent_partners_can_progress_or_be_annexed(self):
        evaluator = UnityConditions()
        for route, partner in (('transvaal', 'LYD'), ('zpb', 'ZPB')):
            journal = object_block(JOURNALS, f'je_sb_{route}_unity')
            annex = child(outcome_field(journal, 'complete', 'effect'), 'if')
            self.assertIn(('annex_with_incorporation', f'c:{partner}'), expression(annex))
            gates = {
                'possible': child(journal, 'possible'),
                'pulse': child(child(journal, 'on_monthly_pulse'), 'limit'),
                'complete': outcome_field(journal, 'complete', 'trigger'),
                'annex_limit': child(annex, 'limit'),
                'invalid': outcome_field(journal, 'invalid', 'trigger'),
            }
            progress = f'sb_{route}_unity_progress'
            cleanup = outcome_field(journal, 'invalid', 'effect')
            self.assertIn('remove_variable = ' + progress, cleanup)
            if partner == 'ZPB':
                self.assertIn('remove_variable = sb_zpb_unity_active_var', cleanup)
            for case in ('independent', 'GBR', 'POR', 'TRN', 'absorbed', 'subject_owner'):
                world = World({tag: Country(tag) for tag in ('TRN', partner, 'GBR', 'POR', 'NAL')})
                trn = world.countries['TRN']
                trn.variables.update({progress, 'sb_zpb_unity_active_var'})
                world.countries['NAL'].overlord = 'GBR'  # Unrelated to either unity entry.
                if case == 'absorbed':
                    del world.countries[partner]
                    trn.owned_states['STATE_EAST_TRANSVAAL' if partner == 'LYD' else 'STATE_NORTHERN_TRANSVAAL'] = 1
                elif case == 'subject_owner':
                    trn.overlord = 'GBR'
                elif case != 'independent':
                    world.countries[partner].overlord = case
                with self.subTest(partner=partner, case=case):
                    passed = {name for name, gate in gates.items()
                              if evaluator._eval_list(expression(gate), world, trn)}
                    if case == 'independent':
                        self.assertEqual({'possible', 'pulse', 'complete', 'annex_limit'}, passed)
                    elif case == 'subject_owner':  # Paused, with its progress, until it is free again.
                        self.assertEqual({'annex_limit'}, passed)
                    else:
                        self.assertEqual({'invalid'}, passed)
