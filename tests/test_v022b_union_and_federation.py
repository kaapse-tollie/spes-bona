"""Execute the B5 boundary conditions and verify its country and event handoffs offline."""
import sys
import unittest

from tests.test_v022b_pillars_1_to_3 import direct, nested
from tests.test_zulu_court_politics import CourtRuntime, definitions, with_parameters
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import ROOT


def script(path):
    return (ROOT / path).read_text(encoding='utf-8-sig')


HOMELAND = definitions('common/scripted_triggers/sb_rhodesian_homeland_triggers.txt')
ZAMBEZI_HOOKS = definitions('common/on_actions/sb_rhodesian_homeland_on_actions.txt')
ZAMBEZI_EVENT = block('events/sb_rhodesian_homeland_events.txt', 'sb_rhodesian_homeland.1')
CHARTER_TRIGGERS = definitions('common/scripted_triggers/sb_rhodesian_venture_triggers.txt')
CHARTER_EFFECTS = definitions('common/scripted_effects/sb_rhodesian_venture_effects.txt')


class SettlementRuntime(CourtRuntime):
    """Use a foreign root, separate countries and distinct owner-states in one region."""
    def __init__(self):
        super().__init__([])
        self.scopes['root'] = {'id': 'foreign', 'vars': {}}
        self.refs = {}
        self.triggers = {**HOMELAND, **CHARTER_TRIGGERS}

    def ref(self, key, scope, prev=None):
        if key.startswith(('s:', 'c:', 'region_state:')):
            head, _, tail = key.partition('.')
            obj = self.refs.get(head)
            return self.ref(tail, obj) if tail and obj is not None else obj
        if key.startswith(('flag:', 'cd:')):
            return sys.intern(key)
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, op, val = node
            if key in self.triggers:
                body = self.triggers[key]
                if isinstance(val, list):
                    passed = self.condition(with_parameters(body, val), scope, prev)
                else:
                    passed = self.condition(body, scope, prev) == (val == 'yes')
            elif key == 'culture_percent_state':
                target = field(val, 'target')
                _, comparison, threshold = next(n for n in val if n[0] == 'value')
                assert comparison == '>='
                passed = scope['shares'].get(target, 0) >= float(threshold)
            elif key in ('is_homeland', 'country_has_primary_culture', 'owns_entire_state_region'):
                passed = val in scope.get(key, set())
            elif key in ('is_country_type', 'is_subject_type', 'is_company_type'):
                passed = scope.get(key) == val
            elif key == 'any_country':
                countries = [actor for name, actor in self.refs.items() if name.startswith('c:')]
                passed = any(self.condition(val, actor, scope) for actor in countries)
            elif key in ('is_ai', 'is_at_war', 'is_active_in_diplomatic_play'):
                passed = bool(scope.get(key)) == (val == 'yes')
            elif key == 'is_direct_subject_of':
                passed = scope.get('overlord') is self.ref(val, scope)
            elif key == 'gdp' and isinstance(val, list):
                assert op == '>'
                passed = scope['gdp'] > self.calc(val, scope, prev)
            elif key == 'is_subject':
                passed = (scope.get('overlord') is not None) == (val == 'yes')
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, val = node
            if key.startswith(('c:', 's:', 'region_state:')) or key == 'owning_company':
                target = self.ref(key, scope, prev)
                if target is not None:
                    self.effect(val, target, scope)
            elif key == 'ordered_scope_state':
                candidates = [s for s in scope['states'] if self.condition(field(val, 'limit'), s, scope)]
                ranked = sorted(candidates, key=lambda s: s[field(val, 'order_by')], reverse=True)
                selected = ranked[int(field(val, 'position'))]
                self.effect([n for n in val if n[0] not in ('order_by', 'limit', 'position')], selected, scope)
            elif key == 'add_homeland':
                scope['is_homeland'].add(val)
            elif key == 'remove_owned_country':
                target = self.ref(val, scope)
                scope['owned'].remove(target['id'])
                target.pop('owning_company')
            elif key == 'change_subject_type':
                assert scope.get('overlord') is not None
                scope['is_subject_type'] = val
            elif key in ('remove_diplomatic_pact', 'create_diplomatic_pact'):
                target = self.ref(field(val, 'country'), scope)
                pact = 'subject_type_' + field(val, 'type')
                if key == 'remove_diplomatic_pact':
                    assert target['overlord'] is scope and target['is_subject_type'] == pact
                    target.pop('overlord')
                    target.pop('is_subject_type')
                else:
                    assert 'overlord' not in target
                    target.update(overlord=scope, is_subject_type=pact)
            elif key == 'add_liberty_desire':
                scope['liberty_desire'] += float(val)
            elif key == 'set_country_type':
                scope['is_country_type'] = val
            else:
                super().effect([node], scope, prev)

    def country_for(self, tag, **fields):
        actor = dict(id=tag, vars={}, states=[], **fields)
        self.refs['c:' + tag] = actor
        return actor


