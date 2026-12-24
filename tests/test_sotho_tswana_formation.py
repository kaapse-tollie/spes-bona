"""Exercise STA formation, naming, cultural synthesis and the Zoutpansberg guards."""
from itertools import product
import unittest

from tests.je_outcomes import outcome_nodes
from tests.test_v022a_culture_split import SettlerRuntime, totals
from tests.test_v022a_flags import FlagRuntime, FORMED, NAMES
from tests.test_v022b_pillars_1_to_3 import direct, nested
from tests.test_v022b_union_and_federation import SettlementRuntime
from tests.test_zulu_court_politics import definitions, with_parameters
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import GAME, ROOT, statements


EFFECTS = definitions('common/scripted_effects/sb_bst_effects.txt')
WARBANDS = {key: nodes for key, nodes in definitions('common/scripted_effects/sb_native_conscription.txt').items()
            if key.startswith('sb_end_native_warbands')}
TIERS = [*(f'native_conscription_{n}' for n in range(1, 13)), 'sb_native_conscription_MTB']
TRIGGERS = definitions('common/scripted_triggers/sb_bst_triggers.txt')
UPLIFTS = {key.removeprefix(prefix).upper(): nodes for source, prefix in (('bst', 'sb_sta_uplift_'), ('nguni', 'sb_nguni_uplift_'))
           for key, nodes in definitions(f'common/decisions/sb_{source}_decisions.txt').items()
           if key.startswith(prefix)}
TRIGGERS['sb_has_land_connection_to_root'] = block(
    'common/scripted_triggers/sb_nguni_triggers.txt', 'sb_has_land_connection_to_root')
STA = block('common/country_formation/sb_formable_countries.txt', 'STA')
POSSIBLE = field(STA, 'possible')
JOURNAL = block('common/journal_entries/1-07_sb_bst_frontier.txt', 'je_sb_sotho_tswana_nation')
OUTCOME = outcome_nodes(JOURNAL, 'complete')
COMPLETION = field(OUTCOME, 'effect')
COMPLETED = 'sb_sotho_tswana_nation_completed_var'
SUPREMACY = 'law_type:law_national_supremacy'
CORES = ('VRYSTAAT', 'DRAKENSBERG', 'TRANSVAAL')
CLIENTS = {'TSW': 'cu:tswana', 'PDI': 'cu:pedi'}
ANNEXABLE = ('vassal', 'puppet')
OTHER_LEVEL_ONE = ('crown_land', 'colony', 'sb_responsible_colony', 'sb_responsible_colony_monarchy',
                   'sb_boer_confederal_partner', 'sb_zulu_chiefdoms', 'sb_confederal_state')
LEVEL_TWO = ('tributary', 'protectorate', 'dominion', 'chartered_company', 'personal_union')
PACT = {'unrecognized': 'tributary', 'recognized': 'protectorate'}
# Vanilla 1.15.3 common/country_ranks.
RANKS = {'unrecognized_power': 1, 'insignificant_power': 2, 'unrecognized_regional_power': 3,
         'minor_power': 4, 'unrecognized_major_power': 5, 'major_power': 6, 'great_power': 7}
EVENT = 'sb_boer_republics.110'
FOUND = 'sb_found_zoutpansberg_republic'
BIRTH = 'sb_formation.010'
SYNTHESIS = 'sb_sta_apply_birth_of_new_nation_synthesis'
FIRED = 'sb_sta_birth_of_new_nation_fired_var'


