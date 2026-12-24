"""Exercise KwaNguni's journal, client pacts, native formation and Cape handoff offline."""
from itertools import permutations, product
import unittest

from tests.je_outcomes import outcome_nodes
from tests.test_sotho_tswana_formation import (
    ANNEXABLE, LEVEL_TWO, OTHER_LEVEL_ONE, PACT, SUPREMACY, UPLIFTS, FormationRuntime, SynthesisRuntime,
)
from tests.test_v022a_culture_split import totals
from tests.test_v022a_flags import FORMED, FlagRuntime
from tests.test_v022b_pillars_1_to_3 import direct, nested
from tests.test_zulu_court_politics import definitions
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import GAME


JE = block('common/journal_entries/1-18_sb_nguni_nation.txt', 'je_sb_nguni_nation')
OUTCOME = outcome_nodes(JE, 'complete')
COMPLETE = field(OUTCOME, 'trigger')
REWARD = field(OUTCOME, 'effect')
NGN = block('common/country_formation/sb_formable_countries.txt', 'NGN')
FORM = field(NGN, 'possible')
TRIGGERS = definitions('common/scripted_triggers/sb_nguni_triggers.txt')
EFFECTS = definitions('common/scripted_effects/sb_nguni_effects.txt')
EFFECTS['sb_sync_swz_east_transvaal_claim_state'] = block(
    'common/scripted_effects/sb_swazi_effects.txt', 'sb_sync_swz_east_transvaal_claim_state')
ENDS = 'sb_swz_claim_ends_with_union'
TRIGGERS[ENDS] = block('common/scripted_triggers/sb_swazi_triggers.txt', ENDS)
TRIGGERS.update({k: v for k, v in definitions('common/scripted_triggers/sb_eastern_sphere_triggers.txt').items()
                 if k.startswith('sb_gaza_')})
EFFECTS.update({k: v for k, v in definitions('common/scripted_effects/sb_eastern_sphere_effects.txt').items()
                if k.startswith('sb_gaza_')})
BIRTH, REACTION = 'sb_formation.020', 'sb_formation.030'
EVENTS = {key: block('events/sb_formation_events.txt', key) for key in (BIRTH, REACTION)}
COMPLETED = 'sb_nguni_nation_completed_var'
ASSIMILATION = {'sb_gaza_consolidated_var': 1, 'sb_gaza_bullhorn_unlocked_var': 1}
SHOWN = field(JE, 'is_shown_when_inactive')
POSSIBLE = field(JE, 'possible')
OVERLORD = 'sb_cap_xho_client_overlord_scope'
FIRED = 'sb_ngn_birth_of_new_nation_fired_var'
CORE = ('ZULULAND', 'EAST_TRANSVAAL', 'LOURENCO_MARQUES')
REGIONS = CORE + ('NATAL', 'EASTERN_CAPE', 'ZAMBEZI', 'ZAMBEZIA', 'TRANSVAAL', 'NORTHERN_TRANSVAAL')
FOUNDERS = ('ZUL', 'SWZ', 'GZA')
CLIENTS = ('NGI', 'XHO', 'MTB', 'MSK')
CULTURES = {'cu:zulu', 'cu:swazi', 'cu:shangaan', 'cu:shangaan_tsonga', 'cu:ngoni', 'cu:xhosa', 'cu:ndebele'}


class NguniRuntime(FormationRuntime):
    """Reuse the STA pact fixture. Each border connects two country-owned states."""
    def __init__(self, founder='ZUL', recognition='unrecognized'):
        super().__init__()
        self.triggers.update(TRIGGERS)
        self.fervor['cu:zulu'] = 25
        self.founder = self.scopes['root'] = self.country_for(
            founder, alive=True, is_country_type=recognition, technologies={'nationalism'}, laws={SUPREMACY}, movements=[])
        for name in REGIONS:
            region = self.refs['s:STATE_' + name] = {'states': [], 'claims': []}
            if name in CORE:
                state = dict(owner=self.founder, state_region=region, vars={})
                self.founder['states'].append(state)
                region['states'].append(state)

    def neighbour(self, tag, other=None, **fields):
        actor = self.country_for(tag, alive=True, is_country_type='decentralized', **fields)
        other = other or self.founder
        actor['states'].append(dict(owner=actor, land=other, vars={}))
        for a, b in ((actor, other), (other, actor)):
            a.setdefault('neighbours', []).append({'owner': b})
        return actor

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key == 'hidden_trigger':
                passed = self.condition(value, scope, prev)
            elif key == 'is_adjacent_to_country':
                target = self.ref(value, scope)
                assert target is not None, value
                passed = any(s['owner'] is target for s in scope.get('neighbours', []))
            elif key == 'any_neighbouring_state':
                passed = any(self.condition(value, s, scope) for s in scope.get('neighbours', []))
            elif key == 'any_state_region':
                passed = any(self.condition(value, self.refs['s:STATE_' + name], scope) for name in REGIONS)
            elif key == 'is_homeland_of_country_cultures':
                passed = bool(scope.get('homelands', set()) & self.ref(value, scope)['primary_cultures'])
            elif key == 'was_formed_from':
                passed = value in scope.get('history', ())
            elif key == 'has_claim_by':
                passed = self.ref(value, scope)['id'] in prev['claims']
            elif key == 'has_state_in_state_region':
                passed = any(s['owner'] is scope for s in self.refs['s:' + value]['states'])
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
            elif key == 'every_scope_state':
                for state in scope['states']:
                    if self.condition(field(value, 'limit'), state, scope):
                        self.effect([n for n in value if n[0] != 'limit'], state, scope)
            elif key == 'sb_refresh_owned_state_names':
                scope['renamed'] = set(scope['primary_cultures'])
            elif key == 'every_state_region':
                for name in REGIONS:
                    region = self.refs['s:STATE_' + name]
                    if self.condition(field(value, 'limit'), region, scope):
                        self.effect([n for n in value if n[0] != 'limit'], region, scope)
            elif key == 'add_loyalists':
                scope['loyalists'] = float(field(value, 'value'))
            elif key == 'add_claim':
                scope['claims'].append(self.ref(value.lower() if value == 'ROOT' else value, scope)['id'])
            elif key == 'trigger_event' and field(value, 'id') == REACTION:
                sender = self.scopes
                self.scopes = {'root': scope}
                if self.condition(field(EVENTS[REACTION], 'trigger'), scope):
                    scope.setdefault('queue', []).append(value)
                self.scopes = sender
            elif key == 'add_journal_entry':
                scope.setdefault('journal_entries', set()).add(field(value, 'type'))
            elif key == 'remove_primary_culture':
                scope['primary_cultures'].remove(value)
            elif key == 'sb_institutions_reconcile':
                self.calls.append(scope['id'])
            else:
                super().effect([node], scope, prev)


