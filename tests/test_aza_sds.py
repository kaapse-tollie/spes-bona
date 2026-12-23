"""Exercise Azania's scripted action gates and transfers. Diplomacy delivery needs DP replay."""
from itertools import product
import unittest

from tests.test_sotho_tswana_formation import FormationRuntime
from tests.test_zulu_court_politics import definitions, with_parameters
from tests.test_zulu_frontier_followup import field


ACTIONS = definitions('common/diplomatic_actions/sb_aza_sds.txt')
HOOKS = definitions('common/on_actions/sb_aza_sds.txt')
EFFECTS = definitions('common/scripted_effects/sb_aza_sds.txt')
EFFECTS['sb_mza_retire_trek_opener'] = definitions(
    'common/scripted_effects/sb_mza_union.txt')['sb_mza_retire_trek_opener']
TRIGGERS = {name: body for source in ('sb_nguni_triggers', 'sb_mza_union', 'sb_azania_triggers', 'sb_aza_sds')
            for name, body in definitions(f'common/scripted_triggers/{source}.txt').items()}
LAWS = {'law_type:law_no_colonial_affairs', 'law_type:law_council_republic'}
FOUNDED = 'sb_aza_founded_var'
PENDING = 'sb_aza_sds_conversion_pending_var'
SDS = 'subject_type_sb_aza_sds'
UPLIFT, INTEGRATE = 'sb_aza_sds_uplift', 'sb_aza_sds_integrate'
SOUTH = 'sr:region_southern_africa'


