"""Run the formation and backlash predicates against the installed 1.15 culture data."""
import unittest

from tests.test_1_15_journal_entries import script_blocks
from tests.test_sotho_tswana_formation import FormationRuntime
from tests.test_zulu_court_politics import definitions
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import GAME, ROOT


FORM = block('common/country_formation/sb_mza_union.txt', 'AZA')
EFFECTS_MZA = definitions('common/scripted_effects/sb_mza_union.txt')
EVENT = block('events/sb_azania_events.txt', 'sb_aza.001')
EFFECTS = definitions('common/scripted_effects/sb_azania_effects.txt')
TRIGGERS = definitions('common/scripted_triggers/sb_azania_triggers.txt')
FRONT = block('common/political_movements/sb_azania_movement.txt', 'movement_sb_azanian_liberation_front')
COUNCIL = 'law_type:law_council_republic'
AFRICA = 'geographic_region_africa'


class AzaniaRuntime(FormationRuntime):
    def __init__(self, groups):
        super().__init__()
        self.groups = groups
        self.triggers.update(TRIGGERS)
        self.triggers.update(definitions('common/scripted_triggers/sb_mza_union.txt'))
        self.actor = self.scopes['root'] = self.country_for(
            'HRO', alive=True, primary_cultures=['cu:herero', 'cu:damara'],
            laws={COUNCIL, 'law_type:law_cultural_exclusion'},
            technologies={'pan-nationalism', 'socialism', 'mass_propaganda'})
        self.actor['states'] = [dict(is_split_state='no', is_in_geographic_region=AFRICA,
                                     region='sr:region_southern_africa') for _ in range(10)]
        self.actor['lists'] = {'sb_union_founder_primaries': ['cu:herero', 'cu:damara']}

    def run(self, nodes, scope, prev=None):
        """Execute the primary-culture record and its restoration. Returns the events sent."""
        events = []
        for key, _, arg in self.branches(nodes, scope, prev):
            if key in EFFECTS_MZA:
                events += self.run(EFFECTS_MZA[key], scope, prev)
            elif key in ('every_primary_culture', 'every_in_list'):
                items = scope['primary_cultures'] if key == 'every_primary_culture' else scope['lists'][field(arg, 'variable')]
                limit = next((v for k, _, v in arg if k == 'limit'), [])
                for culture in list(items):
                    if self.condition(limit, culture, scope):
                        events += self.run([n for n in arg if n[0] not in ('limit', 'variable')], culture, scope)
            elif key == 'root':
                events += self.run(arg, self.actor, scope)
            elif key == 'add_to_variable_list':
                scope['lists'].setdefault(field(arg, 'name'), []).append(self.ref(field(arg, 'target'), scope, prev))
            elif key == 'clear_variable_list':
                del scope['lists'][arg]
            elif key == 'add_primary_culture':
                scope['primary_cultures'].add(self.ref(arg, scope, prev))
            elif key == 'remove_primary_culture':
                scope['primary_cultures'].remove(self.ref(arg, scope, prev))
            elif key == 'trigger_event':
                events.append(field(arg, 'id'))
            elif key == 'every_direct_subject':
                body = [n for n in arg if n[0] != 'limit']
                for subject in list(self.subjects_of(scope)):
                    if self.condition(field(arg, 'limit'), subject, scope):
                        events += self.run(body, subject, scope)
            elif key == 'annex':
                self.ref(arg, scope, prev)['alive'] = False
            elif key != 'sb_refresh_owned_state_names':
                raise AssertionError(key)
        return events

    def subjects_of(self, scope):
        return [c for k, c in self.refs.items() if k.startswith('c:') and c.get('alive') and c.get('overlord') is scope]

    def ref(self, key, scope, prev=None):
        if key.startswith(('geographic_region_', 'sr:', 's:')) or key in ('yes', 'no'):
            return key
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, op, arg = node
            if key == 'hidden_trigger':
                passed = self.condition(arg, scope, prev)
            elif key == 'any_in_list':
                body = [n for n in arg if n[0] != 'variable']
                passed = any(self.condition(body, item, scope) for item in scope['lists'].get(field(arg, 'variable'), ()))
            elif key == 'has_variable_list':
                passed = arg in scope['lists']
            elif key == 'is_target_in_variable_list':
                passed = self.ref(field(arg, 'target'), scope, prev) in scope['lists'].get(field(arg, 'name'), ())
            elif key == 'was_formed_from':
                passed = arg in scope.get('history', ())
            elif key == 'root':
                passed = self.condition(arg, self.actor, scope)
            elif key == 'any_direct_subject':
                passed = any(self.condition(arg, c, scope) for c in self.subjects_of(scope))
            elif key == 'any_primary_culture':
                body = [n for n in arg if n[0] != 'count']
                check = any if body == arg else all
                passed = check(self.condition(body, c, scope) for c in scope['primary_cultures'])
            elif key == 'any_scope_state' and any(n[0] == 'count' for n in arg):
                body = [n for n in arg if n[0] != 'count']
                assert ('count', '>=', '10') in arg
                passed = sum(self.condition(body, s, scope) for s in scope['states']) >= 10
            elif key == 'has_discrimination_trait_group':
                passed = arg in self.groups[scope]
            elif key == 'shares_heritage_trait_group_with_culture':
                passed = self.groups[scope][0] == self.groups[self.ref(arg, scope)][0]
            elif key == 'is_primary_culture_of':
                passed = scope in self.ref(arg, scope)['primary_cultures']
            elif key == 'any_scope_homeland_state':
                passed = any(self.condition(arg, s, scope) for s in self.homelands[scope])
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True