class JournalAndFormationTests(unittest.TestCase):
    def test_journal_visibility_and_completion_follow_the_live_candidate(self):
        self.assertEqual('yes', field(field(JE, 'activation_description'), 'always'))
        # A themed group draws its own box, outside the plain list of potential journals.
        self.assertEqual('je_group_foreign_affairs', field(JE, 'group'))
        for key in ('header', 'effect_header', 'conclusion_desc'):
            self.assertTrue(field(OUTCOME, key))
        founders = field(TRIGGERS['sb_nguni_nation_available'], 'OR')
        self.assertCountEqual(['cd:' + tag for tag in FOUNDERS], direct(founders, 'country_definition'))
        self.assertEqual(['no'], direct(POSSIBLE, 'is_subject'))
        self.assertEqual([[('text', '=', 'sb_nguni_activation_lands_tt'),
                           ('sb_nguni_controls_activation_land', '=', 'yes')]], direct(POSSIBLE, 'custom_tooltip'))
        for gate in (COMPLETE, FORM):
            self.assertEqual(['yes'], list(nested(gate, 'sb_nguni_controls_core_eastern_sphere_land')))
        for tag, tech, land in product((*FOUNDERS, 'NGI', 'CAP'), (True, False), (True, False)):
            rt = NguniRuntime(tag)
            actor = rt.founder
            if tag == 'GZA':
                actor['vars'].update(ASSIMILATION)
            if not tech:
                actor['technologies'].clear()
            if not land:
                rt.refs['s:STATE_ZULULAND']['states'].clear()
            self.assertEqual(tag in FOUNDERS, rt.condition(SHOWN, actor))
            self.assertEqual(tag in FOUNDERS and land, rt.condition(POSSIBLE, actor), (tag, tech, land))
            self.assertEqual(tag in FOUNDERS and tech and land, rt.condition(COMPLETE, actor))
        for reason in ('subject', 'formed', 'completed'):
            rt = NguniRuntime()
            if reason == 'subject':
                rt.founder['overlord'] = rt.country_for('GBR')
            elif reason == 'formed':
                rt.country_for('NGN', alive=True)
            else:
                rt.founder['vars'][COMPLETED] = 1
            self.assertEqual(reason == 'subject', rt.condition(SHOWN, rt.founder), reason)
            for gate in (POSSIBLE, COMPLETE):
                self.assertFalse(rt.condition(gate, rt.founder), reason)
            # A subject keeps the movement, and can complete it once free again.
            self.assertEqual(reason != 'subject', rt.condition(field(outcome_nodes(JE, 'invalid'), 'trigger'), rt.founder))
            if reason == 'subject':
                del rt.founder['overlord']
                self.assertTrue(rt.condition(COMPLETE, rt.founder))

    def test_only_the_assimilation_answer_admits_gaza_even_without_amabutho(self):
        self.assertNotIn('sb_nguni_gaza_path_tt', nested(FORM, 'text'))
        invalid = field(outcome_nodes(JE, 'invalid'), 'trigger')
        for stage, variables in (
                ('before', {}), ('failed', {'sb_gaza_consolidation_failed_var': 1}),
                ('unanswered', {'sb_gaza_consolidated_var': 1}),
                ('shared', {'sb_gaza_consolidated_var': 1, 'sb_gaza_shared_court_var': 1}),
                ('assimilation', ASSIMILATION)):
            rt = NguniRuntime('GZA')
            actor = rt.founder
            actor['vars'].update(variables)
            for gate in (SHOWN, POSSIBLE, COMPLETE):
                self.assertEqual(stage == 'assimilation', rt.condition(gate, actor), stage)
            self.assertEqual(stage != 'assimilation', rt.condition(invalid, actor), stage)
            self.assertFalse(rt.condition(FORM, actor))
            if stage == 'assimilation':
                rt.effect(REWARD, actor)
                self.assertTrue(rt.condition(FORM, actor))
            else:
                actor['vars'][COMPLETED] = 1  # Pre-0.23.9 completion
                self.assertFalse(rt.condition(FORM, actor))
                if stage == 'shared':
                    self.assertFalse(rt.condition(TRIGGERS['sb_can_use_nguni_uplift_decisions'], actor))

    def test_founder_receipt_law_and_native_gates(self):
        self.assertEqual(['sb_nguni_unlock_uplift_decisions_tt'], direct(REWARD, 'custom_tooltip'))
        self.assertNotIn('centralize', repr(REWARD))
        self.assertCountEqual(['STATE_' + name for name in REGIONS], [k for k, _, _ in field(NGN, 'states')])
        self.assertEqual('0.11', field(NGN, 'required_states_fraction'))
        self.assertEqual('yes', field(field(NGN, 'ai_will_do'), 'always'))
        for tag in FOUNDERS:
            rt = NguniRuntime(tag)
            actor = rt.founder
            if tag == 'GZA':
                actor['vars'].update(ASSIMILATION)
            self.assertFalse(rt.condition(FORM, actor))
            actor['laws'].clear()
            self.assertFalse(rt.condition(COMPLETE, actor))
            actor['laws'].add(SUPREMACY)
            rt.effect(REWARD, actor)
            expected = {COMPLETED, f'sb_ngu_inherited_{tag.lower()}_content_var'}
            if tag == 'GZA':
                expected.update(ASSIMILATION)
            self.assertEqual(expected, set(actor['vars']))
            self.assertTrue(rt.condition(FORM, actor))
            for key, value in (('is_at_war', True), ('is_active_in_diplomatic_play', True),
                               ('overlord', rt.country_for('GBR')), ('id', 'NGI'), ('laws', set())):
                before = actor.get(key)
                actor[key] = value
                self.assertFalse(rt.condition(FORM, actor), key)
                actor[key] = before

    def test_fervour_of_any_one_constituent_or_combined_culture_only_gates_formation(self):
        rt = NguniRuntime()
        cultures = CULTURES | {'cu:nguni'}
        rt.fervor = dict.fromkeys(cultures, 24.99)
        rt.fervor['cu:sotho'] = 100
        self.assertTrue(rt.condition(COMPLETE, rt.founder))
        rt.effect(REWARD, rt.founder)
        self.assertFalse(rt.condition(FORM, rt.founder))
        for culture, amount in product(cultures, (25, 50)):
            rt.fervor[culture] = amount
            self.assertTrue(rt.condition(FORM, rt.founder), (culture, amount))
            rt.fervor[culture] = 24.99

    def test_opening_and_both_final_gates_distinguish_full_regions_from_footholds(self):
        for region, gate in product(CORE, (POSSIBLE, COMPLETE, FORM)):
            rt = NguniRuntime()
            if gate is FORM:
                rt.founder['vars'][COMPLETED] = 1
            foreign = rt.country_for('POR', alive=True)
            states = rt.refs['s:STATE_' + region]['states']
            opening = gate is POSSIBLE
            optional = opening and region == 'EAST_TRANSVAAL'
            full = region == 'ZULULAND'
            for owners, expected in (([], optional), ([foreign], optional), ([rt.founder], True),
                                     ([rt.founder, foreign], not full), ([foreign, rt.founder], not full)):
                states[:] = [{'owner': owner} for owner in owners]
                self.assertEqual(expected, rt.condition(gate, rt.founder),
                                 (region, opening, [owner['id'] for owner in owners]))

    def test_formation_waits_for_every_chiefdom_the_founder_can_still_uplift(self):
        def settled(rt, tag):
            if tag == 'MTB':
                actor = rt.refs['c:MTB']
                actor['vars']['sb_ndebele_opening_play_fired'] = 1
                rt.refs['s:STATE_ZAMBEZI']['states'].append({'owner': actor})
        for tag in CLIENTS:
            rt = NguniRuntime()
            rt.founder['vars'][COMPLETED] = 1
            actor = rt.neighbour(tag)
            settled(rt, tag)
            self.assertFalse(rt.condition(FORM, rt.founder), tag)
            # A passing war or crisis still leaves the decision ahead of us.
            for busy in ('is_at_war', 'is_active_in_diplomatic_play'):
                actor[busy] = True
                self.assertFalse(rt.condition(FORM, rt.founder), (tag, busy))
                actor[busy] = False
            for change in (dict(alive=False), dict(overlord=rt.country_for('POR'))):
                before = {k: actor.get(k) for k in change}
                actor.update(change)
                self.assertTrue(rt.condition(FORM, rt.founder), (tag, change))
                actor.update(before)
                if actor.get('overlord') is None: actor.pop('overlord', None)
            self.assertFalse(rt.condition(FORM, rt.founder), tag)
            self.assertEqual('taken', rt.uplift(tag))
            actor.update(is_subject_type='subject_type_vassal', primary_cultures={'cu:nguni'}, liberty_desire=25)
            self.assertTrue(rt.condition(FORM, rt.founder), tag)
            # Once uplifted, a chiefdom that wins its independence holds the nation up again.
            actor.pop('overlord')
            self.assertFalse(rt.condition(FORM, rt.founder), tag)
            actor['alive'] = False
            self.assertTrue(rt.condition(FORM, rt.founder), tag)

    def test_an_independent_centralised_chiefdom_blocks_formation_wherever_it_lies(self):
        for tag, kind in product(CLIENTS, ('unrecognized', 'recognized')):
            rt = NguniRuntime()
            rt.founder['vars'][COMPLETED] = 1
            # No shared border, and nothing shows who uplifted it.
            actor = rt.country_for(tag, alive=True, is_country_type=kind)
            self.assertFalse(rt.condition(FORM, rt.founder), (tag, kind))
            for change in (dict(overlord=rt.country_for('GBR', alive=True)), dict(alive=False),
                           dict(is_country_type='decentralized')):
                before = {k: actor[k] for k in change if k in actor}
                actor.update(change)
                self.assertTrue(rt.condition(FORM, rt.founder), (tag, kind, change))
                for key in change:
                    actor.pop(key)
                actor.update(before)
            self.assertFalse(rt.condition(FORM, rt.founder), (tag, kind))

    def test_a_chain_of_chiefdoms_counts_as_our_border_until_it_is_worked_through(self):
        for count in range(1, 5):
            for order in permutations(CLIENTS, count):
                rt = NguniRuntime()
                rt.founder['vars'][COMPLETED] = 1
                near = rt.founder
                for tag in order:
                    near = rt.neighbour(tag, near)
                    if tag == 'MTB':
                        near['vars']['sb_ndebele_opening_play_fired'] = 1
                        rt.refs['s:STATE_ZAMBEZI']['states'].append({'owner': near})
                blockers = {k[2:]: v for k, _, v in field(TRIGGERS['sb_nguni_uplifts_resolved'], 'NOR')}
                self.assertEqual(set(CLIENTS), set(blockers))
                for tag in order:
                    self.assertTrue(rt.condition(blockers[tag], rt.refs['c:' + tag]), order)
                self.assertFalse(rt.condition(FORM, rt.founder), order)

    def test_a_chiefdom_we_cannot_reach_or_uplift_does_not_block_formation(self):
        for case in ('behind Portugal', 'behind a foreign subject', 'unsettled Matabele', 'behind unsettled Matabele'):
            rt = NguniRuntime()
            rt.founder['vars'][COMPLETED] = 1
            por = rt.country_for('POR', alive=True)
            if case == 'behind Portugal': rt.neighbour('XHO', por)
            elif case == 'behind a foreign subject':
                rt.neighbour('XHO', rt.neighbour('NGI', overlord=por))
            else:
                mtb = rt.neighbour('MTB')
                if case.startswith('behind'): rt.neighbour('MSK', mtb)
            self.assertTrue(rt.condition(FORM, rt.founder), case)

    def test_only_direct_annexable_nguni_subjects_can_supply_a_missing_split(self):
        for region, gate in product(CORE, (POSSIBLE, COMPLETE, FORM)):
            opening = gate is POSSIBLE
            if opening and region == 'EAST_TRANSVAAL':
                continue
            rt = NguniRuntime()
            if gate is FORM:
                rt.founder['vars'][COMPLETED] = 1
            foreign = rt.country_for('POR', alive=True)
            client = rt.country_for('TST', alive=True, primary_cultures={'cu:swazi'})
            full = region == 'ZULULAND'
            states = rt.refs['s:STATE_' + region]['states']
            states[:] = [{'owner': rt.founder if full else foreign}, {'owner': client}]
            for lord, kind in product((foreign, rt.founder), (*ANNEXABLE, *LEVEL_TWO, *OTHER_LEVEL_ONE)):
                client.update(overlord=lord, is_subject_type='subject_type_' + kind)
                self.assertEqual(lord is rt.founder and kind in ANNEXABLE, rt.condition(gate, rt.founder),
                                 (region, lord['id'], kind))
            client.update(primary_cultures={'cu:shangaan_tsonga'}, overlord=rt.founder, is_subject_type='subject_type_vassal')
            self.assertTrue(rt.condition(gate, rt.founder))
            client.update(primary_cultures={'cu:tsonga'}, is_subject_type='subject_type_vassal')
            self.assertFalse(rt.condition(gate, rt.founder))
            client.update(primary_cultures={'cu:swazi'}, overlord=rt.country_for('MID', alive=True, overlord=rt.founder))
            self.assertFalse(rt.condition(gate, rt.founder))
            client['overlord'] = rt.founder
            states[:] = [{'owner': client}]
            self.assertTrue(rt.condition(gate, rt.founder))

    def test_each_other_kingdom_must_be_dead_or_directly_annexable(self):
        for tag in FOUNDERS:
            rt = NguniRuntime(tag)
            if tag == 'GZA':
                rt.founder['vars'].update(ASSIMILATION)
            other = rt.country_for('POR', alive=True)
            for rival in set(FOUNDERS) - {tag}:
                actor = rt.country_for(rival, alive=True, primary_cultures={'cu:zulu'})
                self.assertFalse(rt.condition(COMPLETE, rt.founder))
                for lord, kind in product((rt.founder, other), (*ANNEXABLE, 'protectorate', 'colony', 'crown_land')):
                    actor.update(overlord=lord, is_subject_type='subject_type_' + kind)
                    self.assertEqual(lord is rt.founder and kind in ANNEXABLE,
                                     rt.condition(COMPLETE, rt.founder), (tag, rival, kind))
                actor.update(alive=False)
                self.assertTrue(rt.condition(COMPLETE, rt.founder))

    def test_named_live_direct_subjects_must_be_annexable(self):
        for tag in (*FOUNDERS, *CLIENTS):
            rt = NguniRuntime('SWZ' if tag == 'ZUL' else 'ZUL')
            lord = rt.founder
            lord['vars'][COMPLETED] = 1
            other = rt.country_for('CAP', alive=True, overlord=lord, is_subject_type='subject_type_dominion')
            actor = rt.country_for(tag, alive=True, primary_cultures={'cu:ngoni'})
            for owner in (None, other):
                actor['overlord'] = owner
                self.assertEqual(owner is other or tag in FOUNDERS, rt.condition(FORM, lord), tag)
            actor['overlord'] = lord
            for kind in (*ANNEXABLE, *LEVEL_TWO, *OTHER_LEVEL_ONE):
                actor['is_subject_type'] = 'subject_type_' + kind
                self.assertEqual(kind in ANNEXABLE, rt.condition(FORM, lord), (tag, kind))
            actor.update(alive=False)
            self.assertTrue(rt.condition(FORM, lord))
            actor.update(alive=True, is_subject_type='subject_type_vassal')
            for culture in CULTURES | {'cu:nguni', 'cu:tsonga'}:
                actor['primary_cultures'] = {culture}
                self.assertEqual(culture != 'cu:tsonga', rt.condition(FORM, lord), (tag, culture))

    def test_every_absorbed_subject_must_meet_the_liberty_limit_only_at_formation(self):
        for kind, culture in product(ANNEXABLE, CULTURES | {'cu:nguni'}):
            rt = NguniRuntime()
            founder = rt.founder
            for tag in ('SWZ', 'TST'):
                rt.country_for(tag, alive=True, overlord=founder, is_subject_type='subject_type_' + kind,
                               primary_cultures={culture}, liberty_desire=25)
            outsider = rt.country_for('CAP', alive=True, overlord=founder, is_subject_type='subject_type_puppet',
                                      primary_cultures={'cu:tsonga'}, liberty_desire=98)
            for tag in ('SWZ', 'TST'):
                actor = rt.refs['c:' + tag]
                actor['liberty_desire'] = 25.01
                for gate in (POSSIBLE, COMPLETE):
                    self.assertTrue(rt.condition(gate, founder))
                founder['vars'][COMPLETED] = 1
                self.assertFalse(rt.condition(FORM, founder), (kind, culture, tag))
                actor['liberty_desire'] = 25
                self.assertTrue(rt.condition(FORM, founder))
                del founder['vars'][COMPLETED]
            founder['vars'][COMPLETED] = 1
            rt.refs['c:TST'].update(overlord=outsider, liberty_desire=98)
            self.assertTrue(rt.condition(FORM, founder))

    def test_story_markers_do_not_block_the_journal_or_formation(self):
        natal = ('sb_natal_story_launch_pending_var', 'sb_natal_story_launch_retry_queued_var',
                 'sb_natal_story_launch_lease_var', 'sb_natal_story_play_scope',
                 'sb_natal_guns_bargain_generation_scope', 'sb_natal_refusal_generation_scope')
        eastern = ('sb_zulu_swazi_war_active_var', 'sb_zulu_gaza_followup_pending_var',
                   'sb_zulu_swazi_outcome_delivery_pending_var')
        self.assertNotIn('sb_nguni_has_pending_natal_settlement', TRIGGERS)
        self.assertNotIn('sb_nguni_settlements_clear', TRIGGERS)
        for gate in (SHOWN, POSSIBLE, COMPLETE, FORM):
            self.assertNotIn('sb_nguni_settlements_resolved_tt', nested(gate, 'text'))
            rt = NguniRuntime('GZA')
            rt.founder['vars'].update(ASSIMILATION)
            if gate is FORM:
                rt.founder['vars'][COMPLETED] = 1
            zul = rt.country_for('ZUL', alive=True, overlord=rt.founder, is_subject_type='subject_type_puppet',
                                 primary_cultures={'cu:zulu'})
            cap = rt.country_for('CAP', alive=True)
            self.assertTrue(rt.condition(gate, rt.founder))
            for holder, names in (
                    (rt.founder['vars'], (*natal, *eastern, 'sb_natal_terminal_outcome_scope',
                                         'sb_natal_terminal_outcome_pending_var',
                                         'sb_natal_terminal_outcome_popup_receipt_var')),
                    (zul['vars'], (*natal, *eastern, 'sb_zulu_swazi_outcome_delivery_queued_var')),
                    (rt.containers, ('sb_natal_terminal_outcome_state', 'sb_natal_guns_bargain_generation_state',
                                     'sb_natal_refusal_generation_state', 'sb_martinus_legal_union_generation_state',
                                     'sb_bechuanaland_corridor_state')),
                    (rt.global_vars, ('sb_zululand_chiefdoms_open_global_var', 'sb_martinus_story_war_active_global_var',
                                      'sb_bechuanaland_corridor_watch_global_var', 'sb_bechuanaland_corridor_open_global_var')),
                    (cap['vars'], ('sb_xhosa_delivery_pending_var', 'sb_griqualand_east_pending_var'))):
                for name in names:
                    holder[name] = 1
                    self.assertTrue(rt.condition(gate, rt.founder), name)
                    del holder[name]
            self.assertTrue(rt.condition(gate, rt.founder))


