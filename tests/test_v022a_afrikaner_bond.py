"""WP-A2 script execution. Native recruitment, pulse ordering and UI need DP replay."""
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from tests.test_v022a_culture_split import AFR, BOER, CAPE, RECEIPT, SCRIPTS, SettlerRuntime, descendants
from tests.test_zulu_court_politics import EFFECTS, TRIGGERS, VALUES, definitions, with_parameters
from tests.test_zulu_frontier_followup import ROOT, block, field
from tests.test_zulu_institutions_laws import statements
from tools.validate import find_game_root

NS = 'sb_afrikaner_national_movement'
JE = 'je_' + NS
BOND = 'movement_sb_afrikaner_bond'
LIBERALS = 'movement_sb_cape_liberal'
START = 'sb_afrikaner_bond_started'
CAPE_RESULT = 'sb_cape_politics_outcome'
CQF = 'sb_cape_cqf_ever_passed'
UNITY = 'sb_afrikaner_unity'
BAR = UNITY + '_bar'
REPUBLICS = ('ORA', 'TRN', 'ZPB', 'LYD', 'KLR', 'SGO', 'NRP', 'NAL', 'LJT', 'NRD')
JOURNAL = block('common/journal_entries/1-15_sb_afrikaner_national_movement.txt', JE)
MOVEMENT = block('common/political_movements/sb_afrikaner_bond_movement.txt', BOND)
EVENT_TEXT = (ROOT / 'events/sb_afrikaner_national_movement_events.txt').read_text(encoding='utf-8-sig')
EVENTS = {k: v for k, _, v in statements('pool = {\n' + EVENT_TEXT + '\n}') if isinstance(v, list)}
ACTIONS = definitions('common/on_actions/sb_afrikaner_culture_on_actions.txt')
GATES = (definitions('common/scripted_triggers/sb_afrikaner_bond_triggers.txt') |
         definitions('common/scripted_triggers/sb_dutch_settler_triggers.txt') |
         definitions('common/scripted_triggers/sb_cape_triggers.txt'))
BOND_EFFECTS = SCRIPTS | definitions('common/scripted_effects/sb_afrikaner_bond_effects.txt')
BOND_VALUES = definitions('common/script_values/sb_afrikaner_unity_values.txt')


