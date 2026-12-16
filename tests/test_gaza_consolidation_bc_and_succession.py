"""Source contracts for Gaza. Native movement, Pop rounding and succession delivery need DP replay."""
from itertools import product
import unittest
from unittest.mock import patch

from tests.je_outcomes import outcome_nodes
from tests.test_colonial_government_and_bst_raids import PatchRuntime
from tests.test_nguni_formation import NguniRuntime, REWARD
from tests.test_not_grouping import walk
from tests.test_v022b_pillars_1_to_3 import direct, nested
from tests.test_zulu_court_politics import EFFECTS, TRIGGERS, VALUES, definitions
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import ROOT
from tools.check_override_inventory import localization_keys
from tools.validate import localization_review_classifications


def gaza_definitions(path):
    return {k: v for k, v in definitions(path).items() if k.startswith('sb_gaza_')}


LM, NORTH = 's:STATE_LOURENCO_MARQUES', 's:STATE_ZAMBEZIA'
JOURNAL = 'je_sb_consolidating_gaza'
JE = block('common/journal_entries/1-09_sb_eastern_sphere.txt', JOURNAL)
EVENTS = {n: block('events/sb_gaza_events.txt', f'sb_gaza.{n:03}') for n in (1, 10, 20, 30, 40, 50, 90, 95)}
S2 = {n: block('events/sb_gaza_succession_events.txt', f'sb_gaza_succession.{n}') for n in (100, 101, 102)}
GATES = gaza_definitions('common/scripted_triggers/sb_eastern_sphere_triggers.txt')
HELPERS = gaza_definitions('common/scripted_effects/sb_eastern_sphere_effects.txt')
SUCCESSION = definitions('common/scripted_effects/sb_gaza_succession_effects.txt')
HOOKS = definitions('common/on_actions/sb_gaza_succession_on_actions.txt')
BUTTONS = definitions('common/scripted_buttons/sb_gaza_buttons.txt')
MODS = gaza_definitions('common/static_modifiers/sb_eastern_sphere_modifiers.txt')
SCRIPT_VALUES = definitions('common/script_values/sb_gaza_values.txt')
MARKER = 'cu:sb_raid_transfer'
LOCK = 'sb_gaza_stage_1_incorporation_lock'
RESERVATION = 'sb_gaza_event_cooldown_var'
GRIEVANCE = 'sb_gaza_clandestine_grievance'
FOUNDER = 'sb_gaza_soshangane_scope'
PROTECTION = 'sb_gaza_soshangane_immortal_owned_var'


class GazaRuntime(PatchRuntime):
    """Reuse the BST Pop fixture and court interpreter. Tests drive pulses and native callbacks."""

    def __init__(self):
        super().__init__([])
        self.refs = {}
        self.local_vars = {}
        self.date = (1836, 2, 1)
        self.country = self.scopes['root'] = dict(
            id='GZA', vars={}, states=[], movements=[], journal_entries=set(), modifiers={},
            gold_reserves=20000, gold_reserves_limit=40000, country_has_monarchy_law=True,
            law='law_type:law_legacy_slavery', neighbours=[], queue=[], characters=[])
        self.founder = self.country['ruler'] = self.character('GZA_soshangane')
        self.lm = self.country['capital'] = self.state(self.country, LM, 'tsonga', 'shona', 'shangaan')
        self.north = self.state(self.country, NORTH, 'shona', 'sena')
        self.por = self.refs['c:POR'] = dict(id='POR', alive=True, states=[], vars={})
        self.state(self.por, LM)
        self.trace = []

    def character(self, template):
        character = dict(template=template, vars={}, owner=self.country, alive=True, is_immortal=False)
        self.country['characters'].append(character)
        return character

    def state(self, owner, region, *cultures):
        state = dict(owner=owner, state_region=region, vars={}, modifiers={}, pops=[], is_incorporated=False,
                     turmoil=0, obstinance=0, cultures=['cu:' + c for c in cultures])
        owner['states'].append(state)
        self.refs.setdefault(region, {'states': []})['states'].append(state)
        return state

    def sink(self, tag='MNC', region='s:STATE_ZAMBEZI'):
        owner = dict(id=tag, states=[], is_country_type='decentralized', law='law_type:law_debt_slavery')
        state = self.state(owner, region)
        state.update(state_population=100000, neighbours=[self.north, self.lm],
                     buildings=[dict(is_subsistence_building=True, percent=0.97)])
        self.country['neighbours'].append(state)
        return state

    def ref(self, key, scope, prev=None):
        if key == 'root':
            return self.scopes['root']
        if key == 'state_region':
            return self.refs[scope['state_region']]
        if key.startswith('local_var:'):
            return self.local_vars[key[10:]]
        if key.startswith(('c:', 's:')):
            return self.refs.get(key)
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        collections = {'any_neighbouring_state': 'neighbours', 'any_scope_building': 'buildings',
                       'any_political_movement': 'movements'}
        for node in nodes:
            key, op, value = node
            if key in collections:
                ok = any(self.condition(value, item, scope) for item in scope[collections[key]])
            elif key == 'game_date':
                date = tuple(map(int, value.split('.')))
                ok = {'>=': self.date >= date, '<': self.date < date}[op]
            elif key == 'hidden_trigger':
                ok = self.condition(value, scope, prev)
            elif key == 'state_region':
                ok = scope['state_region'] == value
            elif key == 'has_state_in_state_region':
                ok = any(s['state_region'] == 's:' + value for s in scope['states'])
            elif key == 'has_cultural_community':
                ok = value in scope['cultures']
            elif key == 'has_discrimination_trait':
                assert value == 'language_nguni'
                ok = scope in ('cu:ngoni', 'cu:shangaan')
            elif key == 'has_employee_slots_filled':
                assert field(value, 'pop_type') == 'peasants'
                ok = self.condition([n for n in value if n[0] != 'pop_type'], scope)
            elif key in ('is_immortal', 'is_subsistence_building', 'country_has_monarchy_law'):
                ok = scope[key] == (value == 'yes')
            elif key == 'is_heir_of_own_country':
                ok = (scope['owner'].get('heir') is scope) == (value == 'yes')
            elif key == 'is_template_used':
                ok = any(c['template'] == value for c in scope['characters'])
            else:
                ok = super().condition([node], scope, prev)
            if not ok:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            self.trace.append(key)
            if key in ('every_scope_state', 'every_scope_culture', 'ordered_neighbouring_state', 'random_scope_character'):
                pool = {'every_scope_state': 'states', 'every_scope_culture': 'cultures',
                        'ordered_neighbouring_state': 'neighbours', 'random_scope_character': 'characters'}[key]
                args = {k: v for k, _, v in value}
                items = [s for s in scope[pool] if self.condition(args.get('limit', []), s, scope)]
                if key == 'ordered_neighbouring_state':
                    order = args['order_by']
                    assert args['position'] == '0'
                    items = [max(items, key=lambda s: self.calc(order, s, scope) if isinstance(order, list)
                                 else self.ref(order, s, scope))]
                elif key == 'random_scope_character':
                    items = items[:1]
                for item in items:
                    self.effect([n for n in value if n[0] not in ('limit', 'order_by', 'position')], item, scope)
            elif key in ('prev', 'capital', 'root', 'state_region') or key.startswith(('s:', 'c:')):
                self.effect(value, self.ref(key, scope, prev), scope)
            elif key == 'trigger_event':
                scope.setdefault('queue', []).append({k: v for k, _, v in value})
            elif key == 'add_journal_entry':
                scope['journal_entries'].add(field(value, 'type'))
            elif key == 'set_local_variable':
                self.local_vars[field(value, 'name')] = self.ref(field(value, 'value'), scope, prev)
            elif key == 'change_local_variable':
                self.local_vars[field(value, 'name')] += self.ref(field(value, 'add'), scope, prev)
            elif key == 'add_modifier':
                name = field(value, 'name')
                modifiers = scope.setdefault('modifiers', {})
                assert name not in modifiers, f'duplicate grant of {name}'
                modifiers[name] = int(field(value, 'months'))
            elif key in ('add_acceptance', 'add_radicals_in_state', 'add_loyalists_in_state', 'change_relations'):
                target = {'add_acceptance': 'target', 'change_relations': 'country'}.get(key, 'culture')
                actor = self.ref(field(value, target), scope, prev)
                target_id = actor['id'] if isinstance(actor, dict) else actor
                scope.setdefault(key, []).append((target_id, float(field(value, 'value'))))
            elif key == 'create_political_movement':
                scope['movements'].append(dict(type=field(value, 'type'), culture=field(value, 'culture'),
                                               vars={}, modifiers={}, political_movement_radicalism=0))
            elif key == 'add_movement_enthusiasm_modifier':
                scope['modifiers']['initial_movement_enthusiasm'] = value
            elif key == 'set_capital':
                scope['capital'], = [s for s in scope['states'] if s['state_region'] == 's:' + value]
            elif key == 'set_character_immortal':
                scope['is_immortal'] = value == 'yes'
            elif key == 'create_character':
                self.scopes[field(value, 'save_scope_as')] = self.character(field(value, 'template'))
            elif key in ('add_character_role', 'add_devastation', 'custom_tooltip'):
                scope[key] = value
            else:
                super().effect([node], scope, prev)

    def answer(self, event, choice=0):
        option = direct(event, 'option')[choice]
        self.effect([n for n in option if n[0] not in ('name', 'default_option', 'ai_chance', 'trigger')], self.country)

    def open_journal(self):
        self.effect(field(EVENTS[1], 'immediate'), self.country)
        self.answer(EVENTS[1])

    def description(self, event):
        for key, _, branch in field(field(event, 'desc'), 'first_valid'):
            if key == 'desc':
                return branch
            if self.condition(field(branch, 'trigger'), self.country):
                return field(branch, 'desc')


class GazaTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for registry, scripts in ((TRIGGERS, GATES), (EFFECTS, HELPERS | SUCCESSION), (VALUES, SCRIPT_VALUES)):
            overrides = patch.dict(registry, scripts)
            overrides.start()
            cls.addClassCleanup(overrides.stop)

    def setUp(self):
        self.rt = GazaRuntime()
        self.gaza = self.rt.country
        self.lm, self.north = self.rt.lm, self.rt.north

    def modifier(self, name, **values):
        self.assertEqual(values, {k: v for k, _, v in MODS[name] if k != 'icon'}, name)


class ClandestineTransferTests(GazaTestCase):
    def test_arrival_sums_marked_slaves_before_restoration_and_gates_report_and_costs(self):
        transfer = HELPERS['sb_gaza_execute_clandestine_transfer']
        sink = field(transfer, 'scope:sb_gaza_sink')
        # Supply possible native results immediately after change_poptype, including split Pops.
        self.assertEqual('pop_type:slaves', field(sink[0][2], 'change_poptype'))
        for culture, job, sizes, expected in (
            (MARKER, 'slaves', (), False), (MARKER, 'slaves', (0,), False),
            (MARKER, 'slaves', (1,), False), (MARKER, 'slaves', (500, 399), False),
            (MARKER, 'slaves', (900,), True), (MARKER, 'slaves', (999,), True),
            (MARKER, 'slaves', (500, 500), True), (MARKER, 'slaves', (1000,), True),
            (MARKER, 'peasants', (1000,), False), ('cu:tsonga', 'slaves', (1000,), False),
        ):
            with self.subTest(culture=culture, job=job, sizes=sizes):
                rt = GazaRuntime()
                rt.open_journal()
                rt.country['vars']['sb_gaza_compact_tributary_var'] = 1
                dest = rt.sink()
                rt.scopes.update(sb_gaza_sink=dest, sb_gaza_donor=rt.lm, sb_gaza_original_culture='cu:tsonga')
                dest['pops'] = [dict(culture=culture, is_pop_type=job, total_size=n, state=dest) for n in sizes]
                rt.effect(sink[1:], dest)
                rt.effect(transfer[transfer.index(('scope:sb_gaza_sink', '=', sink)) + 1:], rt.country)
                self.assertNotIn(MARKER, [p['culture'] for p in dest['pops']])
                self.assertEqual('sb_gaza.050.d' if expected else 'sb_gaza.050.d.disrupted', rt.description(EVENTS[50]))
                self.assertEqual(expected, ('cu:tsonga', .005) in rt.lm['add_radicals_in_state'])
                self.assertEqual(24 if expected else None, rt.country['movements'][0]['modifiers'].get(GRIEVANCE))

    def test_held_raid_report_survives_loss_of_receiving_partition(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        g['vars'][RESERVATION] = 50
        rt.add_pop(rt.lm, 1000, 'cu:tsonga', 'peasants')
        dest = rt.sink(region=NORTH)
        rt.effect(field(EVENTS[50], 'immediate'), g)
        self.assertEqual('sb_gaza.050.d', rt.description(EVENTS[50]))
        # A merger invalidates every saved reference to the receiving state.
        rt.refs[NORTH]['states'].remove(dest)
        rt.scopes = {name: obj for name, obj in rt.scopes.items() if obj is not dest}
        self.assertEqual('sb_gaza.050.d', rt.description(EVENTS[50]))
        self.assertIs(g, rt.scopes['sb_gaza_confirmed_arrival'])
        self.assertIs(rt.refs[NORTH], rt.scopes['sb_gaza_sink_region'])
        self.assertIs(rt.refs[LM], rt.scopes['sb_gaza_donor_region'])

    def test_sink_priority_requires_adjacency_slavery_capacity_and_a_clean_donor(self):
        rt = self.rt
        rt.add_pop(self.lm, 1000, 'cu:tsonga', 'peasants')
        other = rt.sink('MSH')
        lower = rt.sink(region=NORTH)
        upper = rt.sink()
        for state in (other, lower, upper):
            self.assertTrue(rt.condition(GATES['sb_gaza_valid_captive_sink'], state))
        priority = SCRIPT_VALUES['sb_gaza_captive_sink_priority']
        self.assertEqual([0, 1, 2], [rt.calc(priority, s) for s in (other, lower, upper)])
        for target, change in (
            (upper, {'neighbours': [self.north]}), (upper, {'state_population': 99999}),
            (upper, {'pops': [{'culture': MARKER}]}), (upper['owner'], {'is_country_type': 'recognized'}),
            (upper['owner'], {'law': 'law_type:law_slavery_banned'}),
            (upper['buildings'][0], {'percent': 0.98}), (upper['buildings'][0], {'is_subsistence_building': False}),
            (self.lm, {'owner': rt.por}), (self.lm['pops'][0], {'total_size': 999}),
            (self.lm['pops'][0], {'culture': 'cu:ngoni'}), (self.lm['pops'][0], {'is_pop_type': 'slaves'}),
        ):
            with self.subTest(field=next(iter(change))), patch.dict(target, change):
                self.assertFalse(rt.condition(GATES['sb_gaza_valid_captive_sink'], upper))
        rt.add_pop(self.lm, 1, MARKER, 'peasants')
        self.assertFalse(rt.condition(GATES['sb_gaza_can_lose_captives'], self.gaza))

    def test_synchronous_transfer_restores_both_cultures_and_charges_only_the_donor(self):
        for rank, size, tributary in product(range(3), (1000, 2800), (False, True)):
            with self.subTest(rank=rank, size=size, tributary=tributary):
                rt = GazaRuntime()
                rt.open_journal()
                g = rt.country
                g['vars'][RESERVATION] = 50
                movement, = g['movements']
                if tributary:
                    g['vars'].update(sb_gaza_020_fired_var=1, sb_gaza_compact_tributary_var=1)
                    movement['modifiers'][GRIEVANCE] = 3
                rt.add_pop(rt.lm, size, 'cu:tsonga', 'peasants')
                rt.add_pop(rt.lm, 4000, 'cu:shangaan', 'peasants')
                rt.add_pop(rt.north, 5000, 'cu:shona', 'peasants')
                sinks = [rt.sink('MSH'), rt.sink(region=NORTH), rt.sink()]
                for invalid in sinks[rank + 1:]:
                    invalid['owner']['law'] = 'law_type:law_slavery_banned'
                dest = sinks[rank]
                rt.add_pop(dest, 200, 'cu:tsonga', 'slaves')
                self.assertTrue(rt.condition(field(EVENTS[50], 'trigger'), g))
                rt.effect(field(EVENTS[50], 'immediate'), g)
                self.assertIs(dest, rt.scopes['sb_gaza_sink'])
                self.assertIs(rt.lm, rt.scopes['sb_gaza_donor'])
                self.assertEqual([(p['culture'], p['is_pop_type'], p['total_size']) for p in dest['pops']],
                                 [('cu:tsonga', 'slaves', 1200)])
                self.assertEqual(size - 1000, sum(p['total_size'] for p in rt.lm['pops'] if p['culture'] == 'cu:tsonga'))
                self.assertNotIn(MARKER, [p['culture'] for s in g['states'] + sinks for p in s['pops']])
                self.assertEqual([('cu:tsonga', .005), ('cu:shona', .005)], rt.lm['add_radicals_in_state'][-2:])
                self.assertEqual([('cu:shona', .30), ('cu:sena', .30)], rt.north['add_radicals_in_state'])
                self.assertEqual(24 if tributary else None, movement['modifiers'].get(GRIEVANCE))
                rt.answer(EVENTS[50])
                self.assertEqual(1, rt.trace.count('move_partial_pop'))
                self.assertNotIn(RESERVATION, g['vars'])
                self.assertEqual((20000, {}, []), (g['gold_reserves'], g['modifiers'], g['queue']))
                self.assertNotIn('add_loyalists_in_state', rt.trace)
        self.modifier(GRIEVANCE, political_movement_radicalism_add='0.03')

    def test_abolition_and_direct_rule_prevent_transfer_even_after_reservation(self):
        self.rt.open_journal()
        self.rt.add_pop(self.lm, 1000, 'cu:tsonga', 'peasants')
        self.rt.sink()
        self.gaza['vars'][RESERVATION] = 50
        valid = field(EVENTS[50], 'trigger')
        self.assertTrue(self.rt.condition(valid, self.gaza))
        with patch.dict(self.gaza, law='law_type:law_slavery_banned'):
            self.assertFalse(self.rt.condition(valid, self.gaza))
        self.gaza['vars'].update(sb_gaza_020_fired_var=1, sb_gaza_compact_direct_var=1)
        self.assertFalse(self.rt.condition(valid, self.gaza))


class ConsolidationTests(GazaTestCase):
    def test_opening_lock_survives_january_and_held_intro_but_follows_eligibility(self):
        startup = definitions('common/on_actions/sb_startup_on_action_handlers.txt')['sb_on_game_started_after_lobby']
        apply = [('sb_gaza_apply_opening_incorporation_lock', '=', 'yes')]
        self.assertIn(('c:GZA', '?=', apply), field(startup, 'effect'))
        monthly = block('common/scripted_effects/sb_eastern_sphere_effects.txt', 'sb_eastern_sphere_monthly_housekeeping')
        cleanup = [n for n in monthly if n[0] == NORTH]
        for month, case in product((1, 2), ('eligible', 'subject', 'dead', 'lost_lm', 'conquered',
                                           'failed', 'complete', 'stage_two', 'incorporated')):
            with self.subTest(month=month, case=case):
                rt = GazaRuntime()
                g = rt.country
                rt.date = (1836, 1, 1)
                rt.scopes['root'] = {'id': 'GBR', 'vars': {}}
                if case == 'stage_two':
                    g['vars']['sb_gaza_stage_2_active_var'] = 1
                rt.north['is_incorporated'] = case == 'incorporated'
                rt.effect(apply, g)
                self.assertNotIn(LOCK, rt.lm['modifiers'])
                if case in ('stage_two', 'incorporated'):
                    self.assertNotIn(LOCK, rt.north['modifiers'])
                    continue
                self.assertEqual(-1, rt.north['modifiers'][LOCK])
                rt.date = (1836, month, 1)
                if month == 2:
                    rt.effect(field(EVENTS[1], 'immediate'), g)
                if case == 'subject':
                    g['overlord'] = rt.por
                elif case == 'dead':
                    g['ruler'] = None
                elif case == 'lost_lm':
                    rt.lm['owner'] = rt.por
                elif case == 'conquered':
                    rt.north['owner'] = rt.por
                elif case == 'failed':
                    g['vars']['sb_gaza_consolidation_failed_var'] = 1
                elif case == 'complete':
                    g['vars']['sb_gaza_consolidated_var'] = 1
                rt.effect(cleanup, rt.scopes['root'])
                self.assertEqual(case == 'eligible', LOCK in rt.north['modifiers'])
                if month == 2 and case == 'eligible':
                    rt.scopes['root'] = g
                    rt.answer(EVENTS[1])  # Duplicate modifier grants fail in the fixture.
                    rt.effect(cleanup, g)
                    self.assertIn(LOCK, rt.north['modifiers'])

    def test_february_opening_requires_both_holdings_and_applies_conquest_once(self):
        rt, g = self.rt, self.gaza
        opening = field(EVENTS[1], 'trigger')
        monthly = block('common/scripted_effects/sb_eastern_sphere_effects.txt', 'sb_eastern_sphere_monthly_housekeeping')
        intro, = [n for n in monthly if n[0] == 'if' and list(nested(n[2], 'sb_gaza_can_open_consolidation'))]
        g['vars']['sb_gaza_intro_scheduled_var'] = 1
        rt.date = (1836, 1, 31)
        self.assertFalse(rt.condition(opening, g))
        rt.effect([intro], g)
        self.assertFalse(g['queue'])
        rt.date = (1836, 2, 1)
        rt.effect([intro], g)
        self.assertEqual([dict(id='sb_gaza.001', days='1', popup='yes')], g['queue'])
        self.assertTrue(rt.condition(opening, g))
        for state in (self.lm, self.north):
            with patch.dict(state, owner=rt.por):
                self.assertFalse(rt.condition(opening, g))
        rt.open_journal()
        self.assertFalse(rt.condition(opening, g))
        self.assertEqual([('cu:tsonga', -50), ('cu:shona', -50)], self.lm['add_acceptance'])
        self.assertEqual([('cu:shona', -50), ('cu:sena', -50)], self.north['add_acceptance'])
        for state in (self.lm, self.north):
            self.assertEqual([(c, .30) for c, _ in state['add_acceptance']], state['add_radicals_in_state'])
        movement, = g['movements']
        self.assertEqual(('movement_cultural_minority', 'cu:tsonga'), (movement['type'], movement['culture']))
        self.assertEqual('yes', movement['modifiers']['initial_movement_enthusiasm'])
        self.assertEqual(-1, self.north['modifiers'][LOCK])
        self.assertNotIn(LOCK, self.lm['modifiers'])
        self.modifier(LOCK, state_disallow_incorporation_bool='yes')
        self.assertNotIn('set_state_type', rt.trace)
        self.assertNotIn('sb_gaza_ai_incorporate_zambezia', HELPERS)

    def test_each_absent_community_skips_its_own_penalty_and_existing_movement_is_reused(self):
        for missing in ('tsonga', 'shona', 'sena'):
            rt = GazaRuntime()
            for state in rt.country['states']:
                state['cultures'] = [c for c in state['cultures'] if c != 'cu:' + missing]
            existing = dict(type='movement_cultural_minority', culture='cu:tsonga', vars={},
                            modifiers={'initial_movement_enthusiasm': 'prior'})
            rt.country['movements'].append(existing)
            rt.open_journal()
            for state, pair in ((rt.lm, ('tsonga', 'shona')), (rt.north, ('shona', 'sena'))):
                self.assertEqual([('cu:' + c, -50) for c in pair if c != missing], state['add_acceptance'])
            self.assertEqual([existing], rt.country['movements'])
            self.assertEqual('prior', existing['modifiers']['initial_movement_enthusiasm'])
            self.assertNotIn('sb_gaza_enthusiasm_owned_var', existing['vars'])

    def test_monthly_dispatch_reserves_each_episode_until_answer_and_counts_from_the_compact(self):
        pulse = field(field(JE, 'on_monthly_pulse'), 'effect')
        for tributary, delay, missed, frontier in product((False, True), (0, 2), (False, True), (False, True)):
            rt = GazaRuntime()
            rt.open_journal()
            rt.por['alive'] = frontier
            g = rt.country
            rt.add_pop(rt.lm, 5000, 'cu:tsonga', 'peasants')
            sink = rt.sink()
            seen = []
            for month in range(3, 54):
                sink['state_population'] = 99999 if missed and month == 4 else 100000
                rt.effect(pulse, g)
                if g['queue']:
                    dispatch, = g['queue']
                    g['queue'].clear()
                    episode = int(dispatch['id'].split('.')[1])
                    seen.append((month, episode))
                    self.assertEqual(episode, g['vars'][RESERVATION])
                    event = EVENTS[episode]
                    self.assertTrue(rt.condition(field(event, 'trigger'), g))
                    with patch.dict(g['vars'], {RESERVATION: 99}):
                        self.assertFalse(rt.condition(field(event, 'trigger'), g))
                    if episode == 20 and delay:
                        continue
                    rt.answer(event, int(episode == 20 and tributary))
                    self.assertNotIn(RESERVATION, g['vars'])
                elif delay and month == 6 + delay:
                    rt.answer(EVENTS[20], int(tributary))
            expected = [] if missed else [(4, 50)]
            expected += [(6, 20), (12, 30)]
            if frontier:
                expected.append((18, 40))
            expected += [(28, 50), (42 + delay, 10), (52, 50)] if tributary else [(24 + delay, 10)]
            self.assertEqual(expected, seen, (tributary, delay, missed, frontier))
        reservations = [v for v in nested(HELPERS['sb_gaza_dispatch_episode'], 'set_variable')
                        if isinstance(v, list) and field(v, 'name') == RESERVATION]
        self.assertCountEqual([(str(n), '4') for n in (10, 20, 30, 40, 50)],
                              [(field(v, 'value'), field(v, 'months')) for v in reservations])
        for n in (10, 20, 30, 40, 50):
            self.assertEqual('3', field(EVENTS[n], 'duration'))

    def test_held_transfer_blocks_compact_and_mismatched_choices_cannot_consume_it(self):
        self.rt.open_journal()
        self.gaza['vars'].update(sb_gaza_je_months_var=5, sb_gaza_event_cooldown_var=50)
        self.rt.effect(field(field(JE, 'on_monthly_pulse'), 'effect'), self.gaza)
        self.assertEqual([], self.gaza['queue'])
        self.rt.answer(EVENTS[20])
        self.assertEqual(50, self.gaza['vars'][RESERVATION])
        self.assertNotIn('sb_gaza_020_fired_var', self.gaza['vars'])

    def test_reopened_intro_locks_before_dispatch_only_until_a_seat_is_settled(self):
        monthly = block('common/scripted_effects/sb_eastern_sphere_effects.txt', 'sb_eastern_sphere_monthly_housekeeping')
        opening = [n for n in monthly if n[0] == NORTH or
                   (n[0] == 'if' and list(nested(n[2], 'sb_gaza_can_open_consolidation')))]
        for seat in (None, 0, 1):
            with self.subTest(seat=seat):
                rt = GazaRuntime()
                g = rt.country
                rt.open_journal()
                if seat is not None:
                    g['vars'][RESERVATION] = 10
                    rt.answer(EVENTS[10], seat)
                rt.lm['owner'] = rt.por
                rt.effect(field(outcome_nodes(JE, 'invalid'), 'effect'), g)
                g['journal_entries'].remove(JOURNAL)
                self.assertNotIn(LOCK, rt.north['modifiers'])
                rt.lm['owner'] = g
                rt.date = (1839, 1, 1)
                rt.trace.clear()
                rt.effect(opening, g)
                self.assertEqual(['sb_gaza.001'], [event['id'] for event in g['queue']])
                self.assertEqual(seat is None, LOCK in rt.north['modifiers'])
                if seat is None:
                    self.assertLess(rt.trace.index('add_modifier'), rt.trace.index('trigger_event'))
                rt.effect(field(EVENTS[1], 'immediate'), g)
                rt.date = (1839, 2, 1)
                rt.effect(opening, g)
                self.assertEqual(seat is None, LOCK in rt.north['modifiers'])
                rt.answer(EVENTS[1])
                self.assertEqual(seat is None, LOCK in rt.north['modifiers'])

    def test_reopening_before_seat_retains_only_settled_episodes(self):
        for regiments, frontier in product((0, 1), ('pending', 'absent', 0, 1)):
            rt = GazaRuntime()
            g = rt.country
            rt.open_journal()
            for episode, choice in ((20, 0), (30, regiments)):
                g['vars'][RESERVATION] = episode
                rt.answer(EVENTS[episode], choice)
            g['vars']['sb_gaza_je_months_var'] = 18
            reward = 'sb_gaza_open_regiments'
            if regiments == 0:
                g['modifiers'][reward] -= 6
            rt.por['alive'] = frontier != 'absent'
            dispatch = HELPERS['sb_gaza_dispatch_episode']
            rt.effect(dispatch, g)
            if frontier in (0, 1):
                rt.answer(EVENTS[40], frontier)
            rt.lm['owner'] = rt.por
            rt.effect(field(outcome_nodes(JE, 'invalid'), 'effect'), g)
            g['journal_entries'].remove(JOURNAL)
            g['queue'].clear()
            self.assertEqual(54 if regiments == 0 else None, g['modifiers'].get(reward))
            self.assertNotIn('sb_gaza_030_fired_var', g['vars'])
            self.assertNotIn('sb_gaza_040_fired_var', g['vars'])
            self.assertIn('sb_gaza_regiments_settled_var', g['vars'])
            self.assertEqual(frontier != 'pending', 'sb_gaza_frontier_settled_var' in g['vars'])
            rt.lm['owner'] = g
            rt.por['alive'] = True
            g['id'] = 'NGN'
            g['vars']['sb_ngu_inherited_gza_content_var'] = 1
            rt.open_journal()
            self.assertEqual(54 if regiments == 0 else None, g['modifiers'].get(reward))
            self.assertIn(LOCK, rt.north['modifiers'])
            g['vars'].update(sb_gaza_je_months_var=24, sb_gaza_compact_elapsed_months_var=18)
            rt.effect(dispatch, g)
            self.assertEqual(['sb_gaza.040' if frontier == 'pending' else 'sb_gaza.010'],
                             [event['id'] for event in g['queue']])

    def test_keep_south_restores_recovered_capital_only_on_live_answer(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        g['capital'] = rt.north
        g['vars'][RESERVATION] = 10
        with patch.dict(rt.lm, owner=rt.por):
            rt.answer(EVENTS[10])
            self.assertIs(rt.north, g['capital'])
        rt.answer(EVENTS[10])
        self.assertIs(rt.lm, g['capital'])
        self.assertLess(rt.trace.index('sb_gaza_begin_stage_2'), rt.trace.index('set_capital'))

    def test_loyalists_include_migrants_but_exclude_nguni_and_other_regions(self):
        other = self.rt.state(self.gaza, 's:STATE_ZAMBEZI', 'chewa')
        for state in (self.lm, self.north):
            state['cultures'] = ['cu:cuwabo', 'cu:chewa', 'cu:lomwe', 'cu:shangaan', 'cu:ngoni']
        self.rt.answer(EVENTS[90])
        for state in (self.lm, self.north):
            self.assertEqual([('cu:cuwabo', .10), ('cu:chewa', .10), ('cu:lomwe', .10)],
                             state['add_loyalists_in_state'])
        self.assertNotIn('add_loyalists_in_state', other)

    def test_compact_regiments_and_seat_choices_have_separate_costs_and_targets(self):
        for choice in (0, 1):
            rt = GazaRuntime()
            rt.open_journal()
            g = rt.country
            rt.north['cultures'].append('cu:tonga')
            for n in (20, 30, 10):
                g['vars'][RESERVATION] = n
                rt.answer(EVENTS[n], choice)
            self.assertNotIn(LOCK, rt.north['modifiers'])
            self.assertIn('sb_gaza_stage_2_active_var', g['vars'])
            if choice == 0:
                self.assertIn('sb_gaza_seat_south_var', g['vars'])
                self.assertEqual({'sb_gaza_direct_administration': -1, 'sb_gaza_open_regiments': 60}, g['modifiers'])
                self.assertIs(rt.lm, g['capital'])
                self.assertNotIn('set_capital', rt.trace)
                self.assertEqual(-1, rt.north['modifiers']['sb_gaza_southern_seat_incorporation'])
                for state in g['states']:
                    self.assertEqual([(c, .03) for c in state['cultures'] if c != 'cu:shangaan'],
                                     [(c, v) for c, v in state['add_radicals_in_state'] if v != .30])
            else:
                self.assertIn('sb_gaza_seat_north_var', g['vars'])
                self.assertEqual({'sb_gaza_tributary_courts': -1}, g['modifiers'])
                self.assertEqual('sb_gaza_tributary_leakage_tt', g['custom_tooltip'])
                self.assertEqual([('cu:tsonga', .05), ('cu:shona', .05)], rt.lm['add_loyalists_in_state'])
                self.assertEqual([('cu:shona', .05), ('cu:sena', .05), ('cu:tonga', .05)], rt.north['add_loyalists_in_state'])
                self.assertIs(rt.north, g['capital'])
                self.assertEqual([('cu:tsonga', .09), ('cu:shona', .09)], rt.lm['add_radicals_in_state'][-2:])
                self.assertEqual(2, len(rt.north['add_radicals_in_state']))
                self.assertEqual(24, g['movements'][0]['modifiers']['sb_gaza_northern_seat_grievance'])
        self.modifier('sb_gaza_direct_administration', country_bureaucracy_cost_add='100', country_authority_add='-300')
        self.modifier('sb_gaza_tributary_courts', country_influence_add='-200')
        self.modifier('sb_gaza_southern_seat_incorporation', state_incorporation_speed_mult='-0.50')
        self.modifier('sb_gaza_northern_seat_grievance', political_movement_radicalism_add='0.08')

    def test_portuguese_frontier_is_rechecked_when_answering_both_options(self):
        for choice, presence in product((0, 1), ('south', 'north', 'withdrawn', 'dead')):
            rt = GazaRuntime()
            rt.open_journal()
            g, por = rt.country, rt.por
            g['vars'][RESERVATION] = 40
            self.assertTrue(rt.condition(field(EVENTS[40], 'trigger'), g))
            frontier = por['states'][0]
            other = rt.state(por, 's:STATE_MOCAMBIQUE')
            if presence == 'north':
                frontier['state_region'] = NORTH
            if presence == 'withdrawn':
                por['states'].remove(frontier)
            por['alive'] = presence != 'dead'
            valid = presence in ('south', 'north')
            self.assertEqual(valid, rt.condition(field(EVENTS[40], 'trigger'), g))
            rt.answer(EVENTS[40], choice)
            self.assertEqual(22000 if valid and not choice else 20000, g['gold_reserves'])
            self.assertEqual([('POR', 25 if choice else -25)] if valid else [], g.get('change_relations', []))
            self.assertEqual('5' if valid and not choice else None, frontier.get('add_devastation'))
            for state in (other, rt.lm, rt.north):
                self.assertNotIn('add_devastation', state)
            self.assertIn('sb_gaza_040_fired_var', g['vars'])
            if not valid:
                self.assertEqual('sb_gaza_frontier_withdrawn_tt', g['custom_tooltip'])

    def test_settlements_can_overlap_but_each_holding_pays_only_once(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        self.assertCountEqual(BUTTONS, direct(JE, 'scripted_button'))
        self.assertEqual(3, len(BUTTONS))
        for button in BUTTONS.values():
            self.assertTrue(rt.condition(field(button, 'visible'), g))
            self.assertFalse(rt.condition(field(button, 'possible'), g))
            self.assertFalse(list(nested(button, 'add_acceptance')))
        g['vars']['sb_gaza_020_fired_var'] = 1
        for location, state in (('lm', self.lm), ('zambezia', self.north)):
            name = 'sb_gaza_izinduna_settlement_' + location
            button = BUTTONS[name + '_button']
            self.assertTrue(rt.condition(field(button, 'possible'), g))
            rt.effect(field(button, 'effect'), g)
            self.assertFalse(rt.condition(field(button, 'possible'), g))
            self.assertEqual(60, state['modifiers']['sb_gaza_izinduna_settlement_state'])
            self.modifier(name + '_cost', country_expenses_add='200')
        self.assertEqual({'sb_gaza_izinduna_settlement_lm_cost': 60,
                          'sb_gaza_izinduna_settlement_zambezia_cost': 60}, g['modifiers'])
        self.modifier('sb_gaza_izinduna_settlement_state', state_radicals_and_loyalists_from_sol_change_mult='0.10',
                      state_lower_strata_expected_sol_add='-0.5')

    def test_hearings_charge_reserve_capacity_and_require_active_tsonga_minority(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        button = BUTTONS['sb_gaza_royal_hearings_button']
        eligible = field(button, 'possible')
        movement, = g['movements']
        movement['political_movement_radicalism'] = .40
        self.assertFalse(rt.condition(eligible, g))
        g['vars']['sb_gaza_020_fired_var'] = 1
        for change in (dict(political_movement_radicalism=.3999), dict(culture='cu:shona'), dict(type='other')):
            with patch.dict(movement, change):
                self.assertFalse(rt.condition(eligible, g))
        self.assertTrue(rt.condition(eligible, g))
        rt.effect(field(button, 'effect'), g)
        self.assertEqual(10000, g['gold_reserves'])
        self.assertFalse(rt.condition(eligible, g))
        self.assertEqual(36, g['modifiers']['sb_gaza_royal_hearings_cost'])
        self.assertEqual(36, movement['modifiers']['sb_gaza_royal_hearings_movement'])
        self.modifier('sb_gaza_royal_hearings_cost', country_authority_cost_add='100', state_conscription_rate_mult='-0.10')
        self.modifier('sb_gaza_royal_hearings_movement', political_movement_radicalism_add='-0.10')

    def test_completion_needs_both_quiet_holdings_and_failure_excludes_invalidation(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        g['vars'].pop('sb_gaza_consolidation_grace_var')
        gates = {k: field(outcome_nodes(JE, k), 'trigger') for k in ('complete', 'fail', 'invalid')}
        for region in (LM, NORTH):
            self.assertIn(('obstinance', '<=', '0'), field(field(gates['complete'], region), 'any_scope_state'))
        for north, south, subject, founder, stage, incorporated, lm_ok, north_ok in product((False, True), repeat=8):
            self.lm.update(owner=g if south else rt.por, obstinance=0 if lm_ok else .01)
            self.north.update(owner=g if north else rt.por, obstinance=0 if north_ok else .01, is_incorporated=incorporated)
            g['overlord'] = rt.por if subject else None
            g['ruler'] = rt.founder if founder else None
            g['vars'] = {'sb_gaza_intro_sequence_completed_var': 1}
            if stage:
                g['vars']['sb_gaza_stage_2_active_var'] = 1
            invalid = subject or not (north and south)
            complete = not invalid and founder and stage and incorporated and lm_ok and north_ok
            expected = {'complete': complete, 'fail': not invalid and not founder, 'invalid': invalid}
            self.assertEqual(expected, {k: rt.condition(v, g) for k, v in gates.items()})
        for state in (self.lm, self.north):
            with patch.dict(state, turmoil=.25):
                self.assertFalse(rt.condition(gates['complete'], g))

    def test_terminal_receipts_precede_notifications_and_survive_cleanup(self):
        for kind, receipt, number in (('complete', 'sb_gaza_consolidated_var', 90),
                                      ('fail', 'sb_gaza_consolidation_failed_var', 95)):
            rt = GazaRuntime()
            rt.open_journal()
            g = rt.country
            g['vars'].update(sb_gaza_compact_direct_var=1, sb_gaza_seat_south_var=1,
                             sb_gaza_izinduna_lm_used_var=1, sb_gaza_event_cooldown_var=30)
            outcome = field(outcome_nodes(JE, kind), 'effect')
            helper, = [HELPERS[k] for k, _, _ in outcome]
            self.assertEqual([('set_variable', '=', receipt), ('sb_gaza_clear_runtime', '=', 'yes')], helper[:2])
            rt.effect(outcome, g)
            self.assertEqual([dict(id=f'sb_gaza.{number:03}', days='1', popup='yes')], g['queue'])
            self.assertTrue(rt.condition(field(EVENTS[number], 'trigger'), g))
            self.assertNotIn(RESERVATION, g['vars'])
            self.assertNotIn(LOCK, rt.north['modifiers'])
            self.assertEqual({receipt, 'sb_gaza_consolidation_seeded_var', 'sb_gaza_compact_direct_var',
                              'sb_gaza_seat_south_var', 'sb_gaza_izinduna_lm_used_var'}, set(g['vars']))
            rt.answer(EVENTS[number])
            if kind == 'complete':
                self.assertEqual([('cu:shona', .10), ('cu:sena', .10)], rt.north['add_loyalists_in_state'])
            else:
                for state in g['states']:
                    self.assertEqual(.05, state['add_radicals_in_state'][-1][1])

    def test_formation_retains_live_progress_terminal_receipts_and_founder_protection(self):
        inheritance = block('common/scripted_effects/sb_nguni_effects.txt', 'sb_nguni_apply_formation_inheritance')
        for stage in ('opening', 'settled', 'sb_gaza_consolidated_var', 'sb_gaza_consolidation_failed_var'):
            rt = GazaRuntime()
            formation = NguniRuntime('GZA')
            actor = formation.founder
            region = formation.refs[NORTH]
            state = dict(owner=actor, state_region=region, vars={})
            actor['states'].append(state)
            region['states'].append(state)
            actor.update(journal_entries=set(), country_has_monarchy_law=True, ruler=rt.founder)
            rt.founder['owner'] = actor
            rt.scopes['root'] = actor
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], actor)
            actor['vars']['sb_gaza_compact_direct_var'] = 1
            if stage != 'opening':
                actor['vars']['sb_gaza_seat_south_var'] = 1
            active = stage in ('opening', 'settled')
            if active:
                actor['journal_entries'].add(JOURNAL)
                actor['vars']['sb_gaza_je_months_var'] = 10 if stage == 'opening' else 26
                if stage == 'settled':
                    actor['vars']['sb_gaza_stage_2_active_var'] = 1
            else:
                actor['vars'][stage] = 1
            before = actor['vars'].copy()
            formation.effect(REWARD, actor)
            actor['id'] = 'NGN'
            formation.effect(inheritance, actor)
            self.assertEqual(before, {k: actor['vars'][k] for k in before})
            self.assertEqual(active, JOURNAL in actor['journal_entries'])
            self.assertNotIn('sb_gaza.001', actor.get('events', []))
            self.assertEqual([dict(id='sb_gaza_succession.100', years='22', popup='yes')], actor['queue'])
            self.assertTrue(rt.founder['is_immortal'])
            self.assertTrue(rt.condition(field(S2[100], 'trigger'), actor))
            actor['vars'].pop('sb_ngu_inherited_gza_content_var')
            self.assertFalse(rt.condition(field(S2[100], 'trigger'), actor))


class SuccessionTests(GazaTestCase):
    def test_after_lobby_schedules_once_and_only_owns_new_immortality(self):
        startup = definitions('common/on_actions/sb_startup_on_action_handlers.txt')['sb_on_game_started_after_lobby']
        calls = direct(field(startup, 'effect'), 'c:GZA')
        self.assertIn([('sb_gaza_schedule_founder_succession', '=', 'yes')], calls)
        schedule = SUCCESSION['sb_gaza_schedule_founder_succession']
        self.assertIn([('name', '=', FOUNDER), ('value', '=', 'ruler'), ('days', '=', '8150')],
                      list(nested(schedule, 'set_variable')))
        for prior, monarchy in product((False, True), repeat=2):
            rt = GazaRuntime()
            rt.scopes['root'] = {'id': 'foreign', 'vars': {}}
            g = rt.country
            g['country_has_monarchy_law'] = monarchy
            rt.founder['is_immortal'] = prior
            for _ in range(2):
                rt.effect(schedule, g)
            self.assertEqual(prior or monarchy, rt.founder['is_immortal'])
            self.assertEqual(monarchy and not prior, PROTECTION in rt.founder['vars'])
            self.assertEqual([dict(id='sb_gaza_succession.100', years='22', popup='yes')] if monarchy else [], g['queue'])
            self.assertEqual([dict(on_action='sb_gaza_expire_founder_protection', days='8150')]
                             if monarchy and not prior else [], rt.founder.get('queue', []))
            expiry = HOOKS['sb_gaza_expire_founder_protection']
            if rt.condition(field(expiry, 'trigger'), rt.founder):
                rt.effect(field(expiry, 'effect'), rt.founder)
            self.assertEqual(prior, rt.founder['is_immortal'])
            self.assertNotIn(PROTECTION, rt.founder['vars'])

    def test_registered_deposition_death_and_republic_callbacks_release_the_founder(self):
        for callback in ('on_ruler_selected', 'on_character_death', 'on_law_activated'):
            rt = GazaRuntime()
            g = rt.country
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
            handler = 'sb_gaza_' + callback
            self.assertIn((handler, 'bare', handler), field(HOOKS[callback], 'on_actions'))
            hook = HOOKS[handler]
            if callback == 'on_ruler_selected':
                root = g['ruler'] = rt.character('GZA_mawewe')
                rt.scopes['previous'] = rt.founder
            elif callback == 'on_character_death':
                root = rt.founder
                root['alive'] = False
            else:
                root = {'owner': g}
                self.assertFalse(rt.condition(field(hook, 'trigger'), root))
                g['country_has_monarchy_law'] = False
            rt.scopes['root'] = root
            for trigger in direct(hook, 'trigger'):
                self.assertTrue(rt.condition(trigger, root))
            rt.effect(field(hook, 'effect'), root)
            self.assertFalse(rt.founder['is_immortal'])
            self.assertNotIn(FOUNDER, g['vars'])
            rt.scopes = {'root': g}
            self.assertFalse(rt.condition(field(S2[100], 'trigger'), g))

    def test_mawewe_and_mzila_are_unique_and_dead_princes_are_not_recreated(self):
        templates = definitions('common/character_templates/sb_gaza_court_characters.txt')
        self.assertEqual({'GZA_mawewe'}, set(templates))
        self.assertEqual('"Mawewe"', field(templates['GZA_mawewe'], 'first_name'))
        self.assertEqual('cu:shangaan', field(templates['GZA_mawewe'], 'culture'))
        for alive in (False, True):
            rt = GazaRuntime()
            mzila = rt.character('GZA_mzila')
            mzila['alive'] = alive
            rt.character('GZA_mawewe')['alive'] = False
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], rt.country)
            rt.effect(field(S2[100], 'immediate'), rt.country)
            self.assertNotIn('create_character', rt.trace)
            self.assertNotIn('sb_gaza_mawewe', rt.scopes)
            self.assertEqual(alive, 'sb_gaza_mzila' in rt.scopes)
            rt.answer(S2[100])
            self.assertIs(mzila if alive else None, rt.country.get('heir'))
            self.assertFalse(rt.founder['alive'])
            self.assertNotIn('sb_gaza_rival_scope', rt.country['vars'])

    def test_held_succession_matches_default_name_and_rival_to_available_princes(self):
        default, alternative = direct(S2[100], 'option')
        self.assertEqual('yes', field(default, 'default_option'))
        for first, second in product(('available', 'dead', 'void', 'exiled', 'foreign'), repeat=2):
            with self.subTest(mawewe=first, mzila=second):
                rt = GazaRuntime()
                g = rt.country
                rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
                rt.effect(field(S2[100], 'immediate'), g)
                mawewe, mzila = rt.scopes['sb_gaza_mawewe'], rt.scopes['sb_gaza_mzila']
                for prince, status in ((mawewe, first), (mzila, second)):
                    prince.update(alive=status != 'dead', is_in_void=status == 'void',
                                  is_in_exile_pool=status == 'exiled', owner=rt.por if status == 'foreign' else g)
                both = first == second == 'available'
                heir = mawewe if first == 'available' else mzila if second == 'available' else None
                suffix = 'a' if heir is mawewe else 'b' if heir is mzila else 'native'
                self.assertEqual(['sb_gaza_succession.100.' + suffix],
                                 [field(n, 'text') for n in direct(default, 'name') if rt.condition(field(n, 'trigger'), g)])
                self.assertEqual(both, rt.condition(field(alternative, 'trigger'), g))
                rt.answer(S2[100])
                self.assertIs(heir, g.get('heir'))
                self.assertIs(mzila if both else None, g['vars'].get('sb_gaza_rival_scope'))
                self.assertFalse(rt.founder['alive'])
                self.assertFalse(rt.founder['is_immortal'])

    def test_held_mzila_answer_still_designates_him_after_mawewe_dies_or_leaves(self):
        for status in ('dead', 'foreign'):
            rt = GazaRuntime()
            g = rt.country
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
            rt.effect(field(S2[100], 'immediate'), g)
            alternative = field(direct(S2[100], 'option')[1], 'trigger')
            self.assertTrue(rt.condition(alternative, g))
            rt.scopes['sb_gaza_mawewe'].update(alive=status != 'dead', owner=rt.por if status == 'foreign' else g)
            self.assertFalse(rt.condition(alternative, g))
            rt.answer(S2[100], 1)
            rt.effect(field(S2[100], 'after'), g)
            self.assertIs(rt.scopes['sb_gaza_mzila'], g.get('heir'))
            self.assertFalse(rt.founder['alive'])
            self.assertNotIn('sb_gaza_rival_scope', g['vars'])

    def test_stale_second_option_releases_protection_without_forcing_native_death(self):
        rt, g = self.rt, self.gaza
        rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
        rt.effect(field(S2[100], 'immediate'), g)
        rt.scopes['sb_gaza_mzila']['is_in_exile_pool'] = True
        rt.answer(S2[100], 1)
        rt.effect(field(S2[100], 'after'), g)
        self.assertTrue(rt.founder['alive'])
        self.assertFalse(rt.founder['is_immortal'])
        self.assertNotIn(FOUNDER, g['vars'])
        self.assertNotIn('heir', g)

    def test_death_description_prioritises_claimant_count_over_compact_and_capital(self):
        base = 'sb_gaza_succession.100.d'
        for compact, seat in product(('direct', 'tributary'), ('north', 'south')):
            rt = GazaRuntime()
            g = rt.country
            rt.effect(field(S2[100], 'immediate'), g)
            g['vars'][f'sb_gaza_compact_{compact}_var'] = 1
            g['vars'][f'sb_gaza_seat_{seat}_var'] = 1
            g['capital'] = rt.lm if seat == 'north' else rt.north
            self.assertEqual(base, rt.description(S2[100]))
            g['capital'] = rt.north if seat == 'north' else rt.lm
            self.assertEqual(f'{base}.{compact}_{seat}', rt.description(S2[100]))
            for prince in ('sb_gaza_mawewe', 'sb_gaza_mzila'):
                with patch.dict(rt.scopes[prince], alive=False):
                    self.assertEqual(base + '.sole', rt.description(S2[100]))
            rt.scopes['sb_gaza_mawewe']['alive'] = False
            rt.scopes['sb_gaza_mzila']['owner'] = rt.por
            self.assertEqual(base + '.native', rt.description(S2[100]))

    def test_1858_designation_precedes_release_and_only_a_live_contest_reaches_1861(self):
        death = field(SUCCESSION['sb_gaza_founder_death'], 'scope:sb_gaza_founder')
        self.assertEqual('yes', field(death, 'kill_character'))
        for choice in (0, 1):
            rt = GazaRuntime()
            g = rt.country
            mzila = rt.character('GZA_mzila')
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
            rt.effect(field(S2[100], 'immediate'), g)
            self.assertIs(mzila, rt.scopes['sb_gaza_mzila'])
            self.assertEqual(1, rt.trace.count('create_character'))
            rt.trace.clear()
            rt.answer(S2[100], choice)
            rt.effect(field(S2[100], 'after'), g)
            self.assertEqual(['set_heir', 'sb_gaza_release_founder', 'set_character_immortal', 'kill_character'],
                             [k for k in rt.trace if k in ('set_heir', 'sb_gaza_release_founder',
                                                          'set_character_immortal', 'kill_character')])
            self.assertFalse(rt.founder['is_immortal'])
            self.assertFalse(rt.founder['alive'])
            self.assertEqual(('GZA_mawewe', 'GZA_mzila')[choice], g['heir']['template'])
            self.assertIs(g['heir'], g['vars']['sb_gaza_incumbent_scope'])
            self.assertEqual(dict(on_action='sb_gaza_confirm_accession', days='1'), g['queue'][-1])
            self.assertNotIn(FOUNDER, g['vars'])
            self.assertIn('sb_gaza_100_resolved_var', g['vars'])
            rt.scopes = {'root': g}
            self.assertFalse(rt.condition(field(S2[101], 'trigger'), g))
            g['ruler'] = g['heir']  # Supply the result of native accession one tick later.
            rt.effect(field(HOOKS['sb_gaza_confirm_accession'], 'effect'), g)
            self.assertEqual(dict(id='sb_gaza_succession.101', years='3', popup='yes'), g['queue'][-1])
            self.assertTrue(rt.condition(field(S2[101], 'trigger'), g))
            g['vars']['sb_gaza_rival_scope']['alive'] = False
            self.assertFalse(rt.condition(field(S2[101], 'trigger'), g))

    def test_1861_backing_rechecked_at_answer_and_domestic_challenges_still_settle_in_1862(self):
        for rival, presence, answer, settlement in product(
                ('GZA_mzila', 'GZA_mawewe'), ('live', 'absent', 'lost', 'no_coast'), (0, 1), (0, 1)):
            rt = GazaRuntime()
            g = rt.country
            incumbent = g['ruler'] = rt.character('GZA_mawewe' if rival == 'GZA_mzila' else 'GZA_mzila')
            challenger = rt.character(rival)
            g['vars'].update(sb_gaza_100_resolved_var=1, sb_gaza_incumbent_scope=incumbent,
                             sb_gaza_rival_scope=challenger)
            rt.refs['c:SWZ'] = dict(id='SWZ', alive=True)
            tag = 'POR' if rival == 'GZA_mzila' else 'SWZ'
            backer = rt.refs['c:' + tag]
            if presence == 'absent':
                del rt.refs['c:' + tag]
            if presence == 'no_coast':
                rt.por['states'].clear()
            self.assertTrue(rt.condition(field(S2[101], 'trigger'), g))
            rt.effect(field(S2[101], 'immediate'), g)
            backed = presence != 'absent' and (tag != 'POR' or presence != 'no_coast')
            self.assertIs(backer if backed else None, rt.scopes.get('sb_gaza_backer'))
            if presence == 'lost':
                backer['alive'] = False
            rt.answer(S2[101], answer)
            rt.answer(S2[101], answer)
            self.assertEqual([(tag, (-15, 15)[answer])] if backed and backer['alive'] else [],
                             g.get('change_relations', []))
            self.assertEqual((10000, 19000)[answer], g['gold_reserves'])
            self.assertEqual([dict(id='sb_gaza_succession.102', years='1', popup='yes')], g['queue'])
            rt.scopes = {'root': g}
            self.assertTrue(rt.condition(field(S2[102], 'trigger'), g))
            rt.effect(field(S2[102], 'immediate'), g)
            rt.answer(S2[102], settlement)
            self.assertIs(challenger if settlement else incumbent, g['ruler'])
            self.assertEqual(24, g['modifiers']['sb_gaza_throne_settled'])
            self.assertEqual(answer != settlement, 'sb_gaza_add_5_radicals' in rt.trace)
            self.assertEqual({'sb_gaza_100_resolved_var'}, set(g['vars']))
            self.assertFalse(rt.condition(field(S2[102], 'trigger'), g))


class GazaScriptContracts(unittest.TestCase):
    def test_no_retired_modifiers_global_fervour_or_zulu_institution_gates(self):
        symbols = set()
        for definitions_by_id in (GATES, HELPERS, MODS, BUTTONS, SCRIPT_VALUES, SUCCESSION, HOOKS, EVENTS, S2, {JOURNAL: JE}):
            for name, nodes in definitions_by_id.items():
                symbols.add(str(name))
                for key, _, value in walk(nodes):
                    symbols.add(key)
                    if isinstance(value, str):
                        symbols.add(value)
        self.assertFalse(symbols.intersection({
            'sb_gaza_narrow_regiments', 'sb_gaza_local_order', 'sb_gaza_collectors',
            'add_fervor', 'sb_gaza_ai_incorporate_zambezia', 'je_sb_zulu_kingdom',
        }))
        self.assertFalse([s for s in symbols if s.startswith('sb_institutions_')])

    def test_reviewed_event_markers_and_new_english_keys(self):
        eastern = ROOT / 'localization/english/sb_eastern_sphere_l_english.yml'
        succession = ROOT / 'localization/english/sb_gaza_succession_l_english.yml'
        markers = localization_review_classifications(eastern.read_text(encoding='utf-8-sig'), [JOURNAL])
        for number in ('001', '010', '030', '090'):
            statuses = [status for kind, key, status, _ in markers if kind == 'event' and key == 'sb_gaza.' + number]
            self.assertEqual(['REVIEWED'], statuses, number)
        required = {'je_sb_consolidating_gaza_seat_tt', 'sb_gaza_compact_required_tt',
                    'sb_gaza_settlement_unused_tt', 'sb_gaza_tributary_leakage_tt', 'sb_gaza_frontier_withdrawn_tt'}
        required.update(key + suffix for key in BUTTONS for suffix in ('', '_desc'))
        required.update(MODS)
        for event, suffixes in (
            ('sb_gaza.050', 't d d.disrupted f a'),
            ('sb_gaza_succession.100', 't d d.native d.sole f a b a.tt b.tt native d.direct_north d.direct_south d.tributary_north d.tributary_south'),
            ('sb_gaza_succession.101', 't d f a b a.tt b.tt d.por d.swz'),
            ('sb_gaza_succession.102', 't d f a b'),
        ):
            required.update(event + '.' + suffix for suffix in suffixes.split())
        self.assertEqual(set(), required - localization_keys(eastern) - localization_keys(succession))
