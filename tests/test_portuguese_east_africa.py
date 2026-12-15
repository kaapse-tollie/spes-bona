"""The Zanj administration and the MZQ company charter are separate routes."""
import unittest
from itertools import product

from tests.test_not_grouping import evaluate, field
from tests.test_zulu_institutions_laws import GAME, ROOT, read, statements
from tools.check_override_inventory import find_object

BUTTON = 'je_colonial_administration_button_zanj'
COMPANY = 'company_type:company_mozambique_company'


class PortugueseEastAfricaTests(unittest.TestCase):
    def test_only_ai_portugal_requires_the_company_for_zanj(self):
        button = find_object(read(ROOT, 'common/scripted_buttons/zz_sb_portuguese_east_africa.txt'),
                             BUTTON, directive='REPLACE')
        # All other conditions, the AI chance and the dynamic colony effect stay native.
        actual = statements(button)
        gate = field(actual, 'possible').pop(0)
        if GAME:
            journal = read(GAME, 'common/journal_entries/00_establish_colonial_administration.txt')
            self.assertIn(('scripted_button', '=', BUTTON), statements(journal))
            vanilla = find_object(read(GAME, 'common/scripted_buttons/00_colonial_administration_buttons.txt'), BUTTON)
            self.assertEqual(statements(vanilla), actual)
        for tag, ai, company in product(('POR', 'IBE', 'GBR'), (False, True), (False, True)):
            with self.subTest(tag=tag, ai=ai, company=company):
                atoms = {
                    repr(('is_ai', '=', 'no')): not ai,
                    repr(('country_definition', '=', 'cd:POR')): tag == 'POR',
                    repr(('has_company', '=', COMPANY)): company,
                }
                self.assertEqual(tag != 'POR' or not ai or company, evaluate([gate], atoms))

    def test_company_charter_still_requires_an_owned_company(self):
        decision = find_object(read(ROOT, 'common/decisions/sb_mozambique_decisions.txt'),
                               'decision_sb_transfer_mozambique_to_company_rule')
        self.assertIn(('has_company', '=', COMPANY), field(statements(decision), 'possible'))