class RhodesianHomeland(unittest.TestCase):
    def setUp(self):
        self.rt = SettlementRuntime()
        self.region = self.rt.refs['s:STATE_ZAMBEZI'] = {
            'states': [], 'is_homeland': {'cu:shona', 'cu:ndebele', 'cu:tonga'}}
        self.cap = self.split('CAP', 0.0499, 500, anglo=True)
        self.bsa = self.split('BSA', 0.0499, 100)
        self.foreign = self.split('FRA', 0.80, 900)
        self.handler = ZAMBEZI_HOOKS['sb_check_zambezi_homeland']

    def split(self, tag, share, size, anglo=False):
        owner = self.rt.country_for(tag, country_has_primary_culture={'cu:anglo_african'} if anglo else set())
        state = dict(owner=owner, shares={'cu:anglo_african': share}, state_population=size,
                     state_region=self.region)
        self.rt.refs['region_state:' + tag] = state
        self.region['states'].append(state)
        owner['states'].append(state)
        return state

    def test_region_and_owned_split_boundaries(self):
        gate = field(self.handler, 'trigger')
        self.assertFalse(self.rt.condition(gate, self.cap))
        self.cap['shares']['cu:anglo_african'] = 0.05
        self.assertTrue(self.rt.condition(gate, self.cap))
        self.foreign['owner']['is_country_type'] = 'decentralized'
        self.assertFalse(self.rt.condition(gate, self.cap))

    def test_recipient_preference_and_delayed_eligibility_changes(self):
        self.cap['shares']['cu:anglo_african'] = 0.10
        self.split('SAF', 0.05, 900, anglo=True)
        deliver = field(self.handler, 'effect')
        self.rt.effect(deliver, self.cap)
        self.assertEqual('SAF', self.rt.global_vars['sb_zambezi_homeland_recipient']['id'])
        self.assertFalse(self.rt.condition(field(self.handler, 'trigger'), self.cap))
        # A delivery that never opened releases its seven-day reservation.
        self.assertEqual('7', field(next(nested(deliver, 'set_global_variable')), 'days'))
        del self.rt.global_vars['sb_zambezi_homeland_recipient']
        self.bsa['shares']['cu:anglo_african'] = 0.05
        self.assertTrue(self.rt.condition(field(self.handler, 'trigger'), self.cap))
        self.rt.effect(deliver, self.cap)
        self.assertIs(self.bsa['owner'], self.rt.global_vars['sb_zambezi_homeland_recipient'])
        self.assertFalse(self.rt.condition(field(self.handler, 'trigger'), self.cap))
        eligibility = field(ZAMBEZI_EVENT, 'trigger')
        self.foreign['owner']['is_country_type'] = 'decentralized'
        self.assertFalse(self.rt.condition(eligibility, self.bsa['owner']))
        self.foreign['owner'].pop('is_country_type')
        self.assertTrue(self.rt.condition(eligibility, self.bsa['owner']))
        self.assertFalse(self.rt.condition(eligibility, self.cap['owner']))
        self.rt.effect(field(ZAMBEZI_EVENT, 'immediate'), self.bsa['owner'])
        self.assertEqual({'cu:anglo_african', 'cu:shona', 'cu:tonga', 'cu:ndebele'}, self.region['is_homeland'])
        self.assertFalse(self.rt.condition(field(self.handler, 'trigger'), self.cap))

    def test_owner_change_and_population_pulse_reach_the_same_handler(self):
        owner_route = ZAMBEZI_HOOKS['sb_on_zambezi_owner_change']
        self.assertIn('sb_on_zambezi_owner_change', str(ZAMBEZI_HOOKS['on_state_owner_change']))
        self.assertTrue(self.rt.condition(field(owner_route, 'trigger'), self.bsa))
        self.assertFalse(self.rt.condition(field(owner_route, 'trigger'), {'state_region': {'id': 'ZAMBEZIA'}}))
        for route in (owner_route, ZAMBEZI_HOOKS['on_monthly_pulse']):
            self.assertIn('sb_check_zambezi_homeland', str(field(route, 'on_actions')))


class CharterSettlement(unittest.TestCase):
    def test_only_the_verified_country_leaves_the_company(self):
        rt = SettlementRuntime()
        rt.triggers.update(definitions('common/scripted_triggers/sb_eastern_sphere_triggers.txt'))
        gbr = rt.country_for('GBR', modifiers={'sb_british_south_africa_company_charter_slot': 1})
        bsa = rt.country_for('BSA', alive=True, overlord=gbr, top_overlord=gbr, is_country_type='company',
                             is_subject_type='subject_type_chartered_company')
        gbr['vars'].update(sb_au_bsa_answer='flag:transition', sb_au_offer_recipient=bsa)
        company = bsa['owning_company'] = dict(owner=rt.scopes['root'], owned={'BSA', 'OTHER'},
                                              is_company_type='company_type:company_sb_british_south_africa_company')
        detach = CHARTER_EFFECTS['sb_au_detach_acceding_company']
        rt.effect(detach, bsa)
        self.assertNotIn('sb_au_bsa_acceded', bsa['vars'])
        self.assertEqual({'BSA', 'OTHER'}, company['owned'])
        company['owner'] = gbr
        rt.effect(detach, bsa)
        self.assertEqual({'OTHER'}, company['owned'])
        self.assertIs(gbr, bsa['overlord'])
        self.assertEqual('subject_type_colony', bsa['is_subject_type'])
        self.assertEqual('colonial', bsa['is_country_type'])
        self.assertNotIn('sb_au_bsa_acceded', bsa['vars'])  # only the convention enrols the confirmed colony
        self.assertIn('sb_british_south_africa_company_charter_slot', gbr['modifiers'])
        self.assertNotIn('sb_au_rhodesian_charter_settled', gbr['vars'])
        rt.effect(detach, bsa)
        self.assertEqual({'OTHER'}, company['owned'])

    def test_finalisation_and_monthly_repair_honour_accession(self):
        finalise = CHARTER_EFFECTS['sb_rhodesian_venture_finalize_bsac_company_setup']
        link = next(b for b in direct(finalise, 'if') if list(nested(b, 'add_owned_country')))
        self.assertIn('sb_au_rhodesian_charter_settled', list(nested(field(link, 'limit'), 'has_variable')))
        handlers = definitions('common/on_actions/sb_rhodesian_venture_on_action_handlers.txt')
        monthly = handlers['sb_on_rhodesian_venture_monthly_pulse_country']
        for section in ('trigger', 'effect'):
            self.assertIn('sb_au_rhodesian_charter_settled', list(nested(field(monthly, section), 'has_variable')))


