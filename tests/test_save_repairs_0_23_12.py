"""Exercise the one-time repairs for older campaigns, and the scripts behind the 0.23.11 error log."""
import re
import unittest

from tests.test_sotho_tswana_formation import TIERS, WARBANDS, FormationRuntime
from tests.test_v022b_pillars_1_to_3 import nested
from tests.test_zulu_court_politics import EFFECTS, definitions
from tests.test_zulu_frontier_followup import field
from tests.test_zulu_institutions_laws import ROOT

HOOKS = definitions('common/on_actions/sb_save_repairs.txt')
REPAIR = HOOKS['sb_on_repair_0_23_12_records']
HOMELAND = definitions('common/scripted_effects/sb_eastern_sphere_effects.txt')['sb_gaza_replace_shangaan_homeland']
LM = 's:STATE_LOURENCO_MARQUES'
DONE = 'sb_0_23_12_repairs_done'


class RepairRuntime(FormationRuntime):
    def __init__(self, homelands):
        super().__init__()
        self.globals = set()
        self.refs[LM] = {'homelands': set(homelands)}

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key == 'has_global_variable':
                passed = value in self.globals
            elif key == 'is_homeland':
                passed = value in scope['homelands']
            elif key == 'is_in_geographic_region':
                passed = scope['continent'] == value
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == 'set_global_variable':
                self.globals.add(value)
            elif key == 'sb_gaza_replace_shangaan_homeland':
                self.effect(HOMELAND, scope, prev)
            elif key == 'remove_homeland':
                scope['homelands'].remove(value)
            elif key == 'every_country':
                # Native every_country leaves decentralised countries to their own list.
                for name, actor in list(self.refs.items()):
                    if (name.startswith('c:') and actor.get('alive') and actor.get('is_country_type') != 'decentralized'
                            and self.condition(field(value, 'limit'), actor, scope)):
                        self.effect([n for n in value if n[0] != 'limit'], actor, scope)
            else:
                super().effect([node], scope, prev)

    def pulse(self):
        self.scopes = {'root': {}}
        if self.condition(field(REPAIR, 'trigger'), {}):
            self.effect(field(REPAIR, 'effect'), {})


class SaveRepairs(unittest.TestCase):
    def test_the_monthly_pulse_runs_the_repair_once(self):
        self.assertEqual(['sb_on_repair_0_23_12_records', 'sb_on_repair_0_23_13_records'],
                         [name for name, _, _ in field(HOOKS['on_monthly_pulse'], 'on_actions')])
        rt = RepairRuntime(('cu:shangaan', 'cu:shangaan_tsonga', 'cu:tsonga'))
        rt.pulse()
        self.assertEqual({'cu:shangaan_tsonga', 'cu:tsonga'}, rt.refs[LM]['homelands'])
        self.assertEqual({DONE}, rt.globals)
        rt.refs[LM]['homelands'].add('cu:shangaan')
        rt.pulse()
        self.assertIn('cu:shangaan', rt.refs[LM]['homelands'])

    def test_only_a_duplicated_homeland_is_removed_even_without_gaza(self):
        for homelands in ({'cu:shangaan'}, {'cu:shangaan_tsonga'}, {'cu:nguni'}, set()):
            rt = RepairRuntime(homelands)
            self.assertNotIn('c:GZA', rt.refs)
            rt.pulse()
            self.assertEqual(homelands, rt.refs[LM]['homelands'])

    def test_native_warbands_is_found_by_its_own_modifiers(self):
        rt = RepairRuntime(())
        def country(tag, kind, tier, continent='geographic_region_africa'):
            actor = rt.country_for(tag, alive=True, is_country_type=kind, modifiers={tier: 1, 'kept': 1})
            actor['states'].append(dict(owner=actor, continent=continent, vars={}))
            return actor
        # The 1874 Maseko vassal and the independent 1884 Xhosa carried no uplift marker.
        msk = country('MSK', 'unrecognized', 'native_conscription_3')
        xho = country('XHO', 'recognized', 'native_conscription_6')
        tsw = country('TSW', 'decentralized', 'native_conscription_3')
        abroad = country('HAW', 'unrecognized', 'native_conscription_1', 'geographic_region_oceania')
        rt.pulse()
        for actor in (msk, xho):
            self.assertEqual({'kept'}, set(actor['modifiers']), actor['id'])
        self.assertIn('native_conscription_3', tsw['modifiers'])
        self.assertIn('native_conscription_1', abroad['modifiers'])

    def test_a_decentralised_people_keeps_every_tier(self):
        for tier in TIERS:
            rt = RepairRuntime(())
            actor = rt.country_for('XHO', alive=True, is_country_type='decentralized', modifiers={tier: 1})
            rt.effect(WARBANDS['sb_end_native_warbands'], actor)
            self.assertIn(tier, actor['modifiers'])

    def test_both_bechuanaland_settlements_end_native_warbands_once_the_tswana_are_a_country(self):
        effects = definitions('common/scripted_effects/sb_bechuanaland_corridor_effects.txt')
        for lord in ('gbr', 'cap'):
            body = field(effects['sb_bechuanaland_make_tsw_subject_of_' + lord], 'c:TSW')
            names = [key for key, _, _ in body]
            self.assertEqual(['if', 'sb_end_native_warbands'], names[:2])
            self.assertEqual(['unrecognized'], list(nested([body[0]], 'set_country_type')))