class ClientTests(unittest.TestCase):
    def test_vanilla_liberty_desire_and_no_relations_bonus_for_either_pact(self):
        if GAME:
            defines = (GAME / 'common/defines/00_defines.txt').read_text(encoding='utf-8-sig')
            self.assertRegex(defines, r'(?m)^\s*INITIAL_LIBERTY_DESIRE\s*=\s*50\b')
        for nodes in [EFFECTS['sb_nguni_centralize_client'], EFFECTS['sb_nguni_centralize_xhosa_client'],
                      *(UPLIFTS[tag] for tag in CLIENTS)]:
            for effect in ('add_liberty_desire', 'change_relations', 'change_subject_type', 'add_treasury'):
                self.assertFalse(list(nested(nodes, effect)))
        for recognition, score in product(PACT, (0, 38, -41)):
            rt = NguniRuntime('GZA', recognition)
            for tag in CLIENTS:
                client = rt.neighbour(tag)
                if tag == 'MTB':
                    client['vars']['sb_ndebele_opening_play_fired'] = 1
                    rt.refs['s:STATE_ZAMBEZI']['states'].append({'owner': client})
                rt.relations[frozenset(('GZA', tag))] = score
            before = rt.relations.copy()
            rt.effect(REWARD, rt.founder)
            self.assertEqual([], rt.pacts)
            for tag in CLIENTS:
                self.assertEqual('taken', rt.uplift(tag))
            self.assertCountEqual([('GZA', tag, PACT[recognition]) for tag in CLIENTS], rt.pacts)
            self.assertEqual(before, rt.relations)
            for tag in CLIENTS:
                actor = rt.refs['c:' + tag]
                self.assertIs(rt.founder, actor['overlord'])
                self.assertEqual(('unrecognized', 50), (actor['is_country_type'], actor['liberty_desire']))

    def test_dead_and_existing_subjects_are_untouched_even_in_the_client_helper(self):
        for tag, case in product(CLIENTS, ('dead', 'foreign', 'indirect', 'vassal', 'tributary')):
            rt = NguniRuntime()
            cap = rt.country_for('CAP', alive=True)
            actor = rt.neighbour(tag, liberty_desire=79)
            if case == 'dead':
                actor['alive'] = False
            elif case in ('foreign', 'indirect'):
                actor['overlord'] = cap
                if case == 'indirect':
                    cap['overlord'] = rt.founder
            else:
                actor.update(overlord=rt.founder, is_subject_type='subject_type_' + case)
            before = dict(actor)
            rt.effect(REWARD, rt.founder)
            self.assertEqual('hidden', rt.uplift(tag))
            rt.effect(EFFECTS['sb_nguni_centralize_client'], actor)
            self.assertEqual(before, actor, (tag, case))
            self.assertEqual(([], [], {}), (rt.pacts, rt.changes, rt.relations))
            self.assertNotIn(OVERLORD, cap['vars'])

    def test_failure_restores_only_the_country_just_uplifted_and_never_grants_xhosa_rewards(self):
        for kind in ('decentralized', 'unrecognized', 'recognized'):
            rt = NguniRuntime()
            cap = rt.country_for('CAP', alive=True)
            ngi = rt.neighbour('NGI')
            xho = rt.neighbour('XHO', ngi, reject_pact=True, modifiers={'native_conscription_6': 1})
            ngi['modifiers'] = {'native_conscription_3': 1}
            xho['is_country_type'] = kind
            rt.effect(REWARD, rt.founder)
            self.assertEqual('taken', rt.uplift('NGI'))
            self.assertEqual('taken' if kind == 'decentralized' else 'hidden', rt.uplift('XHO'))
            expected = ['NGI', 'XHO'] if kind == 'decentralized' else ['NGI']
            self.assertEqual(expected, [tag for _, tag, _ in rt.pacts])
            self.assertEqual('unrecognized', ngi['is_country_type'])
            self.assertFalse(ngi['modifiers'])
            self.assertEqual({'native_conscription_6'}, set(xho['modifiers']))
            self.assertEqual(kind, xho['is_country_type'])
            self.assertEqual([], rt.refs['s:STATE_EASTERN_CAPE']['claims'])
            self.assertNotIn('queue', cap)
            self.assertNotIn(OVERLORD, cap['vars'])

    def test_decisions_survive_formation_and_never_reclaim_a_breakaway(self):
        for founder, tag in product((*FOUNDERS, 'NGN'), CLIENTS):
            rt = NguniRuntime('GZA' if founder == 'NGN' else founder)
            actor = rt.neighbour(tag)
            if tag == 'MTB':
                actor['vars']['sb_ndebele_opening_play_fired'] = 1
                rt.refs['s:STATE_ZAMBEZI']['states'].append({'owner': actor})
            self.assertEqual('hidden', rt.uplift(tag))
            rt.effect(REWARD, rt.founder)
            self.assertEqual([], rt.pacts)
            rt.founder['id'] = founder
            for party, busy in product((actor, rt.founder), ('is_at_war', 'is_active_in_diplomatic_play')):
                party[busy] = True
                self.assertEqual('blocked', rt.uplift(tag))
                party[busy] = False
            self.assertEqual('taken', rt.uplift(tag), (founder, tag))
            self.assertEqual([(founder, tag, 'tributary')], rt.pacts)
            self.assertEqual('hidden', rt.uplift(tag))
            del actor['overlord']
            self.assertEqual('hidden', rt.uplift(tag))

    def test_xhosa_land_border_requires_root_or_its_live_subject_tree(self):
        for bridge in ('direct', 'subject', 'indirect', 'neutral NGI', 'foreign NGI', 'dead NGI', 'sea only'):
            rt = NguniRuntime()
            cap = rt.country_for('CAP', alive=True)
            ngi = rt.neighbour('NGI')
            if bridge in ('subject', 'dead NGI'):
                ngi.update(overlord=rt.founder, alive=bridge != 'dead NGI')
            elif bridge == 'indirect':
                ngi['overlord'] = rt.neighbour('SWZ', overlord=rt.founder)
            elif bridge == 'foreign NGI':
                ngi['overlord'] = cap
            xho = rt.neighbour('XHO', rt.founder if bridge in ('direct', 'sea only') else ngi)
            if bridge == 'sea only':
                xho['states'][0].update(land=None, sea=rt.founder)
            rt.effect(REWARD, rt.founder)
            eligible = bridge in ('direct', 'subject', 'indirect')
            self.assertEqual('taken' if eligible else 'blocked', rt.uplift('XHO'), bridge)
            self.assertEqual(eligible, xho.get('overlord') is rt.founder, bridge)
            self.assertEqual(['XHO'] if eligible else [], rt.refs['s:STATE_EASTERN_CAPE']['claims'])
            self.assertEqual(eligible, 'queue' in cap)

    def test_xhosa_waits_for_cape_or_albany_schedule_delivery_and_active_play(self):
        wars = tuple(f'xhosa_frontier_war_{n}_scheduled' for n in (7, 8, 9))
        for owner, markers in (
            ('CAP', ('griqualand_east_pending', *wars)),
            ('ABY', wars),
            ('XHO', ('xhosa_delivery_pending', 'xhosa_delivery_target_scope', 'xhosa_delivery_generation',
                     'xhosa_story_launch_lease', 'xhosa_story_play_scope', 'xhosa_story_target_scope',
                     'xhosa_story_generation')),
        ):
            for marker in markers:
                rt = NguniRuntime()
                rt.country_for('CAP', alive=True)
                rt.country_for('ABY', alive=True)
                rt.neighbour('XHO')
                rt.effect(REWARD, rt.founder)
                flags = rt.refs['c:' + owner]['vars']
                flags['sb_' + marker + ('' if marker.endswith('_scope') else '_var')] = 1
                self.assertEqual('blocked', rt.uplift('XHO'), (owner, marker))
                flags.clear()
                self.assertEqual('taken', rt.uplift('XHO'))

        for case in ('absent', 'dead', 'griqualand only'):
            rt = NguniRuntime()
            rt.neighbour('XHO')
            rt.effect(REWARD, rt.founder)
            if case != 'absent':
                aby = rt.country_for('ABY', alive=case != 'dead')
                aby['vars']['sb_griqualand_east_pending_var'] = 1
                if case == 'dead':
                    aby['vars'].update({f'sb_{war}_var': 1 for war in wars})
            self.assertEqual('taken', rt.uplift('XHO'), case)

    def test_northern_routes_and_post_trek_matabele(self):
        for tag, route in product(('MTB', 'MSK'), ('direct', 'shared', 'subject', 'distant')):
            rt = NguniRuntime('GZA')
            via = rt.founder
            if route == 'shared':
                via = rt.neighbour('POR')
            elif route in ('subject', 'distant'):
                via = rt.country_for('MTP', alive=True)
                if route == 'subject':
                    via['overlord'] = rt.founder
            actor = rt.neighbour(tag, via)
            if tag == 'MTB':
                actor['vars']['sb_ndebele_opening_play_fired'] = 1
                rt.refs['s:STATE_ZAMBEZI']['states'].append({'owner': actor})
            rt.effect(REWARD, rt.founder)
            allowed = route in ('direct', 'subject')
            self.assertEqual('taken' if allowed else 'blocked', rt.uplift(tag))
            self.assertEqual(allowed, actor.get('overlord') is rt.founder, (tag, route))
        for reason in ('before', 'no retreat', 'is_at_war', 'is_active_in_diplomatic_play'):
            rt = NguniRuntime()
            mtb = rt.neighbour('MTB')
            if reason != 'before':
                mtb['vars']['sb_ndebele_opening_play_fired'] = 1
            if reason != 'no retreat':
                rt.refs['s:STATE_ZAMBEZI']['states'].append({'owner': mtb})
            if reason.startswith('is_'):
                mtb[reason] = True
            rt.effect(REWARD, rt.founder)
            self.assertEqual('blocked', rt.uplift('MTB'))
            self.assertEqual([], rt.pacts, reason)

    def test_new_client_extends_the_border_only_after_its_own_decision(self):
        for near, far in (('MTB', 'MSK'), ('MSK', 'MTB')):
            rt = NguniRuntime()
            rt.neighbour(far, rt.neighbour(near))
            mtb = rt.refs['c:MTB']
            mtb['vars']['sb_ndebele_opening_play_fired'] = 1
            rt.refs['s:STATE_ZAMBEZI']['states'].append({'owner': mtb})
            rt.effect(REWARD, rt.founder)
            self.assertEqual('blocked', rt.uplift(far))
            self.assertEqual('taken', rt.uplift(near))
            self.assertEqual([('ZUL', near, 'tributary')], rt.pacts)
            self.assertEqual('taken', rt.uplift(far))

    def test_cape_reaction_checks_dispatch_delivery_and_held_option_without_resolving_politics(self):
        event = EVENTS[REACTION]
        trigger = field(event, 'trigger')
        option, = direct(event, 'option')
        self.assertEqual(REACTION + '.a', field(option, 'name'))
        self.assertEqual('yes', field(option, 'default_option'))
        effects = [n for n in option if n[0] not in ('name', 'default_option')]
        self.assertNotIn('je_sb_cape_politics', repr(event))
        for case in ('accept', 'retag', 'dead', 'replaced', 'expired'):
            rt = NguniRuntime('SWZ')
            cap = rt.country_for('CAP', alive=True, journal_entries={'je_sb_cape_politics'})
            rt.neighbour('XHO', rt.neighbour('NGI'))
            rt.effect(REWARD, rt.founder)
            self.assertNotIn('queue', cap)
            for tag in ('NGI', 'XHO'):
                self.assertEqual('taken', rt.uplift(tag))
            queued, = cap['queue']
            self.assertEqual(('1', 'yes'), (field(queued, 'days'), field(queued, 'popup')))
            self.assertIs(cap['vars'][OVERLORD], rt.founder)
            rt.scopes = {'root': cap}
            self.assertTrue(rt.condition(trigger, cap))
            self.assertFalse(rt.condition(trigger, dict(cap, id='ABY')))
            self.assertFalse(rt.condition(trigger, dict(cap, vars={})))
            rt.founder['alive'] = False
            self.assertFalse(rt.condition(trigger, cap))
            rt.founder['alive'] = True
            rt.effect(field(event, 'immediate'), cap)
            if case == 'dead':
                rt.founder['alive'] = False
            elif case == 'retag':
                rt.founder['id'] = 'NGN'
            elif case == 'replaced':
                cap['vars'][OVERLORD] = rt.country_for('GZA', alive=True)
            elif case == 'expired':
                del cap['vars'][OVERLORD]
            rt.effect(effects, cap)
            rt.effect(effects, cap)
            pair = frozenset(('CAP', rt.founder['id']))
            self.assertEqual({pair: -25} if case in ('accept', 'retag') else {}, rt.relations)
            self.assertEqual(case == 'replaced', OVERLORD in cap['vars'])
            self.assertEqual({'je_sb_cape_politics'}, cap['journal_entries'])


