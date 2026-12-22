"""Execute the regional union's live country, province, uplift and synthesis rules offline."""
import unittest
from itertools import product

from tests.je_outcomes import outcome_nodes
from tests.test_nguni_formation import NguniRuntime
from tests.test_sotho_tswana_formation import SUPREMACY
from tests.test_zulu_court_politics import definitions, with_parameters
from tests.test_zulu_frontier_followup import block, field


JOURNAL = 'je_sb_mza_union'
JE = block('common/journal_entries/sb_mza_union.txt', JOURNAL)
DECISIONS = definitions('common/decisions/sb_mza_union.txt')
TRIGGERS = definitions('common/scripted_triggers/sb_mza_union.txt')
EFFECTS = definitions('common/scripted_effects/sb_mza_union.txt')
FORM = DECISIONS['sb_mza_form']
REGIONS = ('NATAL', 'ZULULAND', 'LOURENCO_MARQUES', 'VRYSTAAT', 'DRAKENSBERG',
           'TRANSVAAL', 'NORTHERN_TRANSVAAL', 'EAST_TRANSVAAL', 'ZAMBEZI')
FOUNDERS = ('NGN', 'STA')
FAMILIES = {'cu:nguni': {'cu:zulu', 'cu:swazi', 'cu:ndebele', 'cu:shangaan',
                         'cu:shangaan_tsonga', 'cu:ngoni', 'cu:xhosa'},
            'cu:sotho_tswana': {'cu:sotho', 'cu:tswana', 'cu:pedi'}}
CULTURES = set(FAMILIES).union(*FAMILIES.values(), {'cu:tsonga', 'cu:shona', 'cu:venda'})
TARGETS = 'PDI TSW TSO VND MNC MTP MSH NGI XHO MTB MSK'.split()


class UnionRuntime(NguniRuntime):
    """Reuse the earlier formation's actual border, diplomacy and pact fixture."""

    def __init__(self, founder='NGN'):
        super().__init__(founder)
        self.triggers.update(TRIGGERS)
        self.fervor = {'cu:sotho': 25, 'cu:zulu': 25}
        self.founder['technologies'].add('pan-nationalism')
        self.tips = []
        self.founder.update(primary_cultures={'cu:nguni' if founder == 'NGN' else 'cu:sotho_tswana'},
                            journal_entries={JOURNAL}, modifiers={}, states=[])
        for name in REGIONS:
            region = self.refs['s:STATE_' + name] = dict(states=[], is_homeland=set())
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
                    candidates = scope['states']
                limit = next((v for k, _, v in value if k == 'limit'), [])
                for target in candidates:
                    if self.condition(limit, target, scope):
                        self.effect([n for n in value if n[0] != 'limit'], target, scope)
            elif key == 'annex':
                target = self.ref(value, scope, prev)
                target['alive'] = False
                for state in target['states']:
                    state['owner'] = scope
                    scope['states'].append(state)
            elif key == 'change_tag':
                scope['id'] = value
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
                scope['modifiers'][field(value, 'name')] = field(value, 'years')
            elif key == 'remove_modifier':
                del scope['modifiers'][value]
            else:
                super().effect([node], scope, prev)

    def ready(self):
        return self.condition(field(FORM, 'possible'), self.founder)

    def preview(self):
        self.tips = []
        self.effect(field(field(FORM, 'when_taken'), 'show_as_tooltip'), self.founder)
        return self.tips

    def offer(self, tag):
        decision = DECISIONS['sb_mza_uplift_' + tag.lower()]
        if not self.condition(field(decision, 'is_shown'), self.founder):
            return 'hidden'
        if not self.condition(field(decision, 'possible'), self.founder):
            return 'blocked'
        self.effect(field(decision, 'when_taken'), self.founder)
        return 'taken'