class DevelopmentRuntime(FormationRuntime):
    """Reuse the land-border and pact fixture, with owner-state merges on annexation."""
    def __init__(self, recognized=True):
        super().__init__()
        self.triggers.update(TRIGGERS)
        self.aza = self.country_for('AZA', alive=True, laws=LAWS.copy(), primary_cultures={'cu:nguni'},
                                    is_country_type='recognized' if recognized else 'unrecognized',
                                    country_rank='minor_power' if recognized else 'unrecognized_regional_power')
        self.aza['vars'][FOUNDED] = 1
        self.outsider = self.country_for('GBR', alive=True)
        self.regions = {}
        self.grants = []
        self.transfers = []
        self.add_state(self.aza, 'Botswana', 8)

    def add_state(self, owner, region, provinces, land=None):
        area = self.regions.setdefault(region, dict(id=region, states=[], vars={}))
        chunk = dict(owner=owner, num_provinces=provinces, state_region=area, region=SOUTH, land=land)
        owner['states'].append(chunk)
        area['states'].append(chunk)
        return chunk

    def neighbour(self, tag='HRO', cultures=('herero', 'damara'), land=None):
        target = self.country_for(tag, alive=True, is_country_type='decentralized',
                                  country_rank='unrecognized_power', primary_cultures={'cu:' + c for c in cultures})
        self.add_state(target, tag, 3, land or self.aza)
        return target

    def available(self, key, target):
        self.scopes = {'root': self.aza, 'target_country': target}
        return all(self.condition(field(ACTIONS[key], gate), self.aza)
                   for gate in ('selectable', 'potential', 'possible'))

    def accept(self, key, target):
        # A proposal can have become invalid since its preview. Re-enter only the acceptance effect.
        self.scopes = {'root': self.aza, 'target_country': target}
        self.lists = {}
        self.effect(field(ACTIONS[key], 'accept_effect'), self.aza)
        assert all(not area['vars'] for area in self.regions.values())

    def pulse(self, owner=None):
        hook = 'on_law_activated' if owner else 'on_monthly_pulse'
        foreign = {'owner': owner} if owner else {}
        self.scopes = {'root': foreign}
        for name, _, _ in field(HOOKS[hook], 'on_actions'):
            if self.condition(field(HOOKS[name], 'trigger'), foreign):
                self.effect(field(HOOKS[name], 'effect'), foreign)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, arg = node
            if key == 'hidden_trigger':
                passed = self.condition(arg, scope, prev)
            elif key == 'region':
                passed = scope[key] == arg
            elif key == 'has_discrimination_trait_group':
                groups = {'heritage_group_african': {'herero', 'damara', 'san', 'nguni', 'shona', 'sb_raid_transfer'},
                          'language_group_bantu': {'herero', 'nguni', 'shona', 'sb_raid_transfer', 'foreign_bantu'}}
                passed = scope.removeprefix('cu:') in groups[arg]
            elif key == 'is_primary_culture_of':
                passed = scope in self.ref(arg, scope)['primary_cultures']
            elif key == 'any_in_list':
                test = all if ('count', '=', 'all') in arg else any
                body = [n for n in arg if n[0] not in ('list', 'count')]
                passed = test(self.condition(body, item, scope) for item in self.lists.get(field(arg, 'list'), []))
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True

    def annex(self, actor, target):
        self.transfers.append(target['id'])
        if target.get('blocked'):
            return
        for state in target['states']:
            region = state['state_region']
            region['states'].remove(state)
            recipient = self.outsider if region['id'] == target.get('divert') else actor
            existing = next((s for s in region['states'] if s['owner'] is recipient), None)
            if existing:
                existing['num_provinces'] += state['num_provinces']
            else:
                self.add_state(recipient, region['id'], state['num_provinces'])
        target.update(states=[], alive=False, overlord=None)

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, arg = node
            if key in EFFECTS:
                body = EFFECTS[key]
                self.effect(with_parameters(body, arg) if isinstance(arg, list) else body, scope, prev)
            elif key == 'save_temporary_scope_value_as':
                self.scopes[field(arg, 'name')] = self.ref(field(arg, 'value'), scope)
            elif key == 'set_variable' and isinstance(arg, list):
                value = field(arg, 'value')
                loop = field(value, 'every_scope_state')
                scope['vars'][field(arg, 'name')] = float(field(value, 'value')) + sum(
                    self.calc([n for n in loop if n[0] != 'limit'], state, scope)
                    for state in scope['states'] if self.condition(field(loop, 'limit'), state, scope))
            elif key == 'add_to_temporary_list':
                self.lists.setdefault(arg, []).append(scope)
            elif key in ('every_direct_subject', 'every_scope_state', 'every_primary_culture', 'every_in_list'):
                if key == 'every_direct_subject':
                    candidates = [s for s in self.subjects(scope) if s['overlord'] is scope]
                elif key == 'every_in_list':
                    candidates = self.lists.get(field(arg, 'list'), [])
                else:
                    candidates = scope['states' if key == 'every_scope_state' else 'primary_cultures']
                limit = next((v for k, _, v in arg if k == 'limit'), [])
                for item in candidates:
                    if self.condition(limit, item, scope):
                        self.effect([n for n in arg if n[0] not in ('limit', 'list')], item, scope)
            elif key == 'state_region':
                self.effect(arg, scope[key], scope)
            elif key == 'add_primary_culture':
                culture = self.ref(arg, scope, prev)
                self.grants.append((scope['id'], culture))
                scope['primary_cultures'].add(culture)
            elif key == 'annex':
                self.annex(scope, self.ref(arg, scope))
            elif key == 'change_subject_type' and scope.get('reject_change'):
                continue
            elif key == 'add_liberty_desire':
                scope['liberty_desire'] += self.calc(arg, scope, prev)
            else:
                super().effect([node], scope, prev)


