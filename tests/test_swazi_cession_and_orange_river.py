"""Execute the sale and river hooks. Fixtures supply the native border split and Pop merges."""
from copy import deepcopy
from itertools import product
import re
import unittest
from unittest.mock import patch

from tests.test_klip_river_refugees import RefugeeRuntime
from tests.test_natal_zululand_gameplay_contract import named_option, object_block
from tests.test_not_grouping import definition
from tests.test_zulu_court_politics import CourtRuntime, EFFECTS, TRIGGERS, definitions
from tests.test_zulu_institutions_laws import statements


SALE = definitions('common/scripted_effects/sb_swazi_effects.txt')
OUTSIDE = 'sb_swazi_district_has_outside_owner'
HOOKS = definitions('common/on_actions/sb_orange_river.txt')
RIVER = 'state_trait_sb_orange_river'
REGIONS = ('NORTHERN_CAPE', 'BECHUANALAND', 'GRIQUALAND_WEST', 'NAMAQUALAND')
DISTRICTS = ('x73CDE8', 'x25A652', 'x50A011', 'x452304')
SWAZILAND = ('xA30505', 'x90A090', 'x884936', *DISTRICTS)
EVENTS = 'events/sb_swazi_border_events.txt'
CEDED = 'sb_swz_east_transvaal_claim_ceded_global_var'
TRACKED = 'sb_swz_east_transvaal_claim_tracked_global_var'
INHERITED = 'sb_swz_east_transvaal_claim_inherited_global_var'
HOLDER = 'sb_swz_east_transvaal_claim_holder_scope'
SITE = 'sb_swz_east_transvaal_claim_province_scope'
SYNC = 'sb_sync_swz_east_transvaal_claim_state'
INHERITANCE = definition('common/on_actions/sb_regional_on_action_handlers.txt',
                         'sb_on_swz_east_transvaal_claim_inheritance')


def fields(nodes):
    return {key: value for key, _, value in nodes}