class FormationRuntime(SettlementRuntime):
    def __init__(self):
        super().__init__()
        self.triggers.update(TRIGGERS)
        self.fervor = {}
        self.pacts = []
        self.changes = []
        self.relations = {}
        self.calls = []

    def bst(self, recognition, rank=None):
        rank = rank or ('unrecognized_regional_power' if recognition == 'unrecognized' else 'minor_power')
        self.scopes['root'] = self.country_for('BST', alive=True, is_country_type=recognition,
                                              country_rank=rank, laws={SUPREMACY})
        return self.scopes['root']

    def client(self, tag, kind='decentralized', rank='unrecognized_power', **fields):
        # Rank is evaluated after a decentralised client becomes unrecognised.
        client = self.country_for(tag, alive=True, is_country_type=kind, country_rank=rank,
                                  primary_cultures={CLIENTS[tag]}, **fields)
        client['states'].append({'owner': client, 'land': self.scopes['root'], 'vars': {}})
        return client

    def uplift(self, tag):
        decision = UPLIFTS[tag]
        root = self.scopes['root']
        self.scopes = {'root': root}
        if not self.condition(field(decision, 'is_shown'), root):
            return 'hidden'
        if not self.condition(field(decision, 'possible'), root):
            return 'blocked'
        self.effect(field(decision, 'when_taken'), root)
        return 'taken'

    def subjects(self, country):
        for name, actor in self.refs.items():
            if name.startswith('c:') and actor.get('alive') and actor.get('overlord') is country:
                yield actor
                yield from self.subjects(actor)

    def ref(self, key, scope, prev=None):
        if key == 'root':
            return self.scopes['root']
        if key == 'culture_current_fervor':
            return self.fervor.get(scope, 0)
        if key == 'country_rank':
            return RANKS[scope[key]]
        if key.startswith('rank_value:'):
            return RANKS[key.removeprefix('rank_value:')]
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key == 'save_temporary_scope_as':
                self.scopes[value] = scope
                continue
            elif key == 'is_land_adjacent_to_state':
                passed = self.ref(value, scope)['land'] is scope
            elif key == 'any_subject_or_below':
                passed = any(self.condition(value, subject, scope) for subject in self.subjects(scope))
            elif key == 'any_direct_subject':
                passed = any(self.condition(value, actor, scope) for actor in self.refs.values()
                             if actor.get('overlord') is scope)
            elif key == 'country_has_primary_culture':
                passed = value in scope.get('primary_cultures', ())
            elif key == 'has_technology_researched':
                passed = value in scope['technologies']
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key in EFFECTS:
                self.effect(EFFECTS[key], scope, prev)
            elif key in WARBANDS:
                body = WARBANDS[key]
                self.effect(with_parameters(body, value) if isinstance(value, list) else body, scope, prev)
            elif key == 'save_temporary_scope_as':
                self.scopes[value] = scope
            elif key == 'custom_tooltip':
                continue
            elif key == 'hidden_effect':
                self.effect(value, scope, prev)
            elif key == 'root':
                self.effect(value, self.scopes['root'], scope)
            elif key == 'create_diplomatic_pact':
                client = self.ref(field(value, 'country'), scope, prev)
                self.pacts.append((scope['id'], client['id'], field(value, 'type')))
                if client.get('reject_pact'):
                    continue
                # Vanilla 1.15.3 common/defines/00_defines.txt, INITIAL_LIBERTY_DESIRE.
                client.update(overlord=scope, is_subject_type='subject_type_' + field(value, 'type'),
                              liberty_desire=50)
            elif key == 'change_relations':
                target = self.ref(field(value, 'country'), scope, prev)
                pair = frozenset((scope['id'], target['id']))
                self.relations[pair] = self.relations.get(pair, 0) + int(field(value, 'value'))
            elif key == FOUND:
                self.calls.append(scope['id'])
            else:
                if key == 'change_subject_type':
                    self.changes.append((scope['id'], value))
                super().effect([node], scope, prev)


