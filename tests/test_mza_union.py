"""Execute the southern movement, the native formation's gates and its aftermath offline."""
import re
import unittest
from itertools import product

from tests.je_outcomes import outcome_nodes
from tests.test_1_15_journal_entries import script_blocks
from tests.test_nguni_formation import NguniRuntime
from tests.test_sotho_tswana_formation import SUPREMACY
from tests.test_zulu_court_politics import definitions, with_parameters
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import GAME, ROOT


JOURNAL = 'je_sb_mza_union'
FIREARMS = 'je_sb_adopt_firearms'
JE = block('common/journal_entries/sb_mza_union.txt', JOURNAL)
DECISIONS = definitions('common/decisions/sb_mza_union.txt')
TRIGGERS = definitions('common/scripted_triggers/sb_mza_union.txt')
EFFECTS = definitions('common/scripted_effects/sb_mza_union.txt')
FORM = block('common/country_formation/sb_mza_union.txt', 'MZA')
FORMED = block('common/on_actions/sb_cap_subject_cleanup_on_actions.txt', 'sb_on_mza_country_formed')
EVENT = block('events/sb_formation_events.txt', 'sb_formation.040')
ROSTER = {'cu:' + k for k, _, _ in field(block('common/country_definitions/sb_unions.txt', 'MZA'), 'cultures')}
COMPLETE = field(outcome_nodes(JE, 'complete'), 'trigger')
REWARD = field(outcome_nodes(JE, 'complete'), 'effect')
COMPLETED = 'sb_mza_movement_completed_var'
RECORD = 'sb_union_founder_primaries'
REGIONS = ('NATAL', 'ZULULAND', 'LOURENCO_MARQUES', 'VRYSTAAT', 'DRAKENSBERG',
           'TRANSVAAL', 'NORTHERN_TRANSVAAL', 'EAST_TRANSVAAL', 'ZAMBEZI')
OUTER = ('EASTERN_CAPE', 'BOTSWANA', 'BECHUANALAND', 'ZAMBEZIA')
FOUNDERS = ('NGN', 'STA')
FAMILIES = {'cu:nguni': {'cu:zulu', 'cu:swazi', 'cu:ndebele', 'cu:shangaan',
                         'cu:shangaan_tsonga', 'cu:ngoni', 'cu:xhosa'},
            'cu:sotho_tswana': {'cu:sotho', 'cu:tswana', 'cu:pedi'}}
CULTURES = set(FAMILIES).union(*FAMILIES.values(), {'cu:tsonga', 'cu:shona', 'cu:venda'})
FERVOUR = ({'cu:zulu', 'cu:shangaan', 'cu:ndebele', 'cu:xhosa', 'cu:nguni', 'cu:ngoni'},
           {'cu:sotho', 'cu:tswana', 'cu:pedi', 'cu:sotho_tswana'})
TARGETS = 'PDI TSW TSO VND MNC MTP MSH NGI XHO MTB MSK'.split()