class ConstitutionalBoundaries(unittest.TestCase):
    def setUp(self):
        self.rt = SettlementRuntime()
        for topic in ('sb_acts_of_union', 'sb_saf_formation', 'sb_eastern_sphere', 'sb_afrikaner_bond'):
            self.rt.triggers.update(definitions(f'common/scripted_triggers/{topic}_triggers.txt'))
        self.gbr = self.rt.country_for('GBR', alive=True, gold_reserves=40000)
        self.cap = self.subject('CAP', 'subject_type_colony', 'cu:anglo_african')
        self.trn = self.subject('TRN', 'subject_type_puppet', 'cu:boer')
        self.rt.global_vars['sb_imperial_confederation_scheme_failed_var'] = 1
        self.gbr['vars']['sb_au_phase'] = 'flag:preparation'

    def subject(self, tag, pact, culture):
        return self.rt.country_for(tag, alive=True, top_overlord=self.gbr, overlord=self.gbr,
                                   liberty_desire=25, is_subject_type=pact, country_has_primary_culture={culture})

    def eligible(self, trigger, actor=None):
        return self.rt.condition(self.rt.triggers[trigger], actor or self.gbr)

    def test_every_live_british_boer_must_pass_including_frontier_republics(self):
        self.assertTrue(self.eligible('sb_au_can_open_convention'))
        for tag in ('LJT', 'NRD', 'NAL'):
            with self.subTest(tag=tag):
                country = self.subject(tag, 'subject_type_protectorate', 'cu:afrikaner')
                country['liberty_desire'] = 0
                self.assertFalse(self.eligible('sb_au_can_open_convention'))
                country['is_subject_type'] = 'subject_type_colony'
                country['liberty_desire'] = 25.01
                self.assertFalse(self.eligible('sb_au_can_open_convention'))
                country['liberty_desire'] = 25
                self.assertTrue(self.eligible('sb_au_can_open_convention'))
        country['vars']['sb_natalia_british_colony_resolved_var'] = 1
        self.assertFalse(self.eligible('sb_au_is_british_boer', country))
        self.assertTrue(self.eligible('sb_au_is_british_colony', country))

    def test_lack_of_boer_or_early_failure_and_wartime_reservations(self):
        self.rt.global_vars.clear()
        self.assertFalse(self.eligible('sb_au_preparation_available'))
        self.rt.global_vars['sb_imperial_confederation_scheme_failed_var'] = 1
        for marker in ('sb_bg_active', 'sb_bg_council_queued', 'sb_bg_council_host', 'sb_bg_peace_pending'):
            self.gbr['vars'][marker] = 1
            self.assertFalse(self.eligible('sb_au_can_open_convention'))
            del self.gbr['vars'][marker]
        self.trn['top_overlord'] = self.rt.country_for('FRA')
        self.assertFalse(self.eligible('sb_au_preparation_available'))

    def test_grant_rechecks_named_target_balance_and_cooldown(self):
        pay = definitions('common/scripted_effects/sb_acts_of_union_effects.txt')['sb_au_pay_grant']
        self.trn['gold_reserves'] = 0
        bound = with_parameters(pay, [('TARGET', '=', 'c:TRN')])
        self.trn['liberty_desire'] = 25
        self.rt.effect(bound, self.gbr)
        self.assertEqual(40000, self.gbr['gold_reserves'])
        self.trn['liberty_desire'] = 35.01
        self.gbr['gold_reserves'] = 19999
        self.rt.effect(bound, self.gbr)
        self.assertEqual(0, self.trn['gold_reserves'])
        self.gbr['gold_reserves'] = 40000
        self.rt.effect(bound, self.gbr)
        self.rt.effect(bound, self.gbr)
        self.assertEqual((20000, 20000), (self.trn['gold_reserves'], self.gbr['gold_reserves']))
        self.assertAlmostEqual(25.01, self.trn['liberty_desire'])
        cooldown = next(v for v in nested(pay, 'set_variable') if field(v, 'name') == 'sb_au_grant_cooldown')
        self.assertEqual('180', field(cooldown, 'days'))

    def test_harshness_quote_and_balanced_chances_are_read_from_britain(self):
        values = definitions('common/script_values/sb_acts_of_union_values.txt')
        self.assertEqual(20000, self.rt.calc(values['sb_au_calculate_standard_quote'], self.gbr))
        self.gbr['vars']['sb_guerrilla_harshness_var'] = 3
        standard = self.rt.calc(values['sb_au_calculate_standard_quote'], self.gbr)
        self.assertEqual(35000, standard)
        self.gbr['vars']['sb_au_standard_quote'] = standard
        self.assertEqual(70000, self.rt.calc(values['sb_au_generous_quote'], self.gbr))
        self.assertEqual(17500, self.rt.calc(values['sb_au_limited_quote'], self.gbr))
        for constitution, first in [('non_racial', 20), ('qualified', 0), ('hardline', -20)]:
            for policy, second in [('generous', 10), ('standard', 0), ('limited', -10)]:
                for transfer, third in [('sponsor', 10), ('permit', 0)]:
                    self.gbr['vars'].update(sb_au_franchise='flag:' + constitution,
                                            sb_au_reconciliation='flag:' + policy,
                                            sb_au_territories='flag:' + transfer)
                    self.assertEqual(50 + first + second + third,
                                     self.rt.calc(values['sb_au_protectorate_chance'], self.trn))

    def test_human_and_gdp_founder_order_preserves_first_equal_candidate(self):
        choose = definitions('common/scripted_effects/sb_eastern_sphere_effects.txt')['sb_saf_consider_founder']
        for tag, human, gdp, expected in [('ABY', False, 10, 'ABY'), ('CAP', False, 15, 'CAP'),
                                          ('LJT', True, 2, 'LJT'), ('LYD', False, 100, 'LJT'),
                                          ('ORA', True, 5, 'ORA'), ('TRN', True, 5, 'ORA')]:
            actor = self.rt.country_for(tag, gdp=gdp, is_ai=not human)
            self.rt.effect(choose, actor)
            self.assertEqual(expected, self.rt.scopes['sb_saf_founder']['id'])

    def test_merger_waits_for_ratified_union_district_settlements(self):
        saf = self.rt.country_for('SAF', alive=True)
        union_requirement = field(self.rt.triggers['sb_afrikaner_union_ready_for_merger'], 'custom_tooltip')
        self.gbr['vars']['sb_au_phase'] = 'flag:implementing'
        self.assertFalse(self.rt.condition([('custom_tooltip', '=', union_requirement)], saf))
        self.gbr['vars'].pop('sb_au_phase')
        self.gbr['vars']['sb_au_ratified'] = 1
        self.assertTrue(self.rt.condition([('custom_tooltip', '=', union_requirement)], saf))

    def test_native_saf_uses_only_southern_settler_homelands(self):
        native = block('common/country_formation/sb_formable_countries.txt', 'SAF')
        self.assertIn(('use_culture_states', '=', 'yes'), native)
        self.assertFalse({'states', 'geographic_region'}.intersection(k for k, _, _ in native))
        self.assertEqual('1.0', field(native, 'required_states_fraction'))
        for gate in ('possible', 'ai_will_do'):
            self.assertEqual([('always', '=', 'no')], field(native, gate))
        saf = block('common/country_definitions/zz_sb_southern_africa_country_definition_overrides.txt', 'REPLACE:SAF')
        cultures = [k for k, _, _ in field(saf, 'cultures')]
        self.assertNotIn('british', cultures)
        self.assertCountEqual(('anglo_african', 'cape_dutch', 'boer', 'afrikaner'), cultures)

    def test_ordinary_core_single_foreign_province_and_changing_homelands(self):
        full = self.rt.triggers['sb_can_form_b_saf']
        required = next(v for v in direct(full, 'custom_tooltip') if field(v, 'text') == 'decision_sb_form_b_saf_core_tt')
        regions = [field(params, 'REGION') for params in direct(required, 'sb_saf_owns_core_homeland_if_present')]
        self.assertCountEqual(regions, [
            'STATE_CAPE_COLONY', 'STATE_EASTERN_CAPE', 'STATE_NORTHERN_CAPE', 'STATE_GRIQUALAND_WEST',
            'STATE_VRYSTAAT', 'STATE_DRAKENSBERG', 'STATE_NATAL', 'STATE_ZULULAND',
            'STATE_TRANSVAAL', 'STATE_EAST_TRANSVAAL', 'STATE_NORTHERN_TRANSVAAL',
        ])
        for region in regions:
            self.rt.refs['s:' + region] = {'is_homeland': set()}
        self.trn['owns_entire_state_region'] = set(regions[:-1])
        gates = [n for n in required if n[0] != 'text']
        for culture in ('boer', 'cape_dutch', 'afrikaner', 'anglo_african'):
            self.rt.refs['s:' + regions[-1]]['is_homeland'] = {'cu:' + culture}
            self.assertFalse(self.rt.condition(gates, self.trn))
        for culture in ('sotho', 'british'):
            self.rt.refs['s:' + regions[-1]]['is_homeland'] = {'cu:' + culture}
            self.assertTrue(self.rt.condition(gates, self.trn))
        self.rt.refs['s:' + regions[-1]]['is_homeland'] = {'cu:boer'}
        self.trn['owns_entire_state_region'].add(regions[-1])
        self.assertTrue(self.rt.condition(gates, self.trn))


