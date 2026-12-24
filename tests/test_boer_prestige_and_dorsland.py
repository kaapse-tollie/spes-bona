"""Founding and succession checks using the shipped scripts and existing country fixtures."""
from collections import Counter
from itertools import product
from operator import ge, le
import unittest
from unittest.mock import patch

from tests.test_boer_leadership import AF, HENDRIK, SCHOEMAN, LeadershipRuntime, START, TREK, fields
from tests.test_klip_river_refugees import COURT_EFFECTS, EFFECTS
from tests.test_natal_zululand_gameplay_contract import object_block
from tests.test_v022b_pillars_1_to_3 import FrontierB123Runtime, RandRuntime, nested
from tests.test_zulu_court_politics import CourtRuntime, GAME, TRIGGERS, definitions
from tests.test_zulu_institutions_laws import statements

MIGRATION = definitions(TREK)
ORDINARY = 'sb_boer_principality_status'
GRAND = 'sb_boer_grand_principality_status'
HOOKS = 'common/on_actions/sb_maritz_on_actions.txt'
PRESTIGE = 'events/sb_boer_prestige_events.txt'
TAGS = ('ORA', 'TRN', 'LYD', 'ZPB', 'LJT', 'NRD', 'NAL', 'SGO', 'KLR', 'NRP', 'BCM')


def completion(file, journal):
    entry = definitions('common/journal_entries/' + file + '.txt')[journal]
    return next(fields(body)['effect'] for key, _, body in entry
                if key == 'outcome' and fields(body).get('header') == 'je_standard_completion_header')


class DatedRuntime(LeadershipRuntime):
    """Adds the date, and the search through every character including exiles."""
    date = '1836.1.1'

    def condition(self, nodes, scope, prev=None):
        today, *days = [tuple(map(int, day.split('.'))) for day in (self.date, *(v for k, _, v in nodes if k == 'game_date'))]
        tests = [{'>=': ge, '<=': le}[op] for key, op, _ in nodes if key == 'game_date']
        return all(test(today, day) for test, day in zip(tests, days)) and super().condition(
            [node for node in nodes if node[0] != 'game_date'], scope, prev)

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key == 'random_character':
                for person in self.people.values():
                    if self.condition(fields(value)['limit'], person, scope):
                        self.effect([node for node in value if node[0] != 'limit'], person, scope)
                        break
            else:
                super().effect([(key, op, value)], scope, prev)

    def monthly(self, path, name, date, root=None):
        """Run a registered handler of the first of the month."""
        self.date, self.scopes = date, {'root': root}
        action = fields(definitions(path)[name])
        if self.condition(action.get('trigger', []), root):
            self.effect(action['effect'], root)