class NationalismTests(unittest.TestCase):
    def test_bst_can_see_nationhood_before_independence_or_control_of_vrystaat(self):
        shown = field(JOURNAL, 'is_shown_when_inactive')
        possible = field(JOURNAL, 'possible')
        for tag, formed, completed in product(('BST', 'ZUL', 'STA'), (False, True), (False, True)):
            rt = FormationRuntime()
            actor = rt.scopes['root'] = rt.country_for(tag, alive=True)
            if formed:
                rt.country_for('STA', alive=True)
            if completed:
                actor['vars'][COMPLETED] = 1
            for subject, owns in product((False, True), repeat=2):
                actor['overlord'] = rt.country_for('GBR') if subject else None
                actor['owns_entire_state_region'] = {'STATE_VRYSTAAT'} if owns else set()
                self.assertEqual(tag == 'BST' and not formed and not completed, rt.condition(shown, actor))
                self.assertEqual(tag == 'BST' and not subject and owns, rt.condition(possible, actor))

    def test_completion_only_unlocks_free_individual_decisions(self):
        self.assertEqual([('set_variable', '=', COMPLETED),
                          ('custom_tooltip', '=', 'sb_bst_unlock_uplift_decisions_tt')], COMPLETION)
        self.assertEqual({'TSW', 'PDI', 'NGI', 'XHO', 'MSK', 'MTB'}, set(UPLIFTS))
        for tag, decision in UPLIFTS.items():
            self.assertCountEqual(['is_shown', 'possible', 'when_taken', 'ai_chance'], [k for k, _, _ in decision])
            action = field(decision, 'when_taken')
            self.assertEqual(['custom_tooltip', 'hidden_effect'], [k for k, _, _ in action])
            target, = field(action, 'hidden_effect')
            self.assertEqual(('c:' + tag, '?='), target[:2])
            self.assertEqual(1, len(target[2]))
            self.assertEqual('100', field(field(decision, 'ai_chance'), 'value'))

    def test_borders_breakaways_and_formation_persistence(self):
        for actor, tag, route in product(('BST', 'STA'), CLIENTS, ('land', 'sea', 'subject', 'indirect', 'foreign')):
            rt = FormationRuntime()
            bst = rt.bst('unrecognized')
            target = rt.client(tag)
            self.assertEqual('hidden', rt.uplift(tag))
            rt.effect(COMPLETION, bst)
            self.assertEqual([], rt.pacts)
            bst['id'] = actor
            via = rt.country_for('VIA', alive=True)
            if route == 'subject':
                via['overlord'] = bst
            elif route == 'indirect':
                via['overlord'] = rt.country_for('MID', alive=True, overlord=bst)
            if route != 'land':
                target['states'][0].update(land=via, sea=bst)
            eligible = route in ('land', 'subject', 'indirect')
            self.assertEqual('taken' if eligible else 'blocked', rt.uplift(tag), (actor, tag, route))
            self.assertEqual([(actor, tag, 'tributary')] if eligible else [], rt.pacts)
            if eligible:
                self.assertEqual('hidden', rt.uplift(tag))
                del target['overlord']
                self.assertEqual('hidden', rt.uplift(tag))

    def test_corridor_reservations_defer_only_tsw(self):
        for actor, key in (
            ('container', 'sb_bechuanaland_corridor_state'), ('global', 'sb_bechuanaland_corridor_open_global_var'),
            ('CAP', 'total_launch_lease'), ('CAP', 'warren_boer_victory_event_pending'),
            ('GBR', 'warren_direct_launch_lease'), ('GBR', 'warren_proxy_launch_lease'),
            ('SWA', 'proxy_launch_lease'), ('lord', 'direct_launch_lease'),
        ):
            rt = FormationRuntime()
            bst = rt.bst('unrecognized')
            for tag in CLIENTS:
                rt.client(tag)
            rt.effect(COMPLETION, bst)
            if actor in ('container', 'global'):
                flags = rt.containers if actor == 'container' else rt.global_vars
            else:
                country = rt.country_for(actor, alive=True)
                if actor == 'lord':
                    rt.country_for('SWA', alive=True, overlord=country)
                flags = country['vars']
                key = 'sb_bechuanaland_' + key + '_var'
            flags[key] = 1
            self.assertEqual('blocked', rt.uplift('TSW'), key)
            self.assertEqual('taken', rt.uplift('PDI'))
            flags.clear()
            self.assertEqual('taken', rt.uplift('TSW'))

    def test_completion_and_uplift_do_not_require_regional_power_rank(self):
        trigger = field(OUTCOME, 'trigger')
        self.assertEqual([], list(nested(EFFECTS['sb_bst_centralize_sotho_tswana_client'], 'can_have_as_subject')))
        for rank in RANKS:
            recognition = 'unrecognized' if rank.startswith('unrecognized_') else 'recognized'
            rt = FormationRuntime()
            bst = rt.bst(recognition, rank)
            bst.update(owns_entire_state_region={'STATE_VRYSTAAT', 'STATE_DRAKENSBERG'},
                       technologies={'nationalism'})
            clients = [rt.client(tag) for tag in CLIENTS]
            bst['overlord'] = rt.country_for('GBR', alive=True)
            self.assertFalse(rt.condition(trigger, bst), rank)
            self.assertEqual(1, len(direct(JOURNAL, 'outcome')))  # Subjection never fails the movement.
            del bst['overlord']
            self.assertTrue(rt.condition(trigger, bst), rank)
            rt.effect(COMPLETION, bst)
            self.assertEqual([], rt.pacts)
            for tag in CLIENTS:
                self.assertEqual('taken', rt.uplift(tag))
            self.assertEqual([('BST', tag, PACT[recognition]) for tag in CLIENTS], rt.pacts, rank)
            self.assertEqual({}, rt.relations, rank)
            for client in clients:
                self.assertEqual('unrecognized', client['is_country_type'])
                self.assertEqual(50, client['liberty_desire'])

    def test_new_pacts_use_vanilla_liberty_desire_and_bst_recognition(self):
        for nodes in [EFFECTS['sb_bst_centralize_sotho_tswana_client'], *(UPLIFTS[t] for t in CLIENTS)]:
            for key in ('add_liberty_desire', 'change_relations', 'add_treasury'):
                self.assertEqual([], list(nested(nodes, key)))
        for recognition, pact in PACT.items():
            rt = FormationRuntime()
            bst = rt.bst(recognition)
            clients = [rt.client(tag) for tag in CLIENTS]
            rt.effect(COMPLETION, bst)
            self.assertIn(COMPLETED, bst['vars'])
            for tag in CLIENTS:
                self.assertEqual('taken', rt.uplift(tag))
            self.assertEqual([('BST', tag, pact) for tag in CLIENTS], rt.pacts)
            self.assertEqual({}, rt.relations)
            self.assertEqual([], rt.changes)
            for client in clients:
                self.assertEqual('unrecognized', client['is_country_type'])
                self.assertEqual(50, client['liberty_desire'])

    def test_neutral_friendly_and_hostile_relations_survive_new_and_existing_pacts(self):
        for recognition, existing, score in product(PACT, (False, True), (0, 38, -41)):
            rt = FormationRuntime()
            bst = rt.bst(recognition)
            for tag in CLIENTS:
                client = rt.client(tag)
                if existing:
                    client.update(overlord=bst, is_subject_type='subject_type_dominion')
                rt.relations[frozenset(('BST', tag))] = score
            before = rt.relations.copy()
            rt.effect(COMPLETION, bst)
            for tag in CLIENTS:
                self.assertEqual('hidden' if existing else 'taken', rt.uplift(tag))
            self.assertEqual(before, rt.relations, (recognition, existing, score))

    def test_failed_pact_rolls_back_only_the_affected_client(self):
        rt = FormationRuntime()
        bst = rt.bst('unrecognized', 'unrecognized_power')
        tsw = rt.client('TSW', reject_pact=True)
        pdi = rt.client('PDI')
        rt.effect(COMPLETION, bst)
        for tag in CLIENTS:
            self.assertEqual('taken', rt.uplift(tag))
        self.assertEqual([('BST', tag, 'tributary') for tag in CLIENTS], rt.pacts)
        self.assertEqual('decentralized', tsw['is_country_type'])
        self.assertEqual('unrecognized', pdi['is_country_type'])
        self.assertEqual({}, rt.relations)

    def test_native_warbands_ends_with_the_uplift_and_survives_a_rejected_pact(self):
        for tier in TIERS:
            rt = FormationRuntime()
            bst = rt.bst('unrecognized', 'unrecognized_power')
            tsw = rt.client('TSW', reject_pact=True, modifiers={tier: 1, 'kept': 1})
            pdi = rt.client('PDI', modifiers={tier: 1, 'kept': 1})
            rt.effect(COMPLETION, bst)
            for tag in CLIENTS:
                self.assertEqual('taken', rt.uplift(tag))
            self.assertEqual({tier, 'kept'}, set(tsw['modifiers']), tier)
            self.assertEqual({'kept'}, set(pdi['modifiers']), tier)
        if GAME:
            native = (GAME / 'common/static_modifiers/06_conscription_modifiers.txt').read_text(encoding='utf-8-sig')
            self.assertEqual(TIERS[:-1], [name for name, _, _ in statements('x = {\n' + native + '\n}')
                                          if name.startswith('native_conscription_')])

    def test_only_mismatched_level_two_clients_change_type(self):
        for recognition, tag, old in product(PACT, CLIENTS, ANNEXABLE + OTHER_LEVEL_ONE + LEVEL_TWO):
            with self.subTest(recognition=recognition, tag=tag, old=old):
                rt = FormationRuntime()
                bst = rt.bst(recognition)
                client = rt.country_for(tag, alive=True, overlord=bst, is_country_type='recognized',
                                        country_rank='insignificant_power', primary_cultures={'cu:zulu'},
                                        is_subject_type='subject_type_' + old, liberty_desire=73)
                rt.effect(COMPLETION, bst)
                self.assertEqual('hidden', rt.uplift(tag))
                self.assertEqual([], rt.changes)
                rt.effect(EFFECTS['sb_bst_centralize_sotho_tswana_client'], client)
                new = PACT[recognition] if old in LEVEL_TWO else old
                self.assertEqual([], rt.pacts)
                self.assertEqual([] if old == new else [(tag, 'subject_type_' + new)], rt.changes)
                self.assertEqual({}, rt.relations)
                self.assertEqual('recognized', client['is_country_type'])
                self.assertEqual(73, client['liberty_desire'])

    def test_dead_foreign_and_indirect_clients_receive_no_pact_or_relations(self):
        for recognition, tag, case in product(PACT, CLIENTS, ('dead', 'foreign', 'indirect')):
            rt = FormationRuntime()
            bst = rt.bst(recognition)
            client = rt.country_for(tag, alive=case != 'dead', is_country_type='unrecognized')
            if case != 'dead':
                lord = rt.country_for('CAP')
                if case == 'indirect':
                    lord['overlord'] = bst
                client.update(overlord=lord, is_subject_type='subject_type_dominion')
            rt.effect(COMPLETION, bst)
            self.assertEqual('hidden', rt.uplift(tag))
            self.assertEqual(([], [], {}), (rt.pacts, rt.changes, rt.relations), (recognition, tag, case))