class BondRuntime(SettlerRuntime):
    """Extend the A1 merger fixture with chapters, national awakenings and JE bars."""
    def __init__(self):
        super().__init__()
        self.awakenings = set()
        self.fervour = {BOER: 25, CAPE: 10}
        self.date = (1880, 1, 1)
        self.seen = set()

    def country_at(self, tag, *primaries):
        country = dict(id=tag, alive=True, cultures=set(primaries), technology=set(), vars={},
                       journal_entries={}, movements=[], pops=[], laws={}, groups={})
        self.countries[tag] = country
        return country

    def chapter(self, country, kind=BOND):
        movement = dict(type=kind, owner=country, political_movement_support=0, vars={})
        country['movements'].append(movement)
        return movement

    def on_action(self, name, actor):
        for child, _, _ in field(ACTIONS[name], 'on_actions'):
            action = ACTIONS[child]
            if self.condition(field(action, 'trigger'), actor):
                self.effect(field(action, 'effect'), actor)

    def ref(self, key, scope, prev=None):
        if key.endswith('.culture_current_fervor'):
            return self.fervour[key.split('.')[0]]
        if key.startswith('flag:'):
            return key
        if key.startswith('je:'):
            return scope['journal_entries'].get(key[3:])
        if key.startswith('ig:'):
            return scope.get('groups', {}).get(key)
        if key == 'active_law:lawgroup_citizenship':
            return scope.get('citizenship')
        if key == '"scripted_bar_progress(sb_afrikaner_unity_bar)"':
            return scope['bar']
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        branch = None
        for node in nodes:
            key, op, value = node
            if key == 'trigger_if':
                branch = self.condition(field(value, 'limit'), scope, prev)
                passed = not branch or self.condition([n for n in value if n[0] != 'limit'], scope, prev)
            elif key == 'trigger_else':
                passed = branch or self.condition(value, scope, prev)
            elif key == 'any_country':
                passed = any(self.condition(value, c, scope) for c in self.countries.values())
            elif key == 'any_political_movement':
                passed = any(self.condition(value, m, scope) for m in scope['movements'])
            elif key == 'culture_has_national_awakening':
                passed = (scope in self.awakenings) == (value == 'yes')
            elif key == 'has_technology_researched':
                passed = value in scope['technology']
            elif key == 'has_amendment':
                passed = value in scope['amendments']
            elif key == 'game_date':
                assert op == '>='
                passed = self.date >= tuple(map(int, value.split('.')))
            elif key == 'hidden_trigger':
                passed = self.condition(value, scope, prev)
            elif key == 'culture':
                passed = scope['culture'] == value
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key in ('every_country', 'every_political_movement'):
                items = self.countries.values() if key == 'every_country' else scope['movements']
                limit = next((v for k, _, v in value if k == 'limit'), [])
                for item in list(items):
                    if self.condition(limit, item, scope):
                        self.effect([n for n in value if n[0] != 'limit'], item, scope)
            elif key.startswith(('c:', 'je:', 'ig:')):
                target = self.ref(key, scope, prev)
                if target is not None:
                    self.effect(value, target, scope)
            elif key == 'add_journal_entry':
                name = field(value, 'type')
                assert name == JE and name not in scope['journal_entries']
                if any(k == 'is_shown_when_inactive' for k, _, _ in JOURNAL):
                    continue
                entry = scope['journal_entries'][name] = {}
                self.effect(field(JOURNAL, 'immediate'), scope)
                entry['bar'] = 0
            elif key == 'create_political_movement':
                assert field(value, 'type') == BOND
                self.effect(field(MOVEMENT, 'on_created'), self.chapter(scope))
            elif key == 'set_core_ideology':
                scope['ideology'] = value
            elif key == 'add_movement_enthusiasm_modifier':
                pass  # Native recruitment is outside this fixture.
            elif key == 'set_bar_progress':
                assert field(value, 'name') == BAR
                scope['bar'] = self.ref(field(value, 'value'), scope)
            elif key == 'trigger_event':
                event_id = field(value, 'id')
                event = EVENTS[event_id]
                receipt = event_id if ('fire_only_once_globally', '=', 'yes') in event else (scope['id'], event_id)
                if receipt not in self.seen and self.condition(field(event, 'trigger'), scope):
                    self.seen.add(receipt)
                    scope.setdefault('events', []).append(event_id)
                    self.effect(next((v for k, _, v in event if k == 'immediate'), []), scope)
            elif key == 'set_pop_literacy':
                scope['literacy_rate'] = self.calc(field(value, 'literacy_rate'), scope)
            elif key == 'add_fervor':
                self.fervour[scope] += float(value)
            elif key in ('add_loyalists', 'add_radicals', 'change_relations'):
                fields = {k: v for k, _, v in value}
                scope.setdefault('political_effects', []).append(
                    (key, fields.get('culture'), fields.get('interest_group'), fields.get('country'), float(fields['value'])))
            elif key in ('name', 'default_option', 'custom_tooltip'):
                pass
            else:
                super().effect([node], scope, prev)