class FrontierPressureTests(unittest.TestCase):
    PRESSURE = 'sb_xhosa_frontier_pressure'

    def test_the_old_modifier_is_cleared_from_every_country_once(self):
        repair = HOOKS['sb_on_repair_0_23_13_records']
        rt = RepairRuntime(())
        xho = rt.country_for('XHO', alive=True, is_country_type='unrecognized', modifiers={self.PRESSURE: 1, 'kept': 1})
        ngn = rt.country_for('NGN', alive=True, is_country_type='recognized', modifiers={self.PRESSURE: 1})
        cap = rt.country_for('CAP', alive=True, is_country_type='colonial', modifiers={'kept': 1})
        self.assertTrue(rt.condition(field(repair, 'trigger'), {}))
        rt.effect(field(repair, 'effect'), {})
        self.assertEqual([{'kept'}, set(), {'kept'}], [set(c['modifiers']) for c in (xho, ngn, cap)])
        self.assertFalse(rt.condition(field(repair, 'trigger'), {}))

    def test_nothing_grants_it(self):
        for folder in ('common', 'events'):
            for path in (ROOT / folder).rglob('*.txt'):
                source = path.read_text(encoding='utf-8-sig')
                self.assertNotRegex(source, r'add_modifier = (\{\s*name = )?' + self.PRESSURE, path)


class ErrorLogRegressions(unittest.TestCase):
    def test_every_country_name_rule_checks_laws_on_the_named_country(self):
        source = definitions('common/dynamic_country_names/sb_dynamic_names.txt')
        checked = 0
        def walk(nodes, owned):
            nonlocal checked
            for key, _, value in nodes:
                if key in ('has_law', 'has_law_or_variant'):
                    checked += 1
                    self.assertTrue(owned, value)
                elif isinstance(value, list):
                    # The name is chosen for scope:actor, and a check through any other scope reads the wrong laws.
                    walk(value, key == 'scope:actor' or owned and key in ('AND', 'OR', 'NOT', 'NOR', 'limit', 'trigger_if', 'trigger_else'))
        for tag, body in source.items():
            for name in nested(body, 'trigger'):
                walk(name, False)
        self.assertEqual(2, checked)

    def test_recognition_arithmetic_waits_for_its_counters(self):
        source = (ROOT / 'common/scripted_effects/sb_court_coalitions_effects.txt').read_text(encoding='utf-8-sig')
        body = source[source.index('sb_court_back_recognized_heir = {'):]
        body = body[:body.index('\n}\n')]
        guard = 'limit = { has_variable = sb_court_recognition_remaining_var has_variable = sb_court_recognition_pledged_var }'
        before, after = body.split(guard)
        # Follow the braces: the arithmetic must sit inside the guarded block, not merely after it.
        depth, end = 1, 0
        while depth: depth += {'{': 1, '}': -1}.get(after[end], 0); end += 1
        for counter in ('remaining', 'pledged'):
            read = f'var:sb_court_recognition_{counter}_var'
            self.assertNotIn(read, before)
            self.assertIn(read, after[:end])
            self.assertNotIn(read, after[end:])
        self.assertIn('sb_court_calculate_coalitions = yes', after)
        self.assertIn('sb_court_back_recognized_heir', EFFECTS)


if __name__ == '__main__':
    unittest.main()