@unittest.skipUnless(GAME, 'requires the installed cultures and laws')
class AzaniaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def combined(folder):
            return dict(script_blocks(GAME, folder)) | dict(script_blocks(ROOT, folder))
        traits = combined('discrimination_traits')
        cls.groups = {}
        for name, body in combined('cultures').items():
            fields = {k: v for k, _, v in body}
            if fields.get('language') in traits and fields.get('heritage') in traits:
                cls.groups['cu:' + name] = tuple(field(traits[fields[k]], 'trait_group')
                                                 for k in ('heritage', 'language'))

    def setUp(self):
        self.rt = AzaniaRuntime(self.groups)
        self.actor = self.rt.actor

    def test_founder_primaries_and_live_roster(self):
        roster = {key for key, _, arg in EFFECTS['sb_aza_include_homelands']
                  if arg == [('sb_aza_include_culture', '=', 'yes')]}
        self.assertEqual(roster, {c for c in self.groups
                                  if self.rt.condition(TRIGGERS['sb_aza_is_bantu_culture'], c)})
        self.assertEqual(42, len(roster))
        self.assertNotIn('cu:sb_raid_transfer', roster)
        for group, eligible in [('herero damara', True), ('swahili', True), ('shangaan_tsonga', True),
                                ('nguni sotho_tswana', True), ('swahili portuguese', False),
                                ('san', False), ('sb_raid_transfer', False)]:
            self.actor['primary_cultures'] = ['cu:' + c for c in group.split()]
            self.assertEqual(eligible, self.rt.condition(field(FORM, 'potential'), self.actor), group)

    def test_whole_direct_states_technology_laws_and_duplicate_founders(self):
        possible = lambda: all(self.rt.condition(field(FORM, k), self.actor) for k in ('potential', 'possible'))
        self.assertTrue(possible())
        last = self.actor['states'][-1]
        last['is_split_state'] = 'yes'
        self.assertFalse(possible())
        last.update(is_split_state='no', is_in_geographic_region='geographic_region_asia')
        self.assertFalse(possible())
        last['is_in_geographic_region'] = AFRICA
        for key in ('technologies', 'laws'):
            for item in self.actor[key].copy():
                self.actor[key].remove(item)
                self.assertFalse(possible(), item)
                self.actor[key].add(item)
        self.actor['laws'] = {COUNCIL, 'law_type:law_racial_segregation'}
        self.assertTrue(possible())
        self.rt.country_for('AZA', alive=True)
        self.assertFalse(possible())

    def test_native_formation_restores_the_founders_own_primaries(self):
        formed = block('common/on_actions/sb_cap_subject_cleanup_on_actions.txt', 'sb_on_aza_country_formed')
        definition = block('common/country_definitions/sb_unions.txt', 'AZA')
        roster = {'cu:' + name for name, _, _ in field(definition, 'cultures')}
        self.assertEqual({c for c in self.groups if self.rt.condition(TRIGGERS['sb_aza_is_bantu_culture'], c)}, roster)
        self.assertEqual('hegemony', field(definition, 'tier'))
        self.assertEqual([('STATE_TRANSVAAL', None, None)], [(k, None, None) for k, _, _ in field(FORM, 'states')])
        for initial in ({'cu:herero', 'cu:damara'}, {'cu:nguni', 'cu:sotho_tswana'}):
            for kept in (True, False):
                rt = AzaniaRuntime(self.groups)
                actor = rt.actor
                actor.update(primary_cultures=set(initial), lists={})
                self.assertFalse(rt.condition(field(FORM, 'possible'), actor))
                rt.run(EFFECTS_MZA['sb_union_record_primaries'], actor)
                self.assertTrue(rt.condition(field(FORM, 'possible'), actor))
                actor['primary_cultures'].add('cu:swahili')
                self.assertFalse(rt.condition(field(FORM, 'possible'), actor))
                rt.run(EFFECTS_MZA['sb_union_record_primaries'], actor)
                actor['primary_cultures'].remove('cu:swahili')
                self.assertFalse(rt.condition(field(FORM, 'possible'), actor))
                rt.run(EFFECTS_MZA['sb_union_record_primaries'], actor)
                self.assertTrue(rt.condition(field(FORM, 'possible'), actor))
                actor.update(id='AZA', primary_cultures=roster | (initial if kept else set()))
                self.assertTrue(rt.condition(field(formed, 'trigger'), actor))
                events = rt.run(field(formed, 'effect'), actor)
                self.assertEqual(['sb_aza.001'], events)
                self.assertEqual(initial, actor['primary_cultures'])
                self.assertEqual({}, actor['lists'])
                self.assertTrue(rt.condition(field(EVENT, 'trigger'), actor))
                actor['vars'][field(field(EVENT, 'immediate'), 'set_variable')] = 1
                self.assertFalse(rt.condition(field(EVENT, 'trigger'), actor))
                self.assertFalse(rt.condition(field(formed, 'trigger'), actor))

    def subject(self, tag, culture, pact, region=None):
        country = self.rt.country_for(tag, alive=True, overlord=self.actor, is_subject_type='subject_type_' + pact,
                                      primary_cultures={culture})
        country['states'] = [dict(state_region='s:STATE_' + region)] if region else []
        return country

    def test_no_subject_can_lose_the_capital_region_to_the_founding(self):
        possible = field(FORM, 'possible')
        for tag, culture, pact, region, want in (
                ('TRN', 'cu:boer', 'vassal', 'TRANSVAAL', False), ('TRN', 'cu:boer', 'puppet', 'TRANSVAAL', False),
                ('TRN', 'cu:boer', 'vassal', 'NATAL', True), ('TRN', 'cu:boer', 'tributary', 'TRANSVAAL', True),
                ('TSW', 'cu:tswana', 'vassal', 'TRANSVAAL', True)):
            with self.subTest(tag, pact=pact, region=region):
                self.setUp()
                self.subject(tag, culture, pact, region)
                self.assertEqual(want, self.rt.condition(possible, self.actor))

    def test_founding_absorbs_bantu_vassals_the_game_leaves_behind(self):
        formed = block('common/on_actions/sb_cap_subject_cleanup_on_actions.txt', 'sb_on_aza_country_formed')
        # The game skips a subject whose country type differs from the founder's.
        joining = [self.subject('XHO', 'cu:xhosa', 'puppet'), self.subject('VND', 'cu:venda', 'vassal')]
        staying = [self.subject('SWZ', 'cu:swazi', 'tributary'), self.subject('TRN', 'cu:boer', 'vassal')]
        self.actor.update(id='AZA', primary_cultures=set(self.actor['primary_cultures']))
        self.rt.run(field(formed, 'effect'), self.actor)
        self.assertEqual([False, False, True, True], [c['alive'] for c in joining + staying])

    def test_names_follow_the_cultures_added_by_the_founding_event(self):
        steps = [k for k, _, _ in field(EVENT, 'immediate')]
        self.assertLess(steps.index('sb_aza_include_homelands'), steps.index('sb_refresh_owned_state_names'))

    def test_monthly_record_covers_each_possible_founder(self):
        monthly = field(block('common/on_actions/sb_union_founders.txt', 'sb_on_union_founder_monthly'), 'trigger')
        self.assertTrue(self.rt.condition(monthly, self.actor))
        for change in (dict(primary_cultures=['cu:british']), dict(technologies=set()),
                       dict(vars={'sb_aza_founded_var': 1}), dict(is_country_type='decentralized')):
            rt = AzaniaRuntime(self.groups)
            rt.actor.update(change)
            self.assertFalse(rt.condition(monthly, rt.actor), change)

    def test_homelands_claimed_globally_but_whole_ownership_required_for_primaries(self):
        include = EFFECTS['sb_aza_include_culture']
        self.assertEqual('root', field(field(field(include, 'every_scope_homeland_state'),
                                             'state_region'), 'add_claim'))
        for owner, split, culture, expected in [(self.actor, 'yes', 'cu:tiv', False),
                                                (self.actor, 'no', 'cu:tiv', True),
                                                (self.actor, 'no', 'cu:herero', False),
                                                ({}, 'no', 'cu:tiv', False)]:
            self.rt.homelands = {culture: [dict(owner=owner, is_split_state=split)]}
            grants = [field(arg, 'add_primary_culture') for k, _, arg in self.rt.branches(include, culture)
                      if k == 'root']
            self.assertEqual(['prev'] if expected else [], grants)
        self.assertEqual('yes', field(field(EVENT, 'immediate'), 'sb_aza_include_homelands'))

    def test_backlash_through_nested_port_each_heritage_combination(self):
        rt = self.rt
        power = rt.country_for('GBR', alive=True, primary_cultures=['cu:british'])
        subject = rt.country_for('ZAN', alive=True, overlord=power)
        port = rt.country_for('MOM', alive=True, overlord=subject)
        affects = TRIGGERS['sb_aza_faces_backlash']
        self.assertFalse(rt.condition(affects, power))
        port['states'].append(dict(region='sr:region_east_africa', is_split_state='yes'))
        for names, loss in [('herero damara', 0), ('bedouin', -50), ('british portuguese', -100),
                            ('damara bedouin', -25), ('bedouin british', -50), ('herero british', -50)]:
            power['primary_cultures'] = ['cu:' + c for c in names.split()]
            effects = list(rt.branches(EFFECTS['sb_aza_backlash'], power)) if rt.condition(affects, power) else []
            self.assertEqual([loss] if loss else [], [int(field(v, 'value')) for k, _, v in effects
                                                      if k == 'change_relations'], names)

    def test_movement_is_created_by_event_and_recruits_by_heritage(self):
        founding = field(EVENT, 'immediate')
        self.assertEqual('sb_aza_founded_var', field(founding, 'set_variable'))
        self.assertEqual('movement_sb_azanian_liberation_front', field(field(founding, 'create_political_movement'), 'type'))
        self.assertEqual('no', field(field(FRONT, 'creation_trigger'), 'always'))
        for kind, multiplier in [('pop', '3'), ('character', '5')]:
            for culture, allowed in [('british', False), ('san', True), ('herero', True)]:
                candidate = dict(culture='cu:' + culture)
                self.assertEqual(allowed, self.rt.condition(field(FRONT, kind + '_support_trigger'), candidate))
                boosts = [v for k, _, v in self.rt.branches(field(FRONT, kind + '_support_weight'), candidate)
                          if k == 'multiply']
                self.assertEqual([multiplier] if culture == 'herero' else [],
                                 [field(v, 'value') if isinstance(v, list) else v for v in boosts])

    def test_flag_and_name_overrides_in_preview_and_after_formation(self):
        names = definitions('common/dynamic_country_names/sb_unions.txt')
        flags = definitions('common/flag_definitions/sb_unions.txt')
        arms = definitions('common/coat_of_arms/coat_of_arms/sb_unions.txt')

        def select(entries, value, priority):
            candidates = [(int(field(v, 'priority')), field(v, value)) for _, _, v in entries
                          if all(self.rt.condition(condition, self.actor)
                                 for k, _, condition in v if k == 'trigger')]
            winner, selected = max(candidates)
            self.assertGreater(winner, priority)
            return selected

        def check(tag, name, flag):
            self.assertEqual(name, select(names[tag], 'name', 1000))
            self.assertEqual(flag, select(flags[tag], 'coa', 2005))
            texture = field(field(arms[flag], 'textured_emblem'), 'texture').strip('"')
            data = (ROOT / 'gfx/coat_of_arms/textured_emblems' / texture).read_bytes()
            self.assertEqual((900, 600), (int.from_bytes(data[12:14], 'little'),
                                         int.from_bytes(data[14:16], 'little')))

        self.rt.scopes.update(actor=self.actor, initiator=self.actor)
        for tag, history, name, flag in [('STA', 'BST', 'dyn_c_sb_borwa', 'MZA_borwa'), ('NGN', 'ZUL', 'MZA', 'MZA'),
                                         ('TSW', 'TSW', 'dyn_c_sb_borwa', 'MZA_borwa'), ('VND', 'VND', 'MZA', 'MZA')]:
            self.actor.update(id=tag, vars={}, history=())
            check('MZA', name, flag)
            self.actor.update(id='MZA', history=(history, tag))
            check('MZA', name, flag)
            if tag in ('STA', 'NGN'):  # Proclaimed by the old decision
                self.actor.update(vars={'sb_mza_founder_var': 'cd:' + tag}, history=())
                check('MZA', name, flag)
        self.actor['id'] = 'AZA'
        check('AZA', 'dyn_c_sb_usar', 'AZA_usar')
        self.actor['laws'].remove(COUNCIL)
        check('AZA', 'AZA', 'AZA')