class HistoryTests(unittest.TestCase):
    def test_portuguese_armies_keep_metropolitan_recruitment_with_sena_in_southern_africa(self):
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
                if source == path and fields(formation)['name'] == 'Forcas_dos_Rios_de_Sena':
                    self.assertCountEqual([('s:STATE_BEIRA', '1'), ('s:STATE_ALENTEJO', '1')],
                                          [(fields(v)['state_region'], fields(v)['count'])
                                           for k, _, v in formation if k == 'combat_unit'])
                armies[fields(formation)['name']] = (fields(formation)['hq_region'], size)
            return levels, armies

        levels, armies = allocations(path)
        self.assertEqual({'s:STATE_ESTREMADURA': 12, 's:STATE_BEIRA': 6, 's:STATE_ALENTEJO': 3}, levels)
        if GAME:
            self.assertEqual(allocations(GAME / path)[0], levels)
        self.assertEqual(('sr:region_equatorial_africa', 4), armies['Exercito_de_Angola'])
        self.assertEqual(21, sum(size for _, size in armies.values()))
        self.assertEqual(('sr:region_southern_africa', 2), armies['Forcas_dos_Rios_de_Sena'])

    def test_portuguese_garrison_only_fills_a_crisis_shortfall(self):
        strategy = fields(definitions('common/ai_strategies/sb_ai_strategies.txt')[
            'ai_strategy_sb_portuguese_african_garrison'])
        name = 'sb_portuguese_wanted_army_size_add'
        self.assertEqual('political', strategy['type'])
        self.assertEqual([('value', '=', name)], strategy['wanted_army_size'])
        self.assertCountEqual([
            ('is_ai', '=', 'yes'), ('is_subject', '=', 'no'), ('country_definition', '=', 'cd:POR'),
            ('OR', '=', [('has_state_in_state_region', '=', 'STATE_' + region)
                         for region in ('LOURENCO_MARQUES', 'ZAMBEZIA', 'MOCAMBIQUE')]),
            (name, '>', '0'),
            ('OR', '=', [('has_journal_entry', '=', 'je_devorismo'), ('is_at_war', '=', 'yes'),
                         ('is_active_in_diplomatic_play', '=', 'yes')]),
        ], strategy['possible'])
        bonus = definitions('common/script_values/sb_frontier_force_values.txt')[name]
        rt = CourtRuntime([])
        for target, marines in product((0, 18, 19, 20, 21, 40), (0, 1, 3)):
            inputs = dict(wanted_army_size_script_value=target + marines, wanted_marines_size_script_value=marines)
            self.assertEqual(max(0, 20 - target), rt.calc(bonus, inputs), (target, marines))

    def test_maritz_dies_in_1838_wherever_he_is_and_survives_in_later_campaigns(self):
        template, death = 'ORA_gerrit_maritz', 'sb_maritz_death'
        self.assertIn((death, 'bare', death), fields(definitions(HOOKS)['on_monthly_pulse'])['on_actions'])
        start = next(fields(v) for k, _, v in START if k == 'create_character' and fields(v)['template'] == template)
        months = [f'{year}.{month}.1' for year in range(1836, 1841) for month in range(1, 13)]
        # The first check of the campaign with this script, and his death. A save of December 1838 has the third.
        dates = {'1836.1.1': ['1838.10.1'], '1838.11.1': ['1838.11.1'], '1839.1.1': ['1839.1.1'], '1839.2.1': []}
        for place, first in product(('ruler', 'replaced', 'moved', 'exiled', 'country gone', 'dead'), dates):
            with self.subTest(place=place, first=first):
                world = DatedRuntime()
                ora = world.countries['ORA']
                maritz, other = ora['ruler'], _ = world.person('ORA', template), world.person('ORA', 'other')
                world.effect(start['on_created'], maritz)
                self.assertEqual([], world.events)  # A delay on a character never runs.
                if place != 'ruler':
                    ora['ruler'] = other
                if place in ('moved', 'exiled'):
                    ora['characters'].remove(maritz)
                    maritz['owner'] = world.countries['TRN'] if place == 'moved' else None
                if place == 'moved':
                    maritz['owner']['characters'].append(maritz)
                ora['alive'] = place != 'country gone'
                maritz['alive'] = place != 'dead'
                deaths = []
                for date in months[months.index(first):]:
                    before = maritz['alive']
                    world.monthly(HOOKS, death, date)
                    if before and not maritz['alive']:
                        deaths.append(date)
                self.assertEqual([] if place == 'dead' else dates[first], deaths)
                self.assertTrue(other['alive'])