class FederationRuntime(SettlementRuntime):
    def __init__(self):
        super().__init__()
        self.triggers.update(definitions('common/scripted_triggers/sb_eastern_sphere_triggers.txt'))
        self.effects = definitions('common/scripted_effects/sb_eastern_sphere_effects.txt')
        self.fail_annex = False

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            if node[0] == 'sb_southern_formation_has_blocking_story_transaction':
                if bool(scope.get('blocked')) != (node[2] == 'yes'):
                    return False
            elif not super().condition([node], scope, prev):
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, val = node
            if key == 'sb_saf_inherit_member_story':
                self.effect(with_parameters(self.effects[key], val), scope, prev)
            elif key == 'save_temporary_scope_as':
                self.scopes[val] = scope
            elif key == 'every_direct_subject':
                for subject in [v for v in self.refs.values() if v.get('overlord') is scope]:
                    if self.condition(field(val, 'limit'), subject, scope):
                        self.effect([n for n in val if n[0] != 'limit'], subject, scope)
            elif key == 'annex_with_incorporation':
                if not self.fail_annex:
                    self.refs.pop(val)['alive'] = False
            elif key == 'remove_list_variable':
                scope[field(val, 'name')].remove(self.ref(field(val, 'target'), scope))
            else:
                super().effect([node], scope, prev)


