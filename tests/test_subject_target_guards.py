"""Country arguments can be inspected during preview even in an ineligible branch."""
import unittest

from tests.test_griqualand_discovery_and_refusal import EFFECTS as GRIQUALAND_EFFECTS
from tests.test_zulu_court_politics import with_parameters
from tests.test_zulu_institutions_laws import ROOT, statements


EMERGENT = {
    'c:TRN', 'c:SAF', 'c:NAL', 'c:SWA', 'c:ZPB', 'c:LYD', 'c:SGO', 'c:NRP', 'c:NRD', 'c:KLR',
    'c:LJT', 'c:GLE', 'c:RHB', 'c:ABY', 'c:BSA', 'c:STA', 'c:GRQ', 'c:BSL', 'c:GER',
}
SUBJECT_CHECKS = ('is_direct_subject_of', 'is_subject_of')


def unguarded(nodes, parent='', scopes=frozenset()):
    """Only enclosing optional scopes and proven root identity survive a scope change."""
    local = set()
    conjunction = parent.upper() not in ('OR', 'NOT', 'NOR')
    for key, op, value in nodes:
        if isinstance(value, list):
            nested = scopes | {key} if op == '?=' else scopes
            yield from unguarded(value, key, nested)
            if conjunction and key.lower() == 'root' and op == '=':
                scopes = scopes | {v.replace('cd:', 'c:') for k, o, v in value
                                   if k == 'country_definition' and o == '='}
        elif op == '=' and conjunction and key == 'exists':
            local.add(value)
        elif op == '=' and conjunction and (key == 'root.country_definition' or
                                           (parent.lower() == 'root' and key == 'country_definition')):
            scopes = scopes | {value.replace('cd:', 'c:')}
        elif key in SUBJECT_CHECKS and value in EMERGENT and value not in local and value not in scopes:
            yield f'{key} {op} {value}'


class SubjectTargetGuards(unittest.TestCase):
    def test_all_emergent_subject_targets_are_guarded_locally(self):
        failures = []
        for directory in ('common', 'events'):
            for path in sorted((ROOT / directory).rglob('*.txt')):
                source = path.read_text(encoding='utf-8-sig')
                if not any(key in source for key in SUBJECT_CHECKS):
                    continue
                for node in statements('file = {\n' + source + '\n}'):
                    failures.extend(f'{path.relative_to(ROOT)}: {node[0]}: {check}'
                                    for check in unguarded([node]))
        if failures:
            self.fail('\n'.join(failures))

    def test_kimberley_checks_are_guarded_after_transvaal_substitution(self):
        (effect, _, arguments), = GRIQUALAND_EFFECTS['sb_kimberley_finalize_trn_puppet_route']
        self.assertIn(('OVERLORD', '=', 'c:TRN'), arguments)
        expanded = with_parameters(GRIQUALAND_EFFECTS[effect], arguments)
        self.assertEqual([], list(unguarded(expanded)))

    def test_only_a_preceding_guard_for_the_right_target_counts(self):
        for check in SUBJECT_CHECKS:
            atom = f'{check} = c:TRN'
            guarded = f'exists = c:TRN {atom}'
            for branch in ('OR', 'NOT', 'NOR'):
                bare = statements(f'trigger = {{ {branch} = {{ {guarded} }} }}')
                grouped = statements(f'trigger = {{ {branch} = {{ AND = {{ {guarded} }} }} }}')
                self.assertEqual([atom], list(unguarded(bare)), branch)
                self.assertEqual([], list(unguarded(grouped)), branch)
            for body in (f'{atom} exists = c:TRN', f'c:ORA ?= {{ {atom} }}',
                         f'OR = {{ AND = {{ exists = c:TRN }} {atom} }}',
                         f'c:TRN ?= {{ is_country_alive = yes }} c:ORA ?= {{ {atom} }}',
                         f'country_definition = cd:NRD {atom}', f'exists = c:NAL {atom}'):
                self.assertEqual([atom], list(unguarded(statements(f'trigger = {{ {body} }}'))), body)
            for body in (guarded, f'c:TRN ?= {{ c:ORA ?= {{ {atom} }} }}',
                         f'root = {{ country_definition = cd:TRN }} c:ORA ?= {{ {atom} }}'):
                self.assertEqual([], list(unguarded(statements(f'trigger = {{ {body} }}'))), body)