class FormationTests(unittest.TestCase):
    def setUp(self):
        self.rt = FormationRuntime()
        self.bst = self.rt.bst('unrecognized')
        self.rt.fervor['cu:sotho'] = 25
        self.bst['vars'][COMPLETED] = 1
        for region in CORES:
            self.rt.refs['s:STATE_' + region] = {'states': [{'owner': self.bst}]}

    def test_national_supremacy_is_required_at_completion_and_again_at_formation(self):
        self.bst.update(owns_entire_state_region={'STATE_VRYSTAAT', 'STATE_DRAKENSBERG'},
                        technologies={'nationalism'})
        completion = field(OUTCOME, 'trigger')
        self.assertTrue(self.rt.condition(completion, self.bst))
        self.assertTrue(self.rt.condition(POSSIBLE, self.bst))
        self.bst['laws'] = {'law_type:law_racial_segregation'}
        self.assertFalse(self.rt.condition(completion, self.bst))
        self.assertFalse(self.rt.condition(POSSIBLE, self.bst))
        self.bst['laws'] = {SUPREMACY}
        self.bst['technologies'].clear()
        self.assertFalse(self.rt.condition(completion, self.bst))

    def test_fervour_of_any_one_constituent_or_combined_culture_only_gates_formation(self):
        self.bst.update(owns_entire_state_region={'STATE_VRYSTAAT', 'STATE_DRAKENSBERG'},
                        technologies={'nationalism'})
        cultures = {'cu:sotho', 'cu:tswana', 'cu:pedi', 'cu:sotho_tswana'}
        self.rt.fervor = dict.fromkeys(cultures, 24.99)
        self.rt.fervor['cu:zulu'] = 100
        self.assertTrue(self.rt.condition(field(OUTCOME, 'trigger'), self.bst))
        self.assertFalse(self.rt.condition(POSSIBLE, self.bst))
        for culture, amount in product(cultures, (25, 50)):
            self.rt.fervor[culture] = amount
            self.assertTrue(self.rt.condition(POSSIBLE, self.bst), (culture, amount))
            self.rt.fervor[culture] = 24.99

    def test_state_count_guards_and_tooltips(self):
        regions = CORES + ('BOTSWANA', 'BECHUANALAND', 'NORTHERN_TRANSVAAL', 'EAST_TRANSVAAL', 'GRIQUALAND_WEST')
        self.assertCountEqual(['STATE_' + name for name in regions], [k for k, _, _ in field(STA, 'states')])
        self.assertEqual(['0.375'], direct(STA, 'required_states_fraction'))
        guards = statements("""possible = {
            is_at_war = no
            country_definition = cd:BST
            is_subject = no
            has_law = law_type:law_national_supremacy
        }""")
        self.assertCountEqual(guards, [n for n in POSSIBLE if n[0] != 'custom_tooltip'])
        tips = {field(t, 'text'): [n for n in t if n[0] != 'text'] for t in direct(POSSIBLE, 'custom_tooltip')}
        self.assertEqual([('is_active_in_diplomatic_play', '=', 'no')], tips['sb_nguni_no_diplomatic_play_tt'])
        self.assertEqual([('has_variable', '=', COMPLETED)], tips['sb_sotho_tswana_nation_completed_tt'])
        self.assertNotIn('sb_sta_settlements_resolved_tt', tips)
        self.assertIn('sb_sta_culture_fervor_tt', tips)
        checks = {f'sb_sta_controls_{r.lower()}': '_direct_or_level_one_subject' for r in CORES}
        checks.update({f'sb_sta_{tag.lower()}_integrated': '' for tag in CLIENTS})
        for key, suffix in checks.items():
            self.assertEqual([(key + suffix, '=', 'yes')], tips[key + '_tt'])
        self.assertIn('sb_formation_subject_liberty_desire_tt', tips)
        self.assertEqual(len(checks) + 4, len(direct(POSSIBLE, 'custom_tooltip')))
        annexable = TRIGGERS['sb_is_annexable_level_one_subject_of_root']
        self.assertCountEqual(['subject_type_' + t for t in ANNEXABLE], nested(annexable, 'is_subject_type'))
        self.assertNotIn('subject_type_tributary', str(STA))
        self.assertNotIn('subject_type_protectorate', str(STA))

    def test_story_markers_do_not_block_otherwise_valid_sta_formation(self):
        self.rt.global_vars['sb_bechuanaland_corridor_watch_global_var'] = 1
        self.rt.containers['sb_martinus_coercive_generation_state'] = {}
        self.bst['vars'].update(sb_bst_cap_disarmament_pending_var=1, sb_bst_cap_disarmament_wait_var=1,
                                sb_bst_gun_war_play_scope=1, sb_bst_cap_annexation_crisis_var=1)
        self.assertTrue(self.rt.condition(POSSIBLE, self.bst))

    def test_entire_core_region_including_every_split_owner(self):
        self.assertTrue(self.rt.condition(POSSIBLE, self.bst))
        foreign = self.rt.country_for('GBR', alive=True)
        subject = self.rt.country_for('TSW', alive=True, primary_cultures={'cu:tswana'})
        decentralised = self.rt.country_for('WBL', alive=True, is_country_type='decentralized')
        for region in CORES:
            gate = TRIGGERS[f'sb_sta_controls_{region.lower()}_direct_or_level_one_subject']
            states = self.rt.refs['s:STATE_' + region]['states']
            for owners in ([], [foreign], [self.bst, foreign], [self.bst, decentralised]):
                states[:] = [{'owner': owner} for owner in owners]
                self.assertFalse(self.rt.condition(gate, self.bst), region)
            for kind, lord, split in product(ANNEXABLE + LEVEL_TWO + OTHER_LEVEL_ONE,
                                             (self.bst, foreign), (True, False)):
                subject.update(overlord=lord, is_subject_type='subject_type_' + kind)
                states[:] = [{'owner': subject}] + ([{'owner': self.bst}] if split else [])
                self.assertEqual(kind in ANNEXABLE and lord is self.bst, self.rt.condition(gate, self.bst),
                                 (region, kind, lord['id'], split))
            states[:] = [{'owner': self.bst}]

    def test_whole_and_split_cores_require_a_formation_primary_culture(self):
        cases = (('MTB', {'cu:ndebele'}, False), ('CAP', {'cu:anglo_african'}, False),
                 ('ZUL', {'cu:zulu'}, False), ('TSW', {'cu:tswana'}, True),
                 ('PDI', {'cu:pedi'}, True), ('ZUL', {'cu:zulu', 'cu:sotho'}, True))
        for region, kind, split, (tag, cultures, counts) in product(CORES, ANNEXABLE, (False, True), cases):
            subject = self.rt.country_for(tag, alive=True, overlord=self.bst, primary_cultures=cultures,
                                          is_subject_type='subject_type_' + kind)
            core = self.rt.refs['s:STATE_' + region]
            core['states'] = [{'owner': subject}] + ([{'owner': self.bst}] if split else [])
            self.assertEqual(counts, self.rt.condition(TRIGGERS['sb_sta_controls_core_region'], core),
                             (region, kind, split, tag, cultures))

    def test_each_living_client_must_be_direct_and_annexable_even_outside_the_cores(self):
        other = self.rt.country_for('CAP', alive=True, overlord=self.bst)
        for tag, culture in CLIENTS.items():
            branches = field(TRIGGERS[f'sb_sta_{tag.lower()}_integrated'], 'OR')
            live_check = [('is_country_alive', '=', 'yes'), ('sb_is_sta_annexable_level_one_subject_of_root', '=', 'yes')]
            self.assertIn(('c:' + tag, '?=', live_check), branches)
            client = self.rt.country_for(tag, alive=False, primary_cultures={culture})
            self.assertTrue(self.rt.condition(POSSIBLE, self.bst))
            client['alive'] = True
            self.assertFalse(self.rt.condition(POSSIBLE, self.bst))
            for kind, lord in product(ANNEXABLE + LEVEL_TWO + OTHER_LEVEL_ONE, (self.bst, other)):
                client.update(overlord=lord, is_subject_type='subject_type_' + kind,
                              liberty_desire=25 if kind in ANNEXABLE else 0)
                self.assertEqual(kind in ANNEXABLE and lord is self.bst, self.rt.condition(POSSIBLE, self.bst),
                                 (tag, kind, lord['id']))
            client.update(overlord=self.bst, is_subject_type='subject_type_vassal', primary_cultures={'cu:zulu'})
            self.assertFalse(self.rt.condition(POSSIBLE, self.bst), tag)
            client['alive'] = False

    def test_liberty_limit_includes_unnamed_targets_but_excludes_foreign_cultures_and_indirect_subjects(self):
        for kind, culture in product(ANNEXABLE, ('cu:sotho', 'cu:pedi', 'cu:tswana')):
            other = self.rt.country_for('CAP', alive=True, overlord=self.bst, is_subject_type='subject_type_puppet',
                                        primary_cultures={'cu:zulu'}, liberty_desire=99)
            targets = [self.rt.country_for(tag, alive=True, overlord=self.bst, is_subject_type='subject_type_' + kind,
                                           primary_cultures={culture}, liberty_desire=25) for tag in (*CLIENTS, 'TST')]
            self.assertTrue(self.rt.condition(POSSIBLE, self.bst))
            for actor in targets:
                actor['liberty_desire'] = 25.01
                self.assertFalse(self.rt.condition(POSSIBLE, self.bst), (actor['id'], kind, culture))
                actor['liberty_desire'] = 25
            targets[-1].update(overlord=other, liberty_desire=99)
            self.assertTrue(self.rt.condition(POSSIBLE, self.bst))

    def test_split_transvaal_after_nationalism_and_recognition(self):
        del self.bst['vars'][COMPLETED]
        tsw, pdi = [self.rt.client(tag) for tag in CLIENTS]
        self.rt.refs['s:STATE_TRANSVAAL']['states'].append({'owner': tsw})
        self.rt.effect(COMPLETION, self.bst)
        self.assertFalse(self.rt.condition(POSSIBLE, self.bst))
        for tag in CLIENTS:
            self.assertEqual('taken', self.rt.uplift(tag))
        self.assertFalse(self.rt.condition(POSSIBLE, self.bst))
        self.bst['is_country_type'] = 'recognized'
        tsw['is_subject_type'] = 'subject_type_puppet'
        pdi['is_subject_type'] = 'subject_type_protectorate'
        self.assertFalse(self.rt.condition(POSSIBLE, self.bst))
        pdi['is_subject_type'] = 'subject_type_crown_land'
        self.assertFalse(self.rt.condition(POSSIBLE, self.bst))
        pdi['is_subject_type'] = 'subject_type_puppet'
        self.assertFalse(self.rt.condition(POSSIBLE, self.bst))
        pdi['liberty_desire'] = tsw['liberty_desire'] = 25
        self.assertTrue(self.rt.condition(POSSIBLE, self.bst))


