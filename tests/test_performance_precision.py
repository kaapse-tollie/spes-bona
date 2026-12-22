"""Source parity for the 30 October precision pass; visits are not engine timings.

Pre-pass fingerprints preserve complete predicates and native effect arguments.
The pulse interpreter records ordered native calls, not population-engine internals.
"""
from copy import deepcopy
from hashlib import sha256
from itertools import product
import unittest
from unittest.mock import patch

from tests.test_performance_pass import Runtime
from tests.test_zulu_court_politics import TRIGGERS, with_parameters
from tests.test_zulu_institutions_laws import ROOT, CMF, read, statements
from tools.check_override_inventory import find_object


CAPE = 'common/on_actions/sb_cape_on_action_handlers.txt'


def field(nodes, key):
    return next(value for name, _, value in nodes if name == key)


def definition(path, key, directive=None):
    return statements(find_object(read(ROOT, path), key, directive=directive))


def digest(value):
    return sha256(repr(value).encode()).hexdigest()


class PulseRuntime(Runtime):
    def __init__(self):
        super().__init__()
        self.operations = []
        self.pop_visits = 0
        protected = ('boer', 'cape_dutch', 'afrikaner', 'british', 'xhosa', 'nama', 'san', 'tswana', 'cape_malay',
                     'cape_creole', 'griqua', 'oorlam', 'baster', 'german', 'gujarati')
        self.cultures = {
            'cu:'+name: {'id': 'cu:'+name,
                        'groups': {'heritage_group_european'} if name in ('boer', 'cape_dutch', 'afrikaner', 'british', 'german') else set(),
                        'traits': {'heritage_british'} if name == 'british' else set()}
            for name in protected
        }
        self.religions = {name: {'traits': traits} for name, traits in (
            ('rel:protestant', set()), ('rel:catholic', set()), ('rel:sunni', {'heritage_islamic'}))}

    def ref(self, key, scope, prev=None):
        if key == 'ig:ig_rural_folk': return scope.get('rural_folk')
        if key == 'culture': return self.cultures[scope['culture']]
        if key == 'religion': return self.religions[scope['religion']]
        if key in self.cultures: return self.cultures[key]
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key == 'country_has_primary_culture': result = value in scope['primary_cultures']
            elif key == 'has_ideology': result = value.removeprefix('ideology:') in scope['ideologies']
            elif key == 'has_discrimination_trait_group': result = value in scope['groups']
            elif key == 'has_discrimination_trait': result = value in scope['traits']
            elif key == 'any_scope_pop':
                result = False
                for pop in scope['pops']:
                    self.pop_visits += 1
                    if self.condition(value, pop, scope):
                        result = True
                        break
            else: result = super().condition([(key, op, value)], scope, prev)
            if not result: return False
        return True

    def execute(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key in ('sb_save_local_settler_culture', 'sb_save_republican_culture'):
                file = 'sb_afrikaner_merger_effects' if key == 'sb_save_local_settler_culture' else 'sb_dutch_settler_effects'
                effect = definition(f'common/scripted_effects/{file}.txt', key)
                self.execute(with_parameters(effect, value), scope)
            elif key.startswith('cu:'):
                self.execute(value, self.ref(key, scope), scope)
            elif key == 'save_scope_as':
                self.scopes[value] = scope
            elif key == 'ig:ig_rural_folk':
                target = self.ref(key, scope, prev)
                if target is not None: self.execute(value, target, scope)
            elif key in ('every_scope_state', 'every_scope_pop'):
                limit = field(value, 'limit')
                body = [node for node in value if node[0] != 'limit']
                for item in scope['states' if key == 'every_scope_state' else 'pops']:
                    if key == 'every_scope_pop': self.pop_visits += 1
                    if self.condition(limit, item, scope): self.execute(body, item, scope)
            elif key in ('add_ideology', 'remove_ideology'):
                self.operations.append((key, value))
                if key == 'add_ideology': scope['ideologies'].add(value)
                else: scope['ideologies'].remove(value)
            elif key == 'change_pop_culture':
                target = self.ref(field(value, 'target'), scope)['id']
                self.operations.append((key, scope['id'], target, field(value, 'value')))
            else: raise AssertionError(key)


class MajorityRuntime(Runtime):
    def ref(self, key, scope, prev=None):
        constants = {'suppression_base_value': 5, 'bolstering_base_value': 10, 'acceptance_status_5': 80}
        if key in constants: return constants[key]
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key in ('is_being_suppressed', 'is_being_bolstered', 'culture_has_national_awakening'):
                result = scope.get(key, False) == (value == 'yes')
            elif key == 'has_technology_researched': result = value in scope.get('technologies', set())
            elif key == 'anzfp_is_active': result = self.anz_active == (value == 'yes')
            elif key == 'has_pop_culture': result = scope['culture']['id'] == value
            else: result = super().condition([(key, op, value)], scope, prev)
            if not result: return False
        return True


class PrecisionPerformanceTests(unittest.TestCase):
    def test_majority_scores_match_cmf_and_only_the_zero_radical_line_can_disappear(self):
        path = 'common/political_movements/zz_sb_cultural_majority_movement_override.txt'
        current = field(definition(path, 'movement_cultural_majority', 'REPLACE'), 'pop_support_weight')
        before = field(statements(find_object(
            read(CMF, 'common/political_movements/ycom_02_cultural_movement.txt'),
            'movement_cultural_majority', directive='REPLACE')), 'pop_support_weight')
        movement_sets = ([], ['movement_liberal'], ['movement_reactionary'], ['movement_fascist'],
                         ['movement_liberal', 'movement_fascist', 'movement_reactionary'],
                         ['movement_anti_communist'], ['movement_liberal', 'movement_anti_communist'])
        for fraction, movements, status, anz_active, pop_type in product(
                (-0.01, 0, 0.00001, 0.5, 1), movement_sets, (None, 'suppressed', 'bolstered'),
                (False, True), ('peasants', 'shopkeepers', 'officers')):
            country = {'movements': [{'type': name} for name in movements], 'technologies': {'pan-nationalism'}}
            pop = {'owner': country, 'is_pop_type': pop_type,
                   'strata': 'lower' if pop_type == 'peasants' else 'middle',
                   'state': {'is_incorporated': False}, 'pop_radical_fraction': fraction, 'pop_acceptance': 60,
                   'culture': {'id': 'british', 'culture_current_fervor': 55, 'culture_has_national_awakening': True}}
            a, b = MajorityRuntime(), MajorityRuntime()
            for runtime in (a, b):
                runtime.anz_active = anz_active
                if status is not None: runtime.scopes['political_movement'] = {'is_being_'+status: True}
            self.assertEqual(a.calc(before, pop), b.calc(current, pop))
            expected = [entry for entry in a.breakdown
                        if not (fraction == 0 and entry[0] == '"POP_RADICAL_MOVEMENT_LOSSES"')]
            self.assertEqual(expected, b.breakdown)
            if fraction == 0:
                # 1.15 adds an independent anti-communist scan even for non-radicals.
                # Only the radical-poaching scan is eliminated by SB's guard.
                anti_visits = next((i + 1 for i, name in enumerate(movements)
                                    if name == 'movement_anti_communist'), len(movements))
                self.assertEqual(anti_visits, b.visits)
                if movements: self.assertGreater(a.visits, b.visits)
            else: self.assertEqual(a.visits, b.visits)

    def test_nguni_formation_requires_all_eleven_gates(self):
        # The formation fixtures themselves use PulseRuntime during import.
        from tests.test_nguni_formation import ASSIMILATION, COMPLETED, NguniRuntime

        nodes = definition('common/country_formation/sb_formable_countries.txt', 'NGN')
        current = field(nodes, 'possible')
        self.assertEqual(11, len(current))
        self.assertEqual('a7d8cc7aed859f80a9f8e90a148b9ccfde79d8858a1e6e82ea10374f58f0baf7',
                         digest(sorted(current, key=repr)))
        for gates in product((False, True), repeat=12):
            (peace, no_play, founder, independent, law, receipt, eligible, fervour, territory, gathered,
             integrated, loyal) = gates
            rt = NguniRuntime('GZA' if founder else 'NGI')
            actor = rt.founder
            if eligible:
                actor['vars'].update(ASSIMILATION)
            else:
                actor['vars']['sb_gaza_shared_court_var'] = 1
            actor.update(is_at_war=not peace, is_active_in_diplomatic_play=not no_play)
            if not independent:
                actor['overlord'] = rt.country_for('GBR', alive=True)
            if not law:
                actor['laws'].clear()
            if receipt:
                actor['vars'][COMPLETED] = 1
            if not fervour:
                rt.fervor.clear()
            if not territory:
                rt.refs['s:STATE_EAST_TRANSVAAL']['states'].clear()
            if not gathered:
                rt.neighbour('XHO', primary_cultures={'cu:xhosa'})
            rt.country_for('MTB', alive=True, overlord=actor, primary_cultures={'cu:ndebele'},
                           liberty_desire=25 if loyal else 25.01,
                           is_subject_type='subject_type_vassal' if integrated else 'subject_type_tributary')
            self.assertEqual(all(gates), rt.condition(current, actor), gates)

    def test_frontier_law_checks_boer_republics_before_the_native_geography(self):
        nodes = definition('common/laws/00_sb_governance_principles.txt', 'law_frontier_colonization', 'REPLACE')
        alternatives = field(field(nodes, 'can_enact'), 'OR')
        before_klip = deepcopy(alternatives)
        field(before_klip[0][2], 'OR').remove(('country_definition', '=', 'cd:KLR'))
        branch = before_klip[0][2]
        i = branch.index(('sb_has_boer_or_afrikaner_primary', '=', 'yes'))
        branch[i] = ('country_has_primary_culture', '=', 'cu:boer')
        self.assertEqual('6eeaa6a9d20b7b9bb322734b255ac8e1b1c13d9398917d09477e1773740c0f17',
                         digest(sorted(before_klip, key=repr)))
        boer = alternatives[0][2]
        eligible = ('TRN', 'ZPB', 'LYD', 'NAL', 'KLR')
        for tag, culture in product((*eligible, 'CAP', 'FRA'), ('boer', 'afrikaner', 'cape_dutch', 'british')):
            actor = {'id': tag, 'primary_cultures': {'cu:'+culture}}
            self.assertEqual(culture in ('boer', 'afrikaner') and tag in eligible,
                             PulseRuntime().condition(boer, actor))

    def test_klip_spawn_replaces_inherited_resettlement_and_keeps_frontier(self):
        trigger = definition('common/scripted_triggers/sb_great_trek_triggers.txt',
                             'sb_can_use_frontier_colonization')
        law = definition('common/laws/00_sb_governance_principles.txt', 'law_frontier_colonization', 'REPLACE')
        spawn = definition('common/scripted_effects/sb_boer_commandant_effects.txt',
                           'sb_apply_boer_republic_spawn_setup')
        frontier = 'law_type:law_frontier_colonization'
        colonial_laws = {frontier, 'law_type:law_no_colonial_affairs', 'law_type:law_colonial_resettlement'}
        branches = [node for node in spawn if node[0] in ('if', 'else_if')
                    and any(key == 'activate_law' and law in colonial_laws for key, _, law in node[2])]
        with patch.dict(TRIGGERS, {'sb_can_use_frontier_colonization': trigger,
                                   'country_is_colonial_or_company': [('always', '=', 'no')]}):
            for inherited in colonial_laws:
                with self.subTest(inherited=inherited):
                    actor = {'id': 'KLR', 'primary_cultures': {'cu:boer'}, 'vars': {},
                             'states': [], 'laws': {inherited}}
                    runtime = PulseRuntime()
                    self.assertTrue(runtime.condition(field(law, 'can_enact'), actor))
                    actor['states'] = [{'state_region': 's:STATE_NATAL'}]
                    for effect, _, replacement in runtime.branches(branches, actor):
                        self.assertEqual('activate_law', effect)
                        actor['laws'] = {replacement}
                    self.assertEqual({frontier}, actor['laws'])

    def monthly(self):
        effects = field(definition(CAPE, 'sb_on_cape_monthly_pulse_country'), 'effect')
        current = next(node for node in effects if 'add_ideology' in repr(node)
                       and 'ideology_sb_settler_colonialist' in repr(node))
        before = deepcopy(current)
        limit = field(before[2], 'limit')
        limit.remove(next(node for node in limit if node[0] == 'ig:ig_rural_folk'))
        original_limit = deepcopy(limit)
        cultures = field(limit, 'OR')
        i = cultures.index(('sb_has_dutch_settler_primary', '=', 'yes'))
        cultures[i] = ('country_has_primary_culture', '=', 'cu:boer')
        self.assertEqual('3377e82295aff9a303c78476e94f4c6477f25b87d44f297565291eb37d8d77cc', digest(before))
        limit[:] = original_limit
        return before, current

    def test_monthly_keeps_ideology_operations_and_skips_completed_repairs(self):
        before, current = self.monthly()
        isolationist, settler = 'ideology_isolationist', 'ideology_sb_settler_colonialist'
        for culture, region, ideologies in product(
                ('british', 'anglo_african', 'boer', 'cape_dutch', 'afrikaner', 'french'),
                ('s:STATE_NATAL', 's:STATE_EASTERN_CAPE', 's:STATE_TRANSVAAL', 's:STATE_HOME_COUNTIES'),
                (None, set(), {isolationist}, {settler}, {isolationist, settler})):
            actor = {'id': 'CAP', 'primary_cultures': {'cu:'+culture},
                     'states': [{'state_region': region}],
                     'rural_folk': None if ideologies is None else {'ideologies': set(ideologies)}}
            a, b = PulseRuntime(), PulseRuntime()
            # A foreign root's qualifying state must not be borrowed by either body.
            a.scopes['root'] = b.scopes['root'] = {'id': 'GBR', 'states': [{'state_region': 's:STATE_CAPE_COLONY'}]}
            old_actor, new_actor = deepcopy(actor), deepcopy(actor)
            a.execute([before], old_actor)
            b.execute([current], new_actor)
            self.assertEqual(old_actor, new_actor)
            self.assertEqual(a.operations, b.operations)
            if ideologies == {settler}: self.assertEqual(0, b.visits)

    def test_yearly_precheck_optimisation_preserves_ordered_conversion_calls(self):
        current = definition(CAPE, 'sb_on_cape_yearly_pulse_country')
        before = deepcopy(current)
        loops = field(before, 'effect')[0][2]
        for key, _, body in loops:
            if key == 'every_scope_state':
                pop_filter = field(field(body, 'every_scope_pop'), 'limit')
                field(body, 'limit').append(('any_scope_pop', '=', deepcopy(pop_filter)))
        self.assertEqual('91737363f4d18a33455f9e73a105e54b404993bb65712564ca27ee33b8056f12', digest(before))
        sample = PulseRuntime()
        pops = [{'id': str(i), 'culture': culture, 'religion': religion}
                for i, (culture, religion) in enumerate(product(sample.cultures, sample.religions))]
        for tag, population, merged in product(('CAP', 'FRA'), ([], pops, list(reversed(pops))), (False, True)):
            actor = {'id': tag, 'states': [
                {'state_region': region, 'pops': deepcopy(population)} for region in
                ('s:STATE_CAPE_COLONY', 's:STATE_NATAL', 's:STATE_EASTERN_CAPE', 's:STATE_HEREROLAND')]}
            a, b = PulseRuntime(), PulseRuntime()
            if merged:
                a.global_vars['sb_afrikaner_merger_done'] = b.global_vars['sb_afrikaner_merger_done'] = True
            a.execute(field(before, 'effect'), deepcopy(actor))
            b.execute(field(current, 'effect'), deepcopy(actor))
            self.assertEqual(a.operations, b.operations)
            self.assertLessEqual(b.pop_visits, a.pop_visits)
            if tag == 'CAP' and population:
                self.assertTrue(b.operations)
                self.assertLess(b.pop_visits, a.pop_visits)
                self.assertTrue(all(call[3] == '0.02' for call in b.operations))
                german = next(p['id'] for p in population
                              if p['culture'] == 'cu:german' and p['religion'] == 'rel:protestant')
                self.assertEqual({call[2] for call in b.operations if call[1] == german},
                                 {'cu:afrikaner' if merged else 'cu:cape_dutch'})
                protected = {p['id'] for p in population if p['culture'] in
                             ('cu:boer', 'cu:cape_dutch', 'cu:afrikaner') and p['religion'] == 'rel:protestant'}
                self.assertFalse(any(call[1] in protected for call in b.operations))


if __name__ == '__main__':
    unittest.main()
