"""Execute the Crown appointment, law and garrison scripts in the recipient's scope."""
from copy import deepcopy
from itertools import product
import unittest

from tests.test_colonial_government_and_bst_raids import GAME, ROOT, PatchRuntime, block
from tests.test_v022b_pillars_1_to_3 import direct, nested
from tests.test_v022b_union_and_federation import SettlementRuntime
from tests.test_zulu_court_politics import definitions
from tests.test_zulu_frontier_followup import field
from tests.test_zulu_institutions_laws import statements

EFFECTS = definitions('common/scripted_effects/sb_crown_administration.txt')
IDENTITIES = definitions('common/scripted_effects/sb_interest_group_identity_effects.txt')
EFFECTS['sb_apply_british_garrison_identity'] = IDENTITIES['sb_apply_british_garrison_identity']
TRIGGERS = definitions('common/scripted_triggers/sb_crown_administration.txt')
ACTIONS = definitions('common/on_actions/sb_crown_administration.txt')
START = 'sb_establish_crown_administration'
CHECK = 'sb_check_crown_administration'
END = 'sb_end_crown_appointments'
LOCK = 'sb_can_reform_crown_bureaucracy'
NATAL = 'sb_natalia_british_colony_resolved_var'
MILITARY = 'law_military_bureaucrats'
APPOINTED = 'law_appointed_bureaucrats'
LEGACY = 'law_sb_imperial_administration'
AMENDMENT = 'amendment_sb_imperial_administration'
GENERIC = {'ideology_jingoist', 'ideology_loyalist', 'ideology_militarist'}
ANGLO = 'ideology_sb_anglo_colonialism'
LAW_GUARD = 'common/laws/sb_crown_administration_guard.txt'
DEACTIVATE = field(block(ROOT, LAW_GUARD, MILITARY, 'INJECT'), 'on_deactivate')


class CrownRuntime(PatchRuntime):
    def __init__(self, tag, law=APPOINTED, subject='subject_type_colony', overlord='GBR', british_natal=True):
        super().__init__([])
        self.country = {'id': tag, 'alive': True, 'vars': {}, 'law': 'law_type:' + law, 'overlord': overlord,
                        'is_subject_type': subject, 'is_country_type': 'colonial'}
        if tag == 'NAL' and british_natal:
            self.country['vars'][NATAL] = 1
        self.forces = {'owner': self.country, 'ideologies': GENERIC | {'earned'}, 'leader': 17,
                       'members': [17, 28], 'name': 'ig_armed_forces'}
        self.laws = {}
        self.queued = None

    def law_object(self, key):
        return self.laws.setdefault(key, {'type': key, 'amendments': []})

    def ref(self, key, scope, prev=None):
        if key.startswith('c:'):
            return self.country if key[2:] == self.country['id'] else None
        if key == 'ig:ig_armed_forces':
            return self.forces if scope is self.country else None
        if key == 'active_law:lawgroup_bureaucracy':
            return self.law_object(scope['law'])
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key in TRIGGERS:
                passed = self.condition(TRIGGERS[key], scope, prev) == (value == 'yes')
            elif key == 'NAND':
                passed = not self.condition(value, scope, prev)
            elif key == 'is_direct_subject_of':
                passed = scope['overlord'] == value.removeprefix('c:')
            elif key == 'has_ideology':
                passed = value.removeprefix('ideology:') in scope['ideologies']
            elif key == 'type':
                passed = scope['type'] == value
            elif key == 'has_amendment':
                passed = any(a['type'] == value for a in scope['amendments'])
            elif key == 'can_impose_law_default':
                passed = self.scopes['target_country']['overlord'] == scope['id']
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
            elif key.startswith(('ig:', 'active_law:')):
                self.effect(value, self.ref(key, scope, prev), scope)
            elif key == 'set_interest_group_name':
                scope['name'] = value
            elif key == 'add_ideology':
                scope['ideologies'].add(value)
            elif key == 'remove_ideology':
                scope['ideologies'].remove(value)
            elif key == 'add_amendment':
                sponsor = self.ref(field(value, 'sponsor'), scope, prev)
                assert sponsor is self.forces
                scope['amendments'].append({'type': 'amendment_type:' + field(value, 'type')})
            elif key in ('every_law', 'every_scope_amendment'):
                items = self.laws.values() if key == 'every_law' else scope['amendments']
                for item in list(items):
                    if self.condition(field(value, 'limit'), item, scope):
                        self.effect([n for n in value if n[0] != 'limit'], item, scope)
            elif key == 'remove_amendment':
                prev['amendments'].remove(scope)
            else:
                super().effect([node], scope, prev)

    def run(self, name):
        if name in ACTIONS:
            action = ACTIONS[name]
            if self.condition(field(action, 'trigger'), self.country):
                self.effect(field(action, 'effect'), self.country)
        else:
            self.effect(EFFECTS[name], self.country)

    def amendments(self):
        return [a['type'] for a in self.law_object('law_type:' + MILITARY)['amendments']]


COLONIES = definitions('common/scripted_effects/sb_natalia_colony_effects.txt')
FOUNDING = definitions('common/scripted_effects/sb_natalia_effects.txt')
DECISIONS = definitions('common/decisions/sb_british_natal_decisions.txt')
CAPE_CORES = ('CAPE_COLONY', 'EASTERN_CAPE', 'NORTHERN_CAPE')
EVER_NATAL = 'sb_british_natal_ever_formed_global_var'
TRACKED = 'sb_natal_shepstone_tracked_global_var'
RESOLVED = 'sb_natal_shepstone_resolved_global_var'
LOCKED = 'sb_natal_shepstone_repeal_locked_global_var'
NATAL_SETUP = 'sb_apply_british_natal_colony_setup'
CREATE_NATAL = 'sb_create_british_natal_colony_if_missing'
SHELL = 'sb_seed_british_natal_colony_shell'
PORT = 'p:x279045'