class NameRuntime(FlagRuntime):
    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key == 'any_primary_culture':
                passed = any(self.condition(value, culture, scope) for culture in scope['primary'])
            elif key == 'has_discrimination_trait_group':
                passed = value in scope['groups']
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True


class CountryNameTests(unittest.TestCase):
    def test_only_four_subject_types_with_a_european_direct_overlord_get_the_easter_egg(self):
        normal = (0, 'dyn_c_sb_ntswanatsatsi')
        special = (100, 'dyn_c_sb_bophuthasothotswana')
        names = direct(block(NAMES, 'STA'), 'dynamic_country_name')
        self.assertEqual(2, len(names))
        for rule in names:
            self.assertEqual('yes', field(rule, 'is_main_tag_only'))
            self.assertEqual(field(rule, 'name') + '_adj', field(rule, 'adjective'))
        egg, = (rule for rule in names if field(rule, 'name') == special[1])
        actor = field(field(egg, 'trigger'), 'scope:actor')
        self.assertIn(('is_subject', '=', 'yes'), actor)
        self.assertIn(('overlord', '?=', field(actor, 'overlord')), actor)
        rt = NameRuntime()
        sta = rt.country_for('STA')
        self.assertEqual(normal, rt.select(NAMES, 'STA', sta))
        european = rt.country_for('GBR')
        african = rt.country_for('ZUL')
        african.update(primary=[{'groups': {'heritage_group_african'}}], overlord=european)
        european['primary'] = african['primary'] + [{'groups': {'heritage_group_european'}}]
        for kind, lord in product(ANNEXABLE + OTHER_LEVEL_ONE + LEVEL_TWO, (european, african, None)):
            sta.update(subject='subject_type_' + kind, overlord=lord)
            eligible = kind in ('vassal', 'puppet', 'crown_land', 'colony') and lord is european
            self.assertEqual(special if eligible else normal, rt.select(NAMES, 'STA', sta),
                             (kind, lord and lord['id']))


