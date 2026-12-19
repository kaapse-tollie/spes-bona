"""Exercise movement creation with installed cultural traits and the CMF selectors."""
import unittest

from tests.test_1_15_journal_entries import script_blocks
from tests.test_not_grouping import definition, field
from tests.test_performance_precision import PulseRuntime
from tests.test_zulu_institutions_laws import GAME, ROOT, read, statements
from tools.check_override_inventory import find_object


REGIONAL = 'ideology_sb_southern_bantu_pluralist'


class MovementRuntime(PulseRuntime):
    active = None

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key in ('Grey_PLP_is_active', 'Grey_SPA_is_active'):
                result = (self.active == key) == (value == 'yes')
            elif key.startswith('mog_plp_'):
                # Stub the optional mod's Racial Segregation selection.
                result = key == 'mog_plp_rac_seg_culture_minority_trigger'
            elif key == 'any_primary_culture':
                result = any(self.condition(value, self.cultures[c], scope) for c in scope['primary_cultures'])
            elif key.startswith('shares_'):
                trait = key.removeprefix('shares_').removesuffix('_with_any_primary_culture')
                result = any(scope[trait] & self.cultures[c][trait] for c in prev['owner']['primary_cultures'])
            else:
                result = super().condition([(key, op, value)], scope, prev)
            if not result:
                return False
        return True


@unittest.skipUnless(GAME, 'requires installed cultural traits and movement ideologies')
class SouthernBantuMovements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        movement = definition('common/political_movements/zz_sb_cultural_minority_movement_override.txt',
                              'movement_cultural_minority', 'REPLACE')
        cls.creation = field(movement, 'on_created')
        cultures = dict(script_blocks(GAME, 'cultures')) | dict(script_blocks(ROOT, 'cultures'))
        traits = dict(script_blocks(GAME, 'discrimination_traits')) | dict(script_blocks(ROOT, 'discrimination_traits'))
        cls.rt = MovementRuntime()
        for name in 'ngoni shangaan shangaan_tsonga tsonga shona xhosa zulu tswana pedi sotho chewa san british'.split():
            culture = cultures[name]
            traditions = {key for key, _, _ in field(culture, 'traditions')}
            fields = dict(tradition_trait=traditions, traits=traditions.copy())
            for kind in ('heritage', 'language'):
                trait = field(culture, kind)
                fields['traits'].add(trait)
                fields[kind + '_trait'] = {trait}
                fields[kind + '_trait_group'] = {field(traits[trait], 'trait_group')}
            cls.rt.cultures[name] = fields

    def test_creation_respects_close_families_external_cultures_and_optional_mods(self):
        for minority, primaries, expected in (
            ('tsonga', 'shangaan', REGIONAL), ('shona', 'shangaan', REGIONAL),
            ('zulu', 'sotho', REGIONAL), ('tswana', 'zulu', REGIONAL),
            ('ngoni', 'shangaan', 1), ('pedi', 'sotho', 1), ('tswana', 'sotho', 1),
            ('xhosa', 'sotho shangaan', 1), ('chewa', 'shangaan', 2),
            ('tsonga', 'chewa', 2), ('san', 'shangaan', 3), ('tsonga', 'british', 4),
        ):
            movement = dict(culture=minority, owner=dict(primary_cultures=primaries.split()))
            for active in (None, 'Grey_PLP_is_active', 'Grey_SPA_is_active'):
                with self.subTest(minority=minority, primaries=primaries, active=active):
                    self.rt.active = active
                    result = 2 if active else expected
                    ideology = REGIONAL if result == REGIONAL else f'ideology_pluralist_movement_{result}'
                    self.assertEqual([('set_core_ideology', '=', ideology)], list(self.rt.branches(self.creation, movement)))

    def test_same_language_after_consolidation_does_not_change_the_tsonga_programme(self):
        self.rt.active = None
        movement = dict(culture='tsonga', owner=dict(primary_cultures=['shangaan_tsonga']))
        self.assertEqual([('set_core_ideology', '=', REGIONAL)], list(self.rt.branches(self.creation, movement)))

    def test_only_national_supremacy_changes_from_second_pluralist_programme(self):
        native = read(GAME, 'common/ideologies/03_ig_ideologies_movement.txt')
        expected = find_object(native, 'ideology_pluralist_movement_2').replace(
            'law_national_supremacy = disapprove', 'law_national_supremacy = neutral')
        self.assertEqual(statements(expected), definition('common/ideologies/sb_ideologies.txt', REGIONAL))

    def test_state_name_checks_use_the_regional_tradition(self):
        source = read(ROOT, 'common/scripted_effects/zz_sb_dynamic_state_names_southern_africa.txt')
        for state in ('NATAL', 'ZULULAND', 'TRANSVAAL', 'NORTHERN_TRANSVAAL', 'DRAKENSBERG',
                      'VRYSTAAT', 'LOURENCO_MARQUES', 'ZAMBEZIA', 'ZAMBEZI'):
            body = statements(find_object(source.replace('REPLACE:', ''), f'STATE_{state}_state_name_assign'))
            branch, = [v for _, _, v in body if ('set_state_name', '=', f'STATE_{state}_southern_bantu') in v]
            for culture in ('tsonga', 'zulu', 'sotho', 'chewa', 'san'):
                district = dict(owner=dict(primary_cultures=[culture]))
                self.assertEqual(culture in ('tsonga', 'zulu', 'sotho'),
                                 self.rt.condition(field(branch, 'limit'), district), (state, culture))
