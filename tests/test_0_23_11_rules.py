"""Smaller 0.23.11 rules, executed from the shipped scripts. The live game remains DP's check."""
import re
import unittest

from tests.test_zulu_court_politics import ROOT, definitions
from tests.test_zulu_frontier_followup import FrontierRuntime, block, field
from tests.test_zulu_institutions_laws import GAME, statements
from tools.check_override_inventory import find_object

RANKS = {'rank_value:major_power': 2, 'rank_value:great_power': 3}


def source(path): return (ROOT / path).read_text(encoding='utf-8-sig')


class RulesRuntime(FrontierRuntime):
    """Adds only the native triggers and effects these rules use."""
    triggers = {}
    for _file in ('scramble', 'great_trek', 'dutch_settler'):
        triggers.update(definitions(f'common/scripted_triggers/sb_{_file}_triggers.txt'))
    effects = definitions('common/scripted_effects/sb_scramble_effects.txt')

    def __init__(self):
        super().__init__()
        self.world, self.plays = [], []

    def nation(self, name, rank=3, techs=(), europe=True, coastal=True, subject=False, **extra):
        n = dict(id=name, vars={}, alive=True, is_subject=subject, country_rank=rank, techs=set(techs),
                 capital={'europe': europe}, states=[{'coastal': coastal}], progress={}, events=[], **extra)
        self.world.append(n)
        return n

    def ref(self, key, scope, prev=None):
        if key in RANKS: return RANKS[key]
        if key == 'this': return scope
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        rest = []
        for key, op, value in nodes:
            if key in ('NOT', 'NOR', 'OR', 'AND', 'trigger_if', 'trigger_else', 'custom_tooltip'):
                rest.append((key, op, value)); continue
            if key in self.triggers: ok = self.condition(self.triggers[key], scope, prev) == (value == 'yes')
            elif key == 'has_technology_researched': ok = value in scope['techs']
            elif key == 'is_in_geographic_region': ok = scope['europe'] and value == 'geographic_region_europe'
            elif key == 'is_coastal': ok = scope['coastal'] == (value == 'yes')
            elif key == 'any_country': ok = any(self.condition(value, n, scope) for n in self.world)
            elif key == 'any_diplomatic_play': ok = any(self.condition(value, p, scope) for p in self.plays)
            elif key in ('initiator_is', 'target_is'): ok = scope[key[:-3]] is self.ref(value, scope, prev)
            elif key == 'this': ok = scope is self.ref(value, scope, prev)
            elif key == 'country_has_primary_culture': ok = value in scope.get('primaries', ())
            else: rest.append((key, op, value)); continue
            if not ok: return False
        return super().condition(rest, scope, prev)

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key in self.effects: self.effect(self.effects[key], scope, prev)
            elif key == 'custom_tooltip': self.effect([n for n in value if n[0] != 'text'], scope, prev)
            elif key == 'every_country':
                for n in list(self.world):
                    if self.condition(field(value, 'limit'), n, scope):
                        self.effect([x for x in value if x[0] != 'limit'], n, scope)
            elif key == 'trigger_event':
                # The game drops an event whose trigger fails when it is sent.
                event = field(value, 'id')
                scope['arrived'] = self.condition(field(block('events/sb_scramble_events.txt', event), 'trigger'), scope)
                scope['events'].append(event)
            elif key == 'add_technology_progress':
                tech = field(value, 'technology')
                scope['progress'][tech] = scope['progress'].get(tech, 0) + float(field(value, 'progress'))
            else: super().effect([node], scope, prev)