class SynthesisRuntime(SettlerRuntime):
    """Extend the merger fixture to partial conversion in the forming country's states."""
    def __init__(self):
        super().__init__()
        self.tips = []

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == 'custom_tooltip':
                # A wrapper shows its line and applies its effects once. A bare key only shows a line.
                wrapped = isinstance(value, list)
                self.tips.append(field(value, 'text') if wrapped else value)
                if wrapped:
                    self.effect([n for n in value if n[0] != 'text'], scope, prev)
            elif key == 'every_scope_state':
                for state in scope['states']:
                    self.effect(value, state, scope)
            elif key == 'state_region':
                self.effect(value, scope['state_region'], scope)
            elif key == 'change_pop_culture':
                size = int(scope['total_size'] * float(field(value, 'value')))
                scope['total_size'] -= size
                self.add_pop(scope['state'], size, field(value, 'target'), scope['is_pop_type'])
            elif key == 'sb_refresh_owned_state_names':
                scope['renamed_for'] = set(scope['cultures'])
            else:
                super().effect([node], scope, prev)


class BirthOfANationTests(unittest.TestCase):
    def test_generic_unification_excludes_sb_nations_and_preserves_vanilla(self):
        relative = 'events/misc_unifications.txt'
        self.assertTrue((ROOT / relative).is_file(), 'The Vanilla formation.17 override is missing')
        generic = block(relative, 'formation.17')
        exclusions = field(field(generic, 'trigger'), 'NOR')
        for tag in ('STA', 'NGN', 'MZA', 'AZA', 'SAF'):
            self.assertIn(('c:' + tag, '?=', 'THIS'), exclusions)
        self.assertNotIn(('c:ROM', '?=', 'THIS'), exclusions)
        if GAME:
            additions = b'\t\t\tc:STA ?= THIS\n\t\t\tc:NGN ?= THIS\n\t\t\tc:MZA ?= THIS\n\t\t\tc:AZA ?= THIS\n'
            self.assertEqual((GAME / relative).read_bytes(), (ROOT / relative).read_bytes().replace(additions, b'', 1))

    def test_only_sta_dispatches_once_even_before_answering(self):
        handler = 'sb_on_sta_country_formed'
        event = block('events/sb_formation_events.txt', BIRTH)
        dispatch = field(block(FORMED, handler), 'effect')
        self.assertEqual(('set_variable', '=', FIRED), dispatch[0])
        self.assertEqual('trigger_event', dispatch[-1][0])
        self.assertEqual('yes', field(field(dispatch, 'trigger_event'), 'popup'))
        pending = 'sb_bst_cap_disarmament_pending_var'
        wait = 'sb_bst_cap_disarmament_wait_var'
        active = {'sb_bst_gun_war_play_scope', 'sb_bst_cap_annexation_crisis_var'}
        rt = FlagRuntime()
        for tag, stale in product(('BST', 'STA', 'NGN', 'SAF'), (set(), {pending}, {wait}, {pending, wait})):
            country = rt.country_for(tag)
            country['vars'].update(dict.fromkeys(stale | active, 1))
            for _ in range(2):
                rt.dispatch(FORMED, 'on_country_formed', handler, country)
            self.assertEqual(active | ({FIRED} if tag == 'STA' else stale), set(country['vars']))
            self.assertEqual(tag == 'STA', FIRED in country['vars'])
            self.assertEqual([BIRTH] if tag == 'STA' else [], country.get('events', []))
            self.assertEqual(tag == 'STA', rt.condition(field(event, 'trigger'), country))
        self.assertEqual('yes', field(event, 'fire_only_once'))
        option, = direct(event, 'option')
        self.assertEqual(BIRTH + '.a', field(option, 'name'))
        self.assertEqual('yes', field(option, 'default_option'))
        self.assertEqual(['yes'], direct(option, SYNTHESIS))
        self.assertEqual(['yes'], list(nested(event, SYNTHESIS)))

    def test_original_homeland_claims_first_and_visible_timed_rewards(self):
        synthesis = EFFECTS[SYNTHESIS]
        self.assertEqual(['add_modifier', 'add_modifier', 'unification_claims_effect', 'custom_tooltip', 'custom_tooltip'],
                         [key for key, _, _ in synthesis])
        self.assertEqual(['yes'], list(nested(synthesis, 'unification_claims_effect')))
        self.assertEqual(['sb_sta_merged_culture_tt', 'sb_sta_conversion_tt'],
                         [field(line, 'text') for line in direct(synthesis, 'custom_tooltip')])
        self.assertCountEqual([
            [('name', '=', 'sb_sta_birth_of_new_nation'), ('months', '=', '120')],
            [('name', '=', 'unification_prestige'), ('days', '=', 'very_long_modifier_time')],
        ], direct(synthesis, 'add_modifier'))
        for tag in ('sta', 'ngn'):
            modifier = block('common/static_modifiers/sb_modifiers.txt', f'sb_{tag}_birth_of_new_nation')
            self.assertEqual(['0.20'], direct(modifier, 'state_assimilation_mult'))

    def test_only_owned_constituent_homelands_and_five_percent_of_each_local_cohort_change(self):
        rt = SynthesisRuntime()
        cultures = field(block('common/country_definitions/sb_countries.txt', 'STA'), 'cultures')
        sta = rt.scopes['root'] = dict(id='STA', cultures={'cu:' + c for c, _, _ in cultures})
        combined = 'cu:sotho_tswana'
        self.assertEqual({'cu:sotho', 'cu:pedi', 'cu:tswana'}, sta['cultures'])
        regions = [{'cultures': cs} for cs in (
            {'cu:sotho', 'cu:zulu'}, {'cu:pedi', 'cu:tswana', combined}, {'cu:zulu'}, {'cu:tswana'})]
        rt.regions = regions
        sta['states'] = [dict(owner=sta, state_region=region, pops=[]) for region in regions[:3]]
        first, second, third = sta['states']
        foreign = dict(owner='ZUL', state_region=regions[3], pops=[])
        for state, culture, size in ((first, 'cu:sotho', 200), (first, 'cu:zulu', 80),
                                     (second, 'cu:pedi', 100), (second, combined, 10),
                                     (third, 'cu:tswana', 400), (foreign, 'cu:tswana', 200)):
            rt.add_pop(state, size, culture, 'farmers')
        sta['pops'] = [pop for state in sta['states'] for pop in state['pops']]
        lines = [node for node in EFFECTS[SYNTHESIS] if node[0] == 'custom_tooltip']
        self.assertEqual(('add_primary_culture', '=', combined), lines[0][2][1])
        conversion, = nested(lines, 'change_pop_culture')
        self.assertEqual('0.05', field(conversion, 'value'))
        rt.effect(lines, sta)
        self.assertEqual(['sb_sta_merged_culture_tt', 'sb_sta_conversion_tt'], rt.tips)
        self.assertEqual({combined}, sta['cultures'])
        self.assertEqual([{combined, 'cu:zulu'}, {combined}, {'cu:zulu'}, {'cu:tswana'}],
                         [r['cultures'] for r in regions])
        self.assertEqual({'cu:sotho': 190, 'cu:zulu': 80, combined: 10}, totals(first))
        self.assertEqual({'cu:pedi': 95, combined: 15}, totals(second))
        self.assertEqual({'cu:tswana': 380, combined: 20}, totals(third))
        self.assertEqual({'cu:tswana': 200}, totals(foreign))


