"""Supply explicit native formation inputs to the Contested Crown scripts."""
import unittest
from unittest.mock import patch

from tests import test_zulu_contested_crown as dynasty
from tests import test_zulu_court_muster as muster
from tests import test_zulu_reunion as reunion
from tests.test_zulu_court_politics import EFFECTS, TRIGGERS, definitions, with_parameters
from tests.test_zulu_frontier_followup import field

HOLD = 'sb_court_dynastic_preparation'
CHECK = 'sb_court_check_preparation'
WEEK = 'sb_court_preparation_week_var'
PARTNER = 'sb_court_preparation_partner_scope'
IRREGULAR = 'unit_type:combat_unit_type_irregular_infantry'


class PreparationRuntime(reunion.DynasticReunion):
    def calc(self, nodes, scope, prev=None):
        expanded = []
        for key, op, value in nodes:
            if key in ('every_military_formation', 'every_combat_unit'):
                for obj in scope.get(key.replace('every_', 'any_'), []):
                    if self.condition(field(value, 'limit'), obj, scope):
                        total = self.calc([n for n in value if n[0] != 'limit'], obj, scope)
                        expanded.append(('add', '=', str(total)))
            else:
                expanded.append((key, op, value))
        return super().calc(expanded, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, op, value = node
            if key in ('is_army', 'is_mobilized', 'is_at_war', 'is_active_in_diplomatic_play'):
                ok = scope.get(key, False) == (value == 'yes')
            elif key == 'has_unit_type':
                ok = scope['type'] == value
            elif key in ('any_military_formation', 'any_combat_unit', 'any_diplomatic_play'):
                items = getattr(self, 'plays', []) if key == 'any_diplomatic_play' else scope.get(key, [])
                ok = any(self.condition(value, obj, scope) for obj in items)
            elif key == 'sb_play_has_committed_country':
                ok = self.condition(with_parameters(dynasty.HISTORY[key], value), scope, prev)
            else:
                ok = super().condition([node], scope, prev)
            if not ok:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == 'trigger_event' and ('on_action', '=', CHECK) in value:
                assert scope is self.country and field(value, 'days') == '1'
                self.pending = getattr(self, 'pending', 0) + 1
                continue
            if key in ('set_variable', 'add_modifier') and isinstance(value, list):
                fields = {k: v for k, _, v in value}
                if fields.get('name') in (WEEK, HOLD, PARTNER):
                    scope.setdefault('duration', {})[fields['name']] = int(fields['days'])
            super().effect([node], scope, prev)

    def advance(self, days=1):
        for _ in range(days):
            for side in self.country, self.rebel:
                for key, store in ((WEEK, 'vars'), (PARTNER, 'vars'), (HOLD, 'modifiers')):
                    if key in side[store]:
                        side['duration'][key] -= 1
                        if side['duration'][key] == 0:
                            del side[store][key]
            if self.pending:
                assert self.pending == 1
                self.pending = 0
                self.scopes = {'root': self.country}
                if self.condition(field(reunion.HOOKS[CHECK], 'trigger'), self.country):
                    self.effect(field(reunion.HOOKS[CHECK], 'effect'), self.country)


class PreparationTests(unittest.TestCase):
    def setUp(self):
        for namespace, entries in ((EFFECTS, reunion.REUNION), (TRIGGERS, reunion.BOUND)):
            p = patch.dict(namespace, entries)
            p.start()
            self.addCleanup(p.stop)

    def prepare(self, backed=False, early=True, before=None):
        with patch.object(dynasty, 'ClaimantRuntime', PreparationRuntime):
            rt, _, _, left, right = muster.MusterBehaviour().case(back_prince=backed)
        g = rt.country
        g.update(player=False, states=[left])
        war, rt.rebel = dynasty.split(rt, native_rebel_states=[right])
        for side in g, rt.rebel:
            # Recruitment and allocation are engine inputs. Split each service into its own army.
            side['any_military_formation'] = []
            for building in side['vars']['sb_court_muster_state_scope']['buildings']:
                if building['type'] in ('building_barrack', 'building_sb_court_muster'):
                    army = dict(is_army=True, organization_target=100, organization=10)
                    side['any_military_formation'].append(army)
                    building['state'] = side['vars']['sb_court_muster_state_scope']
                    army['any_combat_unit'] = [
                        dict(building=building, manpower=1, type=IRREGULAR, mobilization=0)
                        for _ in range(int(building['level']))]
        if before:
            before(rt.rebel, rt.rebel['any_military_formation'][0])
        rt.scopes = {'root': {'id': 'foreign', 'vars': {}}}
        rt.play = rt.prepare(rt.rebel, war, early)
        return rt

    def assert_hold(self, rt, active):
        for side in rt.country, rt.rebel:
            self.assertEqual(active, HOLD in side['modifiers'])
            self.assertEqual(active, PARTNER in side['vars'])
        self.assertEqual(int(active), getattr(rt, 'pending', 0))

    def test_release_checks_both_services_and_all_armies_on_both_choices_and_hook_orders(self):
        for backed in (True, False):
            for early in (True, False):
                rt = self.prepare(backed, early)
                rt.advance(6)
                self.assert_hold(rt, True)
                slow = rt.rebel['any_military_formation'][-1]
                late = slow['any_combat_unit'][-1]
                late['manpower'] = 0
                rt.advance()
                self.assert_hold(rt, True)
                late['manpower'] = 1
                slow['organization_target'] = 99
                rt.advance(7)
                self.assert_hold(rt, True)
                slow['organization_target'] = 100
                rt.advance(7)
                self.assert_hold(rt, False)
                for side in rt.country, rt.rebel:
                    self.assertEqual({dynasty.AI_MUSTER}, dynasty.war_modifiers(side))
                    self.assertTrue(all(a['organization'] == 10 for a in side['any_military_formation']))

    def test_no_frontier_force_restoration_or_strategy_during_the_muster(self):
        rt = self.prepare()
        g = rt.country
        g.update(id='ZUL', is_active_in_diplomatic_play=True)
        restore = definitions('common/scripted_effects/sb_frontier_force_effects.txt')['sb_restore_ai_frontier_force_floor']
        eligible = dynasty.HISTORY['sb_frontier_ai_force_floor_eligible']
        with patch.dict(dynasty.HISTORY, sb_frontier_artificial_assistance_enabled=[('always', '=', 'yes')]):
            for active in (True, False):
                if not active:
                    rt.run('sb_court_demobilise_dynastic_muster')
                for gate in (field(field(restore, 'if'), 'limit'), eligible):
                    self.assertEqual(not active, rt.condition(gate, g))

    def test_no_extension_for_empty_army_or_repeat_binding(self):
        rt = self.prepare()
        rt.country['any_military_formation'][-1]['any_combat_unit'].clear()
        rt.advance(41)
        self.assert_hold(rt, True)
        rt.run('sb_court_bind_reunion_play', rt.play)
        rt.advance()
        self.assert_hold(rt, False)
        self.assertNotIn('sb_court_fresh_muster_var', rt.country['vars'])

    def test_player_switches_conflicts_and_mobilization_interrupt_the_hold(self):
        for mode in ('control', 'ally', 'war', 'invalid', 'missing', 'early', 'second', 'progress', 'upgrade'):
            with self.subTest(mode=mode):
                rt = self.prepare()
                army = rt.rebel['any_military_formation'][0]
                if mode == 'control':
                    rt.country['player'] = True
                elif mode == 'ally':
                    rt.play['any_scope_initiator_ally'] = [dict(player=True)]
                elif mode == 'war':
                    rt.play['war'] = {'any_war_participant': []}
                    rt.run('sb_court_reconcile_dynastic_supply', rt.rebel)
                    self.assertNotIn(HOLD, rt.country['modifiers'])
                elif mode == 'invalid':
                    del rt.rebel['vars']['sb_court_dynastic_opponent_scope']
                elif mode == 'missing':
                    del rt.country['vars']['sb_court_dynastic_opponent_scope']
                elif mode == 'early':
                    del rt.country['modifiers'][HOLD]
                elif mode == 'second':
                    rt.plays.append(dict(initiator=rt.rebel, target={'id': 'foreign'}))
                elif mode == 'progress':
                    army['any_combat_unit'][0]['mobilization'] = .01
                else:
                    army['any_combat_unit'][0]['type'] = 'unit_type:combat_unit_type_line_infantry'
                rt.advance()
                self.assert_hold(rt, False)
                if mode in ('control', 'ally'):
                    for side in rt.country, rt.rebel:
                        self.assertEqual({dynasty.PROVISIONS, dynasty.SUSPENSION}, dynasty.war_modifiers(side))
                        self.assertIn('sb_court_dynastic_player_involved_var', side['vars'])

    def test_no_start_for_player_mixed_mobilising_or_busy_side(self):
        for before in (lambda c, a: c.update(player=True), lambda c, a: c.update(is_at_war=True),
                       lambda c, a: a.update(is_mobilized=True),
                       lambda c, a: a['any_combat_unit'][0].update(mobilization=.01),
                       lambda c, a: a['any_combat_unit'][0].update(type='unit_type:combat_unit_type_hussars')):
            self.assert_hold(self.prepare(before=before), False)