class BirthTests(unittest.TestCase):
    def test_swazi_founder_ends_the_inheritance_chain_on_formation_itself(self):
        rt = NguniRuntime('SWZ')
        actor = rt.founder
        rt.effect(REWARD, actor)
        actor['primary_cultures'] = CULTURES | {'cu:nguni'}
        actor['id'] = 'NGN'
        rt.refs['c:NGN'] = rt.refs.pop('c:SWZ')
        rt.global_vars.update(sb_swz_east_transvaal_claim_tracked_global_var=1,
                              sb_swz_east_transvaal_claim_checked_global_var=1,
                              sb_swz_east_transvaal_claim_holder_scope=actor,
                              sb_swz_east_transvaal_claim_province_scope={'state': {'owner': actor}})
        FlagRuntime.dispatch(rt, FORMED, 'on_country_formed', 'sb_on_ngn_country_formed', actor)
        self.assertIn('sb_swz_east_transvaal_claim_inherited_global_var', rt.global_vars)
        self.assertNotIn('sb_swz_east_transvaal_claim_holder_scope', rt.global_vars)
        self.assertNotIn('sb_swz_east_transvaal_claim_province_scope', rt.global_vars)
        self.assertEqual(['NGN'], rt.refs['s:STATE_EAST_TRANSVAAL']['claims'])

    def test_a_direct_swazi_founder_of_mzansi_ends_the_inheritance_chain_too(self):
        for history, ended in ((['SWZ'], True), (['ZUL'], False)):
            rt = NguniRuntime('MZA')
            rt.founder['history'] = history
            rt.global_vars.update(sb_swz_east_transvaal_claim_tracked_global_var=1,
                                  sb_swz_east_transvaal_claim_checked_global_var=1,
                                  sb_swz_east_transvaal_claim_holder_scope=rt.founder,
                                  sb_swz_east_transvaal_claim_province_scope={'state': {'owner': rt.founder}})
            rt.effect(EFFECTS['sb_sync_swz_east_transvaal_claim_state'], rt.founder)
            self.assertEqual(ended, 'sb_swz_east_transvaal_claim_inherited_global_var' in rt.global_vars)
            self.assertEqual(ended, 'sb_swz_east_transvaal_claim_holder_scope' not in rt.global_vars)

    def test_native_callback_once_per_ngn_preserves_the_founders_journals(self):
        handler = 'sb_on_ngn_country_formed'
        dispatch = field(block(FORMED, handler), 'effect')
        self.assertEqual(('set_variable', '=', FIRED), dispatch[0])
        self.assertEqual('yes', field(field(dispatch, 'trigger_event'), 'popup'))
        event = EVENTS[BIRTH]
        self.assertEqual('yes', field(event, 'fire_only_once'))
        self.assertEqual(['unification_notification_generic'], list(nested(event, 'post_notification')))
        for tag in (*FOUNDERS, 'STA', 'NGN'):
            rt = NguniRuntime(tag)
            actor = rt.founder
            self.assertEqual(tag == 'NGN', rt.condition(field(event, 'trigger'), actor))
            if tag != 'NGN':
                FlagRuntime.dispatch(rt, FORMED, 'on_country_formed', handler, actor)
                self.assertNotIn(FIRED, actor['vars'])
                self.assertNotIn('events', actor)
        for tag, ongoing, north in product(FOUNDERS, (True, False), (True, False)):
            rt = NguniRuntime(tag)
            actor = rt.founder
            if north:
                region = rt.refs['s:STATE_ZAMBEZIA']
                state = dict(owner=actor, state_region=region, vars={}, is_incorporated=False)
                actor['states'].append(state)
                region['states'].append(state)
            rt.effect(REWARD, actor)
            actor['id'] = 'NGN'
            actor['primary_cultures'] = CULTURES | {'cu:nguni'}
            actor['vars']['sb_prerogative_var'] = 43
            movement = dict(type='movement_cultural_minority', culture='cu:shona', modifiers={})
            actor['movements'].append(movement)
            if tag == 'GZA':
                actor['ruler'] = {'template': 'GZA_soshangane'}
                actor['vars']['sb_gaza_consolidation_seeded_var'] = 1
                if ongoing:
                    actor['vars'].update(sb_gaza_je_months_var=17, sb_gaza_next_leakage_month_var=25)
            if ongoing:
                actor['journal_entries'] = {'je_sb_adopt_firearms', 'je_sb_zulu_kingdom' if tag == 'ZUL'
                                            else 'je_sb_consolidating_gaza'}
            for _ in range(2):
                FlagRuntime.dispatch(rt, FORMED, 'on_country_formed', handler, actor)
            self.assertIn(FIRED, actor['vars'])
            self.assertEqual(['NGN'] if tag == 'ZUL' else [], rt.calls)
            self.assertEqual((CULTURES | {'cu:nguni'}) - {'cu:shangaan_tsonga'}, actor['primary_cultures'])
            self.assertEqual(43, actor['vars']['sb_prerogative_var'])
            self.assertIn('je_sb_adopt_firearms', actor['journal_entries'])
            # Every founder holds Lourenço Marques, enough to recover even without Zambezia.
            recover = tag == 'GZA' and not ongoing
            self.assertEqual(['sb_gaza.001', BIRTH] if recover else [BIRTH], actor['events'])
            self.assertEqual(recover or (ongoing and tag != 'ZUL'), 'je_sb_consolidating_gaza' in actor['journal_entries'])
            self.assertEqual(tag == 'GZA' and ongoing, 'sb_gaza_consolidation_activism' in movement['modifiers'])
            if recover:
                self.assertEqual(2, actor['vars']['sb_gaza_je_months_var'])
                self.assertEqual(4, actor['vars']['sb_gaza_next_leakage_month_var'])
                locked = [s for s in actor['states'] if 'sb_gaza_stage_1_incorporation_lock' in s.get('modifiers', {})]
                self.assertEqual([state] if north else [], locked)
                self.assertNotIn('sb_gaza_nguni_dominated_regiments', actor.get('modifiers', {}))
                self.assertNotIn('sb_gaza_movements_launched_var', actor['vars'])
            elif ongoing and tag == 'GZA':
                self.assertEqual(17, actor['vars']['sb_gaza_je_months_var'])
                self.assertEqual(25, actor['vars']['sb_gaza_next_leakage_month_var'])
            for name in REGIONS:
                added = name not in ('TRANSVAAL', 'NORTHERN_TRANSVAAL') and (name != 'ZAMBEZIA' or north)
                self.assertEqual(['NGN'] if added else [], rt.refs['s:STATE_' + name]['claims'], name)

    def test_zambezia_claim_requires_land_or_integrated_msk(self):
        for case in ('land', 'puppet', 'tributary', 'foreign', 'dead'):
            rt = NguniRuntime('NGN')
            region = rt.refs['s:STATE_ZAMBEZIA']
            if case == 'land':
                region['states'].append({'owner': rt.founder})
            else:
                rt.country_for('MSK', alive=case != 'dead', primary_cultures={'cu:ngoni'},
                               overlord=rt.country_for('POR') if case == 'foreign' else rt.founder,
                               is_subject_type='subject_type_tributary' if case == 'tributary' else 'subject_type_puppet')
            rt.effect(EFFECTS['sb_nguni_apply_formation_inheritance'], rt.founder)
            self.assertEqual(['NGN'] if case in ('land', 'puppet') else [], region['claims'], case)

    def test_claims_precede_cultural_changes_and_timed_modifiers_are_visible(self):
        option, = direct(EVENTS[BIRTH], 'option')
        self.assertEqual(BIRTH + '.a', field(option, 'name'))
        self.assertEqual('yes', field(option, 'default_option'))
        synthesis = 'sb_ngn_apply_birth_of_new_nation_synthesis'
        self.assertEqual(['yes'], direct(option, synthesis))
        self.assertEqual(['yes'], list(nested(EVENTS[BIRTH], synthesis)))
        actions = EFFECTS[synthesis]
        start = next(i for i, (key, _, value) in enumerate(actions) if key == 'custom_tooltip' and isinstance(value, list))
        claims = [node for node in actions[:start] if node[0] in ('if', 'else')]
        for existing, east in product((False, True), repeat=2):
            rt = NguniRuntime('NGN')
            rt.founder['primary_cultures'] = {'cu:ndebele'}
            foreign = rt.country_for('TRN')
            for name in ('NORTHERN_TRANSVAAL', 'TRANSVAAL', 'EAST_TRANSVAAL'):
                region = rt.refs['s:STATE_' + name]
                region['states'].append(dict(owner=foreign, homelands={'cu:ndebele'}))
                if (name != 'EAST_TRANSVAAL' and existing) or (name == 'EAST_TRANSVAAL' and east):
                    region['claims'].append('NGN')
            rt.effect(claims, rt.founder)
            for name in ('NORTHERN_TRANSVAAL', 'TRANSVAAL'):
                self.assertEqual(['NGN'] if existing else [], rt.refs['s:STATE_' + name]['claims'])
            self.assertEqual(['NGN'], rt.refs['s:STATE_EAST_TRANSVAAL']['claims'])
            self.assertEqual(.05 if east else None, rt.founder.get('loyalists'))
        self.assertEqual(['sb_ngn_founding_claims_tt', 'sb_ngn_merged_culture_tt', 'sb_ngn_conversion_tt'],
                         [line if isinstance(line, str) else field(line, 'text') for line in direct(actions, 'custom_tooltip')])
        self.assertEqual(['add_modifier'] * 2, [key for key, _, _ in actions[:2]])
        self.assertCountEqual([
            [('name', '=', 'sb_ngn_birth_of_new_nation'), ('months', '=', '120')],
            [('name', '=', 'unification_prestige'), ('days', '=', 'very_long_modifier_time')],
        ], direct(actions, 'add_modifier'))
        modifier = block('common/static_modifiers/sb_modifiers.txt', 'sb_ngn_birth_of_new_nation')
        self.assertEqual('0.20', field(modifier, 'state_assimilation_mult'))

    def test_only_owned_constituent_homelands_and_five_percent_of_local_pops_change(self):
        definition = block('common/country_definitions/sb_countries.txt', 'NGN')
        primaries = {'cu:' + name for name, _, _ in field(definition, 'cultures')}
        combined = 'cu:nguni'
        self.assertEqual(CULTURES | {combined}, primaries)
        self.assertEqual('no', field(field(NGN, 'inherit_primary_culture'), 'always'))
        actions = EFFECTS['sb_ngn_apply_birth_of_new_nation_synthesis']
        applied = [n for n in actions if n[0] == 'custom_tooltip' and isinstance(n[2], list) or n[0] == 'hidden_effect']
        conversion, = nested(applied, 'change_pop_culture')
        self.assertEqual('0.05', field(conversion, 'value'))
        for initial in (primaries, CULTURES | {'cu:tsonga'}):
            rt = SynthesisRuntime()
            # The formation callback has already removed the alternate primary.
            country = rt.scopes['root'] = dict(id='NGN', cultures=initial - {'cu:shangaan_tsonga'})
            rt.regions = [{'cultures': cs} for cs in (
                CULTURES | {'cu:tsonga'}, {'cu:ngoni', combined}, {'cu:sotho'}, {'cu:xhosa'})]
            country['states'] = [dict(owner=country, state_region=r, pops=[]) for r in rt.regions[:3]]
            first, second, third = country['states']
            foreign = dict(owner='CAP', state_region=rt.regions[3], pops=[])
            for culture in CULTURES | {'cu:tsonga', combined}:
                rt.add_pop(first, 200, culture, 'farmers')
            rt.add_pop(second, 400, 'cu:zulu', 'farmers')
            rt.add_pop(third, 100, 'cu:swazi', 'labourers')
            rt.add_pop(foreign, 200, 'cu:xhosa', 'farmers')
            country['pops'] = [p for s in country['states'] for p in s['pops']]
            rt.effect(applied, country)
            self.assertEqual({combined}, country['cultures'])
            self.assertEqual([{combined, 'cu:tsonga'}, {combined}, {'cu:sotho'}, {'cu:xhosa'}],
                             [r['cultures'] for r in rt.regions])
            self.assertEqual({**dict.fromkeys(CULTURES, 190), 'cu:tsonga': 200, combined: 270}, totals(first))
            self.assertEqual({'cu:zulu': 380, combined: 20}, totals(second))
            self.assertEqual({'cu:swazi': 95, combined: 5}, totals(third))
            self.assertEqual({'cu:xhosa': 200}, totals(foreign))
            # Names follow the owner's new culture, so the refresh comes after the change.
            self.assertEqual({combined}, country['renamed_for'])

    def test_a_shared_lourenco_marques_keeps_its_homelands_until_wholly_held(self):
        actions = EFFECTS['sb_ngn_apply_birth_of_new_nation_synthesis']
        merged = next(value for value in direct(actions, 'custom_tooltip') if isinstance(value, list))
        awards = [n for n in merged if n[0] == 'every_scope_state']
        # The event says so whenever another country keeps part of the region.
        notice = actions[actions.index(('custom_tooltip', '=', merged)) + 1]
        for shared in (True, False):
            rt = SynthesisRuntime()
            country = rt.scopes['root'] = dict(id='NGN', cultures={'cu:nguni'})
            coast = {'cultures': {'cu:shangaan_tsonga', 'cu:tsonga'}}
            natal = {'cultures': {'cu:zulu'}}
            rt.regions = [coast, natal]
            country['states'] = [dict(owner=country, state_region=r, pops=[]) for r in rt.regions]
            coast['states'] = [country['states'][0]] + ([{'owner': {'id': 'POR'}}] if shared else [])
            natal['states'] = [country['states'][1], {'owner': {'id': 'CAP'}}]
            original = rt.ref
            known = {'s:STATE_LOURENCO_MARQUES': coast, 'root': country}
            rt.ref = lambda key, *a, **k: known[key] if key in known else original(key, *a, **k)
            rt.effect(awards + [notice], country)
            self.assertEqual(['sb_ngn_shared_lourenco_marques_tt'] if shared else [], rt.tips)
            self.assertEqual({'cu:shangaan_tsonga', 'cu:tsonga'} if shared else {'cu:nguni', 'cu:tsonga'}, coast['cultures'])
            self.assertEqual({'cu:nguni'}, natal['cultures'])