class PrestigeTests(unittest.TestCase):
    def test_boer_definitions(self):
        country = 'common/country_definitions/'
        overrides = country + 'zz_sb_southern_africa_country_definition_overrides.txt'
        for tag in TAGS:
            path = country + 'sb_countries.txt' if tag in ('LYD', 'ZPB', 'LJT', 'NRD') else overrides
            key = 'REPLACE:' + tag if tag in ('ORA', 'TRN', 'NAL') else tag
            if tag == 'BCM':
                path = country + 'sb_boer_guerrilla_countries.txt'
            data = fields(statements(object_block(path, key)))
            if tag == 'BCM':
                data.update(fields(statements(object_block(overrides, 'INJECT:BCM'))))
            self.assertEqual('city_state', data['tier'], tag)

    def test_trek_never_stacks_or_demotes(self):
        modifiers = definitions('common/static_modifiers/sb_modifiers.txt')
        self.assertEqual(['5', '10'], [fields(modifiers[key])['country_prestige_add'] for key in (ORDINARY, GRAND)])
        finalise = MIGRATION['sb_great_trek_finalize_republic']
        self.assertNotIn('sb_prestige_gain_medium', str(finalise))
        grants = [node for node in finalise if ORDINARY in str(node)]
        for tier, initial, expected in (('city_state', {}, {ORDINARY}), ('city_state', {GRAND: 1}, {GRAND}),
                                        ('principality', {}, set())):
            world = FrontierB123Runtime()
            country = world.tags['LYD']
            country.update(country_tier=tier, modifiers=initial, city_state='city_state')
            world.effect(grants, country)
            self.assertEqual(expected, set(country['modifiers']))
            self.assertFalse(list(world.branches(grants, country)))

    def test_oranje_needs_both_successes_in_either_order(self):
        drakensberg = completion('1-07_sb_bst_frontier', 'je_sb_settle_drakensberg')
        diamonds = completion('1-06_sb_griqualand_west', 'je_sb_griqualand_west_migrant_labour')
        event = fields(statements(object_block(PRESTIGE, 'sb_boer_prestige.001')))
        for first, last in ((drakensberg, diamonds), (diamonds, drakensberg)):
            world = FrontierB123Runtime()
            ora = world.tags['ORA']
            ora['modifiers'] = {ORDINARY: 1}
            for step, eligible in ((first, False), (last, True)):
                world.effect([node for node in step if node[0] != 's:STATE_DRAKENSBERG'], ora)
                self.assertEqual(['sb_boer_prestige.001'] if eligible else [], ora.pop('events', []))
                self.assertEqual(eligible, world.condition(event['trigger'], ora))
            for tag in set(TAGS) - {'ORA'}:
                self.assertFalse(world.condition(event['trigger'], dict(ora, id=tag)))
            with patch.dict(COURT_EFFECTS, MIGRATION):
                world.effect(event['immediate'], ora)
            self.assertEqual({GRAND}, set(ora['modifiers']))
            self.assertFalse(world.condition(event['trigger'], ora))

    def test_legacy_diamond_fields_backfill_requires_completed_homeland_and_kimberley(self):
        class DiamondRuntime(RandRuntime):
            def ref(self, key, scope, prev=None):
                if key == 's:STATE_GRIQUALAND_WEST':
                    return self.region
                return super().ref(key, scope, prev)

        hooks = definitions(HOOKS)
        name = 'sb_backfill_ora_diamond_labour'
        self.assertIn(name, fields(fields(hooks['on_monthly_pulse'])['on_actions']))
        handler = fields(hooks[name])
        receipt = 'sb_ora_diamond_labour_completed_var'
        drakensberg = completion('1-07_sb_bst_frontier', 'je_sb_settle_drakensberg')
        for seeded, owned, homeland, active, settled in product((False, True), repeat=5):
            world = DiamondRuntime()
            ora = world.countries['ORA'] = dict(id='ORA', alive=True, vars={})
            ora['p:x68B5E8.state.owner'] = ora if owned else {'id': 'CAP'}
            world.region = {'homelands': {'cu:boer'} if homeland else set()}
            if seeded:
                world.global_vars['sb_kimberley_remaining_potential_seeded_var'] = 1
            if active:
                ora['journal_entries'] = {'je_sb_griqualand_west_migrant_labour'}
            if settled:
                ora['vars']['sb_settled_drakensberg_var'] = 1
            if world.condition(handler['trigger'], ora):
                world.effect(fields(handler['effect'])['c:ORA'], ora)
            eligible = seeded and owned and homeland and not active
            self.assertEqual(eligible, receipt in ora['vars'])
            self.assertFalse(world.condition(handler['trigger'], ora))
            if not settled:
                self.assertNotIn('events', ora)
                world.effect([node for node in drakensberg if node[0] != 's:STATE_DRAKENSBERG'], ora)
            self.assertEqual(['sb_boer_prestige.001'] if eligible else [], ora.get('events', []))

    @patch.dict(TRIGGERS, definitions('common/scripted_triggers/sb_great_trek_triggers.txt'))
    def test_legacy_grand_status_is_reconciled_once_before_sar(self):
        handler = fields(definitions(HOOKS)['sb_check_sar_proclamation'])
        event = fields(statements(object_block(PRESTIGE, 'sb_boer_prestige.002')))
        restored = {fields(body)['name'] for body in nested(handler['effect'], 'add_modifier')}
        removed = set(nested(handler['effect'], 'remove_modifier'))
        self.assertLessEqual(restored | removed, definitions('common/static_modifiers/sb_modifiers.txt').keys())
        for early, north, trek in product((False, True), repeat=3):
            world = FrontierB123Runtime()
            trn = world.tags['TRN']
            trn.update(modifiers={GRAND: 1}, owns_entire_state_region={'STATE_TRANSVAAL'})
            for province, _, _ in TRIGGERS['sb_controls_lydenburg_core']:
                world.provinces[province[2:].split('.')[0]] = {'state': {'owner': trn}}
            if north:
                trn['owns_entire_state_region'].add('STATE_NORTHERN_TRANSVAAL')
            if early:
                trn['vars']['sb_early_republic_var'] = 1
            if trek:
                trn['vars']['sb_great_trek_completed_var'] = 1
            pulse = fields(handler['effect'])['c:TRN']
            if world.condition(handler['trigger'], trn):
                world.effect(pulse, trn)
            if north and not early:
                self.assertEqual({GRAND}, set(trn['modifiers']))
                self.assertNotIn('events', trn)
                continue
            self.assertEqual({ORDINARY} if trek else set(), set(trn['modifiers']))
            self.assertFalse(world.condition(event['trigger'], trn))
            trn['vars'].pop('sb_early_republic_var', None)
            trn['owns_entire_state_region'].add('STATE_NORTHERN_TRANSVAAL')
            self.assertTrue(world.condition(handler['trigger'], trn))
            world.effect(pulse, trn)
            self.assertEqual('sb_boer_prestige.002', trn['events'][-1])
            self.assertTrue(world.condition(event['trigger'], trn))
            with patch.dict(COURT_EFFECTS, MIGRATION):
                world.effect(event['immediate'], trn)
            trn['owns_entire_state_region'].clear()
            self.assertFalse(world.condition(handler['trigger'], trn))
            self.assertEqual({GRAND}, set(trn['modifiers']))

    @patch.dict(TRIGGERS, definitions('common/scripted_triggers/sb_great_trek_triggers.txt'))
    def test_sar_tracks_the_name_including_conquest_without_unity(self):
        name = statements(object_block('common/dynamic_country_names/sb_dynamic_names.txt', 'REPLACE:TRN'))
        naming = next(fields(fields(body)['trigger'])['scope:actor'] for key, _, body in name
                      if fields(body)['name'] == 'dyn_c_sb_suid_afrikaanse_republiek')
        event = fields(statements(object_block(PRESTIGE, 'sb_boer_prestige.002')))
        unity = completion('1-05_sb_transvaal_unity', 'je_sb_transvaal_unity')
        self.assertNotIn(GRAND, str(unity))
        hooks = definitions(HOOKS)
        self.assertIn('sb_check_sar_proclamation', fields(fields(hooks['on_monthly_pulse'])['on_actions']))
        handler = fields(hooks['sb_check_sar_proclamation'])
        pulse = fields(handler['effect'])['c:TRN']
        for early, west, north, east, unified in product((False, True), repeat=5):
            world = FrontierB123Runtime()
            trn = world.tags['TRN']
            if early:
                trn['vars']['sb_early_republic_var'] = 1
            if unified:
                trn['vars']['sb_transvaal_unity_resolved_var'] = 1
            trn['owns_entire_state_region'] = {region for region, held in (
                ('STATE_TRANSVAAL', west), ('STATE_NORTHERN_TRANSVAAL', north)) if held}
            for province, _, _ in TRIGGERS['sb_controls_lydenburg_core']:
                world.provinces[province[2:].split('.')[0]] = {'state': {'owner': trn if east else world.tags['LYD']}}
            self.assertTrue(world.condition(handler['trigger'], trn))
            world.effect(pulse, trn)
            self.assertEqual(['sb_boer_prestige.002'], trn['events'])
            self.assertEqual(west and north and east and not early, world.condition(naming, trn))
            self.assertEqual(world.condition(naming, trn), world.condition(event['trigger'], trn))
            if not early and west and north and east:
                for tag in set(TAGS) - {'TRN'}:
                    self.assertFalse(world.condition(event['trigger'], dict(trn, id=tag)))
                with patch.dict(COURT_EFFECTS, MIGRATION):
                    world.effect(event['immediate'], trn)
                self.assertEqual({GRAND}, set(trn['modifiers']))
                self.assertFalse(world.condition(event['trigger'], trn))
                self.assertFalse(world.condition(handler['trigger'], trn))

    def test_founders_get_the_landowner_hook_after_their_laws(self):
        hook = 'sb_apply_boer_pro_inboekstelsel_ideology'
        for effect, tag in (('sb_spawn_transvaal_republic_v2', 'TRN'), ('sb_found_zoutpansberg_republic', 'ZPB'),
                            ('sb_found_lydenburg_republic', 'LYD')):
            setup = next(body for body in nested(statements(object_block(TREK, effect)), 'c:' + tag)
                         if 'sb_apply_boer_republic_spawn_setup' in fields(body))
            keys = [k for k, _, _ in setup]
            self.assertGreater(keys.index(hook), max(i for i, key in enumerate(keys)
                                                     if key in ('activate_law', 'sb_apply_boer_republic_spawn_setup')))
        entry = fields(definitions('common/journal_entries/1-02_sb_great_trek.txt')['je_sb_great_trek'])
        world = FrontierB123Runtime()
        for tag in ('LJT', 'NRD', 'NAL', 'KLR', 'NRP', 'SGO'):
            self.assertIn((hook, '=', 'yes'), list(world.branches(entry['immediate'], {'id': tag})))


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


