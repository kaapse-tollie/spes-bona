"""Exercise the Cape bar's first-matching branches and both settler settlements."""
from decimal import Decimal
from itertools import product
import re
import unittest

from tests.test_not_grouping import ROOT, definition, field, walk


BAR = definition('common/scripted_progress_bars/sb_progress_bars.txt', 'sb_cape_balance_bar')
MONTHLY = field(BAR, 'monthly_progress')


def drift(*laws, enacting=None, amendments=(), schools=0, colonial=0, cabinet=(), modifiers=(), balance=None):
    """Evaluate the shipped limits and return signed hundredths of a point."""
    def matches(key, op, value):
        if key == 'OR':
            return any(matches(*item) for item in value)
        if key == 'has_law_or_variant' and value == 'law_type:law_multicultural' and 'sb_non_racialism' in laws:
            return True
        if key in ('has_law', 'has_law_or_variant'):
            return value.removeprefix('law_type:law_') in laws
        if key == 'is_enacting_law':
            return value == f'law_type:law_{enacting}'
        if key == 'active_law:lawgroup_citizenship':
            return field(value, 'has_amendment').removeprefix('amendment_type:amendment_sb_') in amendments
        if key == 'institution_investment_level':
            levels = {'institution_schools': schools, 'institution_colonial_affairs': colonial}
            return levels[field(value, 'institution')] >= int(field(value, 'value'))
        if key.startswith('ig:'):
            return key.removeprefix('ig:ig_') in cabinet
        if key == 'has_modifier':
            return value in modifiers
        if key == 'has_variable':
            return balance is not None
        if key == 'var:sb_cape_balance_current':
            return balance >= int(value) if op == '>=' else balance <= int(value)
        raise AssertionError(key)

    total = 0
    matched = False
    for kind, _, branch in MONTHLY:
        if kind != 'else_if':
            matched = False
        elif matched:
            continue
        while branch:
            if all(matches(*node) for node in field(branch, 'limit')):
                matched = True
                sign, _, factor = branch[1]
                total += {'add': 100, 'subtract': -100}[sign] * Decimal(field(factor, 'value'))
                break
            branch = next((v for k, _, v in branch if k == 'else'), None)
    return total


class CapePolitics(unittest.TestCase):
    def test_both_settler_victories_last_ten_years(self):
        for event in ('sb_cape.101', 'sb_cape.125'):
            option = field(definition('events/sb_cape_events.txt', event), 'option')
            grants = [v for k, _, v in option if k == 'add_modifier' and field(v, 'name') == 'sb_settler_victory']
            self.assertEqual(['120'], [field(grant, 'months') for grant in grants], event)

    def test_only_enactments_and_the_retired_law_are_hidden_and_all_factors_have_labels(self):
        labels = (ROOT / 'localization/english/sb_l_english.yml').read_text(encoding='utf-8-sig')
        keys = set(re.findall(r'^\s*([\w.]+):', labels, re.M))
        rows = [(k, v) for k, _, v in walk(MONTHLY) if k in ('progress_condition', 'else', 'if', 'else_if')]
        self.assertEqual(57, len(rows))
        self.assertEqual(41, sum(k in ('progress_condition', 'else') for k, _ in rows))
        for kind, row in rows:
            limit = field(row, 'limit')
            enacting = any(k == 'is_enacting_law' for k, _, _ in walk(limit))
            retired = limit == [('has_law', '=', 'law_type:law_sb_imperial_administration')]
            self.assertEqual(enacting or retired, kind in ('if', 'else_if'), limit)
            sign, _, factor = row[1]
            self.assertIn(sign, ('add', 'subtract'))
            label = field(factor, 'desc').strip('"')
            self.assertEqual(enacting, label.endswith('_enacting'), label)
            self.assertIn(label, keys)
            self.assertNotIn('format', [k for k, _, _ in factor])

    def test_franchise_priority_and_institution_tiers_do_not_stack(self):
        full = 'cape_qualified_franchise'
        restricted = 'restricted_cape_qualified_franchise'
        for (amendments, base), schools, colonial in product(
                [((), 10), ((full,), 20), ((restricted,), 15), ((full, restricted), 20)], range(7), range(7)):
            self.assertEqual(base + 10 * (min(schools, 5) - min(colonial, 5)),
                             drift('cultural_exclusion', amendments=amendments, schools=schools, colonial=colonial))

    def test_independent_laws_enactments_cabinets_campaigns_and_central_tendency(self):
        self.assertEqual(-10, drift('sb_imperial_administration'))
        self.assertEqual(10, drift('elected_bureaucrats'))
        self.assertEqual(50, drift('sb_non_racialism'))
        for security in ('no_home_affairs', 'national_guard', 'secret_police', 'guaranteed_liberties'):
            self.assertEqual(0, drift(security), security)
            self.assertEqual(-30, drift('ethnostate', security, enacting='no_colonial_affairs'), security)
        self.assertEqual(-20, drift('multicultural', 'agrarianism', enacting='landed_voting',
                                    cabinet=('rural_folk', 'landowners', 'petty_bourgeoisie'),
                                    modifiers=('sb_cape_favour_liberals',), balance=60))
        for balance, adjustment in ((None, 0), (-60, 10), (-59, 0), (59, 0), (60, -10)):
            self.assertEqual(15 + adjustment, drift('racial_segregation', enacting='sb_non_racialism',
                                                    cabinet=('devout', 'armed_forces'),
                                                    modifiers=('sb_cape_favour_settlers',), balance=balance))