class FederationAccession(unittest.TestCase):
    def test_handoff_requires_a_live_federation_and_rechecks_player_consent(self):
        rt = FederationRuntime()
        decision = definitions('common/decisions/sb_saf_federation_decisions.txt')['decision_sb_consent_to_federal_incorporation']
        gate = rt.triggers['sb_saf_can_consent_to_handoff']
        self.assertLess(gate.index(('exists', '=', 'c:SAF')), gate.index(('is_direct_subject_of', '=', 'c:SAF')))
        shown, possible, take = (field(decision, key) for key in ('is_shown', 'possible', 'when_taken'))
        for check in (possible, field(field(take, 'if'), 'limit')):
            self.assertIn(('c:SAF', '?=', [('is_ai', '=', 'yes')]), field(check, 'OR'))
        member = rt.country_for('TRN', is_ai=False, liberty_desire=0, is_subject_type='subject_type_sb_confederal_state')
        member['country_definition'] = rt.ref('cd:TRN', member)
        consent = 'sb_saf_accepts_federal_handoff'
        self.assertFalse(rt.condition(shown, member))
        saf = member['overlord'] = rt.country_for('SAF', is_ai=False)
        saf['vars']['sb_confederated_south_africa_var'] = 1
        self.assertFalse(rt.condition(shown, member))
        saf['sb_saf_outstanding_members'] = [member['country_definition']]
        self.assertTrue(rt.condition(shown, member))
        self.assertFalse(rt.condition(possible, member))
        gbr = rt.country_for('GBR', is_ai=True)
        member['overlord'] = gbr
        self.assertFalse(rt.condition(shown, member))
        member['overlord'] = saf
        member['liberty_desire'] = 1
        self.assertFalse(rt.condition(possible, member))
        member['liberty_desire'] = 0
        self.assertTrue(rt.condition(possible, member))
        gbr['is_ai'], saf['is_ai'] = False, True
        self.assertTrue(rt.condition(possible, member))
        rt.refs.pop('c:SAF')
        rt.effect(take, member)
        self.assertNotIn(consent, member['vars'])
        rt.refs['c:SAF'] = saf
        rt.effect(take, member)
        self.assertIn(consent, member['vars'])
        self.assertFalse(rt.condition(shown, member))

    def test_only_successful_named_annexations_advance_the_founding_roster(self):
        rt = FederationRuntime()
        saf = rt.country_for('SAF', is_ai=False)
        saf['vars'].update(sb_confederated_south_africa_var=1, sb_saf_roster_initialised=1)
        saf['sb_saf_founding_members'] = [rt.ref('cd:' + tag, saf) for tag in ('TRN', 'ORA')]
        saf['sb_saf_outstanding_members'] = list(saf['sb_saf_founding_members'])
        for tag in ('ORA', 'TRN'):
            rt.country_for(tag, alive=True, overlord=saf, is_ai=True, liberty_desire=0,
                           is_subject_type='subject_type_sb_confederal_state')
        target = rt.refs['c:TRN']
        target['vars']['sb_kimberley_trn_claimant_var'] = 1
        def federate(tag):
            body = rt.effects['sb_saf_federate_with']
            rt.effect(with_parameters(body, [('TAG', '=', tag)]), saf)
        for key, val in [('liberty_desire', 0.01), ('is_at_war', True),
                         ('is_active_in_diplomatic_play', True), ('overlord', None)]:
            old = target.get(key)
            target[key] = val
            federate('TRN')
            self.assertTrue(target['alive'])
            target[key] = old
        rt.fail_annex = True
        federate('TRN')
        self.assertEqual(['cd:TRN', 'cd:ORA'], saf['sb_saf_outstanding_members'])
        rt.fail_annex = False
        federate('TRN')
        self.assertFalse(target['alive'])
        self.assertIn('sb_kimberley_trn_claimant_var', saf['vars'])
        self.assertTrue(rt.refs['c:ORA']['alive'])
        self.assertNotIn('sb_federated_south_africa_var', saf['vars'])
        federate('ORA')
        self.assertEqual([], saf['sb_saf_outstanding_members'])
        self.assertIn('sb_federated_south_africa_var', saf['vars'])

    def test_decisions_bind_the_same_tag_at_every_entry_point(self):
        decisions = definitions('common/decisions/sb_saf_federation_decisions.txt')
        expected = {'ABY', 'BSA', 'CAP', 'KLR', 'LJT', 'LYD', 'NAL', 'NRD', 'NRP', 'ORA', 'SGO', 'TRN', 'ZPB'}
        tags = set()
        for name, entry in decisions.items():
            if name.startswith('decision_sb_federate_with_'):
                tag = name.split('_')[-1].upper()
                tags.add(tag)
                for section, helper in [('is_shown', 'sb_saf_is_outstanding_signatory'),
                                        ('possible', 'sb_saf_can_federate_with'),
                                        ('when_taken', 'sb_saf_federate_with')]:
                    self.assertEqual(tag, field(next(nested(field(entry, section), helper)), 'TAG'))
        self.assertEqual(expected, tags)
        rt = FederationRuntime()
        saf = rt.country_for('SAF')
        for initialised in (False, True):
            if initialised:
                saf['vars']['sb_saf_roster_initialised'] = 1
            self.assertFalse(rt.condition(rt.triggers['sb_saf_has_absorbed_founding_roster'], saf))