def restoration_body(name):
    return [node for node in field(COLONIES[name], 'if') if node[0] != 'limit']


class RestorationRuntime(SettlementRuntime):
    """Keep the British root distinct from the colony, region and individual owner-states."""
    def __init__(self):
        super().__init__()
        self.britain = self.scopes['root'] = self.country_for('GBR', alive=True)
        self.port_owner = self.britain
        self.creations = []
        self.transfers = []

    def hold(self, name, owner):
        region = self.ref('s:STATE_' + name, owner)
        state = dict(owner=owner, state_region=region, id=(name, owner['id']))
        owner['states'].append(state)
        region['states'].append(state)
        return state

    def ref(self, key, scope, prev=None):
        if key.lower() == 'root':
            return self.britain
        if key[0].isdigit() and key.count('.') == 2:
            return tuple(map(int, key.split('.')))
        if key == PORT + '.state.owner':
            return self.port_owner
        if key.startswith('s:STATE_'):
            name, _, tag = key.partition('.region_state:')
            region = self.refs.setdefault(name, {'states': []})
            if tag:
                return next((s for s in region['states'] if s['owner']['id'] == tag), None)
            return region
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key == 'any_scope_character':
                passed = any(self.condition(value, char, scope) for char in scope.get('characters', []))
            elif key == 'has_amendment':
                passed = value in scope['amendments']
            elif key == 'sb_natal_has_responsible_government':
                passed = value == 'no'
            elif key == 'sb_natal_has_shepstone_system':
                passed = ('amendment_type:amendment_sb_shepstone_system' in
                          scope['active_law:lawgroup_land_reform']['amendments']) == (value == 'yes')
            elif key == 'has_claim':
                passed = 'c:' + scope['id'] in self.ref(value, scope).get('claims', [])
            elif key == 'has_technology_researched':
                passed = value in scope.get('technologies', ())
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == 'active_law:lawgroup_land_reform':
                self.effect(value, scope[key], scope)
            elif key == 'add_amendment':
                assert prev is self.refs['c:NAL'] and field(value, 'sponsor') == 'PREV.ig:ig_armed_forces'
                scope['amendments'].append('amendment_type:' + field(value, 'type'))
            elif key == 'create_character':
                scope.setdefault('characters', []).append(dict(template=field(value, 'template')))
            elif key == 'root':
                self.effect(value, self.britain, scope)
            elif key == 'save_temporary_scope_as':
                self.scopes[value] = scope
            elif key in ('random_scope_state', 'every_scope_state'):
                for state in scope['states']:
                    if self.condition(field(value, 'limit'), state, scope):
                        self.effect([n for n in value if n[0] != 'limit'], state, scope)
                        if key == 'random_scope_state':
                            break
            elif key == 'create_country':
                origin = self.ref(field(value, 'origin'), scope)
                seed, = [v for k, _, v in value if k == 'province'] + [
                    self.ref(v, scope)['id'] for k, _, v in value if k == 'state']
                self.creations.append((field(value, 'tag'), origin['id'], seed))
            elif key == 'set_state_owner':
                self.transfers.append((scope['id'], self.ref(value, scope)['id']))
            elif key == 'add_claim':
                scope.setdefault('claims', []).append(value)
            elif key == 'create_diplomatic_pact':
                subject = self.ref(field(value, 'country'), scope, prev)
                assert subject.get('overlord') is None
                subject.update(overlord=scope, is_subject_type='subject_type_' + field(value, 'type'))
            elif key == 'transfer_subject':
                self.ref(value, scope, prev)['overlord'] = scope
            else:
                super().effect([node], scope, prev)