class StoryInteropTests(unittest.TestCase):
    def test_court_reunion_checks_the_dynasty_of_the_original_country(self):
        start = block('common/on_actions/sb_court_on_actions.txt', 'sb_court_on_revolution_start')
        bind = block('common/scripted_effects/sb_court_reunion_effects.txt', 'sb_court_bind_reunion_play')
        demand = block('common/scripted_triggers/sb_court_reunion_triggers.txt', 'sb_court_bound_take_power_demand')
        registration, = (gate for gate in nested(start, 'limit') if 'scope:target' in direct(gate, 'exists'))
        for site, body, guard in (
            ('registration', start, registration),
            ('play', bind, field(field(field(bind, 'if'), 'limit'), 'target')),
            ('demand', demand, field(demand, 'scope:target_country')),
        ):
            with self.subTest(site=site):
                self.assertEqual(['yes'], direct(guard, 'sb_is_zulu_dynasty_country'))
                self.assertNotIn('cd:ZUL', list(nested(body, 'country_definition')))

    def test_only_zul_and_zul_founded_ngn_qualify_for_court_reunion(self):
        dynasty = block('common/scripted_triggers/sb_firearms_triggers.txt', 'sb_is_zulu_dynasty_country')
        rt = NguniRuntime('ZUL')
        self.assertTrue(rt.condition(dynasty, rt.founder))
        self.assertFalse(rt.condition(dynasty, rt.country_for('NGN', alive=True)))
        for tag in FOUNDERS:
            rt = NguniRuntime(tag)
            rt.effect(REWARD, rt.founder)
            rt.founder['id'] = 'NGN'
            rt.scopes['root'] = rt.country_for('GBR')
            self.assertEqual(tag == 'ZUL', rt.condition(dynasty, rt.founder), tag)

    def test_all_three_frontier_schedules_and_griqualand_require_decentralised_xhosa(self):
        pulse = block('common/on_actions/sb_cape_on_action_handlers.txt', 'sb_on_cape_monthly_pulse_country')
        scheduler, = (b for b in nested(pulse, 'if') if
                      direct(field(b, 'limit'), 'sb_xhosa_frontier_war_target_is_launchable'))
        self.assertEqual({'sb_frontier_ai_wars.' + n for n in ('100', '110', '120')},
                         {field(e, 'id') for e in nested(scheduler, 'trigger_event')})
        mineral = definitions('common/scripted_triggers/sb_mineral_discoveries_triggers.txt')
        unsettled = 'sb_eastern_cape_frontier_is_unsettled'
        delivery = block('events/sb_griqualand_east_events.txt', 'sb_griqualand_east.220')
        for gate in (mineral['sb_cap_can_form_gle'], field(delivery, 'trigger')):
            self.assertEqual(['yes'], direct(gate, unsettled))
        rt = NguniRuntime('CAP')
        xho = rt.neighbour('XHO')
        xho['states'].append(dict(state_region=rt.refs['s:STATE_EASTERN_CAPE'], num_provinces=1))
        for kind in ('decentralized', 'unrecognized', 'recognized'):
            xho['is_country_type'] = kind
            frontier, = direct(field(scheduler, 'limit'), 'c:XHO')
            self.assertEqual(kind == 'decentralized', rt.condition(frontier, xho))
            self.assertEqual(kind == 'decentralized', rt.condition(mineral[unsettled], rt.founder))

    def test_charter_seed_and_province_transfers_protect_ngn_and_its_direct_subjects(self):
        owner_check = 'sb_rhodesian_venture_seed_owner_is_eligible'
        rt = NguniRuntime('GBR')
        transfer = block('common/scripted_effects/sb_rhodesian_venture_effects.txt',
                         'sb_rhodesian_venture_transfer_eligible_footprint')
        self.assertEqual(['yes'], list(nested(rt.triggers['sb_rhodesian_venture_has_eligible_seed'], owner_check)))
        branches = direct(transfer, 'if')
        self.assertEqual(14, len(branches))
        for branch in branches:
            self.assertEqual(['yes'], list(nested(field(branch, 'limit'), owner_check)))
        ngn = rt.country_for('NGN', alive=True, top_overlord=rt.founder)
        mtb = rt.country_for('MTB', alive=True, overlord=ngn, top_overlord=rt.founder)
        for owner in (ngn, mtb):
            self.assertFalse(rt.condition(rt.triggers[owner_check], owner))
        mtb['overlord'] = rt.founder
        self.assertTrue(rt.condition(rt.triggers[owner_check], mtb))
        unrelated = rt.country_for('MSH', is_country_type='decentralized')
        self.assertTrue(rt.condition(rt.triggers[owner_check], unrelated))