class ScrambleTests(unittest.TestCase):
    OPTION = field(block('events/sb_scramble_events.txt', 'sb_scramble.001'), 'option')

    def learn(self, rt, country, tech='malaria_prevention'):
        country['techs'].add(tech)
        actions = source('common/on_actions/sb_on_actions.txt')
        self.assertRegex(actions, r'on_acquired_technology = \{\s*on_actions = \{ sb_on_spes_bona_acquired_technology \}')
        handler = block('common/on_actions/sb_startup_on_action_handlers.txt', 'sb_on_spes_bona_acquired_technology')
        rt.effect([n for n in field(handler, 'effect') if n[0].startswith('sb_scramble')], country)
        for nation in rt.world:
            for event in nation['events']:
                self.assertTrue(event != 'sb_scramble.001' or nation['arrived'])

    def test_the_first_european_great_power_sets_off_the_race_once(self):
        rt = RulesRuntime(); ready = ('civilizing_mission',)
        major = rt.nation('NET', rank=2, techs=ready)
        america = rt.nation('USA', techs=ready, europe=False)
        britain = rt.nation('GBR', techs=ready)
        france = rt.nation('FRA', techs=ready)
        for name, extra in (('minor', dict(rank=1)), ('inland', dict(coastal=False)), ('subject', dict(subject=True))):
            rt.nation(name, techs=ready, **extra)
        rt.effect(rt.effects['sb_scramble_record_earlier_research'], britain)  # the opening month
        self.learn(rt, america); self.learn(rt, major)
        self.assertNotIn('sb_scramble_malaria_discovered_global_var', rt.global_vars)
        portugal = rt.nation('POR', rank=2, techs=ready)
        self.learn(rt, britain)
        self.assertEqual(['FRA', 'POR'], sorted(n['id'] for n in rt.world if n['events']))
        self.learn(rt, france)
        self.assertEqual(['sb_scramble.001'], portugal['events'])

    def test_the_event_grants_half_the_base_cost_or_holds_it_for_civilising_mission(self):
        cost = 15000
        if GAME:
            technology = next(p for p in (GAME / 'common/technology/technologies').glob('*.txt')
                              if re.search(r'^malaria_prevention\s*=', p.read_text(encoding='utf-8-sig'), re.M))
            era = field(statements(find_object(technology.read_text(encoding='utf-8-sig'), 'malaria_prevention')), 'era')
            eras = ''.join(p.read_text(encoding='utf-8-sig') for p in (GAME / 'common/technology/eras').glob('*.txt'))
            self.assertEqual(cost, int(field(statements(find_object(eras, era)), 'technology_cost')))
        rt = RulesRuntime()
        ready, late = rt.nation('FRA', techs=('civilizing_mission',)), rt.nation('SPA')
        for n in (ready, late): rt.effect(self.OPTION and [x for x in self.OPTION if x[0] not in ('name', 'default_option')], n)
        self.assertEqual({'malaria_prevention': cost / 2}, ready['progress'])
        self.assertEqual({}, late['progress'])
        self.learn(rt, late, 'civilizing_mission')
        self.assertEqual({'malaria_prevention': cost / 2}, late['progress'])
        self.learn(rt, late, 'railways')
        self.assertEqual({'malaria_prevention': cost / 2}, late['progress'])

    def test_a_holder_who_later_becomes_a_great_power_discovers_nothing_new(self):
        rt = RulesRuntime()
        holland, france = rt.nation('NET', rank=2, techs=('civilizing_mission',)), rt.nation('FRA', techs=('civilizing_mission',))
        rt.effect(rt.effects['sb_scramble_record_earlier_research'], france)
        self.learn(rt, holland)
        holland['rank'] = 3
        self.learn(rt, holland, 'railways')
        self.assertNotIn('sb_scramble_malaria_discovered_global_var', rt.global_vars)
        spain = rt.nation('SPA', rank=2, techs=('civilizing_mission',))
        self.learn(rt, france)
        self.assertEqual((['sb_scramble.001'], []), (spain['events'], holland['events']))

    def test_a_running_campaign_with_one_earlier_discoverer_pays_nobody(self):
        for month_first in (True, False):
            for learner in ('GBR', 'FRA'):
                with self.subTest(month_first=month_first, learner=learner):
                    rt = RulesRuntime()
                    rt.nation('GBR', techs=('civilizing_mission', 'malaria_prevention'))
                    rt.nation('FRA', techs=('civilizing_mission',)); rt.nation('POR', rank=2, techs=('civilizing_mission',))
                    nations = {n['id']: n for n in rt.world}
                    if month_first: rt.effect(rt.effects['sb_scramble_record_earlier_research'], nations['POR'])
                    self.learn(rt, nations[learner], 'railways' if learner == 'GBR' else 'malaria_prevention')
                    self.assertIn('sb_scramble_malaria_discovered_global_var', rt.global_vars)
                    self.assertEqual([], [e for n in rt.world for e in n['events']])

    def test_campaigns_that_already_paid_for_the_research_are_not_paid_twice(self):
        rt = RulesRuntime()
        old = rt.nation('GBR', techs=('civilizing_mission', 'malaria_prevention'))
        old['vars']['sb_malaria_prevention_cost_reduction_applied_var'] = 1
        paid = rt.nation('FRA', techs=('civilizing_mission',))
        fresh = rt.nation('PRU', techs=('civilizing_mission',))
        paid['vars']['sb_malaria_prevention_cost_reduction_applied_var'] = 1
        self.learn(rt, paid)
        self.assertIn('sb_scramble_malaria_discovered_global_var', rt.global_vars)
        self.assertEqual([], fresh['events'])