class ColonyRestorationTests(unittest.TestCase):
    def test_only_independent_britain_with_a_missing_colony_and_local_land_can_restore_in_peace(self):
        for tag, name, cores in (('NAL', 'british_natal', ('NATAL',)), ('CAP', 'cape_colony', CAPE_CORES)):
            decision = DECISIONS['decision_sb_reestablish_' + name]
            shown, possible = field(decision, 'is_shown'), field(decision, 'possible')
            effect = 'sb_reestablish_british_natal_colony' if tag == 'NAL' else 'sb_reestablish_cape_colony'
            self.assertEqual([(effect, '=', 'yes')], field(decision, 'when_taken'))
            for region in (*cores, 'GRIQUALAND_WEST', 'EAST_TRANSVAAL', 'ZULULAND'):
                rt = RestorationRuntime()
                gbr = rt.britain
                rt.hold('HOME_COUNTIES', gbr)
                rt.hold(region, gbr)
                self.assertEqual(tag == 'CAP' and region in cores, rt.condition(shown, gbr))
                rt.global_vars[EVER_NATAL] = 1
                self.assertEqual(region in cores, rt.condition(shown, gbr))
                self.assertEqual(region in cores, rt.condition(possible, gbr))
                if region not in cores:
                    continue
                for busy in ('is_at_war', 'is_active_in_diplomatic_play'):
                    self.assertFalse(rt.condition(possible, dict(gbr, **{busy: True})))
                self.assertFalse(rt.condition(shown, dict(gbr, id='FRA')))
                self.assertFalse(rt.condition(shown, dict(gbr, overlord=rt.country_for('FRA'))))
                rt.country_for(tag, alive=True)
                self.assertFalse(rt.condition(shown, gbr))

    def test_britain_must_retain_land_at_both_decision_and_execution(self):
        for name, effect, regions in (
            ('british_natal', 'sb_reestablish_british_natal_colony', ('NATAL', 'ZULULAND', 'EAST_TRANSVAAL')),
            ('cape_colony', 'sb_reestablish_cape_colony', (*CAPE_CORES, 'GRIQUALAND_WEST')),
        ):
            possible = field(DECISIONS['decision_sb_reestablish_' + name], 'possible')
            rt = RestorationRuntime()
            rt.hold('HOME_COUNTIES', rt.country_for('FRA'))
            for region in regions:
                rt.hold(region, rt.britain)
                self.assertFalse(rt.condition(possible, rt.britain))
                self.assertEqual([], list(rt.branches(COLONIES[effect], rt.britain)))
            rt.hold('HOME_COUNTIES', rt.britain)
            self.assertTrue(rt.condition(possible, rt.britain))
            self.assertTrue(list(rt.branches(COLONIES[effect], rt.britain)))

    def test_natal_origin_and_seed_are_chosen_independently(self):
        for cape_alive, port, inland in product((True, False, None), ('GBR', 'CAP', 'POR'), (False, True)):
            if port == 'CAP' and not cape_alive:
                continue
            rt = RestorationRuntime()
            if cape_alive is not None:
                rt.country_for('CAP', alive=cape_alive)
            portugal = rt.country_for('POR', alive=True)
            rt.port_owner = rt.refs['c:' + port]
            rt.hold('NATAL', portugal)
            rt.hold('ZULULAND', rt.britain)
            if inland:
                rt.hold('NATAL', rt.britain)
            rt.effect(FOUNDING[CREATE_NATAL], rt.britain)
            seed = PORT if port != 'POR' else ('NATAL', 'GBR')
            expected = [('NAL', 'CAP' if cape_alive else 'GBR', seed)] if port != 'POR' or inland else []
            self.assertEqual(expected, rt.creations, (cape_alive, port, inland))
            rt.country_for('NAL', alive=True)
            rt.effect(FOUNDING[CREATE_NATAL], rt.britain)
            self.assertEqual(expected, rt.creations)

    def test_cape_seed_requires_a_british_core_even_when_griqualand_is_owned(self):
        create = restoration_body('sb_reestablish_cape_colony')[0]
        for owned in product((True, False), repeat=3):
            rt = RestorationRuntime()
            rt.hold('GRIQUALAND_WEST', rt.britain)
            other = rt.country_for('ORA')
            for region, held in zip(CAPE_CORES, owned):
                rt.hold(region, rt.britain if held else other)
            rt.effect([create], rt.britain)
            expected = [('CAP', 'GBR', (CAPE_CORES[owned.index(True)], 'GBR'))] if any(owned) else []
            self.assertEqual(expected, rt.creations)
            rt.country_for('CAP', alive=True)
            rt.effect([create], rt.britain)
            self.assertEqual(expected, rt.creations)

    def test_port_natal_stays_with_natal_or_a_third_party_under_a_british_root(self):
        setup = COLONIES[NATAL_SETUP]
        self.assertEqual([EVER_NATAL], direct(setup, 'set_global_variable'))
        self.assertEqual(1, len(list(nested(setup, 'set_owner_of_provinces'))))
        natal = field(setup, 's:STATE_NATAL')
        for owner in ('NAL', 'GBR', 'CAP', 'POR', 'ZUL'):
            rt = RestorationRuntime()
            for tag in ('NAL', 'CAP', 'POR', 'ZUL'):
                rt.country_for(tag, alive=True)
            rt.port_owner = rt.refs['c:' + owner]
            region = rt.ref('s:STATE_NATAL', rt.refs['c:NAL'])
            transfers = direct(list(rt.branches(natal, region, rt.refs['c:NAL'])), 'set_owner_of_provinces')
            self.assertEqual(int(owner in ('NAL', 'GBR', 'CAP')), len(transfers), owner)
            for transfer in transfers:
                self.assertIs(rt.refs['c:NAL'], rt.ref(field(transfer, 'country'), region))
                self.assertEqual([('x279045', 'bare', 'x279045')], field(transfer, 'provinces'))

    def test_only_restored_natal_receives_british_eastern_transvaal_and_both_routes_exclude_klip(self):
        assign = 'sb_assign_british_natal_colony_territory'
        excluded = 'sb_klip_river_direct_colony_excluded_var'
        for route, restored in (('sb_found_natal_colony_after_british_annexation', False),
                                ('sb_reestablish_british_natal_colony', True)):
            body = restoration_body(route) if restored else COLONIES[route]
            self.assertEqual((CREATE_NATAL, '=', 'yes'), body[0])
            self.assertEqual(('c:NAL', '?='), body[1][:2])
            natal = field(body, 'c:NAL')
            if restored:
                natal = natal.copy()
                legacy = natal.pop(natal.index((NATAL_SETUP, '=', 'yes')) - 1)
                self.assertEqual(('if', '='), legacy[:2])
                self.assertEqual([TRACKED, RESOLVED], direct(legacy[2], 'set_global_variable'))
                restore = natal.pop(natal.index((NATAL_SETUP, '=', 'yes')) + 1)
                self.assertEqual(('if', '='), restore[:2])
                self.assertEqual([('has_global_variable', '=', 'sb_natal_shepstone_resolved_global_var')],
                                 field(restore[2], 'limit'))
            self.assertEqual([(assign, '=', 'yes'), (SHELL, '=', 'yes'), (NATAL_SETUP, '=', 'yes'),
                              ('set_variable', '=', excluded)], [n for n in natal if not n[0].startswith('s:')])
            self.assertEqual(['yes'], direct(field(body, 'c:GBR'), 'sb_british_transfer_archived_zulu_firearms_to_natal'))
            self.assertEqual(['yes'], direct(field(body, 'c:GBR'), 'sb_british_transfer_preannex_zulu_royal_house_to_natal'))
            rt = RestorationRuntime()
            colony = rt.country_for('NAL')
            foreign = rt.country_for('GZA')
            for name in ('NATAL', 'ZULULAND', 'EAST_TRANSVAAL', 'TRANSVAAL'):
                for owner in (rt.britain, foreign):
                    rt.hold(name, owner)
            rt.effect(COLONIES[assign], colony)
            rt.effect([n for n in natal if n[0].startswith('s:')], colony)
            regions = ['NATAL', 'ZULULAND'] + (['EAST_TRANSVAAL'] if restored else [])
            self.assertCountEqual([((name, 'GBR'), 'NAL') for name in regions], rt.transfers)

    def test_cape_receives_only_british_core_and_griqualand_splits_and_becomes_a_colony(self):
        cape = field(restoration_body('sb_reestablish_cape_colony'), 'c:CAP')
        for lord in (None, 'GBR', 'FRA'):
            rt = RestorationRuntime()
            other = rt.country_for('FRA')
            cap = rt.country_for('CAP', is_country_type='recognized')
            if lord:
                cap.update(is_subject_type='subject_type_protectorate', overlord=rt.refs['c:' + lord])
            for name in (*CAPE_CORES, 'GRIQUALAND_WEST', 'NATAL', 'ZULULAND', 'BECHUANALAND'):
                rt.hold(name, rt.britain)
                rt.hold(name, other)
            for node in rt.branches(cape, cap):
                if node[0] in ('root', 'set_country_type', 'c:GBR', 'change_subject_type') or node[0].startswith('s:'):
                    rt.effect([node], cap)
            self.assertCountEqual([((name, 'GBR'), 'CAP') for name in (*CAPE_CORES, 'GRIQUALAND_WEST')], rt.transfers)
            self.assertIs(rt.britain, cap['overlord'])
            self.assertEqual(('colonial', 'subject_type_colony'), (cap['is_country_type'], cap['is_subject_type']))
            for name in CAPE_CORES:
                region = 's:STATE_' + name
                self.assertEqual(['c:CAP'], rt.refs[region]['claims'])
                self.assertEqual('incorporated', field(field(cape, region + '.region_state:CAP'), 'set_state_type'))
            self.assertNotIn('claims', rt.refs['s:STATE_GRIQUALAND_WEST'])
            self.assertFalse(direct(field(cape, 's:STATE_GRIQUALAND_WEST.region_state:CAP'), 'set_state_type'))

    def test_restored_cape_keeps_the_cape_laws_crown_administration_and_anglo_african_identity(self):
        cape = field(restoration_body('sb_reestablish_cape_colony'), 'c:CAP')
        source = (ROOT / 'common/history/countries/cap - cape colony.txt').read_text(encoding='utf-8-sig')
        history = field(statements(source), 'c:CAP')
        self.assertEqual(direct(history, 'activate_law'), direct(cape, 'activate_law'))
        self.assertEqual(list(nested(history, 'add_amendment')), list(nested(cape, 'add_amendment')))
        self.assertLess(cape.index((SHELL, '=', 'yes')), next(i for i, n in enumerate(cape) if n[0] == 'activate_law'))
        rt = RestorationRuntime()
        cap = rt.country_for('CAP', is_country_type='colonial',
                             country_has_primary_culture={'cu:british', 'cu:boer', 'cu:afrikaner'})
        shell = list(rt.branches(FOUNDING[SHELL], cap))
        self.assertEqual(['cu:anglo_african'], direct(shell, 'add_primary_culture'))
        self.assertCountEqual(cap['country_has_primary_culture'], direct(shell, 'remove_primary_culture'))
        self.assertEqual(['yes'], direct(shell, 'effect_starting_politics_conservative'))
        self.assertEqual(['yes'], direct(list(rt.branches(cape, cap)), START))
        cap['vars']['sb_crown_administration_initialized_var'] = 1
        self.assertFalse(direct(list(rt.branches(cape, cap)), START))

    def test_grey_backfill_and_restoration_respect_both_date_boundaries_and_prior_casts(self):
        local = 'sb_george_grey_cast_var'
        receipt = 'sb_george_grey_cast_global_var'
        actions = definitions('common/on_actions/sb_cape_on_action_handlers.txt')
        monthly = field(actions['sb_on_cape_monthly_pulse_country'], 'effect')
        pulse = [node for node in monthly if 'CAP_george_grey' in str(node) or receipt in str(node)]
        cape = field(restoration_body('sb_reestablish_cape_colony'), 'c:CAP')
        restore = [node for node in cape if local in str(node)]
        for date, prior in product(((1853, 12, 31), (1854, 1, 1), (1861, 12, 31), (1862, 1, 1)),
                                   ('none', 'local', 'character', 'global')):
            rt = RestorationRuntime()
            old = rt.country_for('CAP', game_date=(1853, 1, 1))
            if prior == 'local':
                old['vars'][local] = 1
            if prior == 'character':
                old['characters'] = [dict(template='CAP_george_grey')]
            if prior == 'global':
                rt.global_vars[receipt] = 1
            rt.effect(pulse, old)
            self.assertEqual(prior != 'none', receipt in rt.global_vars)
            cap = rt.country_for('CAP', game_date=date)
            rt.effect(restore, cap)
            self.assertEqual(prior != 'none' or date >= (1862, 1, 1), local in cap['vars'])
            cap['vars'].clear()  # The pulse must also protect a CAP without the local marker.
            rt.effect(pulse, cap)
            cast = prior == 'none' and (1854, 1, 1) <= date < (1862, 1, 1)
            self.assertEqual([dict(template='CAP_george_grey')] if cast else [], cap.get('characters', []))
            self.assertEqual(cast, local in cap['vars'])
            self.assertEqual(cast or prior != 'none', receipt in rt.global_vars)
            rt.effect(pulse, cap)
            self.assertEqual(int(cast), len(cap.get('characters', [])))

    def test_shepstone_choices_write_only_hidden_global_receipts(self):
        interwar = definitions('common/scripted_effects/sb_natal_interwar_effects.txt')
        for action, before, after in (
            ('apply_shepstone_system', ('declined', 'repealed'), ('accepted', 'repeal_locked')),
            ('decline_shepstone_system', ('accepted',), ('declined',)),
            ('apply_repealed_shepstone_consequences', ('accepted', 'repeal_locked'), ('accepted', 'repealed')),
            ('restore_shepstone_system', ('repealed',), ('accepted', 'repeal_locked')),
        ):
            body = interwar['sb_natal_' + action]
            hidden = field(body, 'hidden_effect')
            for key in ('set_global_variable', 'remove_global_variable'):
                self.assertEqual(list(nested(body, key)), list(nested(hidden, key)))
            rt = RestorationRuntime()
            rt.global_vars.update({f'sb_natal_shepstone_{k}_global_var': 1 for k in before})
            rt.effect([n for n in hidden if 'global_variable' in str(n)], rt.country_for('NAL'))
            self.assertEqual({f'sb_natal_shepstone_{k}_global_var' for k in ('tracked', 'resolved', *after)},
                             set(rt.global_vars), action)
            if 'repeal_locked' in after:
                self.assertIn([('name', '=', LOCKED), ('months', '=', '300')], direct(hidden, 'set_global_variable'))

    def test_annexation_before_shepstone_distinguishes_pending_from_lost_legacy_choices(self):
        interwar = definitions('common/scripted_effects/sb_natal_interwar_effects.txt')
        schedule = interwar['sb_natal_schedule_shepstone_system']
        recover = interwar['sb_natal_recover_interrupted_shepstone_system']
        natal = field(restoration_body('sb_reestablish_british_natal_colony'), 'c:NAL')
        setup = natal.index((NATAL_SETUP, '=', 'yes'))
        for legacy in (False, True):
            rt = RestorationRuntime()
            rt.global_vars[EVER_NATAL] = 1
            if not legacy:
                initial = rt.country_for('NAL', alive=True)
                initial['vars'][NATAL] = 1
                rt.effect(schedule, initial)
                self.assertIn(TRACKED, rt.global_vars)
                self.assertNotIn(RESOLVED, rt.global_vars)
                self.assertEqual(['sb_natal_interwar.050'], initial['events'])
            colony = rt.country_for('NAL', alive=True)
            rt.effect(natal[setup-1:setup], colony)
            colony['vars'][NATAL] = 1
            rt.effect(schedule, colony)
            rt.effect(natal[setup+1:], colony)
            self.assertIn(TRACKED, rt.global_vars)
            self.assertEqual(legacy, RESOLVED in rt.global_vars)
            self.assertEqual(legacy, 'sb_natal_shepstone_resolved_var' in colony['vars'])
            self.assertEqual([] if legacy else ['sb_natal_interwar.050'], colony.get('events', []))
            # The monthly pulse now runs on a valid British colony.
            rt.triggers['sb_natal_is_british_colony'] = [('has_variable', '=', NATAL)]
            self.assertFalse(list(rt.branches(recover, colony)))
            if legacy:
                del rt.global_vars[RESOLVED]
                rt.effect(recover, colony)
                self.assertEqual(['sb_natal_interwar.050'], colony['events'])

    def test_restoring_natal_preserves_each_shepstone_outcome_without_replaying_it(self):
        interwar = definitions('common/scripted_effects/sb_natal_interwar_effects.txt')
        schedule = interwar['sb_natal_schedule_shepstone_system']
        monthly = interwar['sb_natal_interwar_monthly_housekeeping']
        backfill = [node for node in monthly if 'sb_natal_shepstone_resolved_global_var' in str(node)]
        natal = field(restoration_body('sb_reestablish_british_natal_colony'), 'c:NAL')
        restore = natal[natal.index((NATAL_SETUP, '=', 'yes')) + 1:]
        amendment = 'amendment_type:amendment_sb_shepstone_system'
        for outcome, flags in (
            ((), ()),
            (('accepted',), ('resolved', 'accepted')),
            (('declined',), ('resolved', 'declined', 'rejection_attraction_applied')),
            (('accepted', 'repealed'), ('resolved', 'accepted', 'repealed',
                                        'repeal_response_resolved', 'repeal_attraction_applied')),
        ):
            rt = RestorationRuntime()
            old = rt.country_for('NAL', alive=True)
            old['vars'].update({f'sb_natal_shepstone_{key}_var': 1 for key in outcome})
            rt.effect(backfill, old)
            self.assertEqual({f'sb_natal_shepstone_{key}_global_var' for key in outcome}
                             | ({TRACKED, RESOLVED} if outcome else set()), set(rt.global_vars))
            colony = rt.country_for('NAL', alive=True)
            colony['vars'][NATAL] = 1
            law = colony['active_law:lawgroup_land_reform'] = {'amendments': []}
            # Setup schedules before restoration has reinstated any country receipts.
            events = direct(list(rt.branches(schedule, colony)), 'trigger_event')
            self.assertEqual([] if outcome else ['sb_natal_interwar.050'], [field(e, 'id') for e in events])
            rt.effect(restore, colony)
            rt.effect(restore, colony)
            if outcome:
                self.assertFalse(list(rt.branches(schedule, colony)))
            self.assertEqual({NATAL, 'sb_klip_river_direct_colony_excluded_var'} |
                             {f'sb_natal_shepstone_{key}_var' for key in flags}, set(colony['vars']))
            self.assertEqual([amendment] if outcome == ('accepted',) else [], law['amendments'])

    def test_governor_creation_uses_the_august_1849_boundary_and_exports_the_character_directly(self):
        install = COLONIES['sb_install_british_natal_governor']
        handle = 'natal_colonial_governor'
        existing = field(install, 'random_scope_character')
        self.assertEqual([('has_variable', '=', 'sb_martin_west_var')], field(existing, 'limit'))
        self.assertEqual(handle, field(existing, 'save_scope_as'))
        self.assertEqual('yes', field(field(install, 'scope:' + handle), 'set_character_as_ruler'))
        for date in ((1849, 7, 31), (1849, 8, 1), (1855, 1, 1)):
            rt = RestorationRuntime()
            natal = rt.country_for('NAL', game_date=date)
            governor, = direct(list(rt.branches(install, natal)), 'create_character')
            self.assertEqual([handle], direct(governor, 'save_scope_as'))
            if date < (1849, 8, 1):
                self.assertEqual(['NAL_martin_west'], direct(governor, 'template'))
            else:
                self.assertFalse(direct(governor, 'template'))
                self.assertEqual('cu:british', field(governor, 'culture'))
                self.assertEqual('ig_armed_forces', field(governor, 'interest_group'))
                self.assertEqual('yes', field(governor, 'ruler'))
            rt.scopes[handle] = {'owner': natal}
            self.assertFalse(direct(list(rt.branches(install, natal)), 'create_character'))