class DorslandTests(unittest.TestCase):
    def test_claims_technology_and_founding_guards(self):
        decision = fields(definitions('common/decisions/sb_namibia_decisions.txt')['decision_sb_sponsor_dorsland_trek'])
        for tech, herero, nama, founded, living, tag in product(
                ('civilizing_mission', 'malaria_prevention'), *[(False, True)] * 4, ('TRN', 'ORA')):
            world = FrontierB123Runtime()
            world.tags['LJT']['alive'] = living
            if founded:
                world.global_vars['sb_dorsland_trek_founded'] = 1
            country = world.tags[tag]
            country['has_technology_researched'] = {tech}
            world.tags['SWA']['has_claim'] = {region for region, held in (
                ('s:STATE_HEREROLAND', herero), ('s:STATE_NAMAQUALAND', nama)) if held}
            eligible = world.condition(decision['is_shown'] + decision['possible'], country)
            self.assertEqual(tag == 'TRN' and tech == 'malaria_prevention' and not (nama or founded or living),
                             eligible, (tech, herero, nama, founded, living, tag))
        frontier = definitions('common/scripted_effects/sb_frontier_republics_effects.txt')
        for nodes in (decision['when_taken'], frontier['sb_frontier_initialise_ljt'],
                      frontier['sb_frontier_settle_trek_republic']):
            self.assertNotIn('has_claim', str(nodes))