class ZoutpansbergTests(unittest.TestCase):
    def setUp(self):
        self.rt = FormationRuntime()
        self.cap = self.rt.scopes['root'] = self.rt.country_for('CAP', alive=True)
        self.trn = self.rt.country_for('TRN', alive=True)

    def test_dispatch_delivery_and_both_held_choices_require_live_transvaal(self):
        pulse = block('common/on_actions/sb_cape_on_action_handlers.txt', 'sb_on_cape_monthly_pulse_country')
        dispatch, = (field(b, 'limit') for b in nested(pulse, 'if') if any(
            ('id', '=', EVENT) in e for e in direct(b, 'trigger_event') if isinstance(e, list)))
        self.cap['vars']['sb_cape_balance_current'] = 30
        event = block('events/sb_boer_republics_events.txt', EVENT)
        options = direct(event, 'option')
        self.assertCountEqual([EVENT + '.a', EVENT + '.b'], [field(o, 'name') for o in options])
        for gate in (dispatch, field(event, 'trigger')):
            self.assertIn(('c:TRN', '?=', [('is_country_alive', '=', 'yes')]), gate)
            self.assertTrue(self.rt.condition(gate, self.cap))
        for alive in (False, True):
            self.trn['alive'] = alive
            for gate in (dispatch, field(event, 'trigger')):
                self.assertEqual(alive, self.rt.condition(gate, self.cap))
            for option in options:
                self.rt.calls.clear()
                self.rt.effect(field(option, 'hidden_effect'), self.cap)
                self.assertEqual(['TRN'] if alive else [], self.rt.calls, field(option, 'name'))

    def test_founding_requires_live_transvaal_and_resolves_origin_before_creation(self):
        founding = block('common/scripted_effects/sb_trek_migration.txt', FOUND)
        self.assertEqual(1, len(list(nested(founding, 'create_country'))))
        for live_trn, live_ora in product((False, True), (True, False, None)):
            self.trn['alive'] = live_trn
            ora = self.rt.country_for('ORA', alive=live_ora)
            if live_ora is None:
                del self.rt.refs['c:ORA']
            self.rt.scopes['sb_zpb_origin_country'] = self.cap
            actions = list(self.rt.branches(founding, self.trn))
            if not live_trn:
                self.assertEqual([], actions)
                self.assertEqual([], list(self.rt.branches(founding, self.cap)))
                continue
            for node in actions:
                if node[0] == 'create_country':
                    self.assertEqual('ZPB', field(node[2], 'tag'))
                    origin = field(node[2], 'origin')
                    self.assertEqual('scope:sb_zpb_origin_country', origin)
                    self.assertIs(ora if live_ora else self.trn, self.rt.ref(origin, self.trn))
                    break
                self.rt.effect([node], self.trn)
            else:
                self.fail('No creation for live TRN')