class DevelopmentActions(unittest.TestCase):
    def test_pact_and_restoration_are_not_independent_offers(self):
        subject = definitions('common/subject_types/sb_aza_sds.txt')[SDS]
        pact = ACTIONS[field(subject, 'diplomatic_action')]
        goal = definitions('common/war_goal_types/sb_aza_sds.txt')[field(subject, 're_establish_war_goal')]
        self.assertEqual('1', field(subject, 'autonomy_level'))
        self.assertFalse(any('autonomy_subject_type_alternatives' in k for k, _, _ in subject))
        self.assertEqual('no', field(field(pact, 'potential'), 'always'))
        self.assertEqual('no', field(field(goal, 'possible'), 'always'))
        for data in (field(pact, 'pact'), goal):
            self.assertEqual(SDS, field(data, 'subject_type'))
        self.assertFalse(any(k in ('income_transfer', 'requirement_to_maintain') for k, _, _ in field(pact, 'pact')))

    def test_uplift_through_any_subject_land_only_and_failed_pact_rollback(self):
        for recognized, route in product((False, True), ('direct', 'subject', 'indirect', 'sea', 'foreign')):
            rt = DevelopmentRuntime(recognized)
            subject = rt.country_for('TSW', alive=True, overlord=rt.aza)
            land = {'direct': rt.aza, 'subject': subject, 'indirect': rt.country_for('SAN', alive=True, overlord=subject),
                    'sea': rt.outsider, 'foreign': rt.aza}[route]
            target = rt.neighbour(land=land)
            target['states'][0]['sea'] = rt.aza
            if route == 'foreign':
                target['states'][0]['region'] = 'sr:region_brazil'
            eligible = route not in ('sea', 'foreign')
            self.assertEqual(eligible, rt.available(UPLIFT, target))
            rt.accept(UPLIFT, target)
            if eligible:
                self.assertIs(rt.aza, target['overlord'])
                self.assertEqual(SDS, target['is_subject_type'])
                self.assertEqual(50, target['liberty_desire'])
                self.assertFalse(rt.available(UPLIFT, target))
            else:
                self.assertFalse(rt.pacts)
            self.assertFalse(rt.grants)
        warbands = {'native_conscription_3': 1, 'kept': 1}
        target = rt.neighbour('SAN2', ('san',))
        target.update(reject_pact=True, modifiers=dict(warbands))
        rt.accept(UPLIFT, target)
        self.assertEqual('decentralized', target['is_country_type'])
        self.assertNotIn('overlord', target)
        self.assertEqual(warbands, target['modifiers'])
        target.pop('reject_pact')
        rt.accept(UPLIFT, target)
        self.assertIs(rt.aza, target['overlord'])
        self.assertEqual({'kept'}, set(target['modifiers']))

    def test_held_uplift_revalidates_current_actor_target_and_border(self):
        for change in ('retag', 'unfounded', 'war', 'play', 'centralised', 'subject', 'lost border', 'corridor'):
            rt = DevelopmentRuntime()
            target = rt.neighbour('TSW')
            self.assertTrue(rt.available(UPLIFT, target))
            if change == 'retag':
                rt.aza['id'] = 'NGN'
            elif change == 'unfounded':
                rt.aza['vars'].clear()
            elif change == 'war':
                rt.aza['is_at_war'] = True
            elif change == 'play':
                target['is_active_in_diplomatic_play'] = True
            elif change == 'centralised':
                target['is_country_type'] = 'unrecognized'
            elif change == 'subject':
                target['overlord'] = rt.outsider
            elif change == 'corridor':
                rt.global_vars['sb_bechuanaland_corridor_open_global_var'] = 1
            else:
                target['states'][0]['land'] = rt.outsider
            rt.accept(UPLIFT, target)
            self.assertFalse(rt.pacts, change)

    def test_agreement_threshold_and_live_primaries_across_successive_integrations(self):
        rt = DevelopmentRuntime()
        first = rt.neighbour('SAN', ('san',))
        rt.accept(UPLIFT, first)
        target = rt.neighbour(land=first)
        rt.add_state(target, 'Botswana', 2)
        rt.add_state(rt.outsider, 'Botswana', 1)
        rt.accept(UPLIFT, target)
        ai = field(ACTIONS[INTEGRATE], 'ai')
        self.assertEqual('yes', field(ACTIONS[INTEGRATE], 'requires_approval'))
        self.assertEqual('no', field(ACTIONS[INTEGRATE], 'uses_random_approval'))
        self.assertGreater(rt.calc(field(ai, 'accept_score'), target), 0)
        for ld in (50, 0.001, 0):
            target['liberty_desire'] = ld
            self.assertEqual(ld == 0, rt.available(INTEGRATE, target))
            self.assertEqual(ld == 0, rt.condition(field(ai, 'will_propose'), rt.aza))
        self.assertFalse(rt.grants)
        target['primary_cultures'].update({'cu:nguni', 'cu:sb_raid_transfer', 'cu:foreign_bantu'})
        rt.accept(INTEGRATE, target)
        rt.accept(INTEGRATE, target)
        self.assertEqual([('AZA', 'cu:herero')], rt.grants)
        first['liberty_desire'] = 0
        rt.accept(INTEGRATE, first)
        self.assertFalse(first['alive'])
        self.assertEqual([('AZA', 'cu:herero')], rt.grants)
        second = rt.neighbour('MSH', ('herero',))
        rt.accept(UPLIFT, second)
        second['liberty_desire'] = 0
        self.assertTrue(rt.available(INTEGRATE, second))
        second['primary_cultures'].add('cu:shona')
        rt.accept(INTEGRATE, second)
        self.assertEqual([('AZA', 'cu:herero'), ('AZA', 'cu:shona')], rt.grants)
        self.assertEqual(['HRO', 'SAN', 'MSH'], rt.transfers)

    def test_changed_relationship_and_failed_or_diverted_transfer_never_reward(self):
        for change in ('blocked', 'divert', 'indirect', 'type', 'liberty', 'war', 'law changed', 'lost territory'):
            rt = DevelopmentRuntime()
            target = rt.neighbour()
            rt.add_state(target, 'Botswana', 4)
            rt.accept(UPLIFT, target)
            target['liberty_desire'] = 0
            self.assertTrue(rt.available(INTEGRATE, target))
            if change == 'blocked':
                target['blocked'] = True
            elif change == 'divert':
                target['divert'] = 'Botswana'
            elif change == 'indirect':
                target['overlord'] = rt.country_for('SAN', overlord=rt.aza, alive=True)
            elif change == 'type':
                target['is_subject_type'] = 'subject_type_puppet'
            elif change == 'liberty':
                target['liberty_desire'] = 0.001
            elif change == 'war':
                target['is_at_war'] = True
            elif change == 'law changed':
                rt.aza['laws'].remove('law_type:law_council_republic')
            else:
                target['alive'] = False
            rt.accept(INTEGRATE, target)
            self.assertEqual(change in ('blocked', 'divert'), bool(rt.transfers), change)
            self.assertFalse(rt.grants, change)

    def test_law_owner_converts_only_direct_states_and_keeps_liberty(self):
        for recognized, law in product((True, False), LAWS):
            rt = DevelopmentRuntime(recognized)
            first, second = rt.neighbour(), rt.neighbour('SAN', ('san',))
            rt.accept(UPLIFT, first)
            rt.accept(UPLIFT, second)
            first['liberty_desire'], second['liberty_desire'] = 0, 23.75
            ordinary = rt.country_for('TSW', alive=True, overlord=rt.aza, is_subject_type='subject_type_vassal')
            indirect = rt.country_for('PDI', alive=True, overlord=ordinary, is_subject_type=SDS)
            rt.aza['proposed'] = 'law_type:law_colonial_exploitation'
            rt.pulse(rt.aza)
            self.assertTrue(rt.available(INTEGRATE, first))
            rt.aza['laws'].remove(law)
            rt.pulse(rt.outsider)
            self.assertFalse(rt.changes)
            self.assertFalse(rt.available(UPLIFT, rt.neighbour('MSH')))
            rt.pulse(rt.aza)
            rt.aza['laws'].clear()
            rt.pulse(rt.aza)
            rt.aza['laws'].update(LAWS)
            rt.pulse(rt.aza)
            expected = 'subject_type_protectorate' if recognized else 'subject_type_tributary'
            self.assertCountEqual([('HRO', expected), ('SAN', expected)], rt.changes)
            self.assertEqual([0, 23.75], [first['liberty_desire'], second['liberty_desire']])
            self.assertTrue(all(c['overlord'] is rt.aza for c in (first, second)))
            self.assertEqual('subject_type_vassal', ordinary['is_subject_type'])
            self.assertEqual(SDS, indirect['is_subject_type'])
            rt.accept(INTEGRATE, first)
            self.assertFalse(rt.transfers)
            self.assertTrue(rt.available(UPLIFT, rt.refs['c:MSH']))

    def test_invalid_conversion_retries_after_laws_return_without_reviving_old_privileges(self):
        for reason in ('rank', 'failure', 'overlord'):
            rt = DevelopmentRuntime()
            target = rt.neighbour()
            rt.accept(UPLIFT, target)
            target['liberty_desire'] = 0
            if reason == 'rank':
                target.update(country_rank='minor_power', is_country_type='recognized')
            elif reason == 'overlord':
                rt.aza['country_rank'] = 'insignificant_power'
            else:
                target['reject_change'] = True
            rt.aza['laws'].clear()
            rt.pulse(rt.aza)
            self.assertEqual(SDS, target['is_subject_type'])
            self.assertIn(PENDING, target['vars'])
            rt.aza['laws'].update(LAWS)
            rt.pulse(rt.aza)
            self.assertFalse(rt.available(INTEGRATE, target))
            rt.aza['country_rank'] = 'major_power'
            target['reject_change'] = False
            rt.pulse()
            self.assertEqual('subject_type_protectorate', target['is_subject_type'])
            self.assertNotIn(PENDING, target['vars'])
            self.assertFalse(rt.available(INTEGRATE, target))


if __name__ == '__main__':
    unittest.main()