class UnionRuntime(NguniRuntime):
    """Reuse the earlier formation's actual border, diplomacy and pact fixture."""

    def __init__(self, founder='NGN', primary=None):
        super().__init__(founder)
        self.triggers.update(TRIGGERS)
        self.triggers.update(definitions('common/scripted_triggers/sb_swazi_triggers.txt'))
        self.fervor = {'cu:sotho': 25, 'cu:zulu': 25}
        self.founder['technologies'].add('pan-nationalism')
        self.tips = []
        primary = primary or {'cu:nguni' if founder == 'NGN' else 'cu:sotho_tswana'}
        self.founder.update(primary_cultures=set(primary), journal_entries={JOURNAL}, modifiers={}, states=[],
                            vars={COMPLETED: 1}, lists={RECORD: list(primary)}, history=[])
        for name in REGIONS + OUTER + ('ZAMBIA',):
            region = self.refs['s:STATE_' + name] = dict(states=[], is_homeland=set(), claims=[])
            if name != 'ZAMBIA':
                self.split(name, self.founder)

    def split(self, name, owner):
        region = self.refs['s:STATE_' + name]
        state = dict(owner=owner, state_region=region, land=None, pops=[])
        region['states'].append(state)
        owner['states'].append(state)
        return state

    def countries(self):
        return [v for k, v in self.refs.items() if k.startswith('c:') and v.get('alive')]

    def ref(self, key, scope, prev=None):
        if key == 'country_definition':
            return 'cd:' + scope['id']
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key == 'any_primary_culture':
                passed = any(self.condition(value, c, scope) for c in scope.get('primary_cultures', ()))
            elif key == 'has_discrimination_trait':
                passed = value == 'tradition_southern_bantu' and scope in CULTURES
            elif key == 'any_decentralized_country':
                passed = any(self.condition(value, c, scope) for c in self.countries()
                             if c.get('is_country_type') == 'decentralized')
            elif key == 'any_in_list':
                body = [n for n in value if n[0] != 'variable']
                passed = any(self.condition(body, c, scope) for c in scope['lists'].get(field(value, 'variable'), ()))
            elif key == 'has_variable_list':
                passed = value in scope['lists']
            elif key == 'is_target_in_variable_list':
                passed = self.ref(field(value, 'target'), scope, prev) in scope['lists'].get(field(value, 'name'), ())
            elif key == 'is_primary_culture_of':
                passed = scope in self.ref(value, scope)['primary_cultures']
            elif key == 'has_claim_by':
                passed = self.ref(value, scope, prev)['id'] in scope['state_region']['claims']
            elif key == 'is_subject_of':
                passed = scope in list(self.subjects(self.ref(value, scope)))
            elif key == 'root':
                passed = self.condition(value, self.scopes['root'], scope)
            elif key == 'culture' and isinstance(value, list):
                passed = self.condition(value, scope['culture'], scope)
            elif key == 'trigger_if':
                matched = self.condition(field(value, 'limit'), scope, prev)
                passed = not matched or self.condition([n for n in value if n[0] != 'limit'], scope, prev)
            elif key == 'trigger_else':
                passed = matched or self.condition(value, scope, prev)
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key in EFFECTS:
                body = EFFECTS[key]
                self.effect(with_parameters(body, value) if isinstance(value, list) else body, scope, prev)
            elif key == 'show_as_tooltip':
                continue
            elif key == 'custom_tooltip':
                self.tips.append((scope['id'], value))
            elif key in ('every_country', 'every_direct_subject', 'every_primary_culture', 'every_decentralized_country',
                         'every_scope_state', 'every_scope_pop'):
                if key == 'every_country':
                    candidates = self.countries()
                elif key == 'every_direct_subject':
                    candidates = [c for c in self.countries() if c.get('overlord') is scope]
                elif key == 'every_decentralized_country':
                    candidates = [c for c in self.countries() if c.get('is_country_type') == 'decentralized']
                elif key == 'every_primary_culture':
                    candidates = list(scope['primary_cultures'])
                elif key == 'every_scope_pop':
                    candidates = [p for state in scope['states'] for p in state['pops']]
                else:
                    candidates = list(scope['states'])
                limit = next((v for k, _, v in value if k == 'limit'), [])
                for target in candidates:
                    if self.condition(limit, target, scope):
                        self.effect([n for n in value if n[0] != 'limit'], target, scope)
            elif key == 'every_scope_homeland_state':
                for region in [r for k, r in self.refs.items() if k.startswith('s:STATE_') and scope in r['is_homeland']]:
                    for state in region['states']:
                        if self.condition(field(value, 'limit'), state, scope):
                            self.effect([n for n in value if n[0] != 'limit'], state, scope)
            elif key == 'every_in_list':
                body = [n for n in value if n[0] not in ('variable', 'limit')]
                for target in list(scope['lists'][field(value, 'variable')]):
                    if self.condition(field(value, 'limit'), target, scope):
                        self.effect(body, target, scope)
            elif key == 'clear_variable_list':
                del scope['lists'][value]
            elif key == 'add_to_variable_list':
                scope['lists'].setdefault(field(value, 'name'), []).append(self.ref(field(value, 'target'), scope, prev))
            elif key.startswith('s:'):
                self.effect(value, self.refs[key], scope)
            elif key == 'add_claim':
                scope['claims'].append(self.ref(value, scope, prev)['id'])
            elif key == 'sb_sync_swz_east_transvaal_claim_state':
                self.calls.append(key)
            elif key == 'trigger_event':
                self.calls.append(field(value, 'id'))
            elif key == 'annex':
                target = self.ref(value, scope, prev)
                target['alive'] = False
                for state in target['states']:
                    state['owner'] = scope
                    scope['states'].append(state)
            elif key == 'state_region':
                self.effect(value, scope[key], scope)
            elif key == 'change_pop_culture':
                scope['change'] = field(value, 'target'), float(field(value, 'value'))
            elif key == 'remove_homeland':
                scope['is_homeland'].remove(value)
            elif key == 'add_primary_culture':
                scope['primary_cultures'].add(value)
            elif key == 'remove_primary_culture':
                scope['primary_cultures'].remove(self.ref(value, scope, prev))
            elif key == 'add_modifier':
                scope['modifiers'][field(value, 'name')] = next(v for k, _, v in value if k in ('years', 'days'))
            elif key == 'remove_modifier':
                del scope['modifiers'][value]
            else:
                super().effect([node], scope, prev)

    def ready(self):
        return self.condition(field(FORM, 'potential'), self.founder) and self.condition(
            field(FORM, 'possible'), self.founder)

    def movement(self):
        return self.condition(COMPLETE, self.founder)

    def preview(self):
        self.tips = []
        self.effect(field(REWARD, 'show_as_tooltip'), self.founder)
        return self.tips

    def form(self):
        """Native formation: new tag, the definition's roster, then the on-action."""
        root = self.founder
        assert self.ready()
        root['history'].append(root['id'])
        self.refs['c:' + root['id']] = dict(id=root['id'], alive=False)
        root['id'] = 'MZA'
        self.refs['c:MZA'] = root
        root['primary_cultures'] = root['primary_cultures'] | ROSTER
        self.formed()

    def formed(self):
        registered = field(definitions('common/on_actions/sb_cap_subject_cleanup_on_actions.txt')['on_country_formed'], 'on_actions')
        assert {'sb_on_mza_country_formed', 'sb_on_aza_country_formed'} <= {k for k, _, _ in registered}
        if self.condition(field(FORMED, 'trigger'), self.founder):
            self.effect(field(FORMED, 'effect'), self.founder)

    def offer(self, tag):
        decision = DECISIONS['sb_mza_uplift_' + tag.lower()]
        if not self.condition(field(decision, 'is_shown'), self.founder):
            return 'hidden'
        if not self.condition(field(decision, 'possible'), self.founder):
            return 'blocked'
        self.effect(field(decision, 'when_taken'), self.founder)
        return 'taken'


