"""Founding and succession checks using the shipped scripts and existing country fixtures."""
from collections import Counter
from datetime import date
from itertools import product
import unittest
from unittest.mock import patch

from tests.test_boer_leadership import AF, HENDRIK, SCHOEMAN, LeadershipRuntime, START, TREK, fields
from tests.test_klip_river_refugees import COURT_EFFECTS, EFFECTS
from tests.test_natal_zululand_gameplay_contract import object_block
from tests.test_v022b_pillars_1_to_3 import nested
from tests.test_zulu_court_politics import GAME, definitions
from tests.test_zulu_institutions_laws import statements

HOOKS = 'common/on_actions/sb_maritz_on_actions.txt'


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

    def test_maritz_death_follows_the_original_character(self):
        template = 'ORA_gerrit_maritz'
        start = next(fields(v) for k, _, v in START if k == 'create_character' and fields(v)['template'] == template)
        world = LeadershipRuntime()
        maritz = world.person('ORA', template)
        world.effect(start['on_created'], maritz)
        delay = 2 * 365 + (date(1838, 9, 23) - date(1838, 1, 1)).days
        self.assertEqual([('sb_maritz_death', template, delay)], world.events)
        delivery = fields(definitions(HOOKS)['sb_maritz_death'])
        self.assertNotIn('trigger', delivery)  # The date guard belongs at delivery.
        check = fields(fields(delivery['effect'])['if'])['limit']
        self.assertEqual(('exists', '=', 'this'), check[0])
        self.assertIn(('game_date', '>=', '1838.9.23'), check)
        successor = world.countries['ORA']['ruler'] = world.person('ORA', 'other')
        for actor, alive, day, expected in ((maritz, True, 22, False), (successor, True, 23, False),
                                            (maritz, False, 23, False), (maritz, True, 23, True)):
            actor.update(alive=alive, game_date=date(1838, 9, day))
            actor['1838.9.23'] = date(1838, 9, 23)
            self.assertEqual(expected, world.condition(check, actor))
        world.effect(delivery['effect'], maritz)
        self.assertFalse(maritz['alive'])
        self.assertTrue(successor['alive'])
        self.assertFalse(world.condition(check, maritz))


@patch.dict(COURT_EFFECTS, {**EFFECTS, **definitions('common/scripted_effects/sb_boer_commandant_effects.txt')})
class LydenburgTests(unittest.TestCase):
    def install(self, world):
        source = statements(object_block(TREK, 'sb_found_lydenburg_republic'))
        setup = next(body for body in nested(source, 'c:LYD') if 'sb_apply_boer_republic_spawn_setup' in fields(body))
        keys = [k for k, _, _ in setup]
        # Start after the commando has been mustered. Keep the event root deliberately foreign.
        offices = setup[keys.index('clear_saved_scope'):keys.index('sb_replace_non_boer_startup_characters')]
        world.effect(offices, world.countries['LYD'])
        return world.countries['LYD']['ruler']

    def test_living_founder_and_succession(self):
        for origin, incumbent, schoeman in product(('ZPB', 'TRN', 'ORA'), (False, True), (False, True)):
            world = LeadershipRuntime(('ORA', 'ZPB', 'TRN', 'LYD'))
            home = world.countries[origin]
            hendrik = world.person(origin, HENDRIK, AF)
            old_group = hendrik['interest_group']
            old_group['leader'] = hendrik
            if origin == 'ZPB' and schoeman:
                other = world.person(origin, 'local', 'ig_rural_folk')
                other['interest_group']['leader'] = other
            deputy = world.person(origin, SCHOEMAN if schoeman else 'local')
            deputy['interest_group']['leader'] = deputy
            home['ruler'] = hendrik if incumbent else world.person(origin, 'incumbent')
            expected = deputy if incumbent else home['ruler']
            self.assertIs(hendrik, self.install(world))
            self.assertIs(expected, home['ruler'])
            self.assertIsNone(old_group.get('leader'))
            self.assertIs(world.countries['LYD'], hendrik['owner'])
            self.assertIs(hendrik, world.ref('ig:' + AF + '.leader', world.countries['LYD']))
            self.assertTrue(hendrik['politician'] and hendrik['general'])
            self.assertNotIn('LYD_cornelis_potgieter', world.people)

    def test_vacancy_without_a_local_candidate(self):
        world = LeadershipRuntime(('ZPB', 'LYD'))
        zpb = world.countries['ZPB']
        zpb['ruler'] = world.person('ZPB', HENDRIK, AF)
        self.assertIs(world.people[HENDRIK], self.install(world))
        self.assertIs(zpb['ruler']['owner'], zpb)
        self.assertTrue(zpb['ruler']['alive'])

    def test_no_resurrection_or_exile_recall(self):
        for status in ({'alive': False}, {'is_in_void': True}, {'is_in_exile_pool': True}):
            world = LeadershipRuntime(('ZPB', 'LYD'))
            hendrik = world.person('ZPB', HENDRIK, AF)
            hendrik.update(status)
            self.assertEqual('LYD_cornelis_potgieter', self.install(world)['template'])
            self.assertIs(world.countries['ZPB'], hendrik['owner'])