class ConventionEventContracts(unittest.TestCase):
    event_file = 'events/sb_acts_of_union_events.txt'
    pool_file = 'common/scripted_effects/sb_acts_of_union_pool_effects.txt'

    def test_lane_filters_default_labels_and_issue_receipts_agree(self):
        rt = SettlementRuntime()
        britain = rt.country_for('GBR')
        record = block('common/scripted_effects/sb_acts_of_union_effects.txt', 'sb_au_record_issue')
        for number, phase, next_phase, receipt, outcomes in [
                (10, 'territories', 'franchise', 'sb_au_territories',
                 {'liberal': ['guarantee'], 'balanced': ['permit', 'sponsor', 'exclude'], 'settler': ['exclude']}),
                (11, 'franchise', 'reconciliation', 'sb_au_franchise',
                 {'liberal': ['non_racial'], 'balanced': ['qualified', 'non_racial', 'hardline'], 'settler': ['hardline']})]:
            event_id = f'sb_acts_of_union.{number:03d}'
            event = block(self.event_file, event_id)
            for lane, expected in outcomes.items():
                initial = dict(sb_au_lane='flag:' + lane, sb_au_phase='flag:' + phase,
                               sb_au_issue_pending='flag:' + phase, sb_au_issue_recipient=britain)
                britain['vars'] = initial.copy()
                self.assertTrue(rt.condition(field(event, 'trigger'), britain))
                choices = [o for o in direct(event, 'option') if all(
                    rt.condition(gate, britain) for gate in direct(o, 'trigger'))]
                self.assertEqual(len(expected), len(choices))
                defaults = [o for o in choices if direct(o, 'default_option') == ['yes']]
                self.assertEqual(1, len(defaults))
                labels = [field(name, 'text') for name in direct(defaults[0], 'name')
                          if rt.condition(field(name, 'trigger'), britain)]
                self.assertEqual([event_id + '.a.' + lane], labels)
                for choice, outcome in zip(choices, expected):
                    with self.subTest(event=event_id, lane=lane, outcome=outcome):
                        britain['vars'] = initial.copy()
                        actions = list(rt.branches(choice, britain))
                        calls = list(nested(actions, 'sb_au_record_issue'))
                        self.assertEqual(1, len(calls))
                        effect = with_parameters(record, calls[0])
                        rt.effect(effect, britain)
                        self.assertEqual('flag:' + outcome, britain['vars'][receipt])
                        self.assertEqual('flag:' + next_phase, britain['vars']['sb_au_phase'])
                        self.assertNotIn('sb_au_issue_pending', britain['vars'])
                        # A repeated old choice cannot consume the next issue's reservation.
                        britain['vars']['sb_au_issue_pending'] = 'flag:' + next_phase
                        rt.effect(effect, britain)
                        self.assertEqual('flag:' + next_phase, britain['vars']['sb_au_issue_pending'])

    def test_monthly_pool_once_per_incident_and_ratification_consumers(self):
        dispatch = block(self.pool_file, 'sb_au_monthly_incident')
        on_action = field(next(nested(dispatch, 'trigger_event')), 'on_action')
        schedule = block('common/on_actions/sb_acts_of_union_incidents.txt', on_action)
        destinations = [dest for weight, _, dest in field(schedule, 'random_events') if weight.isdigit()]
        self.assertEqual([f'sb_acts_of_union.{i:03d}' for i in range(20, 26)], destinations)
        consume = block(self.pool_file, 'sb_au_apply_convention_settlements')
        for dest in destinations:
            event = block(self.event_file, dest)
            self.assertEqual('yes', field(event, 'fire_only_once'))
            self.assertIn(('country_definition', '=', 'cd:GBR'), field(event, 'trigger'))
            self.assertIn(('set_variable', '=', 'sb_au_incident_pending'), field(event, 'immediate'))
            self.assertIn(('remove_variable', '=', 'sb_au_incident_pending'), field(event, 'after'))
            choices = direct(event, 'option')
            self.assertGreaterEqual(len(choices), 2)
            for choice in choices:
                for result in nested(choice, 'set_variable'):
                    var_name, option = field(result, 'name'), field(result, 'value')
                    self.assertIn(option, list(nested(consume, 'var:' + var_name)),
                                  f'{dest} outcome {var_name} = {option} is never applied')

    def test_delegation_requires_an_actual_restricted_franchise(self):
        rt = SettlementRuntime()
        gbr = rt.country_for('GBR')
        gate = field(block(self.event_file, 'sb_acts_of_union.023'), 'trigger')
        for lane in ('liberal', 'balanced', 'settler'):
            for franchise in (None, 'non_racial', 'qualified', 'hardline'):
                gbr['vars'] = {'sb_au_lane': 'flag:' + lane}
                if franchise is not None:
                    gbr['vars']['sb_au_franchise'] = 'flag:' + franchise
                self.assertEqual(lane != 'liberal' and franchise in ('qualified', 'hardline'),
                                 rt.condition(gate, gbr))


