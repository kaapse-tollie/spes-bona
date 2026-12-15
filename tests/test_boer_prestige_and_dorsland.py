from collections import Counter
import unittest

from tests.test_boer_leadership import fields
from tests.test_natal_zululand_gameplay_contract import object_block
from tests.test_zulu_court_politics import GAME
from tests.test_zulu_institutions_laws import statements


class HistoryTests(unittest.TestCase):
    def test_portuguese_armies_match_metropolitan_barracks_and_keep_their_hqs(self):
        path = 'common/history/military_formations/00_military_formations_europe.txt'

        def allocations(source):
            levels, armies = Counter(), {}
            for key, _, formation in statements(object_block(source, 'c:POR ?')):
                if key != 'create_military_formation' or fields(formation)['type'] != 'army':
                    continue
                size = 0
                for kind, _, unit in formation:
                    if kind == 'combat_unit':
                        count = int(fields(unit)['count'])
                        levels[fields(unit)['state_region']] += count
                        size += count
                armies[fields(formation)['name']] = (fields(formation)['hq_region'], size)
            return levels, armies

        levels, armies = allocations(path)
        self.assertEqual({'s:STATE_ESTREMADURA': 12, 's:STATE_BEIRA': 6, 's:STATE_ALENTEJO': 3}, levels)
        if GAME:
            self.assertEqual(allocations(GAME / path)[0], levels)
        self.assertEqual(('sr:region_equatorial_africa', 4), armies['Exercito_de_Angola'])
        self.assertEqual(('sr:region_east_africa', 2), armies['Forcas_dos_Rios_de_Sena'])
