"""Run the formation and backlash predicates against the installed 1.15 culture data."""
import unittest

from tests.test_1_15_journal_entries import script_blocks
from tests.test_sotho_tswana_formation import FormationRuntime
from tests.test_zulu_court_politics import definitions
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import GAME, ROOT


DECISION = block('common/decisions/sb_azania_decisions.txt', 'sb_form_azania')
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

    def ref(self, key, scope, prev=None):
        if key.startswith(('geographic_region_', 'sr:')) or key in ('yes', 'no'):
            return key
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, op, arg = node
            if key == 'hidden_trigger':
                passed = self.condition(arg, scope, prev)
            elif key == 'any_in_list':
                body = [n for n in arg if n[0] != 'list']
                passed = any(self.condition(body, item, scope) for item in self.lists[field(arg, 'list')])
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
            self.assertEqual(eligible, self.rt.condition(field(DECISION, 'is_shown'), self.actor), group)

    def test_whole_direct_states_technology_laws_and_duplicate_founders(self):
        possible = lambda: self.rt.condition(field(DECISION, 'possible'), self.actor)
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

    def test_tag_change_preserves_all_primaries_without_importing_tag_default(self):
        actions = field(field(DECISION, 'when_taken'), 'hidden_effect')
        defaults = field(block('common/country_definitions/sb_unions.txt', 'AZA'), 'cultures')
        for initial in ({'cu:herero', 'cu:damara'}, {'cu:nguni', 'cu:sotho_tswana'}):
            for reset in (True, False):
                rt = AzaniaRuntime(self.groups)
                rt.lists = {}
                actor = rt.actor
                actor['primary_cultures'] = initial.copy()
                events = []
                for key, _, arg in rt.branches(actions, actor):
                    if key == 'every_primary_culture':
                        rt.lists[field(arg, 'add_to_temporary_list')] = actor['primary_cultures'].copy()
                    elif key == 'change_tag':
                        actor['id'] = arg
                        if reset:
                            actor['primary_cultures'] = {'cu:' + name for name, _, _ in defaults}
                    elif key == 'every_in_list':
                        self.assertEqual('prev', field(field(arg, 'root'), 'add_primary_culture'))
                        for culture in rt.lists[field(arg, 'list')]:
                            if rt.condition(field(arg, 'limit'), culture, actor):
                                actor['primary_cultures'].add(culture)
                    elif key == 'remove_primary_culture':
                        actor['primary_cultures'].remove(arg)
                    elif key == 'trigger_event':
                        self.assertTrue(rt.condition(field(EVENT, 'trigger'), actor))
                        events.append(field(arg, 'id'))
                    else:
                        self.fail(key)
                self.assertEqual(['sb_aza.001'], events)
                self.assertEqual(initial, actor['primary_cultures'])
                actor['vars'][field(field(EVENT, 'immediate'), 'set_variable')] = 1
                self.assertFalse(rt.condition(field(EVENT, 'trigger'), actor))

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
        for tag, name, flag in [('STA', 'dyn_c_sb_borwa', 'MZA_borwa'), ('NGN', 'MZA', 'MZA')]:
            self.actor.update(id=tag, vars={})
            check('MZA', name, flag)
            self.actor.update(id='MZA', vars={'sb_mza_founder_var': 'cd:' + tag})
            check('MZA', name, flag)
        self.actor['id'] = 'AZA'
        check('AZA', 'dyn_c_sb_usar', 'AZA_usar')
        self.actor['laws'].remove(COUNCIL)
        check('AZA', 'AZA', 'AZA')