class NdebeleAlliesTests(unittest.TestCase):
    def test_nobody_joins_the_ndebele_against_oranje_but_oranje_may_find_allies(self):
        rt = RulesRuntime()
        mtb, ora, zul = (rt.nation(t) for t in ('MTB', 'ORA', 'ZUL'))
        play = dict(id='play', vars={}, type='dp_native_uprising', initiator=mtb, target=ora)
        rt.plays.append(play)
        allowed = lambda side, enemy: (rt.scopes.update(target_country=side, enemy_country=enemy, initiator=mtb),
                                       rt.condition(rt.triggers['sb_ndebele_opening_join_allowed'], zul))[1]
        self.assertTrue(allowed(mtb, ora))  # an unrelated later war with the same countries
        ora['vars']['sb_great_trek_opening_play_scope'] = play
        self.assertFalse(allowed(mtb, ora))
        # A later uprising between the same two countries is another play.
        rt.plays[:] = [dict(play, id='later')]
        self.assertTrue(allowed(mtb, ora))
        rt.plays[:] = [play]
        self.assertTrue(allowed(ora, mtb))
        self.assertTrue(allowed(mtb, zul))


class SettlerPrimaryTests(unittest.TestCase):
    def test_shared_rule_accepts_anglo_african_boer_and_afrikaner_only(self):
        rt = RulesRuntime()
        for culture, want in (('anglo_african', True), ('boer', True), ('afrikaner', True), ('cape_dutch', False), ('zulu', False)):
            n = rt.nation('X', primaries={'cu:' + culture})
            self.assertEqual(want, rt.condition([('sb_has_anglo_african_or_boer_primary', '=', 'yes')], n), culture)

    def test_a_pending_rhodes_appointment_ends_with_the_anglo_african_primary(self):
        effects = definitions('common/scripted_effects/sb_rhodesian_venture_effects.txt')
        cancel = [body for name, nodes in effects.items() for key, _, body in nodes
                  if key in ('if', 'else_if') and 'sb_de_beers_rhodes_appointment_pending_var' in str(body[1:])
                  and "('NOT', '=', [('country_has_primary_culture', '=', 'cu:anglo_african')])" in str(body[0])]
        self.assertEqual(1, len(cancel))
        for primaries, kept in (({'cu:anglo_african'}, True), ({'cu:boer'}, False)):
            rt = RulesRuntime()
            holder = rt.nation('CAP', primaries=primaries)
            holder['vars']['sb_de_beers_rhodes_appointment_pending_var'] = 1
            rt.effect([('if', '=', cancel[0])], holder)
            self.assertEqual(kept, 'sb_de_beers_rhodes_appointment_pending_var' in holder['vars'], primaries)

    def test_diamond_labour_de_beers_and_rhodes_use_it(self):
        self.assertIn('sb_has_anglo_african_or_boer_primary = yes', source('common/company_types/zz_sb_de_beers_override.txt'))
        self.assertIn('sb_has_anglo_african_or_boer_primary = yes', source('common/scripted_effects/sb_griqualand_west_effects.txt'))
        rhodes = block('common/character_templates/sb_southern_africa_character_template_overrides.txt', 'REPLACE:SAF_cecil_rhodes')
        self.assertIn(('country_has_primary_culture', '=', 'cu:anglo_african'),
                      field(field(rhodes, 'executive_usage'), 'country_trigger'))


class DunnAndFlagTests(unittest.TestCase):
    def test_the_1857_fallback_needs_british_natal(self):
        cast = source('common/scripted_effects/sb_court_politics_effects.txt')
        fallback, = re.findall(r'limit = \{ year >= 1857 [^\n]*', cast)
        self.assertIn('sb_court_british_natal_context = yes', fallback)
        # The gate sits on the branch that creates him.
        after = cast[cast.index(fallback) + len(fallback):]
        self.assertLess(after.index('john_dunn'), after.index('limit = {'))

    def test_vanilla_tricolour_is_not_replaced(self):
        for path in (ROOT / 'common/coat_of_arms/coat_of_arms').glob('*.txt'):
            self.assertNotRegex(path.read_text(encoding='utf-8-sig'), r'(?m)^(?:\w+:)?ZUL\s*=', path.name)


if __name__ == '__main__':
    unittest.main()