class CrownTransitions(unittest.TestCase):
    def test_new_colonies_and_pre_grant_repair_with_foreign_root(self):
        for tag, name in [('CAP', 'ig_sb_imperial_establishment'), ('NAL', 'ig_sb_colonial_garrison')]:
            rt = CrownRuntime(tag)
            for hook in (START, START, CHECK):
                rt.run(hook)
            self.assertEqual([], rt.amendments())
            self.assertFalse(rt.condition(TRIGGERS[LOCK], rt.country))
            self.assertEqual(name, rt.forces['name'])
            self.assertEqual({'earned', 'ideology_loyalist', 'ideology_militarist', 'ideology_sb_imperialist',
                              'ideology_patriotic', ANGLO}, rt.forces['ideologies'])
            rt.effect(DEACTIVATE, rt.country)
            rt.country['law'] = 'law_type:' + APPOINTED
            rt.law_object('law_type:' + MILITARY)['amendments'].append({'type': f'amendment_type:{AMENDMENT}'})
            rt = deepcopy(rt)  # pending native delivery across a save boundary
            self.assertEqual((CHECK, 1), rt.queued)
            rt.run(rt.queued[0])
            self.assertEqual('law_type:' + MILITARY, rt.country['law'])
            self.assertEqual([], rt.amendments())

    def test_grant_then_independence_or_transfer_before_or_after_civilian_reform(self):
        for grant, reform in [(False, False), (True, False), (True, True)]:
            for overlord in (None, 'TRN'):
                rt = CrownRuntime('NAL')
                rt.run(START)
                rt.effect(DEACTIVATE, rt.country)
                if grant:
                    rt.run(END)
                    rt.country['is_subject_type'] = 'subject_type_sb_responsible_colony'
                    if reform:
                        rt.country['law'] = 'law_type:' + APPOINTED
                    rt.run(CHECK)
                    self.assertIn(ANGLO, rt.forces['ideologies'])
                rt.country['overlord'] = overlord
                rt.queued = None
                rt.run('sb_on_crown_relationship_changed')
                if overlord is None:
                    self.assertEqual((CHECK, 1), rt.queued)
                else:
                    self.assertIsNone(rt.queued)
                    self.assertEqual('ig_armed_forces', rt.forces['name'])
                rt = deepcopy(rt)
                rt.run(CHECK)
                self.assertTrue(rt.condition(TRIGGERS[LOCK], rt.country))
                self.assertEqual([], rt.amendments())
                self.assertEqual('law_type:' + (APPOINTED if reform else MILITARY), rt.country['law'])
                self.assertEqual(GENERIC | {'earned'}, rt.forces['ideologies'])
                self.assertEqual(('ig_armed_forces', 17, [17, 28]),
                                 (rt.forces['name'], rt.forces['leader'], rt.forces['members']))
                rt.country['overlord'] = 'GBR'
                for hook in (CHECK, START, 'sb_migrate_legacy_crown_administration'):
                    rt.run(hook)
                self.assertEqual([], rt.amendments())
                self.assertEqual(GENERIC | {'earned'}, rt.forces['ideologies'])

    def test_settled_overlord_and_reform_while_cleanup_is_pending(self):
        rt = CrownRuntime('CAP')
        rt.run(START)
        rt.country['overlord'] = None
        rt.run('sb_on_crown_relationship_changed')
        rt.country['overlord'] = 'GBR'
        rt.run(CHECK)
        self.assertFalse(rt.condition(TRIGGERS[LOCK], rt.country))
        self.assertIn(ANGLO, rt.forces['ideologies'])
        rt.country['overlord'] = 'TRN'
        rt.country['law'] = 'law_type:' + APPOINTED
        rt.run(CHECK)
        self.assertEqual('law_type:' + APPOINTED, rt.country['law'])
        self.assertEqual([], rt.amendments())

    def test_observed_transfer_and_responsible_pact_restoration(self):
        rt = CrownRuntime('CAP')
        rt.run(START)
        # A subject-type restoration can happen outside the diplomatic actions.
        rt.country['is_subject_type'] = 'subject_type_sb_responsible_colony'
        rt.run(CHECK)
        self.assertEqual([], rt.amendments())
        self.assertIn(ANGLO, rt.forces['ideologies'])
        rt.country['overlord'] = 'TRN'
        rt.run('sb_on_crown_relationship_changed')
        rt.country['overlord'] = 'GBR'
        rt.run('sb_on_crown_relationship_changed')
        rt.run(CHECK)
        self.assertEqual(GENERIC | {'earned'}, rt.forces['ideologies'])
        self.assertEqual([], rt.amendments())

    def test_only_legacy_holders_get_the_law_and_only_direct_ordinary_colonies_get_the_lock(self):
        for law in (LEGACY, APPOINTED):
            for subject in ('subject_type_colony', 'subject_type_sb_responsible_colony'):
                for overlord in ('GBR', None, 'TRN'):
                    rt = CrownRuntime('NAL', law, subject, overlord)
                    rt.forces['ideologies'].update({'ideology_colonialist', 'ideology_sb_boer_commando_republicanism'})
                    rt.run(CHECK)
                    rt.run(CHECK)
                    lock = law == LEGACY and overlord == 'GBR' and subject == 'subject_type_colony'
                    self.assertEqual([], rt.amendments())
                    self.assertEqual(not lock, rt.condition(TRIGGERS[LOCK], rt.country))
                    self.assertEqual('law_type:' + (MILITARY if law == LEGACY else law), rt.country['law'])
                    self.assertEqual(overlord == 'GBR', ANGLO in rt.forces['ideologies'])
                    self.assertNotIn('ideology_sb_boer_commando_republicanism', rt.forces['ideologies'])

    def test_other_countries_and_company_platform(self):
        dead = CrownRuntime('NAL', LEGACY)
        dead.country['alive'] = False
        dead.run(CHECK)
        self.assertEqual('law_type:' + LEGACY, dead.country['law'])
        self.assertEqual({NATAL: 1}, dead.country['vars'])
        for tag in ('NAL', 'BSA', 'ORA', 'CAN'):
            rt = CrownRuntime(tag, british_natal=False)
            rt.run(CHECK)
            self.assertEqual({}, rt.country['vars'])
            self.assertTrue(rt.condition(TRIGGERS[LOCK], rt.country))
            if tag == 'BSA':
                rt.run('sb_apply_british_garrison_identity')
                self.assertIn('ideology_colonialist', rt.forces['ideologies'])
                self.assertNotIn(ANGLO, rt.forces['ideologies'])

    def test_imposition_uses_recipient_and_preserves_native_eligibility(self):
        cape = CrownRuntime('CAP')
        cape.run(START)
        cape.scopes['target_country'] = cape.country
        group = field(block(ROOT, 'common/law_groups/sb_crown_administration.txt',
                            'lawgroup_bureaucracy', 'INJECT'), 'change_allowed_trigger')
        self.assertFalse(cape.condition(group, cape.country))
        for law in ('law_hereditary_bureaucrats', 'law_crownland_diets', APPOINTED,
                    'law_elected_bureaucrats', 'law_communal_administration'):
            native = block(GAME, 'common/laws/00_bureaucracy.txt', law)
            self.assertNotIn('can_impose', [k for k, _, _ in native])
            gate = field(block(ROOT, LAW_GUARD, law, 'INJECT'), 'can_impose')
            self.assertFalse(cape.condition(gate, cape.scopes['root']))
            other = CrownRuntime('CAN').country
            cape.scopes['target_country'] = other
            self.assertTrue(cape.condition(gate, cape.scopes['root']))
            self.assertFalse(cape.condition(gate, {'id': 'FRA'}))
            cape.scopes['target_country'] = cape.country

    def test_amendment_platforms_and_vanilla_staffing(self):
        amendment = definitions('common/amendments/sb_amendments.txt')[AMENDMENT]
        self.assertEqual(MILITARY, field(amendment, 'parent'))
        self.assertEqual([(MILITARY, 'bare', MILITARY)], field(amendment, 'allowed_laws'))
        self.assertEqual([('country_liberty_desire_add', '=', '-0.10')], field(amendment, 'modifier'))
        rt = CrownRuntime('CAP')
        for key in ('possible', 'would_sponsor', 'can_repeal', 'ai_will_revoke'):
            self.assertFalse(rt.condition(field(amendment, key), rt.country))
        military_pm = block(GAME, 'common/production_methods/07_government.txt', 'pm_military_bureaucrats')
        self.assertIn((MILITARY, 'bare', MILITARY), field(military_pm, 'unlocking_laws'))
        self.assertIn(('building_employment_officers_add', '=', '250'),
                      field(field(military_pm, 'building_modifiers'), 'level_scaled'))
        ideologies = definitions('common/ideologies/sb_ideologies.txt')
        colonialist = block(GAME, 'common/ideologies/00_ig_ideologies_flavored.txt', 'ideology_colonialist')
        self.assertEqual([n for n in colonialist if n[0] != 'lawgroup_colonization'],
                         [n for n in ideologies[ANGLO] if n[0] != 'lawgroup_colonization'])
        def ratings(ideology, group):
            return {k: v for k, _, v in field(ideologies[ideology], group)}
        self.assertEqual({'law_colonial_exploitation': 'strongly_approve', 'law_frontier_colonization': 'approve',
                          'law_colonial_resettlement': 'approve', 'law_internal_colonization': 'neutral',
                          'law_no_colonial_affairs': 'disapprove'}, ratings(ANGLO, 'lawgroup_colonization'))
        self.assertEqual({MILITARY: 'strongly_approve', 'law_hereditary_bureaucrats': 'neutral',
                          APPOINTED: 'disapprove', 'law_elected_bureaucrats': 'strongly_disapprove',
                          'law_communal_administration': 'strongly_disapprove'},
                         ratings('ideology_sb_imperialist', 'lawgroup_bureaucracy'))
        diets = block(GAME, 'common/laws/00_bureaucracy.txt', 'law_crownland_diets')
        self.assertEqual('law_hereditary_bureaucrats', field(diets, 'parent'))

    def test_both_natal_foundations_and_settlement_acknowledgement(self):
        founding = definitions('common/scripted_effects/sb_natalia_colony_effects.txt')
        common = 'sb_apply_british_natal_colony_setup'
        self.assertIn((common, '=', 'yes'), founding['sb_finalize_british_natal_colony'])
        self.assertIn((common, '=', 'yes'), field(founding['sb_found_natal_colony_after_british_annexation'], 'c:NAL'))
        first_setup = next(v for k, _, v in founding[common]
                           if k == 'if' and (START, '=', 'yes') in v)
        fresh = CrownRuntime('NAL')
        self.assertTrue(fresh.condition(field(first_setup, 'limit'), fresh.country))
        fresh.run(START)
        self.assertFalse(fresh.condition(field(first_setup, 'limit'), fresh.country))
        convert = founding['sb_convert_natalia_to_british_crown_colony']
        pact = next(field(field(v, 'c:GBR'), 'create_diplomatic_pact') for k, _, v in convert
                    if k == 'if' and any(n[0] == 'c:GBR' for n in v))
        self.assertEqual('prev', field(pact, 'country'))
        # Both a new colony and an existing protectorate may be settled from Britain's event.
        for old_overlord in (None, 'GBR', 'CAP'):
            rt = CrownRuntime('NAL', subject='subject_type_protectorate', overlord=old_overlord)
            country = rt.country
            for key, _, value in rt.branches(convert, country):
                if key == 'c:GBR':
                    for operation, _, target in value:
                        if operation == 'create_diplomatic_pact':
                            self.assertIs(country, rt.ref(field(target, 'country'), rt.scopes['root'], country))
                            country['is_subject_type'] = 'subject_type_' + field(target, 'type')
                        else:
                            self.assertEqual('transfer_subject', operation)
                            self.assertIs(country, rt.ref(target, rt.scopes['root'], country))
                        country['overlord'] = 'GBR'
                elif key == 'change_subject_type':
                    country['is_subject_type'] = value
            self.assertEqual(('GBR', 'subject_type_colony'), (country['overlord'], country['is_subject_type']))
        restoration = definitions('common/scripted_effects/sb_natalia_effects.txt')['sb_restore_natalia_after_boer_corridor_victory']
        rt = CrownRuntime('NAL')
        rt.run(START)
        rt.country['overlord'] = 'TRN'
        rt.country['vars'].pop(NATAL)
        rt.run(CHECK)
        def enabled(nodes, key, value):
            return (key, '=', value) in rt.branches(nodes, rt.country)
        self.assertFalse(enabled(restoration, 'activate_law', 'law_type:law_elected_bureaucrats'))
        force_block = next(v for k, _, v in IDENTITIES['sb_apply_boer_republic_interest_group_identity']
                           if k == 'if' and any(n[0] == 'ig:ig_armed_forces' for n in v))
        self.assertFalse(rt.condition(field(force_block, 'limit'), rt.country))
        boer = CrownRuntime('NAL', british_natal=False)
        self.assertTrue(boer.condition(field(force_block, 'limit'), boer.country))

    def test_petition_scores_refusal_and_shared_grant(self):
        actions = definitions('common/diplomatic_actions/sb_subject_autonomy_actions.txt')
        request = actions['sb_ask_responsible_government']
        grant = actions['sb_grant_responsible_government']
        handoff = 'sb_apply_responsible_colony_subject_type_from_overlord'
        self.assertIn((handoff, '=', 'yes'), field(request, 'accept_effect'))
        self.assertNotIn(handoff, str(field(request, 'decline_effect')))
        self.assertIn((handoff, '=', 'yes'), field(field(grant, 'accept_effect'), 'scope:target_country'))
        shared = definitions('common/scripted_effects/sb_subject_autonomy_effects.txt')[handoff]
        self.assertIn((END, '=', 'yes'), field(shared, 'if'))
        self.assertIn(('liberty_desire', '>=', '60'), field(field(field(grant, 'ai'), 'will_propose'), 'scope:target_country'))
        class ProtectiveOverlord(CrownRuntime):
            def condition(self, nodes, scope, prev=None):
                if len(nodes) == 1 and nodes[0][0] == 'has_attitude':
                    return field(nodes[0][2], 'attitude') == 'protective'
                return super().condition(nodes, scope, prev)
        rt = ProtectiveOverlord('CAP')
        recipient = rt.scopes['root']
        recipient.update({'"scope:actor.ai_ideological_opinion(root)"': 0,
                          '"scope:actor.potential_diplomatic_play_power_ratio(root)"': 0.25,
                          '"relations(scope:actor)"': 50, 'relations_threshold:friendly': 80,
                          'relations_threshold:amicable': 50, '"scope:actor.infamy"': 0,
                          'infamy_threshold:infamous': 25, 'infamy_threshold:notorious': 50,
                          'infamy_threshold:pariah': 100})
        for liberty, expected in [(60, 5), (70, 25)]:
            recipient['"scope:actor.liberty_desire"'] = liberty
            self.assertEqual(expected, rt.calc(field(field(request, 'ai'), 'accept_score'), recipient))