class BorderRuntime(RefugeeRuntime):
    def __init__(self):
        CourtRuntime.__init__(self, [])
        self.countries = {tag: {'id': tag, 'vars': {}} for tag in ('SWZ', 'TRN', 'CAP')}
        self.fragments = {tag: {'id': tag, 'pops': []} for tag in self.countries}
        self.regions = {name: {'id': name, 'traits': [], 'states': []}
                        for name in (*REGIONS, 'BOTSWANA', 'EAST_TRANSVAAL')}
        self.regions['EAST_TRANSVAAL']['claims'] = ['SWZ']
        self.provinces = {p: {'state': {'owner': self.countries['SWZ'],
                                       'state_region': self.regions['EAST_TRANSVAAL']}} for p in SWAZILAND}
        self.districts = dict.fromkeys(DISTRICTS, 'SWZ')
        self.lots = {district: [] for district in DISTRICTS}
        self.people = []
        self.cultures = {}
        self.religions = {}
        self.locals = {}
        self.maps = {}
        self.lists = {}
        self.moves = []
        self.grants = []
        self.hidden = 0
        self.loses_last_province = False

    def pop(self, tag, culture, faith, size):
        pop = {'id': len(self.people), 'total_size': size,
               'culture': self.cultures.setdefault(culture, {'id': culture}),
               'religion': self.religions.setdefault(faith, {'id': faith})}
        self.people.append(pop)
        self.fragments[tag]['pops'].append(pop)
        return pop

    def ref(self, key, scope, prev=None):
        key = key.strip('"')
        if key.startswith('p:'):
            name, _, link = key[2:].partition('.')
            if name in DISTRICTS and link == 'state.owner':
                return self.countries[self.districts[name]]
            province = self.provinces[name]
            return self.ref(link, province) if link else province
        if key.startswith('region_state:'):
            return self.fragments.get(key.split(':')[1])
        if key.startswith('cu:'):
            return self.cultures.get(key[3:])
        if key.startswith('s:STATE_'):
            return self.regions[key[8:]]
        if key.startswith('local_var:'):
            return self.locals[key[10:]]
        lookup = re.fullmatch(r'(culture\.variable_map|local_variable_map)\((\w+)\|([^)]*)\)', key)
        if lookup:
            kind, name, target = lookup.groups()
            maps = self.maps if kind == 'local_variable_map' else scope['culture']['maps']
            return maps[name][self.ref(target, scope, prev)['id']]
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key == 'has_variable_map':
                ok = value in scope.get('maps', {})
            elif key in ('is_key_in_variable_map', 'is_key_in_local_variable_map'):
                args = fields(value)
                maps = self.maps if key == 'is_key_in_local_variable_map' else scope.get('maps', {})
                ok = self.ref(args['target'], scope, prev)['id'] in maps.get(args['name'], {})
            elif key == 'has_state_trait':
                ok = value in scope['region']['traits']
            elif key == 'has_claim':
                ok = scope['id'] in self.ref(value, scope)['claims']
            else:
                ok = super().condition([(key, op, value)], scope, prev)
            if not ok:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, op, value = node
            args = fields(value) if isinstance(value, list) else {}
            if key == 'hidden_effect':
                self.hidden += 1
                self.effect(value, scope, prev)
                self.hidden -= 1
            elif key in ('random_province_in_new_world', 'random_province_in_old_world'):
                for province in self.provinces.values():
                    if province.get('world', 'new_world') != key.removeprefix('random_province_in_'):
                        continue
                    if self.condition(args['limit'], province, scope):
                        self.effect([n for n in value if n[0] != 'limit'], province, scope)
                        break
            elif key.startswith(('s:STATE_', 'region_state:')) or key in ('culture', 'religion'):
                target = self.ref(key, scope, prev)
                if target is not None:
                    self.effect(value, target, scope)
                else:
                    assert op == '?='
            elif key == 'set_local_variable':
                val = args['value']
                self.locals[args['name']] = self.calc(val, scope, prev) if isinstance(val, list) else self.ref(val, scope, prev)
            elif key == 'change_local_variable':
                name = args.pop('name')
                operation, operand = next(iter(args.items()))
                amount = self.ref(operand, scope, prev)
                if operation == 'add':
                    self.locals[name] += amount
                elif operation == 'subtract':
                    self.locals[name] -= amount
                else:
                    assert operation == 'modulo'
                    self.locals[name] %= amount
            elif key in ('add_to_variable_map', 'add_to_local_variable_map'):
                maps = self.maps if key == 'add_to_local_variable_map' else scope.setdefault('maps', {})
                target = self.ref(args['key'], scope, prev)['id']
                entries = maps.setdefault(args['name'], {})
                assert target not in entries
                entries[target] = self.ref(args['value'], scope, prev)
            elif key == 'remove_from_variable_map':
                del scope['maps'][args['name']][self.ref(args['key'], scope, prev)['id']]
            elif key == 'clear_variable_map':
                scope.get('maps', {}).pop(value, None)
            elif key == 'add_to_temporary_list':
                self.lists.setdefault(value, []).append(scope)
            elif key == 'every_in_list':
                for item in self.lists.get(args['list'], []):
                    if self.condition(args.get('limit', []), item, scope):
                        self.effect([n for n in value if n[0] not in ('list', 'limit')], item, scope)
            elif key == 'set_owner_of_provinces':
                assert scope is self.regions['EAST_TRANSVAAL'] and args['country'] == 'c:TRN'
                districts = [district for token, _, _ in args['provinces'] for district in token.strip('"').split()]
                changing = tuple(district for district in districts if self.districts[district] != 'TRN')
                if changing:
                    self.grants.append(changing)
                for district in districts:
                    if self.districts[district] != 'TRN':
                        self.fragments.setdefault('TRN', {'id': 'TRN', 'pops': []})
                        for donor, receiver, count in self.lots[district]:
                            if all(pop is not receiver for pop in self.fragments['TRN']['pops']):
                                self.fragments['TRN']['pops'].append(receiver)
                            donor['total_size'] -= count
                            receiver['total_size'] += count
                        self.districts[district] = 'TRN'
                if self.loses_last_province and 'SWZ' not in self.districts.values():
                    self.fragments.pop('SWZ', None)
            elif key == 'move_partial_pop':
                destination = self.ref(args['state'], scope, prev)
                if 'population_ratio' in args:
                    assert destination is self.fragments['TRN'] and args['population_ratio'] == '1'
                    count = scope['total_size']
                else:
                    assert destination is self.fragments['SWZ']
                    count = self.ref(args['population'], scope, prev)
                assert self.hidden and 0 < count <= scope['total_size'] and int(count) == count
                self.moves.append((scope['id'], int(count)))
                scope['total_size'] -= count
                self.pop(destination['id'], scope['culture']['id'], scope['religion']['id'], count)
            elif key == 'add_state_trait':
                scope['traits'].append(value)
            elif key in ('add_claim', 'remove_claim'):
                tag = self.ref(value, scope, prev)['id']
                if key == 'add_claim':
                    assert INHERITED in self.global_vars
                    scope['claims'].append(tag)
                elif tag in scope['claims']:
                    scope['claims'].remove(tag)
            elif key in ('change_relations', 'create_bidirectional_truce', 'custom_description',
                         'sb_create_trn_swz_firearms_treaty', 'sb_swazi_apply_guns_for_land_bonus'):
                continue
            else:
                super().effect([node], scope, prev)

    def accept(self):
        self.scopes = {'root': self.countries['TRN']}
        self.locals.clear()
        self.lists.clear()
        self.maps.clear()
        option = statements(named_option(object_block(EVENTS, 'sb_swazi_border.3'), 'sb_swazi_border.3.a'))
        self.effect([n for n in option if n[0] == 'c:SWZ'], self.scopes['root'])

    def owner_change(self, tag, *, region='EAST_TRANSVAAL', alive=True, provinces=None, notify=True):
        owner = self.countries.setdefault(tag, dict(id=tag, vars={}))
        state = dict(owner=owner, state_region=self.regions[region])
        owner.update(alive=alive, states=[state])
        if provinces is None:
            provinces = SWAZILAND if region == 'EAST_TRANSVAAL' else ()
        for name in provinces:
            self.provinces[name]['state'] = state
            if name in DISTRICTS:
                self.districts[name] = tag
        if region != 'EAST_TRANSVAAL':
            owner['states'].append(dict(owner=owner, state_region=self.regions['EAST_TRANSVAAL']))
        self.scopes = {'root': state}
        if not notify or not self.condition(fields(INHERITANCE)['trigger'], state):
            return False
        self.effect(fields(INHERITANCE)['effect'], state)
        return True

    def track(self):
        self.countries['SWZ']['alive'] = True
        self.effect(SALE[SYNC], self.countries['CAP'])