@patch.dict(TRIGGERS, GATES)
@patch.dict(EFFECTS, BOND_EFFECTS)
@patch.dict(VALUES, BOND_VALUES)
class AfrikanerBondTests(TestCase):
    def setUp(self):
        self.rt = BondRuntime()
        self.cap = self.rt.country_at('CAP', 'cu:anglo_african')
        self.ora = self.rt.country_at('ORA', BOER)
        self.world = self.rt.scopes['root']  # Distinct from every JE recipient.

    def test_launch_requires_active_boer_awakening_and_nationalism_in_one_live_republic(self):
        for tag, alive, primary, british, tech, awake in product(
                (*REPUBLICS, 'CAP', 'ABY', 'SAF', 'FRA'), (False, True), (CAPE, BOER),
                (False, True), (False, True), (False, True)):
            rt = BondRuntime()
            country = rt.country_at(tag, primary)
            country['alive'] = alive
            if british:
                country['vars']['sb_natalia_british_colony_resolved_var'] = 1
            if tech:
                country['technology'].add('nationalism')
            rt.awakenings = {BOER if awake else CAPE}
            expected = tag in REPUBLICS and alive and primary == BOER and (tag != 'NAL' or not british) and tech and awake
            self.assertEqual(rt.condition(GATES['sb_afrikaner_movement_can_begin'], self.world), expected,
                             (tag, alive, primary, british, tech, awake))
        natal = self.rt.country_at('NAL', BOER, 'cu:anglo_african')
        self.assertFalse(self.rt.condition(GATES['sb_is_afrikaner_boer_polity'], natal))

    def test_both_hook_orders_and_monthly_catch_up_admit_once_then_survive_expiry(self):
        for last in ('on_acquired_technology', 'on_national_awakening_started', 'on_monthly_pulse'):
            rt = BondRuntime()
            cap, ora, outsider = rt.country_at('CAP'), rt.country_at('ORA', BOER), rt.country_at('ABY', BOER)
            if last == 'on_acquired_technology':
                rt.awakenings.add(BOER)
                rt.on_action('on_national_awakening_started', BOER)
            else:
                ora['technology'].add('nationalism')
                rt.on_action('on_acquired_technology', ora)
            self.assertNotIn(START, rt.global_vars)
            rt.awakenings.add(BOER)
            ora['technology'].add('nationalism')
            rt.on_action(last, BOER if last == 'on_national_awakening_started' else ora)
            self.assertEqual(rt.global_vars[START], 1)
            rt.awakenings.clear()
            late = [rt.country_at(tag, BOER) for tag in ('SGO', 'LJT', 'NRD')]
            saf = rt.country_at('SAF')
            rt.on_action('on_monthly_pulse', self.world)
            rt.on_action('on_acquired_technology', ora)
            self.assertFalse(outsider['journal_entries'])
            for host in (cap, ora, *late, saf):
                self.assertEqual(list(host['journal_entries']), [JE])
                self.assertEqual(len(host['movements']), 1)
                self.assertEqual(host['journal_entries'][JE]['bar'], rt.global_vars[UNITY])
                self.assertEqual(host.get('events', []), [] if host is saf else [NS + '.001'])
            cap['movements'].clear()  # Native disbandment must survive routine admissions.
            rt.on_action('on_monthly_pulse', self.world)
            self.assertFalse(cap['movements'])

    def test_new_chapters_project_current_unity_after_scripted_admission(self):
        self.assertNotIn('is_shown_when_inactive', [k for k, _, _ in JOURNAL])
        self.assertEqual([('sb_can_admit_afrikaner_national_movement', '=', 'yes')], field(JOURNAL, 'possible'))
        self.assertEqual(BAR, field(JOURNAL, 'scripted_progress_bar'))
        caller = BOND_EFFECTS['sb_admit_afrikaner_bond_chapters']
        self.rt.global_vars[UNITY] = 43
        self.rt.effect(caller, self.world)
        self.assertFalse(self.ora['journal_entries'])
        self.rt.global_vars[START] = 1
        self.rt.effect(caller, self.world)
        for country in (self.ora, self.cap):
            self.assertEqual({JE: {'bar': 43}}, country['journal_entries'])
            self.assertEqual([BOND], [movement['type'] for movement in country['movements']])
        self.assertNotIn('journal_entries', self.world)

    def test_all_cape_endings_publish_then_refresh_old_and_new_chapters_in_place(self):
        expected = {'125': 'settler', '100': 'liberal', '101': 'settler', '102': 'balanced', '104': 'timeout'}
        cape = block('common/journal_entries/1-01_sb_cape_politics.txt', 'je_sb_cape_politics')
        calls = list(descendants(cape, 'sb_cape_finish_politics'))
        self.assertEqual({field(v, 'EVENT')[-3:]: field(v, 'OUTCOME') for v in calls},
                         {event: 'flag:' + lane for event, lane in expected.items()})
        finish = BOND_EFFECTS['sb_cape_finish_politics']
        self.assertEqual(finish[0][2][0][0], 'sb_cape_publish_politics_outcome')
        self.assertLess([k for k, _, _ in finish].index('trigger_event'), len(finish) - 1)
        self.assertIn('sb_cape_balance_current', list(descendants(finish[-1][2], 'remove_variable')))
        old = self.rt.chapter(self.ora)
        old.update(suppressed=True, political_movement_support=0.27)
        other = self.rt.chapter(self.cap, LIBERALS)
        for lane, ideology in ((None, 'ideology_pluralist_movement_2'), ('settler', 'ideology_sb_afrikaner_bond_settler'),
                               ('liberal', 'ideology_pluralist_movement_3'), ('balanced', 'ideology_pluralist_movement_2'),
                               ('timeout', 'ideology_pluralist_movement_2')):
            if lane is not None:
                args = [('OUTCOME', '=', 'flag:' + lane)]
                self.rt.effect(with_parameters(BOND_EFFECTS['sb_cape_publish_politics_outcome'], args), self.cap)
                self.assertEqual(self.rt.global_vars[CAPE_RESULT], 'flag:' + lane)
            else:
                self.rt.effect(field(MOVEMENT, 'on_created'), old)
            new = self.rt.chapter(self.cap)
            self.rt.effect(field(MOVEMENT, 'on_created'), new)
            self.assertEqual([old['ideology'], new['ideology']], [ideology, ideology])
            self.assertEqual((old['suppressed'], old['political_movement_support']), (True, 0.27))
            self.assertNotIn('ideology', other)

    def test_legacy_outcomes_and_actual_franchise_activation(self):
        for receipt, lane in [('sb_cape_liberal_resolved_var', 'liberal'), ('sb_cape_compromise_victory_var', 'balanced'),
                              ('sb_cape_settler_victory_var', 'settler'), ('sb_cape_bitter_settlement', 'timeout')]:
            self.cap['vars'].clear()
            self.cap['modifiers'] = {}
            self.rt.global_vars.clear()
            self.cap['modifiers' if lane == 'timeout' else 'vars'][receipt] = 1
            self.rt.on_action('on_monthly_pulse', self.world)
            self.assertEqual(self.rt.global_vars[CAPE_RESULT], 'flag:' + lane)
        for amendment in ('amendment_sb_cape_qualified_franchise', 'amendment_sb_restricted_cape_qualified_franchise'):
            self.rt.global_vars.pop(CQF, None)
            self.cap['enacting'] = {'amendments': {'amendment_type:' + amendment}}
            self.rt.on_action('on_monthly_pulse', self.world)
            self.assertNotIn(CQF, self.rt.global_vars)
            hook = field(block('common/amendments/sb_amendments.txt', amendment), 'on_activate')
            self.rt.effect(hook, self.ora)
            self.assertNotIn(CQF, self.rt.global_vars)
            self.rt.effect(hook, self.cap)
            self.assertIn(CQF, self.rt.global_vars)
            del self.rt.global_vars[CQF]
            self.cap['citizenship'] = self.cap['enacting']
            self.rt.on_action('on_monthly_pulse', self.world)
            self.assertIn(CQF, self.rt.global_vars)
            del self.cap['citizenship']
            self.rt.on_action('on_monthly_pulse', self.world)
            self.assertIn(CQF, self.rt.global_vars)
        del self.rt.global_vars[CQF]
        self.cap['vars']['sb_cape_franchise_weakened_var'] = 1
        self.rt.on_action('on_monthly_pulse', self.world)
        self.assertIn(CQF, self.rt.global_vars)

    def test_membership_law_rankings_and_post_merger_maintenance(self):
        for culture in (BOER, CAPE, AFR, 'cu:cape_creole', 'cu:anglo_african', 'cu:griqua'):
            for supporter in ('pop', 'character'):
                self.assertEqual(self.rt.condition(field(MOVEMENT, supporter + '_support_trigger'), {'culture': culture}),
                                 culture in (BOER, CAPE, AFR))
                self.assertTrue(field(MOVEMENT, supporter + '_support_weight'))
        self.assertEqual(field(MOVEMENT, 'category'), 'movement_category_pan_national')
        ideology = block('common/ideologies/sb_ideologies.txt', 'ideology_sb_afrikaner_bond_settler')
        self.assertEqual(dict((k, v) for k, _, v in field(ideology, 'lawgroup_citizenship')), {
            'law_ethnostate': 'strongly_approve', 'law_national_supremacy': 'approve',
            'law_racial_segregation': 'neutral', 'law_cultural_exclusion': 'disapprove',
            'law_multicultural': 'strongly_disapprove', 'law_subjecthood': 'disapprove'})
        self.rt.global_vars.update({START: 1, RECEIPT: 1})
        for tag in ('ORA', 'LJT', 'NRD'):
            host = self.rt.country_at(tag, AFR)
            self.assertFalse(self.rt.condition(field(MOVEMENT, 'creation_trigger'), host))
            self.assertFalse(self.rt.condition(field(MOVEMENT, 'disband_trigger'), self.rt.chapter(host)))

    def test_shared_unity_fervour_support_liberal_resistance_and_pre_union_cap(self):
        bar = block('common/scripted_progress_bars/sb_afrikaner_unity_bar.txt', BAR)
        self.assertEqual(field(JOURNAL, 'scripted_progress_bar'), BAR)
        self.assertEqual([field(bar, k) for k in ('min_value', 'start_value', 'max_value')], ['0', '0', '100'])
        self.rt.global_vars.update({START: 1, UNITY: 74.9})
        chapter = self.rt.chapter(self.ora)
        delta = lambda: self.rt.ref('sb_afrikaner_unity_monthly_change', self.world)
        base = delta()
        self.rt.fervour[CAPE] = 50
        self.assertGreater(delta(), base)
        base = delta()
        self.rt.fervour[BOER] = 50
        self.assertGreater(delta(), base)
        base = delta()
        chapter['political_movement_support'] = 0.15
        self.assertAlmostEqual(delta() - base, 1.5)
        self.rt.on_action('on_monthly_pulse', self.world)
        self.assertEqual(self.rt.global_vars[UNITY], 75)
        self.rt.global_vars[CAPE_RESULT] = 'flag:liberal'
        chapter['political_movement_support'] = 0
        self.assertLess(delta(), 0)
        saf = self.rt.country_at('SAF')
        chapter['political_movement_support'] = 1  # A republic cannot decide a Liberal Union's merger.
        self.rt.fervour.update({CAPE: 100, BOER: 100})
        union_chapter = self.rt.chapter(saf)
        union_chapter['political_movement_support'] = 0.149
        self.assertLess(delta(), 0)
        union_chapter['political_movement_support'] = 0.15
        liberal = delta()
        self.assertGreater(liberal, 0)
        for settlement in ('moderate', 'settler'):
            saf['vars']['sb_saf_flag_settlement'] = 'flag:' + settlement
            self.assertGreater(delta(), liberal + 4)
            saf['law'] = 'law_type:law_sb_non_racialism'
            self.assertEqual(delta(), liberal)
            saf.pop('law')
        for start, result in ((99.99, 100), (0, 0)):
            self.rt.global_vars[UNITY] = start
            if start == 0:
                saf['vars']['sb_saf_flag_settlement'] = 'flag:liberal'
                union_chapter['political_movement_support'] = 0
            self.assertEqual(self.rt.ref('sb_afrikaner_unity_next', self.world), result)

    def test_only_live_saf_at_full_unity_can_merge_and_celebration_goes_to_saf_once(self):
        settle, observer, invalid = [v for k, _, v in JOURNAL if k == 'outcome']
        self.rt.global_vars[START] = 1
        journal = self.rt.scopes['journal_entry'] = {'bar': 100}
        trigger, effect = field(settle, 'trigger'), field(settle, 'effect')
        impostor = self.rt.country_at('SAF')
        impostor['id'] = 'CAP'
        self.assertFalse(self.rt.condition(trigger, self.ora))
        del self.rt.countries['SAF']
        for union, alive, points, expected in ((False, False, 100, False), (True, False, 100, False),
                                               (True, True, 99.99, False), (True, True, 100, True)):
            if union:
                saf = self.rt.country_at('SAF', CAPE)
                saf['alive'] = alive
            journal['bar'] = points
            if expected:
                natal = self.rt.country_at('NAL', BOER)
                natal['vars']['sb_natalia_british_colony_resolved_var'] = 1
                self.assertTrue(self.rt.condition(field(invalid, 'trigger'), natal))
                self.assertFalse(self.rt.condition(trigger, natal))
                self.rt.effect(effect, natal)
                self.assertNotIn(RECEIPT, self.rt.global_vars)
            self.assertEqual(self.rt.condition(trigger, self.ora), expected)
            self.rt.effect(effect, self.ora)  # Recheck even if the engine already selected the outcome.
            self.assertEqual(RECEIPT in self.rt.global_vars, expected)
        self.assertEqual(saf['events'], [NS + '.100'])
        self.assertEqual(saf['cultures'], {AFR})
        self.assertEqual(self.ora['cultures'], {AFR})
        self.assertFalse(self.rt.condition(trigger, self.cap))
        self.assertTrue(self.rt.condition(field(observer, 'trigger'), self.cap))
        self.assertFalse(self.rt.condition(field(invalid, 'trigger'), self.ora))
        self.rt.effect(effect, self.cap)
        self.assertEqual(saf['events'], [NS + '.100'])
        # The event is only an acknowledgement. Detect other routes in game scripts.
        callers = {p.relative_to(ROOT).as_posix() for area in ('events', 'common')
                   for p in (ROOT / area).rglob('*.txt')
                   if 'sb_apply_afrikaner_merger = yes' in p.read_text(encoding='utf-8-sig')}
        self.assertEqual(callers, {'common/journal_entries/1-15_sb_afrikaner_national_movement.txt'})

    def test_liberal_union_rechecks_its_own_bond_support_at_full_unity(self):
        saf = self.rt.country_at('SAF', CAPE)
        saf['vars']['sb_saf_flag_settlement'] = 'flag:liberal'
        self.rt.global_vars[START] = 1
        self.rt.scopes['journal_entry'] = {'bar': 100}
        outcome = field(JOURNAL, 'outcome')
        trigger, effect = field(outcome, 'trigger'), field(outcome, 'effect')
        effect_limit = field(field(field(effect, 'hidden_effect'), 'if'), 'limit')
        self.rt.chapter(self.ora)['political_movement_support'] = 0.80
        self.rt.chapter(saf, LIBERALS)['political_movement_support'] = 0.90
        bond = self.rt.chapter(saf)

        bond['political_movement_support'] = 0.15
        self.assertTrue(self.rt.condition(trigger, self.ora))
        bond['political_movement_support'] = 0.149
        self.assertFalse(self.rt.condition(trigger, self.ora))
        self.assertFalse(self.rt.condition(effect_limit, self.ora))
        self.rt.effect(effect, self.ora)
        self.assertNotIn(RECEIPT, self.rt.global_vars)
        self.assertNotIn(NS + '.100', saf.get('events', []))
        self.rt.effect(SCRIPTS['sb_apply_afrikaner_merger'], saf)
        self.assertNotIn(RECEIPT, self.rt.global_vars)

        bond['political_movement_support'] = 0.15
        self.assertTrue(self.rt.condition(trigger, self.ora))
        self.rt.effect(effect, self.ora)
        self.assertIn(RECEIPT, self.rt.global_vars)
        self.assertEqual(saf['events'], [NS + '.100'])

    def test_pool_host_filters_dates_war_receipt_and_stale_popups(self):
        self.rt.global_vars[START] = 1
        saf = self.rt.country_at('SAF')
        outsider = self.rt.country_at('ABY', BOER)
        self.cap['pops'] = [{'culture': 'cu:cape_creole'}]
        self.rt.chapter(self.cap)
        self.rt.global_vars[CAPE_RESULT] = 'flag:balanced'
        def eligible(host):
            return {key[-3:] for key, event in EVENTS.items() if self.rt.condition(field(event, 'trigger'), host)}
        self.assertEqual(eligible(self.cap), {'001', '010', '011', '012', '013', '014'})
        self.assertEqual(eligible(self.ora), {'001', '011'})
        self.assertEqual(eligible(saf), {'013'})
        self.assertFalse(eligible(outsider))
        self.cap['pops'] = []
        del self.rt.global_vars[CAPE_RESULT]
        self.cap['movements'] = []
        self.assertEqual(eligible(self.cap), {'001', '011', '013'})
        self.cap['vars']['sb_cape_franchise_weakened_var'] = 1
        self.assertIn('014', eligible(self.cap))
        for lane in ('liberal', 'timeout', 'settler'):
            self.cap['vars'].clear()
            self.rt.global_vars[CAPE_RESULT] = 'flag:' + lane
            self.assertEqual('014' in eligible(self.cap), lane == 'settler')
        for year, expected in ((1895, False), (1896, True)):
            self.rt.date = (year, 1, 1)
            self.assertEqual('015' in eligible(saf), expected)
        self.rt.date = (1880, 1, 1)
        britain = self.rt.country_at('GBR')
        for actor, target, relevant in [(britain, outsider, False), (self.ora, self.cap, False),
                                        (britain, self.ora, True), (self.ora, britain, True)]:
            self.rt.global_vars.pop('sb_afrikaner_anglo_boer_peace', None)
            self.rt.scopes.update(actor=actor, target=target)
            self.rt.on_action('on_war_end', self.world)
            self.assertEqual('015' in eligible(self.cap), relevant)
        self.assertNotIn('016', eligible(self.cap))
        self.rt.effect(field(EVENTS[NS + '.015'], 'immediate'), self.cap)
        self.assertIn('016', eligible(self.cap))
        self.assertIn('016', eligible(saf))
        self.rt.global_vars[RECEIPT] = 1
        self.assertEqual(eligible(saf), {'100'})
        for key, event in EVENTS.items():
            if not key.endswith('.100'):
                self.assertTrue(self.rt.condition(field(event, 'cancellation_trigger'), self.cap))

    def test_weighted_dispatch_once_only_fields_default_choices_and_art(self):
        pool = field(field(JOURNAL, 'on_monthly_pulse'), 'random_events')
        ids = {NS + '.%03d' % number for number in range(10, 17)}
        self.assertEqual({v for k, _, v in pool if k.isdecimal() and int(k) > 0}, ids)
        self.assertTrue(0 < int(field(pool, 'chance_to_happen')) < 100)
        self.assertEqual(set(EVENTS), ids | {NS + '.001', NS + '.100'})
        game = find_game_root(None)
        for key, event in EVENTS.items():
            options = [v for k, _, v in event if k == 'option']
            self.assertEqual([field(o, 'name') for o in options], [key + '.a'] + ([key + '.b'] if key in ids else []))
            self.assertEqual(sum(('default_option', '=', 'yes') in o for o in options), 1)
            for field_name, suffix in [('title', 't'), ('desc', 'd'), ('flavor', 'f')]:
                self.assertEqual(field(event, field_name), key + '.' + suffix)
            once = 'fire_only_once' if key[-3:] in ('001', '013') else 'fire_only_once_globally'
            self.assertEqual([k for k, _, v in event if k.startswith('fire_only_once') and v == 'yes'], [once])
            if game:
                self.assertTrue((game / field(event, 'icon').strip('"')).is_file())
                picture = field(field(event, 'event_image'), 'video').strip('"') + '.bk2'
                self.assertTrue(next(game.rglob(picture), None), picture)

    def test_koplesboeke_choice_targets_caps_literacy_and_modifies_only_local_liberals(self):
        self.cap['pops'] = [dict(culture=culture, literacy_rate=level) for culture, level in
                            [('cu:cape_creole', 0.3), (CAPE, 0.99), (BOER, 0.4), ('cu:anglo_african', 0.6)]]
        liberals, bond = self.rt.chapter(self.cap, LIBERALS), self.rt.chapter(self.cap)
        abroad = self.rt.chapter(self.ora, LIBERALS)
        self.rt.effect(field(EVENTS[NS + '.010'], 'option'), self.cap)
        self.assertEqual([p['literacy_rate'] for p in self.cap['pops']], [0.32, 1, 0.4, 0.6])
        self.assertEqual(self.cap['modifiers']['sb_bond_civic_associations'], 1)
        self.assertIn('sb_bond_franchise_campaign', liberals['modifiers'])
        self.assertNotIn('modifiers', bond)
        self.assertNotIn('modifiers', abroad)
        self.assertEqual(self.rt.fervour[CAPE], 5)

    def test_choices_reach_their_intended_cultures_movements_and_diplomatic_recipients(self):
        britain = self.rt.country_at('GBR')
        britain['groups']['ig:ig_intelligentsia'] = {}
        self.cap['groups']['ig:ig_devout'] = {}
        bond, liberals = self.rt.chapter(self.cap), self.rt.chapter(self.cap, LIBERALS)
        cases = {
            # (country or IG modifier, Bond modifier, Cape Liberal modifier, political effect)
            ('010', 'b'): (None, 'language_campaign', None, ('add_radicals', 'cu:cape_creole', None, None, .05)),
            ('011', 'a'): (None, 'language_campaign', None, ('add_radicals', 'cu:anglo_african', 'ig:ig_intelligentsia', None, .05)),
            ('011', 'b'): ('classical_dutch', None, None, None),
            ('012', 'a'): (None, 'parliamentary_line', None, ('change_relations', None, None, 'c:GBR', 5)),
            ('012', 'b'): (None, 'protest_meetings', None, ('change_relations', None, None, 'c:GBR', -5)),
            ('013', 'a'): ('bilingual_courts', None, None, ('add_radicals', BOER, None, None, -.05)),
            ('013', 'b'): (None, 'protest_meetings', None, ('add_radicals', CAPE, None, None, .05)),
            ('014', 'a'): ('civic_associations', 'protest_meetings', 'franchise_campaign', ('add_loyalists', 'cu:cape_creole', None, None, .05)),
            ('014', 'b'): ('civic_associations', 'language_campaign', 'restricted_rolls', ('add_loyalists', CAPE, None, None, .05)),
            ('015', 'a'): (None, 'protest_meetings', None, ('add_loyalists', 'cu:cape_creole', None, None, .05)),
            ('015', 'b'): (None, None, 'franchise_campaign', ('add_radicals', 'cu:cape_creole', None, None, .05)),
            ('016', 'a'): (None, None, None, ('add_radicals', 'cu:cape_creole', None, None, -.05)),
            ('016', 'b'): (None, 'language_campaign', None, ('add_radicals', 'cu:cape_creole', None, None, .05)),
        }
        for (number, option), (country_mod, bond_mod, liberal_mod, political_effect) in cases.items():
            with self.subTest(event=number, option=option):
                for scope in (self.cap, bond, liberals):
                    scope['modifiers'] = {}
                self.cap['political_effects'] = []
                event = EVENTS[NS + '.' + number]
                choice = next(o for k, _, o in event if k == 'option' and field(o, 'name').endswith('.' + option))
                self.rt.effect(choice, self.cap)
                for scope, modifier in ((self.cap, country_mod), (bond, bond_mod), (liberals, liberal_mod)):
                    self.assertEqual(set(scope['modifiers']), {'sb_bond_' + modifier} if modifier else set())
                if political_effect:
                    self.assertIn(political_effect, self.cap['political_effects'])
                if number == '014':
                    self.assertEqual(self.cap['modifiers']['sb_bond_civic_associations'], 1 if option == 'a' else -1)
                if (number, option) == ('011', 'a'):
                    self.assertEqual(self.rt.fervour, {BOER: 35, CAPE: 20})
                    self.rt.effect(choice, self.ora)
                    self.assertNotIn('political_effects', self.ora)
        self.assertIn('sb_bond_public_approval', self.cap['groups']['ig:ig_devout']['modifiers'])
        self.assertIn('sb_bond_public_approval', britain['groups']['ig:ig_intelligentsia']['modifiers'])
        mods = definitions('common/static_modifiers/sb_afrikaner_bond_modifiers.txt')
        self.assertEqual(len(mods), 9)
        for body in mods.values():
            self.assertTrue(any(k != 'icon' and float(v) != 0 for k, _, v in body))