class RatificationRuntime(SettlementRuntime):
    """Add counted signatory lists and controlled independent draws to the shared fixture."""
    def __init__(self):
        super().__init__()
        for topic in ('sb_acts_of_union', 'sb_eastern_sphere', 'sb_afrikaner_bond', 'sb_saf_formation'):
            self.triggers.update(definitions(f'common/scripted_triggers/{topic}_triggers.txt'))
        self.values = definitions('common/script_values/sb_acts_of_union_values.txt')
        self.draws = []
        self.calls = []

    def ref(self, key, scope, prev=None):
        if key == 'country_definition' and scope:
            return sys.intern('cd:' + scope['id'])
        if key.startswith('rank_value:'):
            return key
        if key in self.values:
            return self.calc(self.values[key], scope, prev)
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, val in nodes:
            if key == 'any_in_list' and direct(val, 'count'):
                entries = scope.get(field(val, 'variable'), [])
                conditions = [n for n in val if n[0] not in ('count', 'variable')]
                matched = sum(self.condition(conditions, entry, scope) for entry in entries)
                comparison = next(op for key, op, _ in val if key == 'count')
                count = self.ref(field(val, 'count'), scope)
                if not {'=': matched == count, '>=': matched >= count, '>': matched > count}[comparison]:
                    return False
            elif not super().condition([(key, op, val)], scope, prev):
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, val in self.branches(nodes, scope, prev):
            if key == 'random':
                chance = self.ref(field(val, 'chance'), scope)
                if self.draws.pop(0) < chance:
                    self.effect([n for n in val if n[0] != 'chance'], scope, prev)
            elif key in ('sb_au_detach_acceding_company', 'sb_au_enrol_signatory', 'sb_au_maybe_ratify'):
                self.calls.append((key, scope['id']))
            elif key in ('sb_au_try_accession', 'sb_au_end_accession_offer'):
                self.effect(definitions('common/scripted_effects/sb_acts_of_union_effects.txt')[key], scope, prev)
            else:
                super().effect([(key, op, val)], scope, prev)