class RegionalUnion(unittest.TestCase):
    def test_every_southern_bantu_nation_sees_the_movement(self):
        shown, possible = field(JE, 'is_shown_when_inactive'), field(JE, 'possible')
        for founder, primary in (('NGN', 'nguni'), ('ZUL', 'zulu'), ('BST', 'sotho'), ('VND', 'venda'), ('NEW', 'shona')):
            rt = UnionRuntime(founder, {'cu:' + primary})
            root = rt.founder
            root['vars'].clear()
            self.assertTrue(rt.condition(shown, root) and rt.condition(possible, root), founder)
            self.assertTrue(rt.condition(field(FORM, 'potential'), root))
            root['technologies'].remove('pan-nationalism')
            self.assertTrue(rt.condition(shown, root))
            self.assertFalse(rt.condition(possible, root))
            root['technologies'].add('pan-nationalism')
            root['overlord'] = rt.country_for('GBR', alive=True)
            self.assertFalse(rt.condition(possible, root) or rt.movement() or rt.ready())
            del root['overlord']
            root['vars'][COMPLETED] = 1
            self.assertFalse(rt.condition(shown, root) or rt.condition(possible, root))
            self.assertFalse(rt.condition(field(outcome_nodes(JE, 'invalid'), 'trigger'), root))
            root['vars'].clear()
            for change in (dict(is_country_type='decentralized'), dict(primary_cultures={'cu:english'}), dict(id='AZA')):
                before = {k: root[k] for k in change}
                root.update(change)
                self.assertFalse(rt.condition(shown, root) or rt.condition(field(FORM, 'potential'), root), change)
                root.update(before)
            rt.country_for('MZA', alive=True)
            self.assertFalse(rt.condition(shown, root))

    def test_movement_finishes_before_formation_and_unlocks_it(self):
        rt = UnionRuntime('VND', {'cu:venda'})
        root = rt.founder
        root.update(vars={}, lists={})
        self.assertFalse(rt.ready())
        self.assertTrue(rt.movement())
        rt.effect(REWARD, root)
        self.assertEqual({COMPLETED: None}, dict.fromkeys(root['vars']))
        self.assertEqual({RECORD: ['cu:venda']}, root['lists'])
        root['journal_entries'].clear()
        self.assertTrue(rt.ready())
        self.assertEqual('VND', root['id'])
        root['primary_cultures'] = {'cu:venda', 'cu:shona'}
        self.assertFalse(rt.ready())
        # The game's own monthly callback refreshes the record.
        founders = definitions('common/on_actions/sb_union_founders.txt')
        for name, _, _ in field(founders['on_monthly_pulse_country'], 'on_actions'):
            self.assertTrue(rt.condition(field(founders[name], 'trigger'), root))
            rt.effect(field(founders[name], 'effect'), root)
        self.assertCountEqual(['cu:venda', 'cu:shona'], root['lists'][RECORD])
        self.assertTrue(rt.ready())

    def test_requirements_hold_for_the_movement_and_again_for_formation(self):
        gates = lambda rt: (rt.movement(), rt.ready())
        rt = UnionRuntime()
        self.assertEqual((True, True), gates(rt))
        distant = rt.country_for('MNC', alive=True, primary_cultures={'cu:shona'}, is_country_type='decentralized')
        self.assertEqual((False, False), gates(rt))
        self.assertIn(('MNC', 'sb_mza_border_needed_tt'), rt.preview())
        distant['states'].append(dict(owner=distant, land=rt.founder, vars={}))
        self.assertIn(('MNC', 'sb_mza_uplift_needed_tt'), rt.preview())
        distant.update(is_country_type='unrecognized')
        self.assertEqual((False, False), gates(rt))
        self.assertIn(('MNC', 'sb_mza_subjection_needed_tt'), rt.preview())
        foreign = rt.country_for('FRA', alive=True, primary_cultures={'cu:english'})
        distant['overlord'] = foreign
        self.assertEqual((False, False), gates(rt))
        foreign.update(overlord=rt.founder, is_subject_type='subject_type_puppet')
        for kind, desire in product(('vassal', 'tributary', 'protectorate', 'dominion'), (0, 25, 26, 90)):
            distant.update(is_subject_type='subject_type_' + kind, liberty_desire=desire)
            self.assertEqual((True, desire <= 25), gates(rt), (kind, desire))
        self.assertEqual([], [t for t in rt.preview() if t[0] != 'NGN'])
        rt.founder['laws'].remove(SUPREMACY)
        self.assertEqual((False, False), gates(rt))

    def test_fervour_counts_exactly_the_listed_cultures_in_each_family(self):
        for listed, other in (FERVOUR, FERVOUR[::-1]):
            rt = UnionRuntime()
            for culture in ROSTER | CULTURES:
                rt.fervor = {next(iter(other)): 25, culture: 25}
                self.assertEqual((culture in listed,) * 2, (rt.movement(), rt.ready()), culture)
                rt.fervor[culture] = 24.99
                self.assertFalse(rt.movement())

    def test_footholds_come_from_us_or_a_southern_bantu_subject(self):
        for name in REGIONS + OUTER:
            rt = UnionRuntime()
            needed = name != 'ZAMBEZI'
            state, = rt.refs['s:STATE_' + name]['states']
            holder = rt.country_for('SWZ', alive=True, primary_cultures={'cu:swazi'}, liberty_desire=0,
                                    overlord=rt.country_for('MID', alive=True, overlord=rt.founder))
            state['owner'] = holder
            self.assertEqual((True, True), (rt.movement(), rt.ready()), name)
            holder['primary_cultures'] = {'cu:english'}
            self.assertEqual((not needed, name not in REGIONS and not needed), (rt.movement(), rt.ready()), name)

    def test_a_tributary_can_hold_every_core_region(self):
        rt = UnionRuntime()
        tributary = rt.country_for('TSO', alive=True, overlord=rt.founder, is_subject_type='subject_type_tributary',
                                   primary_cultures={'cu:tsonga'}, liberty_desire=25)
        for name in REGIONS:
            for state in rt.refs['s:STATE_' + name]['states']: state['owner'] = tributary
        self.assertEqual((True, True), (rt.movement(), rt.ready()))
        tributary['liberty_desire'] = 26
        self.assertFalse(rt.ready())

    def test_national_supremacy_is_required_by_the_movement_and_the_formation(self):
        rt = UnionRuntime()
        self.assertEqual((True, True), (rt.movement(), rt.ready()))
        rt.founder['laws'] = {'law_type:law_racial_segregation'}
        self.assertEqual((False, False), (rt.movement(), rt.ready()))

    def test_formation_needs_every_part_of_the_nine_core_regions(self):
        for name in REGIONS:
            rt = UnionRuntime()
            part = rt.split(name, rt.country_for('POR', alive=True, primary_cultures={'cu:portuguese'}))
            self.assertEqual((True, False), (rt.movement(), rt.ready()), name)
            part['owner'] = rt.founder
            self.assertTrue(rt.ready())

    def test_peace_open_stories_and_unanswered_foundings_delay_formation(self):
        for founder in FOUNDERS:
            rt = UnionRuntime(founder)
            root = rt.founder
            for key in ('is_at_war', 'is_active_in_diplomatic_play'):
                root[key] = True
                self.assertFalse(rt.ready())
                root[key] = False
            root['journal_entries'].add('je_sb_consolidating_gaza')
            self.assertFalse(rt.ready())
            root['journal_entries'].remove('je_sb_consolidating_gaza')
            root['vars']['sb_' + founder.lower() + '_birth_of_new_nation_fired_var'] = 1
            self.assertTrue(rt.ready())
            root['primary_cultures'] = {'cu:zulu'} if founder == 'NGN' else {'cu:sotho'}
            root['lists'][RECORD] = list(root['primary_cultures'])
            self.assertFalse(rt.ready())

    def test_native_formation_lists_the_whole_tradition_and_never_blocks_itself(self):
        self.assertEqual(17, len(ROSTER))
        self.assertCountEqual(['STATE_' + n for n in REGIONS], [k for k, _, _ in field(FORM, 'states')])
        # The game rounds this share of the nine regions, and doesn't count tributaries' land.
        self.assertEqual(0, round(len(REGIONS) * float(field(FORM, 'required_states_fraction'))))
        self.assertEqual('yes', field(field(FORM, 'ai_will_do'), 'always'))
        self.assertNotIn('sb_mza_form', DECISIONS)
        if GAME:
            cultures = dict(script_blocks(GAME, 'cultures')) | dict(script_blocks(ROOT, 'cultures'))
            self.assertEqual({'cu:' + k for k, body in cultures.items()
                              if any(n[0] == 'traditions' and 'tradition_southern_bantu' in str(n[2]) for n in body)},
                             ROSTER)

    def test_the_journal_joins_the_plain_potential_list(self):
        self.assertEqual('je_group_foreign_affairs', field(JE, 'group'))

    def test_gathering_stays_open_after_the_movement_and_closes_with_the_union(self):
        for entries, done, offered in ((set(), {}, False), ({JOURNAL}, {}, True), (set(), {COMPLETED: 1}, True)):
            rt = UnionRuntime()
            rt.founder.update(journal_entries=entries, vars=done)
            rt.neighbour('VND', primary_cultures={'cu:venda'})
            self.assertEqual('taken' if offered else 'hidden', rt.offer('VND'))
        rt = UnionRuntime()
        rt.form()
        rt.neighbour('VND', primary_cultures={'cu:venda'})
        self.assertEqual('hidden', rt.offer('VND'))

    def test_offers_recheck_frontier_and_diplomacy_and_keep_subject_gate(self):
        for founder, tag in product(FOUNDERS, TARGETS):
            with self.subTest(founder=founder, target=tag):
                rt = UnionRuntime(founder)
                foreign = rt.country_for('FRA', alive=True)
                target = rt.neighbour(tag, other=foreign, primary_cultures={'cu:shona'})
                self.assertEqual('hidden', rt.offer(tag))
                foreign['overlord'] = rt.country_for('MID', alive=True, overlord=rt.founder)
                target.update(is_at_war=True)
                self.assertFalse(rt.ready())
                self.assertEqual('blocked', rt.offer(tag))
                target.update(is_at_war=False, is_active_in_diplomatic_play=True)
                self.assertEqual('blocked', rt.offer(tag))
                target.update(is_active_in_diplomatic_play=False)
                self.assertEqual('taken', rt.offer(tag))
                self.assertEqual('hidden', rt.offer(tag))
                self.assertEqual('subject_type_tributary', target['is_subject_type'])
                self.assertFalse(rt.ready())
                target.update(is_subject_type='subject_type_vassal', liberty_desire=25)
                self.assertTrue(rt.ready())

    def test_trek_delivery_victory_and_absent_oranje(self):
        for founder in FOUNDERS:
            rt = UnionRuntime(founder)
            mtb = rt.neighbour('MTB', primary_cultures={'cu:ndebele'})
            ora = rt.country_for('ORA', alive=True)
            self.assertEqual('blocked', rt.offer('MTB'))
            mtb['vars']['sb_ndebele_opening_play_fired'] = 1
            for marker in ('opening_play_scope', 'outcome_delivery_queued_var',
                           'outcome_delivery_pending_var', 'outcome_popup_receipt_var'):
                ora['vars'] = {'sb_great_trek_' + marker: 1}
                self.assertEqual('blocked', rt.offer('MTB'))
            ora['vars'].clear()
            self.assertEqual('taken', rt.offer('MTB'))  # No Zambezi holding.
            rt = UnionRuntime(founder)
            mtb = rt.neighbour('MTB', primary_cultures={'cu:ndebele'}, reject_pact=True)
            held = 'sb_great_trek_opening_event_reserved_var'
            mtb['vars'][held] = 1
            self.assertEqual('taken', rt.offer('MTB'))
            self.assertEqual({held: 1}, mtb['vars'])
            mtb.update(reject_pact=False)
            self.assertEqual('taken', rt.offer('MTB'))
            self.assertNotIn(held, mtb['vars'])
            self.assertIn('sb_ndebele_opening_play_fired', mtb['vars'])

    def test_existing_offers_suppress_duplicates_but_not_the_contested_trek_fallback(self):
        for owner, marker, earlier in (
                ('NGN', 'sb_nguni_nation_completed_var', ('XHO', 'MSK', 'NGI')),
                ('STA', 'sb_sotho_tswana_nation_completed_var', ('PDI', 'TSW'))):
            rt = UnionRuntime(owner)
            rt.founder['vars'][marker] = 1
            for tag in earlier:
                rt.neighbour(tag, primary_cultures={'cu:shona'})
                self.assertEqual('hidden', rt.offer(tag))
            mtb = rt.neighbour('MTB', primary_cultures={'cu:ndebele'})
            mtb['vars']['sb_ndebele_opening_play_fired'] = 1
            split = rt.split('ZAMBEZI', mtb)
            if owner == 'NGN':
                self.assertEqual('hidden', rt.offer('MTB'))
            split['owner'] = rt.founder
            self.assertEqual('taken', rt.offer('MTB'))

    def test_frontier_extends_and_unlisted_countries_cannot_bypass_local_events(self):
        rt = UnionRuntime()
        manica = rt.neighbour('MNC', primary_cultures={'cu:shona'})
        rt.neighbour('MTP', other=manica, primary_cultures={'cu:shona'})
        self.assertEqual('hidden', rt.offer('MTP'))
        self.assertEqual('taken', rt.offer('MNC'))
        self.assertEqual('taken', rt.offer('MTP'))
        rt.country_for('CAP', alive=True, primary_cultures={'cu:english'})['vars'].update(
            sb_xhosa_frontier_war_8_scheduled_var=1, sb_bechuanaland_total_launch_lease_var=1)
        for tag in ('XHO', 'TSW'):
            rt.neighbour(tag, primary_cultures={'cu:shona'})
            self.assertEqual('blocked', rt.offer(tag))
        self.assertEqual('hidden', rt.offer('OTHERS'))
        extra = rt.neighbour('NEW', primary_cultures={'cu:english', 'cu:shona'}, is_at_war=True)
        self.assertEqual('blocked', rt.offer('OTHERS'))
        extra['is_at_war'] = False
        self.assertEqual('taken', rt.offer('OTHERS'))
        self.assertEqual(['MNC', 'MTP', 'NEW'], [t for _, t, _ in rt.pacts])

    def test_union_annexes_every_depth_and_merges_by_the_founders_own_path(self):
        nguni, sotho = 'cu:nguni', 'cu:sotho_tswana'
        for founder, primary, history, rates, kept in (
                ('NGN', {nguni}, ['ZUL'], (None, .01), set()),
                ('STA', {sotho}, ['BST'], (.01, None), set()),
                ('ZUL', {'cu:zulu'}, [], (.05, .01), set()),
                ('SWZ', {'cu:swazi'}, [], (.05, .01), set()),
                ('BST', {'cu:sotho'}, [], (.01, .05), set()),
                ('VND', {'cu:venda'}, [], (.01, .01), {'cu:venda'}),
                ('ZIM', {'cu:shona', nguni}, [], (.05, .01), {'cu:shona'})):
            with self.subTest(founder=founder):
                rt = UnionRuntime(founder, primary)
                root = rt.founder
                root['history'] = history
                root['vars']['sb_bst_cap_disarmament_pending_var'] = 1
                root['modifiers'] = {'sb_ngn_birth_of_new_nation': 3, 'sb_sta_birth_of_new_nation': 7,
                                     'sb_gaza_assimilation_drive': 2}
                foreign = rt.country_for('FRA', alive=True, overlord=root, is_subject_type='subject_type_puppet',
                                         primary_cultures={'cu:english'}, liberty_desire=10)
                direct = rt.country_for('TSO', alive=True, overlord=root, is_subject_type='subject_type_tributary',
                                        primary_cultures={'cu:tsonga'}, liberty_desire=25)
                nested = rt.country_for('MNC', alive=True, overlord=foreign, is_subject_type='subject_type_vassal',
                                        primary_cultures={'cu:shona'}, liberty_desire=0)
                joining = rt.split('TRANSVAAL', direct)
                rt.split('ZAMBEZI', nested)
                joining['pops'] = [{'culture': c} for c in CULTURES]
                joining['state_region']['is_homeland'] = CULTURES.copy()
                shared = rt.split('EASTERN_CAPE', foreign)['state_region']
                shared['is_homeland'] = CULTURES.copy()
                rt.form()
                self.assertEqual((False, False, True), (direct['alive'], nested['alive'], foreign['alive']))
                self.assertEqual({nguni, sotho} | kept, root['primary_cultures'])
                self.assertEqual({nguni, sotho} | kept, root['renamed'])
                self.assertEqual(CULTURES, shared['is_homeland'])
                self.assertEqual({nguni, sotho, 'cu:shona', 'cu:tsonga', 'cu:venda'},
                                 joining['state_region']['is_homeland'])
                for pop in joining['pops']:
                    rate = dict(zip((nguni, sotho), rates))
                    expected = next(((to, rate[to]) for to, family in FAMILIES.items()
                                     if pop['culture'] in family and rate[to]), None)
                    self.assertEqual(expected, pop.get('change'), pop)
                self.assertEqual({'sb_mza_birth_of_new_nation': '10', 'sb_gaza_assimilation_drive': 2,
                                  'unification_prestige': 'very_long_modifier_time'}, root['modifiers'])
                self.assertEqual('0.20', field(block('common/static_modifiers/sb_mza_union.txt', 'sb_mza_birth_of_new_nation'),
                                               'state_assimilation_mult'))
                self.assertEqual({'EASTERN_CAPE', 'BOTSWANA', 'BECHUANALAND', 'ZAMBEZIA', 'ZAMBIA'},
                                 {n for n in REGIONS + OUTER + ('ZAMBIA',) if rt.refs['s:STATE_' + n]['claims'] == ['MZA']})
                self.assertNotIn('sb_bst_cap_disarmament_pending_var', root['vars'])
                self.assertNotIn(RECORD, root['lists'])
                claim = ['sb_sync_swz_east_transvaal_claim_state'] if founder == 'SWZ' else []
                self.assertEqual(claim + ['sb_formation.040'], rt.calls)
                self.assertTrue(rt.condition(field(EVENT, 'trigger'), root))
                self.assertEqual(founder in ('STA', 'BST'), rt.condition(TRIGGERS['sb_mza_is_borwa'], root))
                rt.formed()  # A second callback finds the founding record.
                self.assertEqual(1, rt.calls.count('sb_formation.040'))

    def test_prestige_is_reported_only_when_the_union_brings_it(self):
        for inherited in (False, True):
            rt = UnionRuntime('NGN', {'cu:nguni'})
            rt.founder['history'] = ['ZUL']
            if inherited:
                rt.founder['modifiers']['unification_prestige'] = 'very_long_modifier_time'
            rt.form()
            self.assertIn('unification_prestige', rt.founder['modifiers'])
            self.assertEqual(not inherited, 'sb_mza_new_prestige' in rt.scopes)

    def test_the_new_bonus_replaces_an_earlier_nations_and_says_so(self):
        for founder, primary, earlier in (('NGN', 'cu:nguni', 'sb_ngn_birth_of_new_nation'),
                                          ('STA', 'cu:sotho_tswana', 'sb_sta_birth_of_new_nation'),
                                          ('NGN', 'cu:nguni', None)):  # Its ten years were already up.
            rt = UnionRuntime(founder, {primary})
            rt.founder['history'] = ['ZUL' if founder == 'NGN' else 'BST']
            if earlier:
                rt.founder['modifiers'][earlier] = '10'
            rt.form()
            self.assertIn('sb_mza_birth_of_new_nation', rt.founder['modifiers'])
            self.assertNotIn(earlier, rt.founder['modifiers'])
            self.assertEqual(bool(earlier), 'sb_mza_replaced_bonus' in rt.scopes)

    def test_every_founder_claims_all_seventeen_peoples_homelands_beyond_the_border(self):
        for founder, primary, history in (('NGN', 'cu:nguni', ['ZUL']), ('STA', 'cu:sotho_tswana', ['BST']),
                                          ('ZUL', 'cu:zulu', []), ('BST', 'cu:sotho', []), ('VND', 'cu:venda', [])):
            with self.subTest(founder=founder):
                rt = UnionRuntime(founder, {primary})
                rt.founder['history'] = history
                cape = rt.country_for('CAP', alive=True, primary_cultures={'cu:british'})
                abroad = sorted(ROSTER | {'cu:chewa', 'cu:boer'})
                for culture in abroad:
                    name = 'ABROAD_' + culture[3:].upper()
                    rt.refs['s:STATE_' + name] = dict(states=[], is_homeland={culture}, claims=[])
                    rt.split(name, cape)
                rt.refs['s:STATE_ABROAD_TSWANA']['claims'].append('MZA')
                rt.refs['s:STATE_NATAL']['is_homeland'].add('cu:zulu')
                shared = rt.refs['s:STATE_ABROAD_SENA']
                shared['is_homeland'].add('cu:shona')
                rt.split('ABROAD_SENA', cape)
                rt.form()
                for culture in abroad:
                    self.assertEqual(['MZA'] if culture in ROSTER else [],
                                     rt.refs['s:STATE_ABROAD_' + culture[3:].upper()]['claims'], culture)
                self.assertEqual([], rt.refs['s:STATE_NATAL']['claims'], 'a region already ours needs no claim')

    @unittest.skipUnless(GAME, 'requires the installed homelands')
    def test_claims_reach_the_three_homelands_beyond_the_listed_regions(self):
        homelands = {}
        for root in (GAME, ROOT):
            path = root / 'common/history/states/00_states.txt'
            if path.exists():
                homelands = {}
                for part in re.split(r'(?=s:STATE_)', path.read_text(encoding='utf-8-sig'))[1:]:
                    region = re.match(r's:STATE_(\w+)', part)[1]
                    homelands.setdefault(region, set()).update('cu:' + c for c in re.findall(r'add_homeland\s*=\s*cu:(\w+)', part))
        listed = set(REGIONS + OUTER + ('ZAMBIA',))
        claimed = {region for region, cultures in homelands.items() if cultures & ROSTER}
        self.assertEqual(listed | {'GRIQUALAND_WEST', 'NAMAQUALAND', 'MOCAMBIQUE'}, claimed)

    def test_a_founders_firearms_progress_carries_into_the_union(self):
        # The game keeps an active journal after its possible check fails unless it may deactivate.
        journal = block('common/journal_entries/1-04_sb_firearms_acquisition.txt', FIREARMS)
        self.assertNotIn('can_deactivate', [k for k, _, _ in journal])
        self.assertNotIn('invalid_outcome', str(journal))
        halfway = {'sb_firearms_je_seeded_var': 1, 'sb_firearms_supply_weeks_var': 130,
                   'sb_firearms_progress_months_var': 30, 'sb_firearms_applied_tier_var': 30}
        finished = {'sb_firearms_je_seeded_var': 1, 'sb_firearms_modernized_var': 1}
        for founder, primary in (('NGN', 'cu:nguni'), ('ZUL', 'cu:zulu'), ('SWZ', 'cu:swazi'), ('BST', 'cu:sotho')):
            for progress, active in ((halfway, True), (finished, False)):
                with self.subTest(founder=founder, active=active):
                    rt = UnionRuntime(founder, {primary})
                    root = rt.founder
                    root['vars'].update(progress)
                    if active:
                        root['journal_entries'].add(FIREARMS)
                        root['modifiers']['sb_iron_age_weapons_30'] = 1
                    rt.form()
                    self.assertEqual('MZA', root['id'])
                    self.assertEqual(progress, {k: v for k, v in root['vars'].items() if k.startswith('sb_firearms')})
                    self.assertEqual(active, FIREARMS in root['journal_entries'])
                    self.assertEqual(active, 'sb_iron_age_weapons_30' in root['modifiers'])