@patch.dict(EFFECTS, SALE)
@patch.dict(TRIGGERS, {k: definitions('common/scripted_triggers/sb_swazi_triggers.txt')[k]
                       for k in (OUTSIDE, 'sb_swz_claim_ends_with_union')})
class SwaziFoodSecurityTests(unittest.TestCase):
    def test_only_a_living_swz_can_start_tracking_for_later_owner_changes(self):
        startup = definition('common/on_actions/sb_startup_on_action_handlers.txt', 'sb_on_game_started')
        sync = ('sb_sync_swz_east_transvaal_claim_state', '=', 'yes')
        self.assertIn(sync, fields(startup)['effect'])
        for alive in (True, False):
            world = BorderRuntime()
            world.countries['SWZ']['alive'] = alive
            world.effect([sync], world.scopes['root'])
            self.assertEqual(alive, TRACKED in world.global_vars)
            world.countries['SWZ']['alive'] = False
            world.effect([sync], world.countries['CAP'])
            self.assertEqual(alive, world.owner_change('GZA'))
            self.assertEqual(alive, INHERITED in world.global_vars)
            self.assertEqual(alive, 'GZA' in world.regions['EAST_TRANSVAAL']['claims'])

    def test_cession_removes_the_claim_and_prevents_revival_after_annexation(self):
        region = fields(SALE['sb_swazi_settle_boer_frontier'])['s:STATE_EAST_TRANSVAAL']
        self.assertEqual([('remove_claim', '=', 'c:SWZ'), ('hidden_effect', '=', [('set_global_variable', '=', CEDED)])],
                         region[-2:])
        for tag in ('ZUL', 'GZA', 'NGN'):
            world = BorderRuntime()
            world.track()
            world.accept()
            self.assertIn(CEDED, world.global_vars)
            world.countries['SWZ']['alive'] = False
            world.owner_change(tag)
            world.effect(SALE[SYNC], world.countries['CAP'])
            self.assertNotIn(HOLDER, world.global_vars)
            self.assertEqual([], world.regions['EAST_TRANSVAAL']['claims'])

    def test_only_the_tracked_split_passes_the_claim_and_an_ineligible_annexer_ends_the_chain(self):
        eligible = ('GZA', 'ZUL', 'NGN')
        for tag, alive, claimed in product((*eligible, 'TRN', 'GBR', 'NAL'), (True, False), (True, False)):
            with self.subTest(tag=tag, alive=alive, claimed=claimed):
                world = BorderRuntime()
                world.track()
                self.assertFalse(world.owner_change(tag, alive=alive, provinces=()))
                world.countries['SWZ']['alive'] = False
                claims = world.regions['EAST_TRANSVAAL']['claims']
                claims[:] = [tag] if claimed else []
                # Even an owner with a prior Eastern Transvaal split cannot collect elsewhere.
                self.assertFalse(world.owner_change(tag, region='BOTSWANA', alive=alive))
                self.assertNotIn(INHERITED, world.global_vars)
                self.assertTrue(world.owner_change(tag, alive=alive))
                self.assertIn(INHERITED, world.global_vars)
                expected = [tag] if claimed or (tag in eligible and alive) else []
                self.assertEqual(expected, claims)
                world.owner_change('GZA', provinces=())
                self.assertEqual(expected, claims)

    def test_follow_the_actual_holder_both_directions_across_reload_and_prior_claims(self):
        for first, second in (('ZUL', 'GZA'), ('GZA', 'ZUL'), ('NGN', 'GZA'), ('ZUL', 'NGN')):
            for existing in (True, False):
                world = BorderRuntime()
                world.track()
                world.regions['EAST_TRANSVAAL']['claims'] = ['TRN'] + ([first] if existing else [])
                world.countries['SWZ']['alive'] = False
                world.owner_change(first)
                self.assertIs(world.countries[first], world.global_vars[HOLDER])
                world = deepcopy(world)
                world.owner_change(second, provinces=())
                self.assertEqual(['TRN', first], world.regions['EAST_TRANSVAAL']['claims'])
                world.countries[first]['alive'] = False
                world.owner_change(second)
                world.owner_change(second)
                world.effect(SALE[SYNC], world.countries['CAP'])
                self.assertIs(world.countries[second], world.global_vars[HOLDER])
                self.assertEqual(['TRN', first, second], world.regions['EAST_TRANSVAAL']['claims'])

    def test_partial_loss_reselects_the_holders_own_land_before_a_later_full_annexation(self):
        for area, region in (('new_world', 'BOTSWANA'), ('old_world', 'MOCAMBIQUE')):
            world = BorderRuntime()
            world.track()
            world.countries['SWZ']['alive'] = False
            world.owner_change('ZUL')
            world.regions.setdefault(region, {'id': region})
            world.provinces['other'] = {'state': {'owner': world.countries['ZUL'],
                                                  'state_region': world.regions[region]}, 'world': area}
            world.owner_change('GZA')
            self.assertNotIn('GZA', world.regions['EAST_TRANSVAAL']['claims'])
            self.assertIs(world.provinces['other'], world.global_vars[SITE])
            world.countries['ZUL']['alive'] = False
            world.owner_change('NGN', region=region, provinces=('other',))
            self.assertEqual(['SWZ', 'ZUL', 'NGN'], world.regions['EAST_TRANSVAAL']['claims'])

    def test_last_land_moves_before_the_country_is_removed(self):
        world = BorderRuntime()
        world.track()
        world.owner_change('GZA')
        self.assertNotIn('GZA', world.regions['EAST_TRANSVAAL']['claims'])
        self.assertIn(SITE, world.global_vars)
        world.countries['SWZ']['alive'] = False
        world.effect(SALE[SYNC], world.countries['CAP'])
        self.assertIs(world.countries['GZA'], world.global_vars[HOLDER])
        self.assertEqual(['SWZ', 'GZA'], world.regions['EAST_TRANSVAAL']['claims'])

    def test_missed_or_merged_callback_uses_actual_new_owner_without_renewing_a_broken_chain(self):
        for annexer in ('GZA', 'TRN'):
            world = BorderRuntime()
            world.track()
            world.countries['SWZ']['alive'] = False
            world.owner_change(annexer, notify=False)
            world.owner_change('ZUL', provinces=())
            world.effect(SALE[SYNC], world.countries['CAP'])
            self.assertEqual(annexer == 'GZA', 'GZA' in world.regions['EAST_TRANSVAAL']['claims'])
            world.countries[annexer]['alive'] = False
            world.owner_change('ZUL')
            world.effect(SALE[SYNC], world.countries['CAP'])
            self.assertEqual(annexer == 'GZA', 'ZUL' in world.regions['EAST_TRANSVAAL']['claims'])

    def test_old_swazi_victory_needs_the_prior_claim_all_districts_and_victory_receipt(self):
        for missing in (None, 'victory', 'claim', 'sold', *SWAZILAND):
            world = BorderRuntime()
            world.global_vars.update({TRACKED: 1, INHERITED: 1})
            world.owner_change('ZUL', notify=False)
            zul = world.countries['ZUL']
            zul['vars'].update(sb_court_swazi_result_var=1, sb_court_swazi_ruler_scope={
                'modifiers': {} if missing == 'victory' else {'sb_court_swazi_victory': 1}})
            if missing in SWAZILAND:
                world.owner_change('TRN', provinces=(missing,), notify=False)
            if missing == 'sold':
                world.global_vars[CEDED] = 1
            claims = world.regions['EAST_TRANSVAAL']['claims']
            claims[:] = [] if missing == 'claim' else ['ZUL']
            world.effect(SALE[SYNC], world.countries['CAP'])
            zul['alive'] = False
            world.owner_change('GZA')
            self.assertEqual(missing is None, 'GZA' in claims, missing)

    def test_swaziland_forming_nguni_blocks_inheritance_even_after_nguni_disappears(self):
        world = BorderRuntime()
        world.track()
        world.countries['SWZ']['alive'] = False
        world.countries['NGN'] = dict(id='NGN', vars={'sb_ngu_inherited_swz_content_var': 1})
        world.owner_change('NGN')
        world.effect(SALE['sb_sync_swz_east_transvaal_claim_state'], world.countries['NGN'])
        self.assertIn(INHERITED, world.global_vars)
        world.countries['NGN']['alive'] = False
        world.owner_change('GZA')
        self.assertEqual(['SWZ'], world.regions['EAST_TRANSVAAL']['claims'])

    def test_legacy_sale_is_remembered_before_annexation_from_each_foreign_hook(self):
        hooks = [('regional', 'sb_on_eastern_sphere_monthly_pulse_country')]
        hooks += [('diplomatic_play', 'sb_on_spes_bona_' + name) for name in
                  ('diplomatic_play_started', 'wargoal_enforced', 'wargoal_enforced_by_timer')]
        for source, hook in hooks:
            action = definition(f'common/on_actions/sb_{source}_on_action_handlers.txt', hook)
            sync = ('sb_sync_swz_east_transvaal_claim_state', '=', 'yes')
            self.assertIn(sync, fields(action)['effect'])
            for sold, resolved, claim in product((False, True), repeat=3):
                world = BorderRuntime()
                swz = world.countries['SWZ']
                swz['alive'] = True
                if sold:
                    swz['vars']['sb_swazi_boer_land_sold_var'] = 1
                if resolved:
                    world.global_vars['sb_swazi_boer_border_resolved_global_var'] = 1
                claims = world.regions['EAST_TRANSVAAL']['claims']
                if not claim:
                    claims.clear()
                root = world.scopes['root'] = dict(id=hook, vars={})
                world.effect([sync], root)
                self.assertIn(TRACKED, world.global_vars)
                ceded = sold or (resolved and not claim)
                self.assertEqual(ceded, CEDED in world.global_vars)
                swz['alive'] = False
                world.owner_change('ZUL')
                self.assertEqual(not ceded, 'ZUL' in claims)

    def test_all_partial_ownerships_keep_each_native_split_together(self):
        for owners in product(('SWZ', 'TRN', 'CAP'), repeat=4):
            with self.subTest(owners=owners):
                world = BorderRuntime()
                world.districts.update(zip(DISTRICTS, owners))
                expected = [tuple(d for d in DISTRICTS if world.districts[d] == seller) for seller in ('CAP', 'SWZ')]
                world.accept()
                self.assertEqual(world.grants, [batch for batch in expected if batch])

    def test_merged_transvaal_residents_and_held_acceptance(self):
        world = BorderRuntime()
        seller = world.pop('SWZ', 'swazi', 'animist', 10000)
        buyer = world.pop('TRN', 'swazi', 'animist', 138681)
        world.lots[DISTRICTS[0]] = [(seller, buyer, 4000)]
        for replay in (deepcopy(world), world):
            replay.accept()
            replay.accept()
            self.assertEqual(replay.moves, [(buyer['id'], 2000)])
            self.assertEqual(sum(p['total_size'] for p in replay.fragments['SWZ']['pops']), 8000)
            self.assertEqual(replay.people[buyer['id']]['total_size'], 140681)
            self.assertTrue(all(not culture.get('maps') for culture in replay.cultures.values()))

    def test_zulu_cession_moves_every_remnant_and_never_returns_merged_arrivals(self):
        world = BorderRuntime()
        zulu = world.pop('SWZ', 'zulu', 'animist', 1500)
        other = world.pop('SWZ', 'zulu', 'protestant', 500)
        resident = world.pop('TRN', 'zulu', 'animist', 3000)
        # An odd Zulu transfer must not contribute to the half-return remainder.
        world.lots[DISTRICTS[0]].append((zulu, resident, 701))
        returns = []
        for culture, transferred, returned in (('swazi', 801, 400), ('tsonga', 601, 301)):
            seller = world.pop('SWZ', culture, 'animist', 1000)
            buyer = world.pop('TRN', culture, 'animist', 4000)
            world.lots[DISTRICTS[1]].append((seller, buyer, transferred))
            returns.append((buyer['id'], returned))

        world.accept()
        self.assertEqual(returns + [(zulu['id'], 799), (other['id'], 500)], world.moves)
        self.assertEqual(3701, resident['total_size'])
        self.assertEqual([4401, 4300], [world.people[i]['total_size'] for i, _ in returns])
        for culture, retained, received in (('zulu', 0, 5000), ('swazi', 599, 4401), ('tsonga', 700, 4300)):
            for tag, expected in (('SWZ', retained), ('TRN', received)):
                self.assertEqual(expected, sum(p['total_size'] for p in world.fragments[tag]['pops']
                                               if p['culture']['id'] == culture), (tag, culture))
        self.assertTrue(all(not culture.get('maps') for culture in world.cultures.values()))

    def test_odd_heads_across_cultures_and_faiths_and_third_party(self):
        world = BorderRuntime()
        for i, (culture, faith, n) in enumerate((('swazi', 'animist', 3), ('swazi', 'protestant', 1), ('tsonga', 'animist', 1))):
            seller = world.pop('SWZ', culture, faith, n + 5)
            buyer = world.pop('TRN', culture, faith, 100)
            world.lots[DISTRICTS[i]].append((seller, buyer, n))
        outside = world.pop('CAP', 'swazi', 'protestant', 501)
        world.districts[DISTRICTS[3]] = 'CAP'
        world.lots[DISTRICTS[3]].append((outside, world.people[3], 501))
        old_total = sum(p['total_size'] for p in world.people)
        unrelated = world.pop('TRN', 'swazi', 'catholic', 5000)
        world.accept()
        self.assertEqual(world.moves, [(1, 1), (3, 1)])
        self.assertEqual(unrelated['total_size'], 5000)
        self.assertEqual(world.people[3]['total_size'], 601)
        self.assertEqual(sum(p['total_size'] for p in world.people), old_total + 5000)

    def test_new_fragment_no_remnant_and_terminal_sale(self):
        for missing_remnant, resolved, expected in ((False, False, 2), (True, False, 0), (False, True, 0)):
            world = BorderRuntime()
            world.fragments.pop('TRN')
            world.loses_last_province = missing_remnant
            if resolved:
                world.countries['SWZ']['vars']['sb_swazi_boer_pressure_resolved_var'] = 1
            seller = world.pop('SWZ', 'tsonga', 'animist', 5)
            # The recipient fragment and its first Pop are created by the native transfer.
            buyer = dict(seller, id=99, total_size=0)
            world.lots[DISTRICTS[0]] = [(seller, buyer, 5)]
            world.accept()
            self.assertEqual(sum(n for _, n in world.moves), expected)
        self.assertNotIn('sb_swazi_apply_boer_buy_time_settlement', named_option(object_block(EVENTS, 'sb_swazi_border.3'), 'sb_swazi_border.3.b'))

    def test_no_swazi_transfer_and_silent_acceptance(self):
        world = BorderRuntime()
        world.pop('SWZ', 'swazi', 'animist', 6000)
        resident = world.pop('TRN', 'swazi', 'animist', 10000)
        world.districts = dict.fromkeys(DISTRICTS, 'TRN')
        world.accept()
        self.assertEqual((world.moves, resident['total_size']), ([], 10000))

        region = fields(SALE['sb_swazi_settle_boer_frontier'])['s:STATE_EAST_TRANSVAAL']
        visible = [node for node in region if node[0] != 'hidden_effect']
        self.assertEqual([key for key, _, _ in visible], ['set_owner_of_provinces', 'remove_claim'])
        provinces = fields(fields(visible)['set_owner_of_provinces'])['provinces']
        self.assertEqual(tuple(province for province, _, _ in provinces), DISTRICTS)
        offer = named_option(object_block(EVENTS, 'sb_swazi_border.2'), 'sb_swazi_border.2.a')
        self.assertIn('id = sb_swazi_border.3 days = 5', offer)
        self.assertNotIn('sb_swazi_count_cession', offer)

    def test_orange_river_start_backfill_and_new_owner(self):
        trait = fields(definitions('common/state_traits/sb_state_traits.txt')[RIVER])
        self.assertEqual(trait['modifier'], [('building_subsistence_output_mult', '=', '0.05')])
        self.assertTrue(trait['icon'].endswith('/river.dds"'))
        for hook in ('on_game_started', 'on_monthly_pulse'):
            world = BorderRuntime()
            for region in world.regions.values():
                region['states'] = [{'region': region}]
            if hook == 'on_monthly_pulse':
                world.regions['NORTHERN_CAPE']['traits'].append(RIVER)
            for entry in (hook, 'on_monthly_pulse'):
                for action, _, _ in fields(HOOKS[entry])['on_actions']:
                    body = fields(HOOKS[action])
                    if world.condition(body['trigger'], {}):
                        world.effect(body['effect'], {})
            for name in REGIONS:
                self.assertEqual(world.regions[name]['traits'], [RIVER])
            bechuanaland = world.regions['BECHUANALAND']
            bechuanaland['states'].append({'region': bechuanaland})
            self.assertTrue(all(world.condition([('has_state_trait', '=', RIVER)], state) for state in bechuanaland['states']))
            self.assertEqual(world.regions['BOTSWANA']['traits'], [])