class RatificationSettlement(unittest.TestCase):
    def setUp(self):
        self.rt = RatificationRuntime()
        self.effects = definitions('common/scripted_effects/sb_acts_of_union_effects.txt')
        self.gbr = self.rt.country_for('GBR', alive=True, gold_reserves=35000, country_rank='rank_value:great_power')
        self.gbr['vars'].update(sb_au_phase='flag:ratification', sb_au_territories='flag:permit',
                                sb_au_franchise='flag:qualified', sb_au_reconciliation='flag:standard',
                                sb_au_bsa_answer='flag:absent', sb_au_cost=35000, sb_au_roster_count=2)
        self.rt.global_vars['sb_imperial_confederation_scheme_failed_var'] = 1
        actors = []
        for tag, culture, delegation in [('CAP', 'anglo_african', 'colony'), ('TRN', 'boer', 'boer')]:
            actor = self.rt.country_for(tag, alive=True, overlord=self.gbr, top_overlord=self.gbr,
                                        is_subject_type='subject_type_colony', liberty_desire=25,
                                        country_has_primary_culture={'cu:' + culture})
            actor['vars'].update(sb_au_original_definition=self.rt.ref('country_definition', actor),
                                 sb_au_consent='flag:accepted', sb_au_delegation='flag:' + delegation)
            actors.append(actor)
        self.gbr['sb_au_signatories'] = actors

    def test_required_parties_and_cash_are_rechecked_before_constitution(self):
        def ready():
            return self.rt.condition(self.rt.triggers['sb_au_ready_to_ratify'], self.gbr)
        self.assertTrue(ready())
        self.gbr['gold_reserves'] -= 1
        self.assertFalse(ready())
        self.gbr['gold_reserves'] += 1
        cape, republic = self.gbr['sb_au_signatories']
        for key, replacement in [('vars', {**republic['vars'], 'sb_au_original_definition': 'cd:LYD'}),
                                 ('vars', {**republic['vars'], 'sb_au_consent': 'flag:invited'}),
                                 ('top_overlord', self.rt.country_for('FRA')), ('alive', False)]:
            saved = republic[key]
            republic[key] = replacement
            self.assertFalse(ready(), key)
            republic[key] = saved
        # The native iterator can drop dead countries. A replacement Boer under
        # Britain does not satisfy the missing recorded signatory.
        self.gbr['sb_au_signatories'] = [cape]
        self.assertFalse(ready())
        self.gbr['sb_au_signatories'].append(republic)
        self.rt.country_for('NRD', alive=True, overlord=self.gbr, top_overlord=self.gbr,
                            is_subject_type='subject_type_protectorate', liberty_desire=80,
                            country_has_primary_culture={'cu:boer'})
        self.assertTrue(ready(), 'A new Level 2 government did not sign the frozen roster')

    def test_fixed_territories_draw_independently_and_the_implementation_retry_cannot_reroll(self):
        self.gbr['sb_au_territories_at_open'] = [
            self.rt.country_for(tag, alive=True, top_overlord=self.gbr) for tag in ('BST', 'SWZ', 'TSW')]
        commits = list(nested(self.effects['sb_au_constitute_union'], 'sb_au_roll_territory'))
        self.assertEqual(['BST', 'SWZ', 'TSW'], [field(args, 'TAG') for args in commits])
        for vote, draws, expected in [
                ('permit', [49, 50, 12], ['included', 'excluded', 'included']),
                ('guarantee', [], ['included'] * 3), ('exclude', [], ['excluded'] * 3)]:
            self.gbr['vars']['sb_au_territories'] = 'flag:' + vote
            self.rt.draws = draws.copy()
            for args in commits:
                self.rt.effect(with_parameters(self.effects['sb_au_roll_territory'], args), self.gbr)
            self.assertEqual([], self.rt.draws)
            self.assertEqual(['flag:' + result for result in expected], [
                self.gbr['vars']['sb_au_' + tag + '_result'] for tag in ('BST', 'SWZ', 'TSW')])
        finish = self.effects['sb_au_finish_ratification']
        self.assertFalse(list(nested(finish, 'sb_au_roll_territory')))
        self.assertFalse(list(nested(finish, 'add_treasury')))
        retry = next(branch for branch in direct(self.effects['sb_au_monthly'], 'if')
                     if ('var:sb_au_phase', '?=', 'flag:implementing') in field(branch, 'limit'))
        self.assertEqual(['yes'], direct(retry, 'sb_au_finish_ratification'))

    def test_constitution_order_and_completion_receipt(self):
        # Follow calls across country scope switches; the flag settlement and
        # payment have different lifetime boundaries on the former tag and GBR.
        def names(nodes):
            result = []
            for key, _, val in nodes:
                result.append(key if key != 'set_variable' else
                              (val if isinstance(val, str) else field(val, 'name')))
                if isinstance(val, list):
                    result.extend(names(val))
            return result

        def ordered(nodes, *expected):
            sequence = names(nodes)
            positions = [sequence.index(key) for key in expected]
            self.assertEqual(sorted(positions), positions)

        start = self.effects['sb_au_constitute_union']
        ordered(start, 'sb_au_valid_responsible_colony', 'sb_saf_record_imperial_founder',
                'sb_saf_flag_settlement', 'change_tag', 'sb_union_south_africa_var',
                'add_treasury', 'sb_au_roll_territory', 'sb_au_finish_ratification')
        finish = self.effects['sb_au_finish_ratification']
        ordered(finish, 'sb_apply_responsible_colony_subject_type_from_overlord', 'sb_au_settle_territory',
                'sb_au_absorb_member', 'sb_au_apply_constitution', 'sb_au_ratified_citizenship', 'sb_au_ratified')
        ordered(self.effects['sb_au_apply_constitution'], 'sb_apply_responsible_colony_governance_from_overlord',
                'activate_law', 'add_primary_culture')
        ordered(self.effects['sb_au_absorb_member'], 'play_as', 'sb_saf_inherit_member_story',
                'annex_with_incorporation', 'remove_list_variable')

    def test_only_live_offeree_can_record_its_answer_and_charge_is_deferred_to_ratification(self):
        bsa = self.rt.country_for('BSA', alive=True, is_ai=True, overlord=self.gbr, top_overlord=self.gbr,
                                  is_country_type='colonial', is_subject_type='subject_type_colony')
        self.rt.refs['s:STATE_ZAMBEZI'] = {'id': 'Zambezi'}
        bsa['states'] = [{'state_region': self.rt.refs['s:STATE_ZAMBEZI']}]
        offer = block('events/sb_acts_of_union_events.txt', 'sb_acts_of_union.014')
        for answer, expected in [
                ('accepted', [('sb_au_detach_acceding_company', 'BSA'), ('sb_au_enrol_signatory', 'BSA'),
                              ('sb_au_maybe_ratify', 'GBR')]), ('refused', [('sb_au_maybe_ratify', 'GBR')])]:
            self.gbr['vars']['sb_au_bsa_answer'] = 'flag:offered'
            self.gbr['vars']['sb_au_offer_recipient'] = bsa
            self.rt.calls.clear()
            choice = next(o for o in direct(offer, 'option')
                          if field(next(nested(o, 'sb_au_answer_accession')), 'ACCEPT') == ('yes' if answer == 'accepted' else 'no'))
            self.assertEqual(1, len(direct(choice, 'c:GBR')))
            args = next(nested(choice, 'sb_au_answer_accession'))
            effect = with_parameters(self.effects['sb_au_answer_accession'], args)
            self.rt.effect(effect, self.gbr)
            self.rt.effect(effect, self.gbr)
            self.assertEqual(expected, self.rt.calls)
            self.assertEqual('flag:' + answer, self.gbr['vars']['sb_au_bsa_answer'])
            self.assertEqual(35000, self.gbr['gold_reserves'])
        self.gbr['vars']['sb_au_bsa_answer'] = 'flag:offered'
        self.gbr['vars']['sb_au_offer_recipient'] = bsa
        bsa['overlord'] = self.rt.country_for('POR')
        self.rt.calls.clear()
        self.rt.effect(effect, self.gbr)
        self.assertEqual([], self.rt.calls)
        self.assertEqual('flag:offered', self.gbr['vars']['sb_au_bsa_answer'])