class RegionalUnion(unittest.TestCase):
    def test_journal_requires_live_centralised_countries_at_any_direct_tier(self):
        for founder in FOUNDERS:
            rt = UnionRuntime(founder)
            root = rt.founder
            root['journal_entries'].clear()
            candidate = rt.neighbour('XHO', primary_cultures={'cu:xhosa'})
            other = rt.country_for('GBR', alive=True, primary_cultures={'cu:english'})
            opening = field(JE, 'possible')
            self.assertTrue(rt.condition(opening, root))
            self.assertEqual('hidden', rt.offer('XHO'))
            self.assertFalse(rt.ready())
            root['technologies'].remove('pan-nationalism')
            self.assertFalse(rt.condition(opening, root))
            root['technologies'].add('pan-nationalism')
            candidate.update(is_country_type='recognized', primary_cultures={'cu:english', 'cu:xhosa'})
            self.assertFalse(rt.condition(opening, root))
            candidate.update(overlord=other)
            self.assertFalse(rt.condition(opening, root))
            other.update(overlord=root)
            self.assertFalse(rt.condition(opening, root))
            candidate.update(overlord=root, is_subject_type='subject_type_tributary', liberty_desire=70)
            self.assertTrue(rt.condition(opening, root))
            root['journal_entries'].add(JOURNAL)
            self.assertFalse(rt.ready())
            candidate.update(alive=False)
            self.assertTrue(rt.ready())
            root['overlord'] = other
            self.assertFalse(rt.condition(opening, root))
            self.assertFalse(rt.ready())

    def test_every_split_requires_a_direct_integrable_owner(self):
        for founder, name in product(FOUNDERS, REGIONS):
            with self.subTest(founder=founder, region=name):
                rt = UnionRuntime(founder)
                holder = rt.country_for('MNC', alive=True, primary_cultures={'cu:shona'},
                                        is_country_type='unrecognized', overlord=rt.founder)
                rt.split(name, holder)
                for kind, ld in product(('puppet', 'vassal', 'tributary', 'protectorate'), (25, 26)):
                    holder.update(is_subject_type='subject_type_' + kind, liberty_desire=ld)
                    self.assertEqual(kind in ('puppet', 'vassal') and ld == 25, rt.ready())
                # A non-participating direct puppet tests the region check alone.
                holder.update(primary_cultures={'cu:english'}, is_subject_type='subject_type_puppet',
                              liberty_desire=0)
                self.assertFalse(rt.ready())
                holder.update(overlord=rt.country_for('MID', alive=True, overlord=rt.founder))
                self.assertFalse(rt.ready())

    def test_opposite_family_only_and_held_synthesis(self):
        for founder, destination in (('NGN', 'cu:sotho_tswana'), ('STA', 'cu:nguni')):
            rt = UnionRuntime(founder)
            for culture in CULTURES:
                rt.fervor = {culture: 25}
                self.assertEqual(culture in FAMILIES[destination] | {destination}, rt.ready(), culture)
            rt.fervor = {destination: 24}
            self.assertFalse(rt.ready())
            rt.fervor[destination] = 25
            rt.founder['laws'].remove(SUPREMACY)
            self.assertFalse(rt.ready())
            rt.founder['laws'].add(SUPREMACY)
            rt.founder['vars']['sb_' + founder.lower() + '_birth_of_new_nation_fired_var'] = 1
            self.assertTrue(rt.ready())
            rt.founder['primary_cultures'] = {'cu:zulu'} if founder == 'NGN' else {'cu:sotho'}
            self.assertFalse(rt.ready())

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

    def test_live_preview_and_stale_click(self):
        rt = UnionRuntime()
        root = rt.founder
        root['journal_entries'].clear()
        rival = rt.country_for('STA', alive=True, primary_cultures={'cu:sotho_tswana'})
        self.assertIn(('STA', 'sb_mza_subjection_needed_tt'), rt.preview())
        root['journal_entries'].add(JOURNAL)
        self.assertIn(('STA', 'sb_mza_level_needed_tt'), rt.preview())
        rival.update(overlord=root, is_subject_type='subject_type_vassal', liberty_desire=26)
        self.assertIn(('STA', 'sb_mza_loyalty_needed_tt'), rt.preview())
        rival['liberty_desire'] = 25
        self.assertTrue(rt.ready())
        rt.neighbour('VND', primary_cultures={'cu:venda'})
        self.assertIn(('VND', 'sb_mza_uplift_needed_tt'), rt.preview())
        rt.split('NATAL', rt.country_for('CAP', alive=True, primary_cultures={'cu:english'}))
        self.assertIn(('CAP', 'sb_mza_foreign_land_tt'), rt.preview())
        rt.effect(field(FORM, 'when_taken'), root)
        self.assertEqual('NGN', root['id'])
        self.assertTrue(rival['alive'])

    def test_formation_absorbs_only_participants_then_merges_once(self):
        for founder, destination in (('NGN', 'cu:sotho_tswana'), ('STA', 'cu:nguni')):
            rt = UnionRuntime(founder)
            root = rt.founder
            root['vars']['sb_ngu_inherited_gza_content_var'] = 1
            root['modifiers'] = {'sb_ngn_birth_of_new_nation': 3, 'sb_sta_birth_of_new_nation': 7,
                                 'sb_gaza_assimilation_drive': 2}
            client = rt.country_for('TSO', alive=True, overlord=root, is_subject_type='subject_type_vassal',
                                    primary_cultures={'cu:tsonga'}, liberty_desire=25)
            foreign = rt.country_for('FRA', alive=True, overlord=root, is_subject_type='subject_type_puppet',
                                     primary_cultures={'cu:english'}, liberty_desire=10)
            joining = rt.split('TRANSVAAL', client)
            joining['pops'] = [{'culture': c} for c in CULTURES]
            joining['state_region']['is_homeland'] = CULTURES.copy()
            split = rt.split('EASTERN_CAPE', foreign)['state_region']
            rt.split('EASTERN_CAPE', root)
            split['is_homeland'] = CULTURES.copy()
            self.assertTrue(rt.ready())
            rt.effect(field(FORM, 'when_taken'), root)
            self.assertEqual('MZA', root['id'])
            self.assertFalse(rt.ready())
            self.assertEqual('cd:' + founder, root['vars']['sb_mza_founder_var'])
            self.assertTrue(root['vars']['sb_ngu_inherited_gza_content_var'])
            self.assertTrue(rt.condition(field(outcome_nodes(JE, 'complete'), 'trigger'), root))
            self.assertFalse(client['alive'])
            self.assertTrue(foreign['alive'])
            self.assertEqual(set(FAMILIES), root['primary_cultures'])
            self.assertEqual(CULTURES, split['is_homeland'])
            self.assertEqual(set(FAMILIES) | {'cu:shona', 'cu:tsonga', 'cu:venda'},
                             joining['state_region']['is_homeland'])
            for pop in joining['pops']:
                expected = (destination, .01) if pop['culture'] in FAMILIES[destination] else None
                self.assertEqual(expected, pop.get('change'))
            self.assertEqual({'sb_mza_birth_of_new_nation': '10', 'sb_gaza_assimilation_drive': 2},
                             root['modifiers'])
