"""Check formation requirements and country-scoped subject labels offline."""
import unittest

from tests.test_nguni_formation import JE
from tests.test_sotho_tswana_formation import FormationRuntime, JOURNAL
from tests.test_v022b_pillars_1_to_3 import direct
from tests.test_zulu_court_politics import definitions, with_parameters
from tests.test_zulu_frontier_followup import field
from tests.test_zulu_institutions_laws import CMF, GAME, ROOT, statements


def exposed_checks(nodes, triggers, path=()):
    for key, _, value in nodes:
        if key in ('custom_tooltip', 'hidden_trigger'):
            continue
        if (key.split('.')[-1] in ('has_variable', 'has_global_variable', 'container_exists')
                or 'var:' in key or isinstance(value, str) and 'var:' in value):
            yield ' -> '.join((*path, key))
        if key in triggers:
            if key in path:
                raise AssertionError(f'Recursive scripted trigger: {key}')
            body = triggers[key]
            if isinstance(value, list):
                body = with_parameters(body, value)
            yield from exposed_checks(body, triggers, (*path, key))
        elif isinstance(value, list):
            yield from exposed_checks(value, triggers, (*path, key))


class FormationTooltipTests(unittest.TestCase):
    def test_no_exposed_checks_in_formations_or_journal_outcomes(self):
        triggers = {}
        for root in (GAME, CMF, ROOT):
            if root:
                for path in sorted((root / 'common/scripted_triggers').rglob('*.txt')):
                    source = path.read_text(encoding='utf-8-sig')
                    for name, _, body in statements('triggers = {\n' + source + '\n}'):
                        if isinstance(body, list):
                            triggers[name.split(':')[-1]] = body
        formations = definitions('common/country_formation/sb_formable_countries.txt')
        for tag, formation in formations.items():
            for possible in direct(formation, 'possible'):
                self.assertEqual([], list(exposed_checks(possible, triggers)), tag)
        for tag, journal in (('STA', JOURNAL), ('NGN', JE)):
            for outcome in direct(journal, 'outcome'):
                for trigger in direct(outcome, 'trigger'):
                    self.assertEqual([], list(exposed_checks(trigger, triggers)), tag)

    def test_guard_follows_nested_helpers_and_stops_at_tooltip_boundaries(self):
        triggers = {
            'outer': statements('outer = { NOT = { inner = yes } }'),
            'inner': statements("""inner = {
                has_global_variable = pending
                container_exists = state
                var:progress >= 1
                exists = root.var:client
                custom_tooltip = { text = condition_tt has_variable = covered }
            }"""),
        }
        source = statements("""possible = {
            has_variable = pending
            outer = no
            hidden_trigger = { outer = yes }
            custom_tooltip = { text = covered_tt outer = yes }
        }""")
        self.assertEqual(['has_variable', 'outer -> NOT -> inner -> has_global_variable',
                          'outer -> NOT -> inner -> container_exists', 'outer -> NOT -> inner -> var:progress',
                          'outer -> NOT -> inner -> exists'], list(exposed_checks(source, triggers)))

    def test_subject_labels_follow_the_founders_recognition(self):
        selectors = definitions('common/customizable_localization/sb_formation_custom_loc.txt')
        rt = FormationRuntime()
        for recognition, level_one, initial in (('recognized', 'puppet', 'protectorate'),
                                                 ('unrecognized', 'vassal', 'tributary')):
            country = rt.bst(recognition)
            for prefix, expected in (('sb_level_one_subject_', level_one), ('sb_initial_client_subject_', initial)):
                selector = selectors[prefix + 'concept']
                self.assertEqual('country', field(selector, 'type'))
                choice = next(row for row in direct(selector, 'text')
                              if all(rt.condition(gate, country) for gate in direct(row, 'trigger')))
                self.assertEqual(prefix + expected, field(choice, 'localization_key'))
