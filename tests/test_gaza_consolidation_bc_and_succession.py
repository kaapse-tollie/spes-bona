"""Source contracts for Gaza. Native movement, Pop rounding and succession delivery need DP replay."""
from decimal import Decimal, ROUND_DOWN
from itertools import product
import json
import re
import unittest
from unittest.mock import patch

from tests.je_outcomes import outcome_nodes
from tests.test_colonial_government_and_bst_raids import PatchRuntime
from tests.test_nguni_formation import NguniRuntime, REWARD
from tests.test_not_grouping import walk
from tests.test_v022b_pillars_1_to_3 import direct, nested
from tests.test_zulu_court_politics import EFFECTS, TRIGGERS, VALUES, definitions
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import GAME, ROOT
from tools.check_override_inventory import localization_keys
from tools.validate import localization_review_classifications


def gaza_definitions(path):
    return {k: v for k, v in definitions(path).items() if k.startswith('sb_gaza_')}


LM, NORTH = 's:STATE_LOURENCO_MARQUES', 's:STATE_ZAMBEZIA'
JOURNAL = 'je_sb_consolidating_gaza'
HISTORY = field(block('common/history/countries/gza - gaza.txt', 'COUNTRIES'), 'c:GZA')
OPENING = [n for n in HISTORY if n[0] in ('add_journal_entry', 'set_variable', 'add_modifier')]
STARTUP = definitions('common/on_actions/sb_startup_on_action_handlers.txt')
DAY_ZERO = field(field(STARTUP['sb_on_game_started'], 'effect'), 'c:GZA')
AFTER_LOBBY = field(field(STARTUP['sb_on_game_started_after_lobby'], 'effect'), 'c:GZA')
MONTHLY = block('common/scripted_effects/sb_eastern_sphere_effects.txt', 'sb_eastern_sphere_monthly_housekeeping')
REGIONAL_CLEANUP = [n for n in MONTHLY if n[0] in (LM, NORTH)]
JE = block('common/journal_entries/1-09_sb_eastern_sphere.txt', JOURNAL)
PULSE = field(field(JE, 'on_monthly_pulse'), 'effect')
EVENTS = {n: block('events/sb_gaza_events.txt', f'sb_gaza.{n:03}') for n in (1, 10, 20, 30, 40, 50, 90, 95)}
S2 = {n: block('events/sb_gaza_succession_events.txt', f'sb_gaza_succession.{n:03}')
      for n in (90, 100, 101, 102, 110, 111, 112, 113, 120)}
SUCCESSION_JE = 'je_sb_gaza_succession'
CRISIS = block('common/journal_entries/1-09_sb_eastern_sphere.txt', SUCCESSION_JE)
PREFERENCE = 'sb_gaza_founder_preference_var'
PREP = 'sb_gaza_dynastic_war_prep_var'
ACTIVE = 'sb_gaza_dynastic_war_active_var'
RESULT = 'sb_gaza_102_resolved_var'
REWORK = 'sb_gaza_succession_rework_var'
MONTH = 'sb_gaza_succession_month_var'
BARS = ('sb_gaza_succession_suppression_bar', 'sb_gaza_succession_peril_bar')
PROGRESS = definitions('common/scripted_progress_bars/sb_gaza_succession_progress_bars.txt')
FOUNDER_EVENTS = [dict(id='sb_gaza_succession.090', years='17', popup='yes'),
                  dict(id='sb_gaza_succession.100', years='22', popup='yes')]
GATES = gaza_definitions('common/scripted_triggers/sb_eastern_sphere_triggers.txt')
HELPERS = gaza_definitions('common/scripted_effects/sb_eastern_sphere_effects.txt')
SUCCESSION = definitions('common/scripted_effects/sb_gaza_succession_effects.txt')
SUCCESSION.update(definitions('common/scripted_effects/sb_gaza_supply_effects.txt'))
SUCCESSION.update(definitions('common/scripted_effects/sb_gaza_mawewe_effects.txt'))
GATES.update(gaza_definitions('common/scripted_triggers/sb_gaza_supply_triggers.txt'))
FUNDING = definitions('common/decisions/sb_gaza_supply_decisions.txt')
INVOLVEMENT = [('sr:region_southern_africa', 1000), ('sr:region_east_africa', 1000)]
SUPPLY_PULSE = field(field(CRISIS, 'on_monthly_pulse'), 'effect')
HOOKS = definitions('common/on_actions/sb_gaza_succession_on_actions.txt')
BUTTONS = definitions('common/scripted_buttons/sb_gaza_buttons.txt')
SUCCESSION_BUTTONS = {k: v for k, v in BUTTONS.items() if k.startswith('sb_gaza_succession_')}
MODS = gaza_definitions('common/static_modifiers/sb_eastern_sphere_modifiers.txt')
MODS.update(definitions('common/static_modifiers/sb_gaza_succession_modifiers.txt'))
SCRIPT_VALUES = definitions('common/script_values/sb_gaza_values.txt')
MARKER = 'cu:sb_raid_transfer'
LOCK = 'sb_gaza_stage_1_incorporation_lock'
RESERVATION = 'sb_gaza_event_cooldown_var'
GRACE = 'sb_gaza_consolidation_grace_var'
GRIEVANCE = 'sb_gaza_clandestine_grievance'
REGIMENTS = 'sb_gaza_nguni_dominated_regiments'
ENTHUSIASM = 'sb_gaza_minority_enthusiasm'
ACTIVISM = 'sb_gaza_consolidation_activism'
SURGE = 'sb_gaza_opening_activism_surge'
LAUNCHED = 'sb_gaza_movements_launched_var'
MINORITIES = ('cu:tsonga', 'cu:shona', 'cu:sena', 'cu:cuwabo', 'cu:chewa')
ARMY = 'active_law:lawgroup_army_model'
AMABUTHO = 'law_type:law_sb_amabutho_system'
BULLHORN = 'amendment_sb_bullhorn_tactics'
FOUNDER = 'sb_gaza_soshangane_scope'
PROTECTION = 'sb_gaza_soshangane_immortal_owned_var'
EXPIRY = 'sb_gaza_expire_founder_protection'


class GazaRuntime(PatchRuntime):
    """Reuse the BST Pop fixture and court interpreter. Tests drive pulses and native callbacks."""

    def __init__(self):
        super().__init__([])
        self.refs = {}
        self.local_vars = {}
        self.date = (1836, 1, 1)
        self.country = self.scopes['root'] = dict(
            id='GZA', vars={}, states=[], movements=[], journal_entries=set(), modifiers={}, primaries={'cu:shangaan'},
            gold_reserves=20000, gold_reserves_limit=40000, country_has_monarchy_law=True,
            radical_fraction=0, loyalist_fraction=0,
            is_ai=False, in_default=False, credit=30000, principal=0,
            law='law_type:law_legacy_slavery', neighbours=[], queue=[], characters=[])
        self.country[ARMY] = dict(type=AMABUTHO, amendments={})
        self.country['ig:ig_armed_forces'] = {'id': 'armed_forces'}
        self.founder = self.country['ruler'] = self.character('GZA_soshangane')
        self.lm = self.country['capital'] = self.state(self.country, LM, 'tsonga', 'shona', 'shangaan')
        self.north = self.state(self.country, NORTH, 'shona', 'sena', 'ngoni')
        self.por = self.refs['c:POR'] = dict(id='POR', alive=True, states=[], vars={}, gold_reserves=20000,
                                         credit=0, principal=0, in_default=False, is_ai=False, queue=[])
        self.state(self.por, LM)
        self.refs[LM]['homelands'] = {'cu:shangaan'}
        self.fervor = {'cu:shangaan': 34}
        # A country JE with an inactive trigger already has a record at startup,
        # even when the trigger itself is false.
        self.country['inactive_journal_entries'] = {SUCCESSION_JE} if direct(CRISIS, 'is_shown_when_inactive') else set()
        self.bars = {}
        self.succession_attempts = []
        self.trace = []
        self.culture_changes = []
        self.arrival_size = None
        self.raid_draw = 6  # Use the longest interval in the multi-episode regression.
        self.reject_ruler = None

    def character(self, template):
        character = dict(template=template, vars={}, owner=self.country, alive=True, is_immortal=False,
                         careers={}, culture='cu:shangaan')
        self.country['characters'].append(character)
        return character

    def state(self, owner, region, *cultures):
        state = dict(owner=owner, state_region=region, vars={}, modifiers={}, pops=[], is_incorporated=False,
                     turmoil=0, obstinance=0, cultures=['cu:' + c for c in cultures])
        owner['states'].append(state)
        self.refs.setdefault(region, {'states': []})['states'].append(state)
        return state

    def transfer(self, state, owner):
        state['owner']['states'].remove(state)
        state['owner'] = owner
        owner['states'].append(state)

    def sink(self, tag='MNC', region='s:STATE_ZAMBEZI'):
        owner = dict(id=tag, states=[], is_country_type='decentralized', law='law_type:law_debt_slavery')
        state = self.state(owner, region)
        state.update(state_population=100000, neighbours=[self.north, self.lm],
                     buildings=[dict(is_subsistence_building=True, percent=0.97)])
        self.country['neighbours'].append(state)
        return state

    def movement(self, culture, kind='movement_cultural_minority', activism=0):
        movement = dict(type=kind, culture=culture, vars={}, modifiers={}, political_movement_radicalism=activism)
        self.country['movements'].append(movement)
        return movement

    def ref(self, key, scope, prev=None):
        if key.startswith(('cd:', 'movement_type:')):
            return key
        if key == 'root':
            return self.scopes['root']
        if key == 'je:' + SUCCESSION_JE:
            return self.bars if SUCCESSION_JE in scope['journal_entries'] else None
        if key.startswith('"je:je_sb_gaza_succession.scripted_bar_progress('):
            return self.bars[key.split('(')[1].split(')')[0]]
        if key.startswith('"scripted_bar_progress('):
            return scope[key.split('(')[1].split(')')[0]]
        if key == 'state_region':
            return self.refs[scope['state_region']]
        if key.startswith('local_var:'):
            return self.local_vars[key[10:]]
        if key.startswith(('c:', 's:')):
            return self.refs.get(key)
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        collections = {'any_scope_character': 'characters', 'any_neighbouring_state': 'neighbours', 'any_scope_building': 'buildings',
                       'any_political_movement': 'movements'}
        for node in nodes:
            key, op, value = node
            if key == 'any_scope_state' and direct(value, 'count'):
                (count,) = value
                ok = self.condition([count], {'count': len(scope['states'])})
            elif key in ('is_revolutionary', 'is_secessionist', 'has_revolution', 'is_interest_group_leader'):
                ok = scope.get(key, False) == (value == 'yes')
            elif key == 'any_civil_war':
                wars = scope.get('wars', [])
                checks = [self.condition([n for n in value if n[0] != 'count'], w, scope) for w in wars]
                ok = all(checks) if direct(value, 'count') == ['all'] else any(checks)
            elif key == 'is_civil_war_type':
                ok = scope['type'] == value
            elif key in collections:
                ok = any(self.condition(value, item, scope) for item in scope[collections[key]])
            elif key == 'game_date':
                date = tuple(map(int, value.split('.')))
                ok = {'>=': self.date >= date, '<': self.date < date}[op]
            elif key == 'hidden_trigger':
                ok = self.condition(value, scope, prev)
            elif key == 'has_game_rule':
                ok = value in scope['rules']
            elif key == 'state_region':
                ok = scope['state_region'] == value
            elif key == 'is_land_adjacent_to_state':
                ok = scope['id'] in self.ref(value, scope, prev).get('land_borders', ())
            elif key == 'has_state_in_state_region':
                ok = any(s['state_region'] == 's:' + value for s in scope['states'])
            elif key == 'has_cultural_community':
                ok = value in scope['cultures']
            elif key == 'strata':
                ok = scope['strata'] == value
            elif key == 'has_law' and value == AMABUTHO:
                ok = scope[ARMY]['type'] == value
            elif key == 'has_amendment':
                ok = value.removeprefix('amendment_type:') in scope['amendments']
            elif key == 'has_discrimination_trait':
                assert value == 'heritage_nguni'
                ok = scope in ('cu:ngoni', 'cu:shangaan', 'cu:shangaan_tsonga', 'cu:zulu', 'cu:xhosa',
                               'cu:swazi', 'cu:nguni', 'cu:ndebele')
            elif key == 'was_formed_from':
                ok = value in scope.get('history', ())
            elif key == 'is_homeland':
                ok = value in scope['homelands']
            elif key == 'has_employee_slots_filled':
                assert field(value, 'pop_type') == 'peasants'
                ok = self.condition([n for n in value if n[0] != 'pop_type'], scope)
            elif key in ('is_immortal', 'is_subsistence_building', 'country_has_monarchy_law', 'in_default', 'is_ai'):
                ok = scope[key] == (value == 'yes')
            elif key == 'is_heir_of_own_country':
                ok = (scope['owner'].get('heir') is scope) == (value == 'yes')
            elif key == 'is_ruler_of_any_country':
                ok = any(c.get('ruler') is scope for c in (self.country, self.por)) == (value == 'yes')
            elif key == 'remaining_career_length':
                role = field(value, 'role')
                ok = scope.get(role, False) and scope['careers'].get(role, 0) >= int(field(value, 'years'))
            elif key == 'has_inactive_journal_entry':
                ok = value in scope['inactive_journal_entries']
            elif key == 'is_template_used':
                ok = any(c['template'] == value for c in scope['characters'])
            else:
                ok = super().condition([node], scope, prev)
            if not ok:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            self.trace.append(key)
            if key == 'random_list':
                assert [weight for weight, _, _ in value] == ['1'] * 7
                self.effect(value[self.raid_draw][2], scope, prev)
            elif key in ('every_scope_state', 'every_scope_culture', 'every_scope_character',
                         'ordered_neighbouring_state', 'random_scope_character'):
                pool = {'every_scope_state': 'states', 'every_scope_culture': 'cultures', 'every_scope_character': 'characters',
                        'ordered_neighbouring_state': 'neighbours', 'random_scope_character': 'characters'}[key]
                args = {k: v for k, _, v in value}
                items = [s for s in scope[pool] if self.condition(args.get('limit', []), s, scope)]
                if key == 'ordered_neighbouring_state':
                    order = args['order_by']
                    assert args['position'] == '0'
                    assert items or args.get('check_range_bounds') == 'no'
                    items = sorted(items, key=lambda s: self.calc(order, s, scope) if isinstance(order, list)
                                   else self.ref(order, s, scope), reverse=True)[:1]
                elif key == 'random_scope_character':
                    items = items[:1]
                for item in items:
                    self.effect([n for n in value if n[0] not in ('limit', 'order_by', 'position', 'check_range_bounds')], item, scope)
            elif key in ('random_civil_war', 'every_civil_war', 'random_political_movement', 'every_interest_group'):
                pool = {'random_political_movement': 'movements', 'every_interest_group': 'igs'}.get(key, 'wars')
                limit = dict((k, v) for k, _, v in value).get('limit', [])
                for item in scope.get(pool, []):
                    if self.condition(limit, item, scope):
                        self.effect([n for n in value if n[0] != 'limit'], item, scope)
                        if key.startswith('random_'):
                            break
            elif key == 'add_ideology':
                scope['ideology'] = value
            elif key == 'remove_ideology':
                assert scope.pop('ideology') == value
            elif key == 'add_civil_war_progress':
                scope['civil_war_progress'] += int(value)
            elif key == 'set_character_as_ruler':
                owner = scope['owner']
                previous = owner.get('ruler')
                if scope is self.reject_ruler:
                    continue
                owner['ruler'] = scope
                with patch.dict(self.scopes, root=scope, previous=previous):
                    self.effect(field(HOOKS['sb_gaza_on_ruler_selected'], 'effect'), scope)
            elif key == 'transfer_character':
                scope['owner'] = self.ref(value, scope, prev)
            elif key == 'exile_character':
                scope['is_in_exile_pool'] = value == 'yes'
            elif key == 'clean_up_exile_character_roles':
                assert scope['is_in_exile_pool']
            elif key == 'remove_character_role':
                scope[value] = False
            elif key == 'add_radicals':
                scope['radicals'] = float(field(value, 'value'))
            elif key == 'ordered_scope_pop':
                super().effect([(key, '=', [n for n in value if n[0] != 'check_range_bounds'])], scope, prev)
            elif key == 'move_partial_pop' and self.arrival_size is not None:
                # Supply a native short delivery without bypassing the script's marking or confirmation.
                assert 0 <= self.arrival_size <= int(field(value, 'population')) == 1000
                if self.arrival_size:
                    move = [(k, op, str(self.arrival_size) if k == 'population' else v) for k, op, v in value]
                    super().effect([(key, '=', move)], scope, prev)
            elif key == 'add_primary_culture':
                scope['primaries'].add(value)
            elif key == 'remove_primary_culture':
                scope['primaries'].remove(value)
                assert scope['primaries']
            elif key == 'set_fervor':
                self.fervor[scope] = self.fervor[value.removesuffix('.culture_current_fervor')]
            elif key == 'add_homeland':
                scope['homelands'].add(value)
            elif key == 'remove_homeland':
                scope['homelands'].remove(value)
            elif key == 'change_character_culture':
                scope['culture'] = value
            elif key == 'every_scope_pop' and scope is self.country:
                super().effect([node], {'pops': [p for s in scope['states'] for p in s['pops']]}, prev)
            elif key == 'change_pop_culture':
                amount = field(value, 'value')
                state = scope['state']
                target = self.ref(field(value, 'target'), scope)
                if amount == '1':
                    size = scope['total_size']
                    super().effect([node], scope, prev)
                else:
                    if amount in SCRIPT_VALUES:
                        formula = SCRIPT_VALUES[amount]
                        fraction = (Decimal(field(formula, 'value')) / scope[field(formula, 'divide')]).quantize(
                            Decimal('0.00001'), rounding=ROUND_DOWN)
                        fraction = min(fraction + Decimal(field(formula, 'add')), Decimal(field(formula, 'max')))
                    else:
                        fraction = Decimal(amount)
                    # The two population components truncate independently.
                    workforce, dependants = scope.pop('split')
                    assert workforce + dependants == scope['total_size']
                    size = int(workforce * fraction) + int(dependants * fraction)
                    scope['total_size'] -= size
                    if not scope['total_size']:
                        state['pops'].remove(scope)
                    if size:
                        self.add_pop(state, size, target, scope['is_pop_type'])
                self.culture_changes.append((state['state_region'], scope['culture'], target, size))
            elif key in ('prev', 'capital', 'root', 'state_region', ARMY) or key.startswith(('s:', 'c:')):
                self.effect(value, self.ref(key, scope, prev), scope)
            elif key == 'je:' + SUCCESSION_JE:
                journal = self.ref(key, scope)
                if journal is not None:
                    self.effect(value, journal, scope)
            elif key == 'add_progress':
                name = field(value, 'name')
                scope[name] = min(100, max(0, scope[name] + float(field(value, 'value'))))
            elif key == 'add_involvement':
                scope.setdefault('involvement', []).append((field(value, 'strategic_region'), int(field(value, 'value'))))
            elif key == 'add_amendment':
                amendment = field(value, 'type')
                assert amendment not in scope['amendments']
                scope['amendments'][amendment] = self.ref(field(value, 'sponsor'), scope, prev)
            elif key == 'trigger_event':
                scope.setdefault('queue', []).append({k: v for k, _, v in value})
            elif key == 'add_journal_entry':
                journal = field(value, 'type')
                if journal == SUCCESSION_JE:
                    self.succession_attempts.append((scope['vars'].get(REWORK), scope['vars'].get(MONTH)))
                if journal in scope['journal_entries'] or journal in scope.get('inactive_journal_entries', set()):
                    continue
                scope['journal_entries'].add(journal)
                if journal == SUCCESSION_JE:
                    for immediate in direct(CRISIS, 'immediate'):
                        self.effect(immediate, scope)
                    self.bars.update(dict.fromkeys(direct(CRISIS, 'scripted_progress_bar'), 0))
            elif key == 'set_local_variable':
                self.local_vars[field(value, 'name')] = self.ref(field(value, 'value'), scope, prev)
            elif key == 'change_local_variable':
                self.local_vars[field(value, 'name')] += self.ref(field(value, 'add'), scope, prev)
            elif key == 'add_modifier':
                name = field(value, 'name')
                modifiers = scope.setdefault('modifiers', {})
                assert name not in modifiers, f'duplicate grant of {name}'
                durations = {k: int(v) for k, _, v in value if k in ('years', 'months')}
                if not durations:
                    assert name in ('sb_gaza_claimant_mobilisation', 'sb_gaza_claimant_sponsorship', 'sb_gaza_civil_war_victor')
                modifiers[name] = 12 * durations['years'] if 'years' in durations else durations.get('months', -1)
            elif key in ('add_acceptance', 'add_radicals_in_state', 'add_loyalists_in_state', 'change_relations'):
                target = {'add_acceptance': 'target', 'change_relations': 'country'}.get(key, 'culture')
                actor = self.ref(field(value, target), scope, prev)
                target_id = actor['id'] if isinstance(actor, dict) else actor
                scope.setdefault(key, []).append((target_id, float(field(value, 'value'))))
            elif key == 'create_political_movement':
                if field(value, 'type') == 'movement_sb_gaza_succession':
                    scope['movements'].append(dict(type=field(value, 'type'), owner=scope, vars={}, modifiers={}))
                else:
                    scope['movements'].append(dict(type=field(value, 'type'), culture=field(value, 'culture'),
                                                   vars={}, modifiers={}, political_movement_radicalism=0))
            elif key == 'recalculate_pop_ig_support':
                assert value == 'yes' and scope is self.country
                assert JOURNAL in scope['journal_entries'] or PREP in scope['vars']
            elif key == 'set_capital':
                scope['capital'], = [s for s in scope['states'] if s['state_region'] == 's:' + value]
            elif key == 'set_state_type':
                assert value == 'incorporated'
                scope['is_incorporated'] = True
            elif key == 'set_character_immortal':
                scope['is_immortal'] = value == 'yes'
            elif key == 'create_character':
                prince = self.scopes[field(value, 'save_scope_as')] = self.character(field(value, 'template'))
                for callback in direct(value, 'on_created'):
                    self.effect(callback, prince, scope)
            elif key == 'add_character_role':
                scope[value] = True
                scope[key] = value
            elif key == 'set_career_length':
                role = field(value, 'role')
                assert scope.get(role), 'career set before the role was assigned'
                scope['careers'][role] = int(field(value, 'years'))
            elif key in ('add_devastation', 'custom_tooltip', 'sb_boost_firearms_progress_10'):
                scope[key] = value
            else:
                super().effect([node], scope, prev)

    def answer(self, event, choice=0):
        option = direct(event, 'option')[choice]
        # A held option may have lost its trigger. Exercise the execution guard independently.
        metadata = ('name', 'default_option', 'ai_chance', 'trigger', 'show_as_unavailable')
        self.effect([n for n in option if n[0] not in metadata], self.country)

    def advance_bars(self):
        journal = {'owner': self.country}
        for bar in BARS:
            for key, _, body in self.branches(field(PROGRESS[bar], 'monthly_progress'), journal):
                if key == 'progress_condition':
                    if not self.condition(field(body, 'limit'), journal):
                        continue
                    body = field(body, 'add')
                else:
                    assert key == 'add'
                self.bars[bar] = min(100, self.bars[bar] + self.calc(body, journal))

    def open_journal(self):
        self.effect(OPENING, self.country)
        self.effect(DAY_ZERO, self.country)
        self.effect(field(EVENTS[1], 'immediate'), self.country)
        self.answer(EVENTS[1])

    def description(self, event, section='desc'):
        for key, _, branch in field(field(event, section), 'first_valid'):
            if key == 'desc':
                return branch
            if self.condition(field(branch, 'trigger'), self.country):
                return field(branch, 'desc')


class GazaTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for registry, scripts in ((TRIGGERS, GATES), (EFFECTS, HELPERS | SUCCESSION), (VALUES, SCRIPT_VALUES)):
            overrides = patch.dict(registry, scripts)
            overrides.start()
            cls.addClassCleanup(overrides.stop)

    def setUp(self):
        self.rt = GazaRuntime()
        self.gaza = self.rt.country
        self.lm, self.north = self.rt.lm, self.rt.north

    def modifier(self, name, **values):
        self.assertEqual(values, {k: v for k, _, v in MODS[name] if k != 'icon'}, name)


class ClandestineTransferTests(GazaTestCase):
    def test_isolated_repeat_raid_preserves_donor_identity_and_counts_only_new_arrivals(self):
        for delivered in (0, 899, 900, 1000):
            with self.subTest(delivered=delivered):
                rt = GazaRuntime()
                rt.open_journal()
                g = rt.country
                g['vars'].update(sb_gaza_020_fired_var=1, sb_gaza_compact_tributary_var=1)
                rt.add_pop(rt.lm, 4000, 'cu:tsonga', 'peasants')
                donor, = rt.lm['pops']
                dest = rt.sink()
                rt.add_pop(dest, 600, 'cu:shona', 'peasants')
                movement = g['movements'][0]
                for raid, arrivals in enumerate((1000, delivered)):
                    # The second popup has fresh scopes and the earlier grievance has expired.
                    rt.scopes = {'root': g}
                    rt.local_vars.clear()
                    rt.culture_changes.clear()
                    rt.lm['add_radicals_in_state'].clear()
                    movement['modifiers'].pop(GRIEVANCE, None)
                    g['vars'][RESERVATION] = 50
                    rt.arrival_size = arrivals
                    rt.effect(field(EVENTS[50], 'immediate'), g)
                    rt.answer(EVENTS[50])
                    self.assertIs(donor, rt.lm['pops'][0])
                    self.assertEqual(('cu:tsonga', 4000 - raid * 1000 - arrivals),
                                     (donor['culture'], donor['total_size']))
                    self.assertEqual([
                        (dest['state_region'], 'cu:tsonga', MARKER, arrivals),
                        (dest['state_region'], MARKER, 'cu:tsonga', arrivals),
                    ] if arrivals else [], rt.culture_changes)
                    self.assertEqual([('cu:shona', 'peasants', 600), ('cu:tsonga', 'slaves', raid * 1000 + arrivals)],
                                     [(p['culture'], p['is_pop_type'], p['total_size']) for p in dest['pops']])
                    self.assertEqual(arrivals, rt.local_vars['sb_gaza_arrived_slaves'])
                    confirmed = arrivals >= 900
                    self.assertEqual(confirmed, 'sb_gaza_confirmed_arrival' in rt.scopes)
                    self.assertEqual(confirmed, bool(rt.lm['add_radicals_in_state']))
                    self.assertEqual(12 if confirmed else None, movement['modifiers'].get(GRIEVANCE))

    def test_occupied_sink_marks_a_fraction_with_independent_workforce_and_dependant_floors(self):
        self.assertEqual([('value', '=', '1010'), ('divide', '=', 'total_size'),
                          ('add', '=', '0.00001'), ('max', '=', '1')],
                         SCRIPT_VALUES['sb_gaza_captive_transfer_fraction'])
        # A numerator of 1,000 plus one fixed-point unit still loses a person at 251 + 750.
        old = 1000 * 100000 // 1001 + 1
        self.assertEqual(999, 251 * old // 100000 + 750 * old // 100000)
        for total, workforce, marked in ((1000, 250, 1000), (1001, 251, 1001), (1500, 375, 1009),
                                         (16904, 4226, 1009), (444487, 111122, 1013)):
            with self.subTest(total=total):
                rt = GazaRuntime()
                rt.open_journal()
                g = rt.country
                g['vars'][RESERVATION] = 50
                rt.add_pop(rt.lm, total, 'cu:tsonga', 'peasants')
                rt.lm['pops'][0]['split'] = (workforce, total - workforce)
                dest = rt.sink()
                rt.add_pop(dest, 2000, 'cu:tsonga', 'peasants')
                rt.add_pop(dest, 100, 'cu:tsonga', 'slaves')
                resident = dest['pops'][0]
                rt.effect(field(EVENTS[50], 'immediate'), g)
                rt.answer(EVENTS[50])
                self.assertEqual((LM, 'cu:tsonga', MARKER, marked), rt.culture_changes[0])
                self.assertGreaterEqual(rt.culture_changes[0][-1], 1000)
                remainder = [(LM, MARKER, 'cu:tsonga', marked - 1000)] if marked > 1000 else []
                self.assertEqual(remainder + [(dest['state_region'], MARKER, 'cu:tsonga', 1000)],
                                 rt.culture_changes[1:])
                self.assertIs(resident, dest['pops'][0])
                self.assertEqual([('cu:tsonga', 'peasants', 2000), ('cu:tsonga', 'slaves', 1100)],
                                 [(p['culture'], p['is_pop_type'], p['total_size']) for p in dest['pops']])
                self.assertEqual([('cu:tsonga', total - 1000)] if total > 1000 else [],
                                 [(p['culture'], p['total_size']) for p in rt.lm['pops']])
                self.assertEqual(1000, rt.local_vars['sb_gaza_arrived_slaves'])
                self.assertIs(g, rt.scopes['sb_gaza_confirmed_arrival'])

    def test_arrival_sums_marked_slaves_before_restoration_and_gates_both_costs(self):
        transfer = HELPERS['sb_gaza_execute_clandestine_transfer']
        sink = field(transfer, 'scope:sb_gaza_sink')
        # Supply possible native results immediately after change_poptype, including split Pops.
        self.assertEqual('pop_type:slaves', field(sink[0][2], 'change_poptype'))
        for culture, job, sizes, expected in (
            (MARKER, 'slaves', (), False), (MARKER, 'slaves', (0,), False),
            (MARKER, 'slaves', (1,), False), (MARKER, 'slaves', (500, 399), False),
            (MARKER, 'slaves', (900,), True), (MARKER, 'slaves', (999,), True),
            (MARKER, 'slaves', (500, 500), True), (MARKER, 'slaves', (1000,), True),
            (MARKER, 'peasants', (1000,), False), ('cu:tsonga', 'slaves', (1000,), False),
        ):
            with self.subTest(culture=culture, job=job, sizes=sizes):
                rt = GazaRuntime()
                rt.open_journal()
                rt.country['vars']['sb_gaza_compact_tributary_var'] = 1
                rt.trace.clear()
                rt.lm['add_radicals_in_state'].clear()
                dest = rt.sink()
                rt.scopes.update(sb_gaza_sink=dest, sb_gaza_donor=rt.lm, sb_gaza_original_culture='cu:tsonga')
                dest['pops'] = [dict(culture=culture, is_pop_type=job, total_size=n, state=dest) for n in sizes]
                rt.effect(sink[1:], dest)
                rt.effect(transfer[transfer.index(('scope:sb_gaza_sink', '?=', sink)) + 1:], rt.country)
                self.assertNotIn(MARKER, [p['culture'] for p in dest['pops']])
                self.assertIs(rt.country if expected else None, rt.scopes.get('sb_gaza_confirmed_arrival'))
                self.assertEqual([('cu:tsonga', .005), ('cu:shona', .005)] if expected else [],
                                 rt.lm['add_radicals_in_state'])
                self.assertEqual(int(expected), rt.trace.count('add_modifier'))
                self.assertEqual([('cu:tsonga', 12)] if expected else [],
                                 [(m['culture'], m['modifiers'][GRIEVANCE]) for m in rt.country['movements']
                                  if GRIEVANCE in m['modifiers']])

    def test_raid_previews_tributary_grievance_but_grants_it_only_on_arrival(self):
        event = EVENTS[50]
        self.assertEqual('sb_gaza.050.d', field(event, 'desc'))
        self.assertEqual([('sb_gaza_prepare_clandestine_raid', '=', 'yes')], field(event, 'immediate'))
        option, = direct(event, 'option')
        live = field(option, 'if')
        self.assertEqual(['sb_gaza_050_raid_transfer_tt', 'sb_gaza_050_raid_radicals_tt'], direct(live, 'custom_tooltip'))
        self.assertEqual([[('sb_gaza_execute_clandestine_transfer', '=', 'yes')]], direct(live, 'hidden_effect'))
        preview = field(live, 'if')
        tributary = [('has_variable', '=', 'sb_gaza_compact_tributary_var')]
        self.assertEqual(tributary, field(preview, 'limit'))
        self.assertEqual(['sb_gaza_050_raid_grievance_tt'], direct(preview, 'custom_tooltip'))
        self.assertNotIn(GRIEVANCE, str(option))
        transfer = HELPERS['sb_gaza_execute_clandestine_transfer']
        arrival, = [v for v in direct(transfer, 'if') if field(v, 'limit') == [('exists', '=', 'scope:sb_gaza_confirmed_arrival')]]
        compact = field(arrival, 'if')
        self.assertEqual(tributary, field(compact, 'limit'))
        movements = field(compact, 'every_political_movement')
        self.assertEqual(['scope:sb_gaza_original_culture'] * 2, list(nested(movements, 'culture')))
        grant = [('name', '=', GRIEVANCE), ('months', '=', '12')]
        self.assertEqual([grant], direct(movements, 'add_modifier'))
        self.assertEqual([grant], list(nested(transfer, 'add_modifier')))

    def test_held_raid_grievance_follows_the_actual_pop_after_reselection(self):
        for change_donor in (True, False):
            with self.subTest(change_donor=change_donor):
                rt = GazaRuntime()
                rt.open_journal()
                g = rt.country
                g['vars'].update(sb_gaza_020_fired_var=1, sb_gaza_compact_tributary_var=1, sb_gaza_event_cooldown_var=50)
                rt.add_pop(rt.lm, 2000, 'cu:tsonga', 'peasants')
                donor = rt.north if change_donor else rt.lm
                rt.add_pop(donor, 1000, 'cu:shona', 'peasants')
                dest = rt.sink()
                rt.effect(field(EVENTS[50], 'immediate'), g)
                self.assertIs(rt.lm, rt.scopes['sb_gaza_donor'])
                self.assertEqual('cu:tsonga', rt.scopes['sb_gaza_captive_culture'])
                rt.lm['pops'][0]['total_size'] = 999
                rt.answer(EVENTS[50])
                self.assertIs(donor, rt.scopes['sb_gaza_donor'])
                self.assertEqual(['cu:shona'], [p['culture'] for p in dest['pops']])
                self.assertEqual(['cu:shona'], [m['culture'] for m in g['movements'] if GRIEVANCE in m['modifiers']])

    def test_held_raid_reselects_a_lost_receiving_partition_only_with_a_live_route(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        g['vars'][RESERVATION] = 50
        rt.add_pop(rt.lm, 1000, 'cu:tsonga', 'peasants')
        dest = rt.sink(region=NORTH)
        rt.effect(field(EVENTS[50], 'immediate'), g)
        self.assertIs(dest, rt.scopes['sb_gaza_sink'])
        self.assertEqual('cu:tsonga', rt.scopes['sb_gaza_captive_culture'])
        self.assertNotIn('move_partial_pop', rt.trace)
        # A merger invalidates every saved reference to the receiving state.
        rt.refs[NORTH]['states'].remove(dest)
        g['neighbours'].remove(dest)
        rt.scopes = {name: obj for name, obj in rt.scopes.items() if obj is not dest}
        self.assertIs(rt.refs[NORTH], rt.scopes['sb_gaza_sink_region'])
        self.assertIs(rt.refs[LM], rt.scopes['sb_gaza_donor_region'])
        self.assertTrue(rt.condition(field(EVENTS[50], 'cancellation_trigger'), g))
        rt.answer(EVENTS[50])
        self.assertNotIn('move_partial_pop', rt.trace)
        self.assertEqual(50, g['vars'][RESERVATION])
        replacement = rt.sink()
        self.assertFalse(rt.condition(field(EVENTS[50], 'cancellation_trigger'), g))
        rt.answer(EVENTS[50])
        self.assertIs(replacement, rt.scopes['sb_gaza_sink'])
        self.assertIs(g, rt.scopes['sb_gaza_confirmed_arrival'])
        self.assertEqual([], dest['pops'])
        self.assertEqual(1000, replacement['pops'][0]['total_size'])

    def test_sink_priority_requires_adjacency_slavery_capacity_and_a_clean_donor(self):
        rt = self.rt
        rt.add_pop(self.lm, 1000, 'cu:tsonga', 'peasants')
        other = rt.sink('MSH')
        lower = rt.sink(region=NORTH)
        upper = rt.sink()
        for state in (other, lower, upper):
            self.assertTrue(rt.condition(GATES['sb_gaza_valid_captive_sink'], state))
        priority = SCRIPT_VALUES['sb_gaza_captive_sink_priority']
        self.assertEqual([0, 1, 2], [rt.calc(priority, s) for s in (other, lower, upper)])
        for target, change in (
            (upper, {'neighbours': [self.north]}), (upper, {'state_population': 99999}),
            (upper, {'pops': [{'culture': MARKER}]}), (upper['owner'], {'is_country_type': 'recognized'}),
            (upper['owner'], {'law': 'law_type:law_slavery_banned'}),
            (upper['buildings'][0], {'percent': 0.98}), (upper['buildings'][0], {'is_subsistence_building': False}),
            (self.lm, {'owner': rt.por}), (self.lm['pops'][0], {'total_size': 999}),
            (self.lm['pops'][0], {'culture': 'cu:ngoni'}), (self.lm['pops'][0], {'is_pop_type': 'slaves'}),
        ):
            with self.subTest(field=next(iter(change))), patch.dict(target, change):
                self.assertFalse(rt.condition(GATES['sb_gaza_valid_captive_sink'], upper))
        rt.add_pop(self.lm, 1, MARKER, 'peasants')
        self.assertFalse(rt.condition(GATES['sb_gaza_can_lose_captives'], self.gaza))

    def test_synchronous_transfer_restores_both_cultures_and_charges_only_the_donor(self):
        for rank, size, tributary in product(range(3), (1000, 2800), (False, True)):
            with self.subTest(rank=rank, size=size, tributary=tributary):
                rt = GazaRuntime()
                rt.open_journal()
                g = rt.country
                g['vars'][RESERVATION] = 50
                movement, other = g['movements']
                if tributary:
                    g['vars'].update(sb_gaza_020_fired_var=1, sb_gaza_compact_tributary_var=1)
                    movement['modifiers'][GRIEVANCE] = 3
                rt.add_pop(rt.lm, size, 'cu:tsonga', 'peasants')
                rt.add_pop(rt.lm, 4000, 'cu:shangaan', 'peasants')
                rt.add_pop(rt.north, 5000, 'cu:shona', 'peasants')
                sinks = [rt.sink('MSH'), rt.sink(region=NORTH), rt.sink()]
                for invalid in sinks[rank + 1:]:
                    invalid['owner']['law'] = 'law_type:law_slavery_banned'
                dest = sinks[rank]
                rt.add_pop(dest, 200, 'cu:tsonga', 'slaves')
                self.assertTrue(rt.condition(field(EVENTS[50], 'trigger'), g))
                rt.effect(field(EVENTS[50], 'immediate'), g)
                self.assertIs(dest, rt.scopes['sb_gaza_sink'])
                self.assertIs(rt.lm, rt.scopes['sb_gaza_donor'])
                self.assertEqual('cu:tsonga', rt.scopes['sb_gaza_captive_culture'])
                self.assertEqual(200, dest['pops'][0]['total_size'])
                self.assertEqual(3 if tributary else None, movement['modifiers'].get(GRIEVANCE))
                self.assertNotIn('move_partial_pop', rt.trace)
                rt.answer(EVENTS[50])
                self.assertEqual(tributary, g['custom_tooltip'] == 'sb_gaza_050_raid_grievance_tt')
                self.assertEqual([(p['culture'], p['is_pop_type'], p['total_size']) for p in dest['pops']],
                                 [('cu:tsonga', 'slaves', 1200)])
                self.assertEqual(size - 1000, sum(p['total_size'] for p in rt.lm['pops'] if p['culture'] == 'cu:tsonga'))
                self.assertNotIn(MARKER, [p['culture'] for s in g['states'] + sinks for p in s['pops']])
                self.assertEqual([('cu:tsonga', .005), ('cu:shona', .005)], rt.lm['add_radicals_in_state'][-2:])
                self.assertEqual([('cu:shona', .30), ('cu:sena', .30)], rt.north['add_radicals_in_state'])
                self.assertEqual(12 if tributary else None, movement['modifiers'].get(GRIEVANCE))
                self.assertNotIn(GRIEVANCE, other['modifiers'])
                rt.answer(EVENTS[50])
                self.assertEqual(1, rt.trace.count('move_partial_pop'))
                self.assertNotIn(RESERVATION, g['vars'])
                self.assertEqual((20000, {REGIMENTS: -1}, []), (g['gold_reserves'], g['modifiers'], g['queue']))
                self.assertNotIn('add_loyalists_in_state', rt.trace)
        self.modifier(GRIEVANCE, political_movement_radicalism_add='0.03')

    def test_tributary_grievance_targets_the_captured_culture_or_all_subject_minorities(self):
        for represented in (False, True):
            with self.subTest(represented=represented):
                rt = GazaRuntime()
                rt.open_journal()
                g = rt.country
                g['vars'].update(sb_gaza_020_fired_var=1, sb_gaza_compact_tributary_var=1, sb_gaza_event_cooldown_var=50)
                for culture in MINORITIES[2:]:
                    rt.movement(culture)
                rt.movement('cu:tonga')
                rt.movement('cu:sena', 'other')
                culture = 'cu:sena' if represented else 'cu:lomwe'
                rt.add_pop(rt.north, 2000, culture, 'peasants')
                rt.sink()
                rt.effect(field(EVENTS[50], 'immediate'), g)
                self.assertEqual(culture, rt.scopes['sb_gaza_captive_culture'])
                rt.answer(EVENTS[50])
                self.assertEqual([culture] if represented else list(MINORITIES),
                                 [m['culture'] for m in g['movements'] if m['modifiers'].get(GRIEVANCE) == 12])

    def test_abolition_and_direct_rule_prevent_transfer_even_after_reservation(self):
        self.rt.open_journal()
        self.rt.add_pop(self.lm, 1000, 'cu:tsonga', 'peasants')
        self.rt.sink()
        self.gaza['vars'][RESERVATION] = 50
        valid = field(EVENTS[50], 'trigger')
        self.assertTrue(self.rt.condition(valid, self.gaza))
        self.rt.effect(field(EVENTS[50], 'immediate'), self.gaza)
        with patch.dict(self.gaza, law='law_type:law_slavery_banned'):
            self.assertFalse(self.rt.condition(valid, self.gaza))
            self.rt.answer(EVENTS[50])
        self.gaza['vars'].update(sb_gaza_020_fired_var=1, sb_gaza_compact_direct_var=1)
        self.assertFalse(self.rt.condition(valid, self.gaza))
        self.rt.answer(EVENTS[50])
        self.assertNotIn('sb_gaza_execute_clandestine_transfer', self.rt.trace)
        self.assertNotEqual('sb_gaza_050_raid_grievance_tt', self.gaza.get('custom_tooltip'))
        self.assertFalse(any(GRIEVANCE in m['modifiers'] for m in self.gaza['movements']))
        self.assertEqual(50, self.gaza['vars'][RESERVATION])
        self.assertEqual(1000, self.lm['pops'][0]['total_size'])


class ConsolidationTests(GazaTestCase):
    def test_opening_lock_survives_january_and_held_intro_but_follows_eligibility(self):
        for month, case in product((1, 2), ('eligible', 'subject', 'dead', 'lost_lm', 'conquered',
                                           'failed', 'complete', 'stage_two', 'incorporated')):
            with self.subTest(month=month, case=case):
                rt = GazaRuntime()
                g = rt.country
                rt.date = (1836, 1, 1)
                rt.scopes['root'] = {'id': 'GBR', 'vars': {}}
                if case == 'stage_two':
                    g['vars']['sb_gaza_stage_2_active_var'] = 1
                rt.north['is_incorporated'] = case == 'incorporated'
                rt.effect(OPENING, g)
                rt.effect(DAY_ZERO, g)
                self.assertNotIn(LOCK, rt.lm['modifiers'])
                if case in ('stage_two', 'incorporated'):
                    self.assertNotIn(LOCK, rt.north['modifiers'])
                    continue
                self.assertEqual(-1, rt.north['modifiers'][LOCK])
                rt.date = (1836, month, 1)
                if month == 2:
                    rt.effect(field(EVENTS[1], 'immediate'), g)
                if case == 'subject':
                    g['overlord'] = rt.por
                elif case == 'dead':
                    g['ruler'] = None
                elif case == 'lost_lm':
                    rt.transfer(rt.lm, rt.por)
                elif case == 'conquered':
                    rt.transfer(rt.north, rt.por)
                elif case == 'failed':
                    g['vars']['sb_gaza_consolidation_failed_var'] = 1
                elif case == 'complete':
                    g['vars']['sb_gaza_consolidated_var'] = 1
                if case != 'eligible':
                    # Check the monthly fallback for a stranded lock after journal removal.
                    g['journal_entries'].remove(JOURNAL)
                rt.effect(REGIONAL_CLEANUP, rt.scopes['root'])
                self.assertEqual(case in ('eligible', 'lost_lm'), LOCK in rt.north['modifiers'])
                if month == 2 and case == 'eligible':
                    rt.scopes['root'] = g
                    rt.answer(EVENTS[1])  # Duplicate modifier grants fail in the fixture.
                    rt.effect(REGIONAL_CLEANUP, g)
                    self.assertIn(LOCK, rt.north['modifiers'])

    def test_day_zero_history_and_both_startup_hooks_seed_before_the_day_one_intro(self):
        rt, g = self.rt, self.gaza
        self.assertIn(('activate_law', '=', AMABUTHO), HISTORY)
        rt.effect(OPENING, g)
        self.assertEqual({'je_sb_adopt_firearms', JOURNAL}, g['journal_entries'])
        self.assertEqual({}, g['modifiers'])
        self.assertNotIn(REGIMENTS, str(HISTORY))
        self.assertNotIn(REGIMENTS, str(HELPERS['sb_gaza_seed_day_zero_consolidation']))
        self.assertEqual(0, g['vars']['sb_gaza_je_months_var'])
        self.assertEqual(4, g['vars']['sb_gaza_next_leakage_month_var'])
        self.assertIn([('name', '=', 'sb_gaza_consolidation_grace_var'), ('months', '=', '1')],
                      direct(OPENING, 'set_variable'))
        self.assertFalse(rt.condition(field(outcome_nodes(JE, 'invalid'), 'trigger'), g))
        self.assertEqual([('sb_gaza_seed_day_zero_consolidation', '=', 'yes')], DAY_ZERO)
        self.assertEqual(DAY_ZERO, AFTER_LOBBY[:1])
        for action in ('on_game_started', 'on_game_started_after_lobby'):
            router = block('common/on_actions/sb_on_actions.txt', action)
            self.assertIn('sb_' + action, [k for k, _, _ in field(router, 'on_actions')])
            self.assertIn(('c:GZA', '?=', DAY_ZERO if action == 'on_game_started' else AFTER_LOBBY),
                          field(STARTUP['sb_' + action], 'effect'))
        rt.scopes['root'] = {'id': 'GBR', 'vars': {}}
        rt.effect(DAY_ZERO, g)
        self.assertFalse(g['queue'])
        self.assertIn('sb_gaza_consolidation_seeded_var', g['vars'])
        self.assertEqual([('cu:tsonga', -65), ('cu:shona', -65)], self.lm['add_acceptance'])
        self.assertEqual([('cu:shona', -65), ('cu:sena', -65)], self.north['add_acceptance'])
        self.assertFalse(g['movements'])
        self.assertNotIn(REGIMENTS, g['modifiers'])
        for state in (self.lm, self.north):
            self.assertEqual(120, state['modifiers']['recently_conquered_state'])
            self.assertIn('sb_gaza_conquest_owned_var', state['vars'])
        self.assertEqual(-1, self.north['modifiers'][LOCK])
        rt.effect(AFTER_LOBBY, g)
        self.assertEqual(FOUNDER_EVENTS + [dict(id='sb_gaza.001', days='1', popup='yes')], g['queue'])
        self.assertIn('sb_gaza_intro_scheduled_var', g['vars'])
        rt.scopes['root'] = g
        opening = field(EVENTS[1], 'trigger')
        self.assertTrue(rt.condition(opening, g))
        rt.date = (1836, 1, 2)
        self.assertTrue(rt.condition(opening, g))
        rt.effect(field(EVENTS[1], 'immediate'), g)
        self.assertNotIn(REGIMENTS, g['modifiers'])
        self.assertNotIn(LAUNCHED, g['vars'])
        self.assertNotIn('recalculate_pop_ig_support', rt.trace)
        self.assertFalse(g['movements'])
        for state in (self.lm, self.north):
            rt.transfer(state, rt.por)
        self.assertFalse(rt.condition(opening, g))
        self.assertTrue(rt.condition(field(EVENTS[1], 'cancellation_trigger'), g))
        rt.answer(EVENTS[1])
        self.assertNotIn('sb_gaza_001_fired_var', g['vars'])
        self.assertNotIn(REGIMENTS, g['modifiers'])
        self.assertFalse(g['movements'])
        for state in (self.lm, self.north):
            rt.transfer(state, g)
        option, = direct(EVENTS[1], 'option')
        self.assertEqual('sb_gaza.001.a', field(option, 'name'))
        self.assertEqual([[('name', '=', REGIMENTS), ('months', '=', '-1')]],
                         direct(field(option, 'if'), 'add_modifier'))
        rt.answer(EVENTS[1])
        rt.answer(EVENTS[1])
        self.assertIn('sb_gaza_001_fired_var', g['vars'])
        self.assertEqual({REGIMENTS: -1}, g['modifiers'])
        self.modifier(REGIMENTS, building_training_rate_mult='-0.50')
        self.assertIn(LAUNCHED, g['vars'])
        self.assertEqual(['cu:tsonga', 'cu:shona'], [m['culture'] for m in g['movements']])
        for movement in g['movements']:
            self.assertEqual('movement_cultural_minority', movement['type'])
            self.assertEqual({ENTHUSIASM: 240, SURGE: 6, ACTIVISM: -1}, movement['modifiers'])
            self.assertIn('sb_gaza_enthusiasm_owned_var', movement['vars'])
        launch = HELPERS['sb_gaza_launch_subject_movements']
        self.assertIn([('name', '=', ENTHUSIASM), ('months', '=', '240'), ('is_decaying', '=', 'yes')],
                      list(nested(launch, 'add_modifier')))
        self.modifier(ENTHUSIASM, political_movement_pop_attraction_mult='2.0')
        self.modifier(ACTIVISM, political_movement_radicalism_add='0.25')
        self.modifier(SURGE, political_movement_activism_growth_mult='5')
        self.assertEqual(1, rt.trace.count('recalculate_pop_ig_support'))
        self.assertLess(rt.trace.index('sb_gaza_sync_consolidation_activism'), rt.trace.index('recalculate_pop_ig_support'))
        self.assertNotIn('sb_gaza_intro_scheduled_var', g['vars'])
        self.assertFalse(rt.condition(opening, g))
        self.assertEqual(1, rt.trace.count('sb_gaza_apply_startup_consolidation_effects'))
        self.assertEqual(4, rt.trace.count('add_acceptance'))
        self.assertEqual(2, rt.trace.count('create_political_movement'))
        self.assertEqual(2, rt.trace.count('add_journal_entry'))
        for state in (self.lm, self.north):
            self.assertEqual([(c, .30) for c, _ in state['add_acceptance']], state['add_radicals_in_state'])
            self.assertEqual(120, state['modifiers']['recently_conquered_state'])
        self.assertEqual(-1, self.north['modifiers'][LOCK])
        self.assertNotIn(LOCK, self.lm['modifiers'])
        self.modifier(LOCK, state_disallow_incorporation_bool='yes')
        self.assertNotIn('set_state_type', rt.trace)
        self.assertNotIn('sb_gaza_ai_incorporate_zambezia', HELPERS)

    def test_conquest_receipt_matches_decay_and_preserves_a_native_grant(self):
        startup = HELPERS['sb_gaza_apply_startup_consolidation_effects']
        self.assertEqual([[('name', '=', 'sb_gaza_conquest_owned_var'), ('months', '=', '120')]],
                         list(nested(startup, 'set_variable')))
        self.assertEqual([[('name', '=', 'recently_conquered_state'), ('months', '=', '120'),
                           ('is_decaying', '=', 'yes')]], list(nested(startup, 'add_modifier')))
        self.lm['modifiers']['recently_conquered_state'] = 7
        self.rt.open_journal()
        self.assertNotIn('sb_gaza_conquest_owned_var', self.lm['vars'])
        self.rt.effect(HELPERS['sb_gaza_clear_runtime'], self.gaza)
        self.assertEqual({'recently_conquered_state': 7}, self.lm['modifiers'])
        self.assertNotIn('recently_conquered_state', self.north['modifiers'])
        self.assertNotIn('sb_gaza_conquest_owned_var', self.north['vars'])

    def test_launch_uses_each_community_once_and_never_creates_sena(self):
        for tsonga, shona in product((False, True), repeat=2):
            with self.subTest(tsonga=tsonga, shona=shona):
                rt = GazaRuntime()
                g = rt.country
                expected = [c for c, present in zip(MINORITIES, (tsonga, shona)) if present]
                rt.lm['cultures'] = ['cu:sena']
                rt.north['cultures'] = expected + list(MINORITIES[2:])
                rt.open_journal()
                self.assertEqual(expected, [m['culture'] for m in g['movements']])
                self.assertIn(LAUNCHED, g['vars'])
                self.assertEqual(len(expected), rt.trace.count('create_political_movement'))
                rt.effect(HELPERS['sb_gaza_clear_runtime'], g)
                self.assertTrue(all(not m['modifiers'] and not m['vars'] for m in g['movements']))
                rt.north['cultures'] = list(MINORITIES)
                rt.effect(HELPERS['sb_gaza_launch_subject_movements'], g)
                self.assertEqual(expected, [m['culture'] for m in g['movements']])
                self.assertTrue(all(not m['modifiers'] for m in g['movements']))
                self.assertEqual(1, rt.trace.count('recalculate_pop_ig_support'))

    def test_gaza_attraction_depends_on_pop_owner_culture_strata_and_job(self):
        movement = block('common/political_movements/zz_sb_cultural_minority_movement_override.txt',
                         'REPLACE:movement_cultural_minority')
        lower, = [node for node in field(movement, 'pop_support_weight')
                  if node[0] == 'else_if' and field(node[2], 'limit') == [('strata', '=', 'lower')]]
        self.gaza['journal_entries'].add(JOURNAL)
        for owner, culture, strata, job in product((self.gaza, self.rt.por), (*MINORITIES, 'cu:ngoni', 'cu:tonga'),
                                                   ('lower', 'middle'), ('peasants', 'soldiers', 'labourers')):
            with self.subTest(owner=owner['id'], culture=culture, strata=strata, job=job):
                pop = dict(owner=owner, culture=culture, strata=strata, is_pop_type=job)
                base = {'peasants': 5, 'soldiers': 15, 'labourers': 10}[job]
                bonus = 20 if job == 'peasants' else 10
                if owner is self.rt.por or culture not in MINORITIES:
                    bonus = 0
                self.assertEqual(base + bonus if strata == 'lower' else 0, self.rt.calc([lower], pop))
        self.gaza['journal_entries'].remove(JOURNAL)
        self.assertEqual(5, self.rt.calc([lower], dict(owner=self.gaza, culture='cu:tsonga',
                                                       strata='lower', is_pop_type='peasants')))

    def test_each_absent_community_skips_its_own_penalty_and_existing_movement_is_reused(self):
        for missing in ('tsonga', 'shona', 'sena'):
            rt = GazaRuntime()
            for state in rt.country['states']:
                state['cultures'] = [c for c in state['cultures'] if c != 'cu:' + missing]
            existing = dict(type='movement_cultural_minority', culture='cu:tsonga', vars={},
                            modifiers={ENTHUSIASM: 120})
            rt.country['movements'].append(existing)
            rt.open_journal()
            for state, pair in ((rt.lm, ('tsonga', 'shona')), (rt.north, ('shona', 'sena'))):
                self.assertEqual([('cu:' + c, -65) for c in pair if c != missing], state['add_acceptance'])
            expected = ['cu:tsonga'] if missing == 'shona' else ['cu:tsonga', 'cu:shona']
            self.assertEqual(expected, [m['culture'] for m in rt.country['movements']])
            self.assertIs(existing, rt.country['movements'][0])
            self.assertEqual({ENTHUSIASM: 120, SURGE: 6, ACTIVISM: -1}, existing['modifiers'])
            self.assertNotIn('sb_gaza_enthusiasm_owned_var', existing['vars'])
            rt.effect(HELPERS['sb_gaza_clear_runtime'], rt.country)
            self.assertEqual({ENTHUSIASM: 120}, existing['modifiers'])

    def test_reused_movement_keeps_its_pre_existing_vanilla_enthusiasm_after_cleanup(self):
        existing = dict(type='movement_cultural_minority', culture='cu:tsonga', vars={},
                        modifiers={'initial_movement_enthusiasm': 'prior'})
        self.gaza['movements'].append(existing)
        self.rt.open_journal()
        self.assertIs(existing, self.gaza['movements'][0])
        self.assertEqual('prior', existing['modifiers']['initial_movement_enthusiasm'])
        self.assertEqual(240, existing['modifiers'][ENTHUSIASM])
        self.rt.effect(HELPERS['sb_gaza_clear_runtime'], self.gaza)
        self.assertEqual({'initial_movement_enthusiasm': 'prior'}, existing['modifiers'])

    def test_monthly_dispatch_reserves_each_episode_until_answer_and_counts_from_the_compact(self):
        pulse = field(field(JE, 'on_monthly_pulse'), 'effect')
        for tributary, delay, missed, frontier in product((False, True), (0, 2), (False, True), (False, True)):
            rt = GazaRuntime()
            rt.open_journal()
            rt.por['alive'] = frontier
            g = rt.country
            rt.add_pop(rt.lm, 5000, 'cu:tsonga', 'peasants')
            sink = rt.sink()
            seen = []
            for month in range(1, 54):
                sink['state_population'] = 99999 if missed and month == 4 else 100000
                rt.effect(pulse, g)
                if g['queue']:
                    dispatch, = g['queue']
                    g['queue'].clear()
                    episode = int(dispatch['id'].split('.')[1])
                    seen.append((month, episode))
                    self.assertEqual(episode, g['vars'][RESERVATION])
                    event = EVENTS[episode]
                    self.assertTrue(rt.condition(field(event, 'trigger'), g))
                    with patch.dict(g['vars'], {RESERVATION: 99}):
                        self.assertFalse(rt.condition(field(event, 'trigger'), g))
                    if episode == 20 and delay:
                        continue
                    if episode == 50:
                        rt.scopes = {'root': g}
                        rt.effect(field(event, 'immediate'), g)
                    rt.answer(event, int(episode == 20 and tributary))
                    self.assertNotIn(RESERVATION, g['vars'])
                elif delay and month == 6 + delay:
                    rt.answer(EVENTS[20], int(tributary))
            expected = [] if missed else [(4, 50)]
            expected += [(6, 20), (12, 30)]
            if frontier:
                expected.append((18, 40))
            expected += [(19, 50), (34, 50), (42 + delay, 10), (49, 50)] if tributary else [(24 + delay, 10)]
            self.assertEqual(expected, seen, (tributary, delay, missed, frontier))
        reservations = [v for v in nested(HELPERS['sb_gaza_dispatch_episode'], 'set_variable')
                        if isinstance(v, list) and field(v, 'name') == RESERVATION]
        self.assertCountEqual([(str(n), '4') for n in (10, 20, 30, 40, 50)],
                              [(field(v, 'value'), field(v, 'months')) for v in reservations])
        for n in (10, 20, 30, 40, 50):
            self.assertEqual('3', field(EVENTS[n], 'duration'))

    def test_equal_raid_draws_use_actual_dispatch_even_after_a_held_popup(self):
        for draw in range(7):
            rt = GazaRuntime()
            rt.raid_draw = draw
            rt.open_journal()
            g = rt.country
            rt.sink()
            rt.add_pop(rt.lm, 5000, 'cu:tsonga', 'peasants')
            for _ in range(4):
                rt.effect(PULSE, g)
            self.assertEqual('sb_gaza.050', g['queue'].pop()['id'])
            self.assertEqual(4 + 9 + draw, g['vars']['sb_gaza_next_leakage_month_var'])
            g['vars'].update(sb_gaza_je_months_var=13 + draw, sb_gaza_event_cooldown_var=30)
            rt.effect(PULSE, g)
            self.assertFalse(g['queue'])
            del g['vars'][RESERVATION]
            rt.effect(PULSE, g)
            self.assertEqual('sb_gaza.050', g['queue'].pop()['id'])
            self.assertEqual(15 + draw + 9 + draw, g['vars']['sb_gaza_next_leakage_month_var'])

    def test_compact_recovery_reuses_future_draw_or_resumes_from_month_four(self):
        for draw, future in product(range(7), (False, True)):
            rt = GazaRuntime()
            rt.raid_draw = draw
            g = rt.country
            g['vars'].update(sb_gaza_consolidation_seeded_var=1, sb_gaza_compact_tributary_var=1)
            if future:
                g['vars'].update(sb_gaza_je_months_var=25, sb_gaza_next_leakage_month_var=33)
            rt.effect(HELPERS['sb_gaza_start_consolidation'], g)
            self.assertEqual(25 if future else 2, g['vars']['sb_gaza_je_months_var'])
            self.assertEqual(33 if future else 13 + draw, g['vars']['sb_gaza_next_leakage_month_var'])
            self.assertEqual(0 if future else 1, rt.trace.count('random_list'))

    def test_held_transfer_blocks_compact_and_mismatched_choices_cannot_consume_it(self):
        self.rt.open_journal()
        self.gaza['vars'].update(sb_gaza_je_months_var=5, sb_gaza_event_cooldown_var=50)
        self.rt.effect(field(field(JE, 'on_monthly_pulse'), 'effect'), self.gaza)
        self.assertEqual([], self.gaza['queue'])
        self.rt.answer(EVENTS[20])
        self.assertEqual(50, self.gaza['vars'][RESERVATION])
        self.assertNotIn('sb_gaza_020_fired_var', self.gaza['vars'])

    def test_recovery_restores_only_unsettled_lock_and_unanswered_intro(self):
        opening = [n for n in MONTHLY if n[0] in (LM, NORTH) or
                   (n[0] == 'if' and list(nested(n[2], 'sb_gaza_can_open_consolidation')))]
        for seat, answered in ((None, False), (None, True), (0, True), (1, True)):
            with self.subTest(seat=seat, answered=answered):
                rt = GazaRuntime()
                g = rt.country
                rt.effect(OPENING, g)
                rt.effect(DAY_ZERO, g)
                rt.effect(field(EVENTS[1], 'immediate'), g)
                if answered:
                    rt.answer(EVENTS[1])
                if seat is not None:
                    g['vars'][RESERVATION] = 10
                    rt.answer(EVENTS[10], seat)
                for state in (rt.lm, rt.north):
                    rt.transfer(state, rt.por)
                self.assertTrue(rt.condition(field(outcome_nodes(JE, 'invalid'), 'trigger'), g))
                rt.effect(field(outcome_nodes(JE, 'invalid'), 'effect'), g)
                g['journal_entries'].remove(JOURNAL)
                self.assertNotIn(LOCK, rt.north['modifiers'])
                self.assertNotIn(REGIMENTS, g['modifiers'])
                self.assertTrue(all(not m['modifiers'] for m in g['movements']))
                for state in (rt.lm, rt.north):
                    rt.transfer(state, g)
                rt.date = (1839, 1, 1)
                rt.trace.clear()
                rt.effect(opening, g)
                self.assertIn(JOURNAL, g['journal_entries'])
                self.assertEqual(-1 if answered else None, g['modifiers'].get(REGIMENTS))
                self.assertEqual(answered, LAUNCHED in g['vars'])
                self.assertEqual(int(answered), rt.trace.count('sb_gaza_launch_subject_movements'))
                self.assertNotIn('recalculate_pop_ig_support', rt.trace)
                self.assertEqual(2 if answered else 0, len(g['movements']))
                self.assertTrue(all(m['modifiers'] == {ACTIVISM: -1} for m in g['movements']))
                self.assertNotIn('sb_gaza_apply_startup_consolidation_effects', rt.trace)
                self.assertEqual([] if answered else [dict(id='sb_gaza.001', days='1', popup='yes')], g['queue'])
                self.assertEqual(seat is None, LOCK in rt.north['modifiers'])
                if not answered:
                    self.assertLess(rt.trace.index('add_journal_entry'), rt.trace.index('trigger_event'))
                    self.assertTrue(rt.condition(field(EVENTS[1], 'trigger'), g))
                    rt.effect(field(EVENTS[1], 'immediate'), g)
                rt.date = (1839, 2, 1)
                rt.effect(opening, g)
                self.assertEqual(seat is None, LOCK in rt.north['modifiers'])
                self.assertEqual(0 if answered else 1, len(g['queue']))
                if not answered:
                    rt.answer(EVENTS[1])
                self.assertEqual(-1, g['modifiers'][REGIMENTS])
                self.assertEqual(0 if answered else 1, rt.trace.count('recalculate_pop_ig_support'))
                self.assertEqual(seat is None, LOCK in rt.north['modifiers'])

    def test_recovery_launches_missing_movements_after_a_previously_answered_intro(self):
        rt, g = self.rt, self.gaza
        g['vars'].update(sb_gaza_001_fired_var=1, sb_gaza_consolidation_seeded_var=1)
        rt.effect(HELPERS['sb_gaza_start_consolidation'], g)
        self.assertEqual([], g['queue'])
        self.assertEqual(-1, g['modifiers'][REGIMENTS])
        self.assertEqual(['cu:tsonga', 'cu:shona'], [m['culture'] for m in g['movements']])
        self.assertIn(LAUNCHED, g['vars'])
        self.assertEqual(1, rt.trace.count('recalculate_pop_ig_support'))
        self.assertTrue(all(m['modifiers'] == {ACTIVISM: -1, SURGE: 6, ENTHUSIASM: 240} for m in g['movements']))

    def test_reopening_before_seat_retains_only_settled_episodes(self):
        for regiments, frontier in product((0, 1), ('pending', 'absent', 0, 1)):
            rt = GazaRuntime()
            g = rt.country
            rt.open_journal()
            for episode, choice in ((20, 0), (30, regiments)):
                g['vars'][RESERVATION] = episode
                rt.answer(EVENTS[episode], choice)
            g['vars']['sb_gaza_je_months_var'] = 18
            self.assertEqual(regiments == 0, 'sb_gaza_regiments_opened_var' in g['vars'])
            self.assertEqual(regiments == 1, REGIMENTS in g['modifiers'])
            rt.por['alive'] = frontier != 'absent'
            dispatch = HELPERS['sb_gaza_dispatch_episode']
            rt.effect(dispatch, g)
            if frontier in (0, 1):
                rt.answer(EVENTS[40], frontier)
            g['overlord'] = rt.por
            self.assertTrue(rt.condition(field(outcome_nodes(JE, 'invalid'), 'trigger'), g))
            rt.effect(field(outcome_nodes(JE, 'invalid'), 'effect'), g)
            g['journal_entries'].remove(JOURNAL)
            g['queue'].clear()
            self.assertNotIn(REGIMENTS, g['modifiers'])
            self.assertNotIn('sb_gaza_030_fired_var', g['vars'])
            self.assertNotIn('sb_gaza_040_fired_var', g['vars'])
            self.assertIn('sb_gaza_regiments_settled_var', g['vars'])
            self.assertEqual(frontier != 'pending', 'sb_gaza_frontier_settled_var' in g['vars'])
            g['overlord'] = None
            rt.por['alive'] = True
            g['id'] = 'NGN'
            g['vars']['sb_ngu_inherited_gza_content_var'] = 1
            rt.effect(HELPERS['sb_gaza_start_consolidation'], g)
            self.assertEqual(19, g['vars']['sb_gaza_next_leakage_month_var'])
            self.assertEqual(-1 if regiments == 1 else None, g['modifiers'].get(REGIMENTS))
            self.assertEqual(1, rt.trace.count('recalculate_pop_ig_support'))
            self.assertIn('sb_gaza_030_fired_var', g['vars'])
            self.assertEqual(1, rt.trace.count('sb_gaza_apply_startup_consolidation_effects'))
            self.assertIn(LOCK, rt.north['modifiers'])
            g['vars'].update(sb_gaza_je_months_var=24, sb_gaza_compact_elapsed_months_var=18)
            rt.effect(dispatch, g)
            self.assertEqual(['sb_gaza.040' if frontier == 'pending' else 'sb_gaza.010'],
                             [event['id'] for event in g['queue']])

    def test_keep_south_restores_recovered_capital_only_on_live_answer(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        g['capital'] = rt.north
        g['vars'][RESERVATION] = 10
        rt.transfer(rt.lm, rt.por)
        rt.answer(EVENTS[10])
        self.assertIs(rt.north, g['capital'])
        self.assertEqual(10, g['vars'][RESERVATION])
        rt.transfer(rt.lm, g)
        rt.answer(EVENTS[10])
        self.assertIs(rt.lm, g['capital'])
        self.assertLess(rt.trace.index('sb_gaza_begin_stage_2'), rt.trace.index('set_capital'))

    def test_seat_options_show_but_cannot_execute_after_their_region_is_lost(self):
        for south, north, choice in product((False, True), (False, True), (0, 1)):
            with self.subTest(south=south, north=north, choice=choice):
                rt = GazaRuntime()
                rt.open_journal()
                g = rt.country
                del g['vars'][GRACE]  # The opening month has passed.
                g['vars'][RESERVATION] = 10
                event = EVENTS[10]
                option = direct(event, 'option')[choice]
                self.assertEqual(('sb_gaza.010.a', 'sb_gaza.010.b')[choice], field(option, 'name'))
                self.assertEqual([('always', '=', 'yes')], field(option, 'show_as_unavailable'))
                self.assertTrue(rt.condition(field(option, 'trigger'), g))
                if not south:
                    rt.transfer(rt.lm, rt.por)
                    g['capital'] = rt.north
                if not north:
                    rt.transfer(rt.north, rt.por)
                self.assertEqual(south or north, rt.condition(field(event, 'trigger'), g))
                self.assertEqual(not (south or north), rt.condition(field(event, 'cancellation_trigger'), g))
                available = (south, north)[choice]
                self.assertEqual(available, rt.condition(field(option, 'trigger'), g))
                rt.lm['add_radicals_in_state'].clear()
                rt.trace.clear()
                rt.answer(event, choice)
                self.assertEqual(available, 'sb_gaza_stage_2_active_var' in g['vars'])
                self.assertEqual(available, RESERVATION not in g['vars'])
                self.assertEqual(available and choice == 0, 'sb_gaza_seat_south_var' in g['vars'])
                self.assertEqual(available and choice == 1, 'sb_gaza_seat_north_var' in g['vars'])
                self.assertEqual(available and choice == 1, GRACE in g['vars'])
                if available:
                    self.assertIs((rt.lm, rt.north)[choice], g['capital'])
                else:
                    self.assertFalse(rt.trace)
                if choice and north and not south:
                    self.assertTrue(rt.north['is_incorporated'])
                penalise = choice and south and north
                self.assertEqual([('cu:tsonga', .10), ('cu:shona', .10)] if penalise else [],
                                 rt.lm['add_radicals_in_state'])
                self.assertEqual(24 if penalise else None,
                                 g['movements'][0]['modifiers'].get('sb_gaza_northern_seat_grievance'))

    def test_northern_wait_starts_on_answer_and_only_delays_success(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        del g['vars'][GRACE]
        g['vars'][RESERVATION] = 10
        gates = {k: field(outcome_nodes(JE, k), 'trigger') for k in ('complete', 'fail', 'invalid')}
        for immediate in direct(EVENTS[10], 'immediate'):
            rt.effect(immediate, g)
        self.assertNotIn(GRACE, g['vars'])
        self.assertFalse(rt.condition(gates['complete'], g))
        rt.answer(EVENTS[10], 1)
        self.assertIn(GRACE, g['vars'])
        self.assertEqual('sb_gaza_010_north_delay_tt', g['custom_tooltip'])
        self.north['is_incorporated'] = True  # Moving the capital incorporates the north.
        with patch.dict(g, ruler=None):
            self.assertTrue(rt.condition(gates['fail'], g))
        with patch.dict(g, overlord=rt.por):
            self.assertTrue(rt.condition(gates['invalid'], g))

        # Model native expiry using the duration written by the answer.
        timer, = [v for v in nested(direct(EVENTS[10], 'option')[1], 'set_variable')
                  if isinstance(v, list) and field(v, 'name') == GRACE]
        for day in (0, 29, 30):
            if day >= int(field(timer, 'days')):
                g['vars'].pop(GRACE, None)
            for turmoil in (.1991, .25, .2977):
                self.lm['turmoil'] = turmoil
                self.assertEqual(day == 30 and turmoil < .25, rt.condition(gates['complete'], g), (day, turmoil))

    def test_loyalists_include_migrants_but_exclude_nguni_and_other_regions(self):
        other = self.rt.state(self.gaza, 's:STATE_ZAMBEZI', 'chewa')
        for state in (self.lm, self.north):
            state['cultures'] = ['cu:cuwabo', 'cu:chewa', 'cu:lomwe', 'cu:shangaan', 'cu:ngoni']
        self.rt.answer(EVENTS[90])
        for state in (self.lm, self.north):
            self.assertEqual([('cu:cuwabo', .20), ('cu:chewa', .20), ('cu:lomwe', .20)],
                             state['add_loyalists_in_state'])
        self.assertNotIn('add_loyalists_in_state', other)

    def test_machangana_merger_covers_all_owned_states_and_later_princes(self):
        for choice in (0, 1):
            rt = GazaRuntime()
            country = rt.country
            foreign = rt.por['states'][0]
            third = rt.state(country, 's:STATE_ZAMBEZI', 'tsonga')
            adviser = rt.character('adviser')
            adviser['culture'] = 'cu:shona'
            for state in (rt.lm, rt.north, third, foreign):
                rt.add_pop(state, 8000, 'cu:shangaan', 'peasants')
                rt.add_pop(state, 6000, 'cu:tsonga', 'peasants')
                state['pops'][-1]['split'] = (1500, 4500)
                rt.add_pop(state, 751, 'cu:tsonga', 'farmers')
                state['pops'][-1]['split'] = (199, 552)
                rt.add_pop(state, 300, 'cu:shona', 'farmers')
                state['pops'][-1]['split'] = (100, 200)
            rt.answer(EVENTS[90], choice)
            if not choice:
                self.assertLess(rt.trace.index('add_loyalists_in_state'), rt.trace.index('change_pop_culture'))
            primary = 'cu:shangaan' if choice else 'cu:shangaan_tsonga'
            self.assertEqual(not choice, 'sb_gaza_shared_court_var' in country['vars'])
            self.assertEqual({primary}, country['primaries'])
            self.assertEqual({primary}, rt.refs[LM]['homelands'])
            self.assertEqual(34, rt.fervor[primary])
            self.assertEqual(primary, rt.founder['culture'])
            self.assertEqual('cu:shona', adviser['culture'])
            for state in (rt.lm, rt.north, third, foreign):
                if not choice and state is not foreign:
                    expected = [(primary, 'peasants', 8060), (primary, 'farmers', 6),
                                ('cu:tsonga', 'peasants', 5940), ('cu:tsonga', 'farmers', 745)]
                else:
                    expected = [('cu:shangaan', 'peasants', 8000), ('cu:tsonga', 'peasants', 6000),
                                ('cu:tsonga', 'farmers', 751)]
                self.assertCountEqual(expected + [('cu:shona', 'farmers', 300)],
                                      [(p['culture'], p['is_pop_type'], p['total_size']) for p in state['pops']])
            rt.effect([n for n in field(S2[90], 'immediate') if n[0] == 'sb_gaza_find_prince'], country)
            for prince in ('sb_gaza_mawewe', 'sb_gaza_mzila'):
                self.assertEqual(primary, rt.scopes[prince]['culture'])

    def test_shared_court_converts_each_tsonga_pop_only_once(self):
        self.rt.add_pop(self.lm, 100, 'cu:shangaan_tsonga', 'peasants')
        self.rt.add_pop(self.lm, 20000, 'cu:tsonga', 'peasants')
        self.lm['pops'][-1]['split'] = (5000, 15000)
        for _ in range(2):
            self.rt.answer(EVENTS[90])
            self.assertCountEqual([('cu:shangaan_tsonga', 300), ('cu:tsonga', 19800)],
                                  [(p['culture'], p['total_size']) for p in self.lm['pops']])

    def test_consolidation_default_follows_the_country_at_timeout(self):
        default, wide = direct(EVENTS[90], 'option')
        self.assertEqual(['yes'], direct(default, 'default_option'))
        self.assertFalse(direct(default, 'trigger'))
        self.assertFalse(direct(wide, 'default_option'))
        self.assertEqual('sb_gaza.090.b', field(wide, 'name'))
        for tag in ('GZA', 'NGN'):
            rt = GazaRuntime()
            g = rt.country
            g['vars']['sb_gaza_consolidated_var'] = 1
            self.assertTrue(rt.condition(field(EVENTS[90], 'trigger'), g))
            if tag == 'NGN':
                g.update(id=tag, primaries={'cu:nguni'})
            self.assertTrue(rt.condition(field(EVENTS[90], 'trigger'), g))
            self.assertEqual(['sb_gaza.090.a' if tag == 'GZA' else 'sb_gaza.090.b'],
                             [field(n, 'text') for n in direct(default, 'name') if rt.condition(field(n, 'trigger'), g)])
            self.assertEqual(tag == 'GZA', rt.condition(field(wide, 'trigger'), g))
            rt.answer(EVENTS[90])
            self.assertEqual({'cu:shangaan_tsonga' if tag == 'GZA' else 'cu:nguni'}, g['primaries'])
            self.assertEqual(tag == 'GZA', bool(rt.lm.get('add_loyalists_in_state')))
            self.assertEqual(tag == 'GZA', 'sb_gaza_shared_court_var' in g['vars'])
            self.assertEqual(tag == 'NGN', 'sb_gaza_bullhorn_unlocked_var' in g['vars'])
            self.assertEqual({'sb_gaza_shared_court' if tag == 'GZA' else 'sb_gaza_nguni_assimilation_drive': 120},
                             g['modifiers'])

    @patch.dict(TRIGGERS, definitions('common/scripted_triggers/sb_game_rule_triggers.txt'))
    def test_consolidation_ai_weights_do_not_restrict_player_choices(self):
        options = direct(EVENTS[90], 'option')
        for rule, expected in (('dynamic_historical', [80, 20]), ('strict_historical', [100, 0]), ('off', [50, 50])):
            for tag in ('GZA', 'NGN'):
                self.gaza.update(id=tag, rules={'sb_frontier_ai_behavior_' + rule})
                for ai in (False, True):
                    self.gaza['is_ai'] = ai
                    available = [o for o in options if all(self.rt.condition(t, self.gaza) for t in direct(o, 'trigger'))]
                    self.assertEqual(options if tag == 'GZA' else options[:1], available)
                weights = []
                for option in available:
                    chance = field(option, 'ai_chance')
                    weight = int(field(chance, 'base'))
                    for modifier in direct(chance, 'modifier'):
                        if self.rt.condition(field(modifier, 'trigger'), self.gaza):
                            weight += int(field(modifier, 'add'))
                    weights.append(weight)
                if tag == 'GZA':
                    self.assertEqual(expected, weights, rule)
                else:
                    self.assertGreater(weights[0], 0, rule)

    def test_completion_removes_training_penalty_and_only_assimilation_unlocks_bullhorn(self):
        amendment = block('common/amendments/sb_amendments.txt', BULLHORN)
        self.assertEqual(['law_sb_amabutho_system'], [k for k, _, _ in field(amendment, 'allowed_laws')])
        self.assertEqual([('unit_army_offense_mult', '=', '0.05')], field(amendment, 'modifier'))
        self.modifier('sb_gaza_nguni_assimilation_drive', state_assimilation_mult='0.50',
                      state_allow_assimilation_in_homeland_bool='yes', country_authority_mult='-0.10')
        self.modifier('sb_gaza_shared_court', country_authority_mult='0.10')
        shared, assimilation = direct(EVENTS[90], 'option')
        self.assertEqual(['sb_gaza_090_tsonga_tt', 'sb_gaza_090_nguni_warning_tt'],
                         list(nested(shared, 'custom_tooltip')))
        self.assertEqual('yes', field(assimilation, 'sb_gaza_drive_nguni_assimilation'))
        self.assertEqual([('name', '=', 'sb_gaza_nguni_assimilation_drive'), ('years', '=', '10')],
                         field(HELPERS['sb_gaza_drive_nguni_assimilation'], 'add_modifier'))
        for choice, model in product((0, 1), ('amabutho', 'already_attached', 'professional')):
            with self.subTest(choice=choice, model=model):
                rt = GazaRuntime()
                rt.open_journal()
                g = rt.country
                army = g[ARMY]
                if model == 'professional':
                    army['type'] = 'law_type:law_professional_army'
                if model == 'already_attached':
                    army['amendments'][BULLHORN] = {'id': 'existing'}
                self.assertFalse(rt.condition(field(amendment, 'possible'), g))
                rt.effect(field(outcome_nodes(JE, 'complete'), 'effect'), g)
                self.assertIn(REGIMENTS, g['modifiers'])
                rt.answer(EVENTS[90], choice)
                reward = 'sb_gaza_nguni_assimilation_drive' if choice else 'sb_gaza_shared_court'
                self.assertEqual({reward: 120}, g['modifiers'])
                for state, cultures in ((rt.lm, MINORITIES[:2]), (rt.north, MINORITIES[1:3])):
                    self.assertEqual([] if choice else [(c, .20) for c in cultures], state.get('add_loyalists_in_state', []))
                    self.assertEqual([(c, .30) for c in cultures] + ([(c, .20) for c in cultures] if choice else []),
                                     state['add_radicals_in_state'])
                self.assertEqual(bool(choice), 'sb_gaza_bullhorn_unlocked_var' in g['vars'])
                self.assertEqual(bool(choice) and model != 'professional', rt.condition(field(amendment, 'possible'), g))
                self.assertEqual(int(choice and model == 'amabutho'), rt.trace.count('add_amendment'))
                if model == 'already_attached':
                    self.assertEqual({BULLHORN: {'id': 'existing'}}, army['amendments'])
                elif choice and model == 'amabutho':
                    self.assertIs(g['ig:ig_armed_forces'], army['amendments'][BULLHORN])
                else:
                    self.assertFalse(army['amendments'])
                tooltip = 'sb_gaza_090_bullhorn_requires_amabutho_tt' if model == 'professional' else None
                self.assertEqual(tooltip if choice else 'sb_gaza_090_nguni_warning_tt', g.get('custom_tooltip'))
                if model == 'professional':
                    army['type'] = AMABUTHO
                    self.assertEqual(bool(choice), rt.condition(field(amendment, 'possible'), g))

    def test_compact_regiments_and_seat_choices_have_separate_costs_and_targets(self):
        for choice in (0, 1):
            rt = GazaRuntime()
            rt.open_journal()
            g = rt.country
            rt.north['cultures'].append('cu:tonga')
            for n in (20, 30, 10):
                g['vars'][RESERVATION] = n
                rt.answer(EVENTS[n], choice)
                if n == 20 and choice:
                    self.assertEqual('sb_gaza_tributary_leakage_tt', g['custom_tooltip'])
                if n == 30 and choice:
                    self.assertEqual('sb_gaza_030_keep_regiments_tt', g['custom_tooltip'])
            self.assertNotIn(LOCK, rt.north['modifiers'])
            self.assertIn('sb_gaza_stage_2_active_var', g['vars'])
            if choice == 0:
                self.assertIn('sb_gaza_seat_south_var', g['vars'])
                self.assertEqual({'sb_gaza_direct_administration': -1}, g['modifiers'])
                self.assertIs(rt.lm, g['capital'])
                self.assertNotIn('set_capital', rt.trace)
                self.assertEqual({'recently_conquered_state': 120}, rt.north['modifiers'])
                for state in g['states']:
                    self.assertEqual([(c, .01) for c in state['cultures'] if c not in ('cu:shangaan', 'cu:ngoni')],
                                     [(c, v) for c, v in state['add_radicals_in_state'] if v != .30])
            else:
                self.assertIn('sb_gaza_seat_north_var', g['vars'])
                self.assertEqual({'sb_gaza_tributary_courts': -1, REGIMENTS: -1}, g['modifiers'])
                self.assertEqual([('cu:tsonga', .01), ('cu:shona', .01)], rt.lm['add_loyalists_in_state'])
                self.assertEqual([('cu:shona', .01), ('cu:sena', .01), ('cu:tonga', .01)], rt.north['add_loyalists_in_state'])
                self.assertIs(rt.north, g['capital'])
                self.assertEqual([('cu:tsonga', .10), ('cu:shona', .10)], rt.lm['add_radicals_in_state'][-2:])
                self.assertEqual(2, len(rt.north['add_radicals_in_state']))
                self.assertEqual(24, g['movements'][0]['modifiers']['sb_gaza_northern_seat_grievance'])
                self.assertNotIn('sb_gaza_northern_seat_grievance', g['movements'][1]['modifiers'])
        self.modifier('sb_gaza_direct_administration', country_bureaucracy_cost_add='100', country_authority_mult='-0.50')
        self.modifier('sb_gaza_tributary_courts', country_influence_mult='-0.50')
        self.modifier('sb_gaza_northern_seat_grievance', political_movement_radicalism_add='0.05')

    def test_portuguese_frontier_is_rechecked_when_answering_both_options(self):
        for choice, presence in product((0, 1), ('south', 'north', 'withdrawn', 'dead')):
            rt = GazaRuntime()
            rt.open_journal()
            g, por = rt.country, rt.por
            g['vars'][RESERVATION] = 40
            self.assertTrue(rt.condition(field(EVENTS[40], 'trigger'), g))
            frontier = por['states'][0]
            other = rt.state(por, 's:STATE_MOCAMBIQUE')
            if presence == 'north':
                frontier['state_region'] = NORTH
            if presence == 'withdrawn':
                por['states'].remove(frontier)
            por['alive'] = presence != 'dead'
            valid = presence in ('south', 'north')
            self.assertEqual(valid, rt.condition(field(EVENTS[40], 'trigger'), g))
            rt.answer(EVENTS[40], choice)
            self.assertEqual(22000 if valid and not choice else 20000, g['gold_reserves'])
            self.assertEqual([('POR', 25 if choice else -25)] if valid else [], g.get('change_relations', []))
            self.assertEqual('5' if valid and not choice else None, frontier.get('add_devastation'))
            for state in (other, rt.lm, rt.north):
                self.assertNotIn('add_devastation', state)
            self.assertIn('sb_gaza_040_fired_var', g['vars'])
            if not valid:
                self.assertEqual('sb_gaza_frontier_withdrawn_tt', g['custom_tooltip'])

    def test_settlements_can_overlap_but_each_holding_pays_only_once(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        consolidation = BUTTONS.keys() - SUCCESSION_BUTTONS.keys()
        self.assertCountEqual(consolidation, direct(JE, 'scripted_button'))
        self.assertEqual(3, len(consolidation))
        for name in consolidation:
            button = BUTTONS[name]
            self.assertTrue(rt.condition(field(button, 'visible'), g))
            self.assertFalse(rt.condition(field(button, 'possible'), g))
            self.assertFalse(list(nested(button, 'add_acceptance')))
        g['vars']['sb_gaza_020_fired_var'] = 1
        for location, state in (('lm', self.lm), ('zambezia', self.north)):
            name = 'sb_gaza_izinduna_settlement_' + location
            button = BUTTONS[name + '_button']
            self.assertTrue(rt.condition(field(button, 'possible'), g))
            rt.effect(field(button, 'effect'), g)
            self.assertFalse(rt.condition(field(button, 'possible'), g))
            self.assertEqual(60, state['modifiers']['sb_gaza_izinduna_settlement_state'])
            self.modifier(name + '_cost', country_expenses_add='500')
        self.assertEqual({REGIMENTS: -1, 'sb_gaza_izinduna_settlement_lm_cost': 60,
                          'sb_gaza_izinduna_settlement_zambezia_cost': 60}, g['modifiers'])
        self.modifier('sb_gaza_izinduna_settlement_state', state_radicals_and_loyalists_from_sol_change_mult='0.10',
                      state_lower_strata_expected_sol_add='-0.5')

    def test_lost_settlement_stops_cost_and_benefit_without_refunding_the_once_only_choice(self):
        benefit = 'sb_gaza_izinduna_settlement_state'
        for lost in ('lm', 'zambezia'):
            with self.subTest(lost=lost):
                rt = GazaRuntime()
                rt.open_journal()
                g = rt.country
                g['vars']['sb_gaza_020_fired_var'] = 1
                regions = {'lm': rt.lm, 'zambezia': rt.north}
                for name in regions:
                    button = BUTTONS[f'sb_gaza_izinduna_settlement_{name}_button']
                    rt.effect(field(button, 'effect'), g)
                rt.transfer(regions[lost], rt.por)
                rt.effect(PULSE, g)
                for name, state in regions.items():
                    cost = f'sb_gaza_izinduna_settlement_{name}_cost'
                    self.assertEqual(None if name == lost else 60, g['modifiers'].get(cost))
                    self.assertEqual(None if name == lost else 60, state['modifiers'].get(benefit))
                    self.assertIn(f'sb_gaza_izinduna_{name}_used_var', g['vars'])
                rt.transfer(regions[lost], g)
                rt.effect(PULSE, g)
                self.assertNotIn(benefit, regions[lost]['modifiers'])
                self.assertNotIn(f'sb_gaza_izinduna_settlement_{lost}_cost', g['modifiers'])
                self.assertIn(f'sb_gaza_izinduna_{lost}_used_var', g['vars'])
                button = BUTTONS[f'sb_gaza_izinduna_settlement_{lost}_button']
                self.assertFalse(rt.condition(field(button, 'possible'), g))

    def test_foreign_housekeeping_clears_orphans_and_reacquisition_relocks_only_in_stage_one(self):
        handler = 'sb_on_eastern_sphere_monthly_pulse_country'
        router = block('common/on_actions/sb_on_actions.txt', 'on_monthly_pulse_country')
        self.assertIn(handler, [k for k, _, _ in field(router, 'on_actions')])
        pulse = block('common/on_actions/sb_regional_on_action_handlers.txt', handler)
        self.assertIn(('sb_eastern_sphere_monthly_housekeeping', '=', 'yes'), field(pulse, 'effect'))
        self.assertEqual([(region, '=', [('sb_gaza_clear_orphaned_state_modifiers', '=', 'yes')])
                          for region in (LM, NORTH)], REGIONAL_CLEANUP)
        for stage_two, incorporated in product((False, True), repeat=2):
            with self.subTest(stage_two=stage_two, incorporated=incorporated):
                rt = GazaRuntime()
                rt.open_journal()
                g = rt.country
                if stage_two:
                    g['vars'][RESERVATION] = 10
                    rt.answer(EVENTS[10])
                for state in (rt.lm, rt.north):
                    state['modifiers']['sb_gaza_izinduna_settlement_state'] = 60
                    rt.transfer(state, rt.por)
                gbr = rt.scopes['root'] = dict(id='GBR')
                self.assertTrue(rt.condition(field(pulse, 'trigger'), gbr))
                rt.effect(REGIONAL_CLEANUP, gbr)
                for state in (rt.lm, rt.north):
                    self.assertEqual({'recently_conquered_state': 120}, state['modifiers'])
                    rt.transfer(state, g)
                rt.scopes['root'] = g
                rt.north['is_incorporated'] = incorporated
                rt.effect(PULSE, g)
                rt.effect(PULSE, g)
                self.assertEqual(None if stage_two or incorporated else -1, rt.north['modifiers'].get(LOCK))
                self.assertNotIn(LOCK, rt.lm['modifiers'])

    def test_monthly_sync_reinstates_activism_only_for_the_five_subject_minorities(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        del g['movements'][0]['modifiers'][ACTIVISM]
        for culture in MINORITIES[2:]:
            rt.movement(culture)
        subjects = g['movements'].copy()
        others = [rt.movement('cu:ngoni'), rt.movement('cu:tonga'), rt.movement('cu:tsonga', 'other'),
                  rt.movement(None, 'other')]
        pulse = field(field(JE, 'on_monthly_pulse'), 'effect')
        for _ in range(2):
            rt.effect(pulse, g)
            for movement in subjects:
                self.assertEqual(-1, movement['modifiers'][ACTIVISM])
                self.assertEqual(movement['culture'] in MINORITIES[:2], ENTHUSIASM in movement['modifiers'])
            self.assertTrue(all(not m['modifiers'] for m in others))
        rt.effect(field(outcome_nodes(JE, 'invalid'), 'effect'), g)
        g['journal_entries'].remove(JOURNAL)
        rt.effect(pulse, g)
        self.assertTrue(all(not m['modifiers'] for m in subjects))

    def test_hearings_charge_reserve_capacity_and_require_an_active_subject_minority(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        button = BUTTONS['sb_gaza_royal_hearings_button']
        eligible = field(button, 'possible')
        guard = field(field(eligible, 'any_political_movement'), 'hidden_trigger')
        self.assertEqual([('exists', '=', 'culture'), ('sb_gaza_is_subject_minority_movement', '=', 'yes')], guard)
        for culture in MINORITIES[2:]:
            rt.movement(culture)
        subjects = g['movements'].copy()
        excluded = [rt.movement(None, 'other', .50), rt.movement('cu:tsonga', 'other', .50),
                    rt.movement('cu:tonga', activism=.50)]
        subjects[0]['political_movement_radicalism'] = .40
        self.assertFalse(rt.condition(eligible, g))
        g['vars']['sb_gaza_020_fired_var'] = 1
        for movement in subjects:
            movement['political_movement_radicalism'] = .3999
            self.assertFalse(rt.condition(eligible, g))
            with patch.dict(movement, political_movement_radicalism=.40):
                self.assertTrue(rt.condition(eligible, g), movement['culture'])
        subjects[-1]['political_movement_radicalism'] = .40
        rt.effect(field(button, 'effect'), g)
        self.assertEqual(10000, g['gold_reserves'])
        self.assertFalse(rt.condition(eligible, g))
        self.assertEqual(36, g['modifiers']['sb_gaza_royal_hearings_cost'])
        for movement in subjects:
            self.assertEqual(36, movement['modifiers']['sb_gaza_royal_hearings_movement'])
        self.assertTrue(all(not m['modifiers'] for m in excluded))
        self.modifier('sb_gaza_royal_hearings_cost', country_authority_cost_add='100', state_conscription_rate_mult='-0.10')
        self.modifier('sb_gaza_royal_hearings_movement', political_movement_radicalism_add='-0.10')

    def test_completion_requires_at_least_one_holding_and_checks_only_owned_regions(self):
        rt, g = self.rt, self.gaza
        rt.open_journal()
        gates = {k: field(outcome_nodes(JE, k), 'trigger') for k in ('complete', 'fail', 'invalid')}
        self.assertIn(('sb_gaza_has_target_holdings', '=', 'yes'), field(gates['complete'], 'hidden_trigger'))
        regions = direct(gates['complete'], 'trigger_if')
        self.assertEqual(2, len(regions))
        for region, check in zip((LM, NORTH), regions):
            self.assertEqual([('has_state_in_state_region', '=', region[2:])], field(check, 'limit'))
            partition = field(field(check, region), 'any_scope_state')
            self.assertIn(('owner', '=', 'root'), partition)
            self.assertIn(('obstinance', '<=', '0'), partition)
        for south, north in product((False, True), repeat=2):
            rt.transfer(self.lm, g if south else rt.por)
            rt.transfer(self.north, g if north else rt.por)
            self.assertEqual(south or north, rt.condition(GATES['sb_gaza_has_target_holdings'], g))
            for case in product((False, True), repeat=7):
                subject, founder, stage, incorporated, lm_ok, north_ok, grace = case
                self.lm['obstinance'] = 0 if lm_ok else .01
                self.north.update(obstinance=0 if north_ok else .01, is_incorporated=incorporated)
                g['overlord'] = rt.por if subject else None
                g['ruler'] = rt.founder if founder else None
                g['vars'] = {}
                if stage:
                    g['vars']['sb_gaza_stage_2_active_var'] = 1
                if grace:
                    g['vars']['sb_gaza_consolidation_grace_var'] = 1
                invalid = subject or not (north or south)
                quiet = (not south or lm_ok) and (not north or (incorporated and north_ok))
                complete = not invalid and founder and stage and quiet and not grace
                expected = {'complete': complete, 'fail': not invalid and not founder, 'invalid': invalid}
                self.assertEqual(expected, {k: rt.condition(v, g) for k, v in gates.items()}, (south, north, case))
            g.update(overlord=None, ruler=rt.founder, vars={'sb_gaza_stage_2_active_var': 1})
            self.lm['obstinance'] = 0
            self.north.update(obstinance=0, is_incorporated=True)
            for state, held in ((self.lm, south), (self.north, north)):
                for turmoil in (.24999, .25):
                    with patch.dict(state, turmoil=turmoil):
                        self.assertEqual((south or north) and (not held or turmoil < .25),
                                         rt.condition(gates['complete'], g))

    def test_terminal_receipts_precede_notifications_and_survive_cleanup(self):
        for kind, receipt, number in (('complete', 'sb_gaza_consolidated_var', 90),
                                      ('fail', 'sb_gaza_consolidation_failed_var', 95)):
            rt = GazaRuntime()
            rt.open_journal()
            g = rt.country
            g['vars'].update(sb_gaza_compact_direct_var=1, sb_gaza_seat_south_var=1,
                             sb_gaza_izinduna_lm_used_var=1, sb_gaza_event_cooldown_var=30)
            outcome = field(outcome_nodes(JE, kind), 'effect')
            helper, = [HELPERS[k] for k, _, _ in outcome]
            self.assertEqual([('set_variable', '=', receipt), ('sb_gaza_clear_runtime', '=', 'yes')], helper[:2])
            rt.effect(outcome, g)
            self.assertEqual([dict(id=f'sb_gaza.{number:03}', days='1', popup='yes')], g['queue'])
            self.assertTrue(rt.condition(field(EVENTS[number], 'trigger'), g))
            self.assertNotIn(RESERVATION, g['vars'])
            self.assertNotIn(LOCK, rt.north['modifiers'])
            self.assertEqual(kind == 'complete', REGIMENTS in g['modifiers'])
            self.assertTrue(all(not m['modifiers'] for m in g['movements']))
            self.assertEqual({receipt, LAUNCHED, 'sb_gaza_001_fired_var', 'sb_gaza_consolidation_seeded_var', 'sb_gaza_compact_direct_var',
                              'sb_gaza_seat_south_var', 'sb_gaza_izinduna_lm_used_var'}, set(g['vars']))
            rt.answer(EVENTS[number])
            self.assertNotIn(REGIMENTS, g['modifiers'])
            if kind == 'complete':
                self.assertEqual([('cu:shona', .20), ('cu:sena', .20)], rt.north['add_loyalists_in_state'])
            else:
                for state in g['states']:
                    self.assertEqual(.05, state['add_radicals_in_state'][-1][1])

    def test_formation_retains_live_progress_terminal_receipts_and_founder_protection(self):
        inheritance = block('common/scripted_effects/sb_nguni_effects.txt', 'sb_nguni_apply_formation_inheritance')
        for stage in ('opening', 'settled', 'sb_gaza_consolidated_var', 'sb_gaza_consolidation_failed_var'):
            rt = GazaRuntime()
            formation = NguniRuntime('GZA')
            actor = formation.founder
            region = formation.refs[NORTH]
            state = dict(owner=actor, state_region=region, vars={})
            actor['states'].append(state)
            region['states'].append(state)
            actor.update(journal_entries=set(), country_has_monarchy_law=True, ruler=rt.founder)
            rt.founder['owner'] = actor
            rt.scopes['root'] = actor
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], actor)
            actor['vars']['sb_gaza_compact_direct_var'] = 1
            if stage != 'opening':
                actor['vars']['sb_gaza_seat_south_var'] = 1
            active = stage in ('opening', 'settled')
            if active:
                actor['journal_entries'].add(JOURNAL)
                actor['vars']['sb_gaza_je_months_var'] = 10 if stage == 'opening' else 26
                if stage == 'settled':
                    actor['vars']['sb_gaza_stage_2_active_var'] = 1
            else:
                actor['vars'][stage] = 1
            before = actor['vars'].copy()
            formation.effect(REWARD, actor)
            actor['id'] = 'NGN'
            formation.effect(inheritance, actor)
            self.assertEqual(before, {k: actor['vars'][k] for k in before})
            self.assertEqual(active, JOURNAL in actor['journal_entries'])
            self.assertNotIn('sb_gaza.001', actor.get('events', []))
            self.assertEqual(FOUNDER_EVENTS, actor['queue'])
            self.assertTrue(rt.founder['is_immortal'])
            self.assertTrue(rt.condition(field(S2[100], 'trigger'), actor))
            actor['vars'].pop('sb_ngu_inherited_gza_content_var')
            self.assertFalse(rt.condition(field(S2[100], 'trigger'), actor))


class SuccessionTests(GazaTestCase):
    def test_after_lobby_schedules_once_and_only_owns_new_immortality(self):
        self.assertEqual(['yes'], direct(AFTER_LOBBY, 'sb_gaza_schedule_founder_succession'))
        release = SUCCESSION['sb_gaza_release_founder']
        self.assertEqual([[('set_character_immortal', '=', 'no')]], list(nested(release, 'hidden_effect')))
        self.assertEqual(['no'], list(nested(release, 'set_character_immortal')))
        schedule = SUCCESSION['sb_gaza_schedule_founder_succession']
        self.assertIn([('name', '=', FOUNDER), ('value', '=', 'ruler'), ('days', '=', '8150')],
                      list(nested(schedule, 'set_variable')))
        for prior, monarchy in product((False, True), repeat=2):
            rt = GazaRuntime()
            rt.scopes['root'] = {'id': 'foreign', 'vars': {}}
            g = rt.country
            g['country_has_monarchy_law'] = monarchy
            rt.founder['is_immortal'] = prior
            for _ in range(2):
                rt.effect(schedule, g)
            self.assertEqual(prior or monarchy, rt.founder['is_immortal'])
            self.assertEqual(monarchy and not prior, PROTECTION in rt.founder['vars'])
            self.assertEqual(FOUNDER_EVENTS if monarchy else [], g['queue'])
            self.assertEqual([], rt.founder.get('queue', []))  # A delay on a character never runs.

    def test_the_founders_own_pulse_ends_his_protection_even_after_gaza_is_gone(self):
        expiry = HOOKS[EXPIRY]
        self.assertIn((EXPIRY, 'bare', EXPIRY), field(HOOKS['on_monthly_pulse_character'], 'on_actions'))
        for home, prior in product(('gaza', 'gone', 'late save'), (False, True)):
            rt = GazaRuntime()
            rt.founder['is_immortal'] = prior
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], rt.country)
            if home == 'gone':
                rt.country['alive'] = False
                rt.founder['owner'] = rt.por
            for rt.date, protected in (((1836, 2, 1), True), ((1858, 4, 30), True), ((1858, 5, 1), False), ((1861, 1, 1), False)):
                if home == 'late save' and rt.date < (1861, 1, 1):
                    continue
                rt.scopes = {'root': rt.founder}
                if rt.condition(field(expiry, 'trigger'), rt.founder):
                    rt.effect(field(expiry, 'effect'), rt.founder)
                # Immortality granted by another story is never ours to take.
                self.assertEqual(prior or protected, rt.founder['is_immortal'], (home, prior, rt.date))
                self.assertEqual(protected and not prior, PROTECTION in rt.founder['vars'])

    def test_registered_deposition_death_and_republic_callbacks_release_the_founder(self):
        for callback in ('on_ruler_selected', 'on_character_death', 'on_law_activated'):
            rt = GazaRuntime()
            g = rt.country
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
            handler = 'sb_gaza_' + callback
            self.assertIn((handler, 'bare', handler), field(HOOKS[callback], 'on_actions'))
            hook = HOOKS[handler]
            if callback == 'on_ruler_selected':
                root = g['ruler'] = rt.character('GZA_mawewe')
                rt.scopes['previous'] = rt.founder
            elif callback == 'on_character_death':
                root = rt.founder
                root['alive'] = False
            else:
                root = {'owner': g}
                self.assertFalse(rt.condition(field(hook, 'trigger'), root))
                g['country_has_monarchy_law'] = False
            rt.scopes['root'] = root
            for trigger in direct(hook, 'trigger'):
                self.assertTrue(rt.condition(trigger, root))
            rt.effect(field(hook, 'effect'), root)
            self.assertFalse(rt.founder['is_immortal'])
            self.assertNotIn(FOUNDER, g['vars'])
            rt.scopes = {'root': g}
            self.assertFalse(rt.condition(field(S2[100], 'trigger'), g))

    def test_mawewe_and_mzila_are_unique_and_dead_princes_are_not_recreated(self):
        templates = definitions('common/character_templates/sb_gaza_court_characters.txt')
        self.assertEqual({'GZA_mawewe'}, set(templates))
        self.assertEqual('"Mawewe"', field(templates['GZA_mawewe'], 'first_name'))
        self.assertEqual('cu:shangaan', field(templates['GZA_mawewe'], 'culture'))
        for alive in (False, True):
            rt = GazaRuntime()
            mzila = rt.character('GZA_mzila')
            mzila['alive'] = alive
            rt.character('GZA_mawewe')['alive'] = False
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], rt.country)
            rt.effect(field(S2[100], 'immediate'), rt.country)
            self.assertNotIn('create_character', rt.trace)
            self.assertNotIn('sb_gaza_mawewe', rt.scopes)
            self.assertEqual(alive, 'sb_gaza_mzila' in rt.scopes)
            rt.answer(S2[100])
            self.assertIs(mzila if alive else None, rt.country.get('heir'))
            self.assertFalse(rt.founder['alive'])
            self.assertNotIn('sb_gaza_rival_scope', rt.country['vars'])

    def test_held_succession_matches_default_name_and_rival_to_available_princes(self):
        default, alternative = direct(S2[100], 'option')
        self.assertEqual('yes', field(default, 'default_option'))
        for first, second in product(('available', 'dead', 'void', 'exiled', 'foreign'), repeat=2):
            with self.subTest(mawewe=first, mzila=second):
                rt = GazaRuntime()
                g = rt.country
                rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
                rt.effect(field(S2[100], 'immediate'), g)
                mawewe, mzila = rt.scopes['sb_gaza_mawewe'], rt.scopes['sb_gaza_mzila']
                for prince, status in ((mawewe, first), (mzila, second)):
                    prince.update(alive=status != 'dead', is_in_void=status == 'void',
                                  is_in_exile_pool=status == 'exiled', owner=rt.por if status == 'foreign' else g)
                both = first == second == 'available'
                heir = mawewe if first == 'available' else mzila if second == 'available' else None
                suffix = 'a' if heir is mawewe else 'b' if heir is mzila else 'native'
                self.assertEqual(['sb_gaza_succession.100.' + suffix],
                                 [field(n, 'text') for n in direct(default, 'name') if rt.condition(field(n, 'trigger'), g)])
                self.assertEqual(both, rt.condition(field(alternative, 'trigger'), g))
                rt.answer(S2[100])
                self.assertIs(heir, g.get('heir'))
                self.assertIs(mzila if both else None, g['vars'].get('sb_gaza_rival_scope'))
                self.assertFalse(rt.founder['alive'])
                self.assertFalse(rt.founder['is_immortal'])

    def test_held_mzila_answer_still_designates_him_after_mawewe_dies_or_leaves(self):
        for status in ('dead', 'foreign'):
            rt = GazaRuntime()
            g = rt.country
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
            rt.effect(field(S2[100], 'immediate'), g)
            alternative = field(direct(S2[100], 'option')[1], 'trigger')
            self.assertTrue(rt.condition(alternative, g))
            rt.scopes['sb_gaza_mawewe'].update(alive=status != 'dead', owner=rt.por if status == 'foreign' else g)
            self.assertFalse(rt.condition(alternative, g))
            rt.answer(S2[100], 1)
            rt.effect(field(S2[100], 'after'), g)
            self.assertIs(rt.scopes['sb_gaza_mzila'], g.get('heir'))
            self.assertFalse(rt.founder['alive'])
            self.assertNotIn('sb_gaza_rival_scope', g['vars'])

    def test_stale_second_option_releases_protection_without_forcing_native_death(self):
        rt, g = self.rt, self.gaza
        rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
        rt.effect(field(S2[100], 'immediate'), g)
        rt.scopes['sb_gaza_mzila']['is_in_exile_pool'] = True
        rt.answer(S2[100], 1)
        rt.effect(field(S2[100], 'after'), g)
        self.assertTrue(rt.founder['alive'])
        self.assertFalse(rt.founder['is_immortal'])
        self.assertNotIn(FOUNDER, g['vars'])
        self.assertNotIn('heir', g)

    def test_death_description_prioritises_claimant_count_over_compact_and_capital(self):
        base = 'sb_gaza_succession.100.d'
        for compact, seat in product(('direct', 'tributary'), ('north', 'south')):
            rt = GazaRuntime()
            g = rt.country
            rt.effect(field(S2[100], 'immediate'), g)
            g['vars'][f'sb_gaza_compact_{compact}_var'] = 1
            g['vars'][f'sb_gaza_seat_{seat}_var'] = 1
            g['capital'] = rt.lm if seat == 'north' else rt.north
            self.assertEqual(base, rt.description(S2[100]))
            g['capital'] = rt.north if seat == 'north' else rt.lm
            self.assertEqual(f'{base}.{compact}_{seat}', rt.description(S2[100]))
            # Keep the saved capital reference stale while checking the actual holdings.
            for state in (rt.lm, rt.north):
                rt.transfer(state, rt.por)
                south_only = state is rt.north and compact == 'direct' and seat == 'south'
                self.assertEqual(base + '.direct_south' if south_only else base, rt.description(S2[100]))
                rt.transfer(state, g)
            for prince in ('sb_gaza_mawewe', 'sb_gaza_mzila'):
                with patch.dict(rt.scopes[prince], alive=False):
                    self.assertEqual(base + '.sole', rt.description(S2[100]))
            rt.scopes['sb_gaza_mawewe']['alive'] = False
            rt.scopes['sb_gaza_mzila']['owner'] = rt.por
            self.assertEqual(base + '.native', rt.description(S2[100]))

    def test_1858_designation_precedes_release_and_only_a_live_contest_opens_the_journal(self):
        death = field(SUCCESSION['sb_gaza_founder_death'], 'scope:sb_gaza_founder')
        self.assertEqual('yes', field(death, 'kill_character'))
        for choice in (0, 1):
            rt = GazaRuntime()
            g = rt.country
            mzila = rt.character('GZA_mzila')
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
            rt.effect(field(S2[100], 'immediate'), g)
            self.assertIs(mzila, rt.scopes['sb_gaza_mzila'])
            self.assertEqual(1, rt.trace.count('create_character'))
            rt.trace.clear()
            rt.answer(S2[100], choice)
            rt.effect(field(S2[100], 'after'), g)
            self.assertEqual(['set_heir', 'sb_gaza_release_founder', 'set_character_immortal', 'kill_character'],
                             [k for k in rt.trace if k in ('set_heir', 'sb_gaza_release_founder',
                                                          'set_character_immortal', 'kill_character')])
            self.assertFalse(rt.founder['is_immortal'])
            self.assertFalse(rt.founder['alive'])
            self.assertEqual(('GZA_mawewe', 'GZA_mzila')[choice], g['heir']['template'])
            self.assertIs(g['heir'], g['vars']['sb_gaza_incumbent_scope'])
            self.assertEqual(dict(on_action='sb_gaza_confirm_accession', days='1'), g['queue'][-1])
            self.assertNotIn(FOUNDER, g['vars'])
            self.assertIn('sb_gaza_100_resolved_var', g['vars'])
            rt.scopes = {'root': g}
            self.assertFalse(rt.condition(field(S2[101], 'trigger'), g))
            g['ruler'] = g['heir']  # Supply the result of native accession one tick later.
            rt.effect(field(HOOKS['sb_gaza_confirm_accession'], 'effect'), g)
            self.assertIn(SUCCESSION_JE, g['journal_entries'])
            self.assertEqual([10, 25], [rt.bars[b] for b in BARS])
            self.assertEqual(FOUNDER_EVENTS + [dict(on_action='sb_gaza_confirm_accession', days='1')], g['queue'])
            self.assertFalse(rt.condition(field(S2[101], 'trigger'), g))
            g['vars']['sb_gaza_rival_scope']['alive'] = False
            self.assertFalse(rt.condition(GATES['sb_gaza_contest_live'], g))

    def test_legacy_1861_backing_rechecked_at_answer_and_domestic_challenges_still_settle_in_1862(self):
        for rival, presence, answer, settlement in product(
                ('GZA_mzila', 'GZA_mawewe'), ('live', 'absent', 'lost', 'no_coast'), (0, 1), (0, 1)):
            rt = GazaRuntime()
            g = rt.country
            incumbent = g['ruler'] = rt.character('GZA_mawewe' if rival == 'GZA_mzila' else 'GZA_mzila')
            challenger = rt.character(rival)
            g['vars'].update(sb_gaza_100_resolved_var=1, sb_gaza_incumbent_scope=incumbent,
                             sb_gaza_rival_scope=challenger)
            rt.refs['c:SWZ'] = dict(id='SWZ', alive=True)
            tag = 'POR' if rival == 'GZA_mzila' else 'SWZ'
            backer = rt.refs['c:' + tag]
            if presence == 'absent':
                del rt.refs['c:' + tag]
            if presence == 'no_coast':
                rt.por['states'].clear()
            self.assertTrue(rt.condition(field(S2[101], 'trigger'), g))
            rt.effect(field(S2[101], 'immediate'), g)
            backed = presence != 'absent' and (tag != 'POR' or presence != 'no_coast')
            self.assertIs(backer if backed else None, rt.scopes.get('sb_gaza_backer'))
            suffix = '.' + tag.lower() if backed else ''
            self.assertEqual('sb_gaza_succession.101.d' + suffix, rt.description(S2[101]))
            self.assertEqual('sb_gaza_succession.101.f' + suffix, rt.description(S2[101], 'flavor'))
            if presence == 'lost':
                backer['alive'] = False
            rt.answer(S2[101], answer)
            rt.answer(S2[101], answer)
            self.assertEqual([(tag, (-15, 15)[answer])] if backed and backer['alive'] else [],
                             g.get('change_relations', []))
            self.assertEqual((10000, 19000)[answer], g['gold_reserves'])
            self.assertEqual([dict(id='sb_gaza_succession.102', years='1', popup='yes')], g['queue'])
            rt.scopes = {'root': g}
            self.assertTrue(rt.condition(field(S2[102], 'trigger'), g))
            rt.effect(field(S2[102], 'immediate'), g)
            rt.answer(S2[102], settlement)
            self.assertIs(challenger if settlement else incumbent, g['ruler'])
            self.assertEqual(24, g['modifiers']['sb_gaza_throne_settled'])
            self.assertEqual(answer != settlement, 'sb_gaza_add_5_radicals' in rt.trace)
            self.assertEqual({'sb_gaza_100_resolved_var': 1, RESULT: 7}, g['vars'])
            rt.answer(S2[102], 1 - settlement)
            self.assertIs(challenger if settlement else incumbent, g['ruler'])
            self.assertFalse(rt.condition(field(S2[102], 'trigger'), g))


class DynasticCrisisTests(GazaTestCase):
    def designated(self, preference=None, choice=0):
        rt = GazaRuntime()
        g = rt.country
        g['heir'] = rt.character('GZA_mzila')
        rt.refs['c:SWZ'] = dict(id='SWZ', alive=True, vars={})
        rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
        for event, answer in ((90, preference), (100, choice)):
            if answer is None:
                continue  # A 0.23.2 save has only .100 queued.
            rt.scopes = {'root': g}
            self.assertTrue(rt.condition(field(S2[event], 'trigger'), g))
            rt.effect(field(S2[event], 'immediate'), g)
            self.assertEqual(1, rt.trace.count('create_character'))
            rt.answer(S2[event], answer)
            if event == 90:
                self.assertEqual(answer + 1, g['vars'][PREFERENCE])
                name = 'sb_gaza_uncommitted_succession' if answer == 2 else 'sb_gaza_royal_endorsement'
                self.assertEqual(72, g['modifiers'][name])
                self.assertFalse(rt.condition(field(S2[event], 'trigger'), g))
                self.assertIs(g['ruler'], rt.founder)
        self.assertEqual(dict(on_action='sb_gaza_confirm_accession', days='1'), g['queue'].pop())
        g['queue'].clear()
        g['ruler'] = g['heir']
        rt.scopes = {'root': g}
        return rt

    def accession(self, preference=None, choice=0):
        rt = self.designated(preference, choice)
        g = rt.country
        rt.effect(field(HOOKS['sb_gaza_confirm_accession'], 'effect'), g)
        self.assertEqual([(1, 0)], rt.succession_attempts)
        self.assertIn(SUCCESSION_JE, g['journal_entries'])
        self.assertNotIn(SUCCESSION_JE, g['inactive_journal_entries'])
        rt.scopes['journal_entry'] = rt.bars
        return rt

    def test_preference_and_actual_accession_select_the_two_starting_bars(self):
        self.modifier('sb_gaza_royal_endorsement', country_authority_add='-100')
        self.modifier('sb_gaza_uncommitted_succession', country_prestige_add='5')
        self.assertFalse(direct(CRISIS, 'is_shown_when_inactive'))
        self.assertFalse(direct(CRISIS, 'disable_evaluation'))
        self.assertEqual(['no', 'no'], [field(CRISIS, k) for k in ('transferable', 'can_revolution_inherit')])
        self.assertEqual(list(BARS), direct(CRISIS, 'scripted_progress_bar'))
        for bar in BARS:
            nodes = PROGRESS[bar]
            self.assertEqual(['0', '0', '100'], [field(nodes, k) for k in ('start_value', 'min_value', 'max_value')])
            pulse, = field(nodes, 'monthly_progress')
            self.assertEqual([('sb_gaza_succession_peacetime', '=', 'yes')], field(field(pulse[2], 'limit'), 'owner'))
        for preference, choice in product((0, 1, 2, None), (0, 1)):
            rt = self.accession(preference, choice)
            self.assertEqual(('GZA_mawewe', 'GZA_mzila')[choice], rt.country['ruler']['template'])
            rival = rt.country['vars']['sb_gaza_rival_scope']
            self.assertEqual(('GZA_mzila', 'GZA_mawewe')[choice], rival['template'])
            self.assertTrue(rival['politician'])
            self.assertEqual(100, rival['careers']['politician'])
            expected = (10, 25) if preference in (None, 2) else (20, 10) if preference == choice else (0, 45)
            self.assertEqual(expected, tuple(rt.bars[b] for b in BARS), (preference, choice))
            self.assertNotIn(PREFERENCE, rt.country['vars'])
            self.assertEqual(expected == (0, 45), 'sb_gaza_preference_defied_var' in rt.country['vars'])
            self.assertFalse(rt.country['modifiers'])

    def test_endorsement_and_neutrality_keep_the_heir_and_retain_only_the_other_prince(self):
        for choice, years in product((1, 2), (None, 0, 4, 100, 125)):
            with self.subTest(choice=choice, years=years):
                rt = GazaRuntime()
                g = rt.country
                mzila = g['heir'] = rt.character('GZA_mzila')
                if years is not None:
                    mawewe = rt.character('GZA_mawewe')
                    if years:
                        mawewe['politician'] = True
                        mawewe['careers']['politician'] = years
                rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
                rt.effect(field(S2[90], 'immediate'), g)
                self.assertNotIn('politician', mzila)
                prince = rt.scopes['sb_gaza_mawewe']
                self.assertTrue(prince['politician'])
                self.assertEqual(max(100, years or 0), prince['careers']['politician'])
                rt.answer(S2[90], choice)
                self.assertIs(mzila, g['heir'])
                self.assertNotIn('politician', mzila)
                self.assertEqual(choice + 1, g['vars'][PREFERENCE])
                self.assertNotIn('set_heir', rt.trace)
                self.assertEqual(int(not years), rt.trace.count('add_character_role'))
                self.assertEqual(int((years or 0) < 100), rt.trace.count('set_career_length'))

    def test_discovery_does_not_assign_a_political_career_to_a_ruler(self):
        rt = self.rt
        prince = rt.por['ruler'] = rt.character('GZA_mawewe')
        rt.effect(field(S2[100], 'immediate'), rt.country)
        self.assertIs(prince, rt.scopes['sb_gaza_mawewe'])
        self.assertNotIn('politician', prince)

    def test_designation_restores_the_displaced_heir_before_changing_heirs(self):
        rt, g = self.rt, self.gaza
        mzila = g['heir'] = rt.character('GZA_mzila')
        rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], g)
        rt.effect(field(S2[100], 'immediate'), g)
        self.assertNotIn('politician', mzila)
        rt.trace.clear()
        rt.answer(S2[100], 0)
        self.assertIs(mzila, g['vars']['sb_gaza_rival_scope'])
        self.assertEqual(100, mzila['careers']['politician'])
        self.assertLess(rt.trace.index('set_career_length'), rt.trace.index('set_heir'))

    def test_duplicate_confirmation_cannot_reseed_a_live_crisis(self):
        rt = self.accession(1, 0)
        g = rt.country
        g['vars'][MONTH] = 12
        rt.bars.update(dict(zip(BARS, (37, 61))))
        # The rival may die before a second confirmation arrives. The open journal settles that itself.
        for rival_lives in (True, False):
            g['vars']['sb_gaza_rival_scope']['alive'] = rival_lives
            before = g['vars'].copy()
            rt.effect(field(HOOKS['sb_gaza_confirm_accession'], 'effect'), g)
            self.assertEqual([(1, 0)], rt.succession_attempts)
            self.assertEqual(before, g['vars'])
            self.assertEqual([37, 61], list(rt.bars.values()))

    def test_rejected_add_rolls_back_only_the_provisional_opening(self):
        hidden = ('is_shown_when_inactive', '=', [('always', '=', 'no')])
        with patch(__name__ + '.CRISIS', CRISIS + [hidden]):
            rt = self.designated(0, 1)
            g = rt.country
            before = g['vars'].copy()
            self.assertEqual(1, before[PREFERENCE])
            self.assertEqual({SUCCESSION_JE}, g['inactive_journal_entries'])
            rt.effect(field(HOOKS['sb_gaza_confirm_accession'], 'effect'), g)
            self.assertEqual([(1, 0)], rt.succession_attempts)
            self.assertNotIn(SUCCESSION_JE, g['journal_entries'])
            self.assertFalse(rt.bars)
            self.assertNotIn('sb_gaza_shift_bars', rt.trace)
            self.assertEqual(before, g['vars'])
            for name in ('sb_gaza_incumbent_scope', 'sb_gaza_rival_scope'):
                self.assertIs(before[name], g['vars'][name])

    def test_1853_used_template_is_reused_or_skipped_even_after_death(self):
        for alive in (True, False):
            rt = GazaRuntime()
            rt.character('GZA_mzila')
            prince = rt.character('GZA_mawewe')
            prince['alive'] = alive
            rt.effect(SUCCESSION['sb_gaza_schedule_founder_succession'], rt.country)
            self.assertEqual(alive, rt.condition(field(S2[90], 'trigger'), rt.country))
            rt.effect(field(S2[90], 'immediate'), rt.country)
            self.assertIs(prince if alive else None, rt.scopes.get('sb_gaza_mawewe'))
            self.assertNotIn('create_character', rt.trace)

    def offer_portugal(self, rt, answer=0):
        g, por = rt.country, rt.por
        self.assertFalse(por['queue'])  # A Portuguese holding in LM alone is insufficient.
        rt.north['land_borders'] = {'POR'}
        rt.effect(SUPPLY_PULSE, g)
        self.assertEqual([dict(id='sb_gaza_succession.120', popup='yes')], por['queue'])
        self.assertTrue(rt.condition(field(S2[120], 'trigger'), por))
        with patch.dict(rt.scopes, root=por):
            self.assertIs(g, rt.scopes['sb_gaza_court'])
            self.assertIs(g['vars']['sb_gaza_rival_scope'], rt.scopes['sb_gaza_rival'])
            if answer is not None:
                self.reply_portugal(rt, answer)
                self.assertFalse(rt.condition(field(S2[120], 'trigger'), por))

    def reply_portugal(self, rt, answer):
        option = direct(S2[120], 'option')[answer]
        rt.effect([n for n in option if n[0] == 'if'], rt.por)

    def start_funding(self, rt):
        start = FUNDING['sb_gaza_fund_rival']
        with patch.dict(rt.scopes, root=rt.por):
            for key in ('is_shown', 'possible'):
                self.assertTrue(rt.condition(field(start, key), rt.por))
            rt.effect(field(start, 'when_taken'), rt.por)
            self.assertFalse(rt.condition(field(start, 'is_shown'), rt.por))
            self.assertIs(rt.country['vars']['sb_gaza_rival_scope'], rt.por['vars']['sb_gaza_backed_prince_scope'])

    def test_offer_on_accession_or_late_contact_and_stale_answers(self):
        rt = self.designated()
        g = rt.country
        rt.north['land_borders'] = {'POR'}
        rt.por['states'].clear()
        rt.state(rt.por, NORTH)
        rt.effect(field(HOOKS['sb_gaza_confirm_accession'], 'effect'), g)
        self.assertEqual([dict(id='sb_gaza_succession.120', popup='yes')], rt.por['queue'])
        self.reply_portugal(rt, 1)
        self.reply_portugal(rt, 0)
        self.reply_portugal(rt, 1)
        rt.effect(SUPPLY_PULSE, g)
        self.assertEqual([('GZA', 25)], rt.por['change_relations'])
        self.assertFalse(rt.por['vars'])
        self.assertEqual(1, len(rt.por['queue']))
        for reason in ('border', 'prince', 'mobilisation', 'settled'):
            rt = self.accession()
            self.offer_portugal(rt, None)
            g = rt.country
            if reason == 'border':
                rt.north['land_borders'].clear()
            elif reason == 'prince':
                g['vars']['sb_gaza_rival_scope'] = rt.character('GZA_mzila')
            else:
                g['vars'][PREP if reason == 'mobilisation' else RESULT] = 1
            self.assertTrue(rt.condition(field(S2[120], 'cancellation_trigger'), rt.por))
            for answer in (0, 1):
                self.reply_portugal(rt, answer)
            self.assertNotIn('change_relations', rt.por)
            self.assertFalse(rt.por['vars'])

    def test_gaza_dynasty_alone_keeps_the_contest_and_existing_shipment_schedule_in_mzansi(self):
        for founder, inherited in product(('GZA', None), (False, True)):
            rt = self.accession(preference=0)
            g = rt.country
            self.offer_portugal(rt)
            self.start_funding(rt)
            rt.effect(field(SUCCESSION_BUTTONS['sb_gaza_succession_interdict_patron_button'], 'effect'), g)
            rt.effect(SUPPLY_PULSE, g)
            self.assertIn('sb_gaza_shipped_var', rt.por['vars'])
            g['vars'][MONTH] = 23
            g['id'] = 'MZA'
            if founder == 'GZA':
                g['history'] = ['GZA']
            if inherited:
                g['vars']['sb_ngu_inherited_gza_content_var'] = 1
            keep = founder == 'GZA' or inherited
            self.assertFalse(rt.condition(GATES['sb_gaza_is_gaza_origin'], g))
            self.assertEqual(keep, rt.condition(GATES['sb_gaza_contest_live'], g))
            self.assertEqual(not keep, rt.condition(field(direct(CRISIS, 'outcome')[-1], 'trigger'), g))
            if keep:
                rt.effect(SUPPLY_PULSE, g)
                self.assertEqual(24, g['vars'][MONTH])
                self.assertEqual('sb_gaza_succession.101', g['queue'][-1]['id'])
                self.assertEqual((18500, 19800, 10.50), (rt.por['gold_reserves'], g['gold_reserves'], rt.bars[BARS[1]]))
                self.assertIs(g['vars']['sb_gaza_rival_scope'], rt.por['vars']['sb_gaza_backed_prince_scope'])
                self.assertIn('sb_gaza_interdict_var', g['vars'])
                g['country_has_monarchy_law'] = False
                self.assertTrue(rt.condition(field(direct(CRISIS, 'outcome')[-1], 'trigger'), g))

    def test_paid_shipments_and_interdiction_only_charge_active_months(self):
        start, stop = [SUCCESSION_BUTTONS['sb_gaza_succession_' + key + '_button']
                       for key in ('interdict_patron', 'end_interdiction')]
        for choice in (0, 1):
            rt = self.accession(choice=choice)
            g, por = rt.country, rt.por
            self.offer_portugal(rt)
            rt.effect(SUPPLY_PULSE, g)
            self.assertFalse(rt.condition(field(start, 'visible'), g))
            self.assertEqual(20000, por['gold_reserves'])
            self.assertNotIn('sb_gaza_shipped_var', por['vars'])
            self.start_funding(rt)
            self.assertTrue(rt.condition(field(start, 'visible'), g))
            self.assertTrue(rt.condition(field(start, 'possible'), g))
            rt.effect(field(start, 'effect'), g)
            self.assertFalse(rt.condition(field(start, 'visible'), g))
            self.assertTrue(rt.condition(field(stop, 'visible'), g))
            rt.effect(SUPPLY_PULSE, g)
            self.assertEqual((19250, 19900, 25.25), (por['gold_reserves'], g['gold_reserves'], rt.bars[BARS[1]]))
            self.assertEqual([('POR', -1)], g['change_relations'])
            rt.effect(field(stop, 'effect'), g)
            rt.effect(SUPPLY_PULSE, g)
            self.assertEqual((18500, 19900, 25.75), (por['gold_reserves'], g['gold_reserves'], rt.bars[BARS[1]]))
            rt.effect(field(start, 'effect'), g)
            rt.effect(field(FUNDING['sb_gaza_end_funding'], 'when_taken'), por)
            self.assertNotIn('sb_gaza_interdict_var', g['vars'])
            rt.effect(SUPPLY_PULSE, g)
            self.start_funding(rt)
            rt.north['land_borders'].clear()
            rt.effect(SUPPLY_PULSE, g)
            self.assertNotIn('sb_gaza_funding_var', por['vars'])
            self.assertIn('sb_gaza_shipped_var', por['vars'])
            self.assertEqual((18500, 19900, 25.75), (por['gold_reserves'], g['gold_reserves'], rt.bars[BARS[1]]))
            rt.bars[BARS[1]] = 100
            rt.effect(SUPPLY_PULSE, g)
            self.assertEqual(INVOLVEMENT, por['involvement'])
            self.assertFalse(por['vars'])
            self.assertEqual([('POR', -1)], g['change_relations'])
            self.assertEqual(1, len(por['queue']))

    def test_shipment_coup_records_payment_before_installation_and_never_awards_a_pledge(self):
        for intercept, paid, success in product((False, True), repeat=3):
            rt = self.accession()
            g, por = rt.country, rt.por
            self.offer_portugal(rt)
            self.start_funding(rt)
            if intercept:
                rt.effect(field(SUCCESSION_BUTTONS['sb_gaza_succession_interdict_patron_button'], 'effect'), g)
            rt.bars[BARS[1]] = 100 - ((.25 if intercept else .50) if paid else 0)
            if not success:
                rt.reject_ruler = g['vars']['sb_gaza_rival_scope']
            rt.effect(SUPPLY_PULSE, g)
            rt.effect(SUPPLY_PULSE, g)
            self.assertEqual(20000 - 750 * paid, por['gold_reserves'])
            self.assertEqual(20000 - 100 * (intercept and paid), g['gold_reserves'])
            self.assertEqual(INVOLVEMENT if paid and success else [], por.get('involvement', []))
            self.assertNotIn('sb_gaza_civil_war_victor', g['ruler'].get('modifiers', {}))
            self.assertFalse(por['vars'])

    def test_insufficient_funds_or_default_stop_only_the_affected_action(self):
        for side, default in product(('GZA', 'POR'), (False, True)):
            rt = self.accession()
            g, por = rt.country, rt.por
            self.offer_portugal(rt)
            self.start_funding(rt)
            rt.effect(field(SUCCESSION_BUTTONS['sb_gaza_succession_interdict_patron_button'], 'effect'), g)
            payer = g if side == 'GZA' else por
            payer.update(in_default=default, credit=0, gold_reserves=20000 if default else (99 if side == 'GZA' else 749))
            before = (g['gold_reserves'], por['gold_reserves'])
            rt.effect(SUPPLY_PULSE, g)
            self.assertEqual(before[0], g['gold_reserves'])
            self.assertEqual(before[1] - (750 if side == 'GZA' else 0), por['gold_reserves'])
            self.assertEqual(25.50 if side == 'GZA' else 25, rt.bars[BARS[1]])
            self.assertNotIn('change_relations', g)
            self.assertNotIn('sb_gaza_interdict_var', g['vars'])

    def test_domestic_buttons_apply_their_own_cooldowns_and_shifts(self):
        self.assertCountEqual(SUCCESSION_BUTTONS, direct(CRISIS, 'scripted_button'))
        self.assertEqual(5, len(SUCCESSION_BUTTONS))
        for key, months, suppression, peril in (
                ('muster', 18, 16, 10), ('indunas', 18, 5, -12),
                ('tributaries', 24, 0, -12)):
            rt = self.accession()
            g = rt.country
            g['government_legitimacy'] = 60
            button = SUCCESSION_BUTTONS['sb_gaza_succession_' + key + '_button']
            self.assertEqual(str(months), field(field(button, 'cooldown'), 'months'))
            self.assertTrue(rt.condition(field(button, 'visible'), g))
            rt.effect(field(button, 'effect'), g)
            self.assertEqual([10 + suppression, 25 + peril], list(rt.bars.values()))
            g['vars'][PREP] = 1
            self.assertFalse(rt.condition(field(button, 'visible'), g))

    def test_paid_choices_recheck_cash_default_and_strict_player_credit_limit(self):
        muster = SUCCESSION_BUTTONS['sb_gaza_succession_muster_button']
        for event, choice, change in ((None, None, (16, 10)), (101, 1, (8, -5)),
                                      (111, 2, (4, -10)), (112, 1, (8, -5))):
            for ai, default, cash, debt, credit in product(
                    (True, False), (True, False), (10000, 3000, 0, -1000), (0, 3000), (0, 10000, 10001, 13001)):
                rt = self.accession()
                g = rt.country
                if event == 101:
                    g['vars'][MONTH] = 24
                    rt.effect(field(S2[101], 'immediate'), g)
                g.update(is_ai=ai, in_default=default, gold_reserves=cash, principal=debt, credit=credit)
                projected = debt + max(0, 10000 - max(0, cash))
                self.assertEqual(projected, rt.ref('sb_gaza_succession_projected_principal', g))
                allowed = not default and (cash >= 10000 or (not ai and projected < credit))
                gate = field(direct(S2[event], 'option')[choice], 'trigger') if event else field(muster, 'possible')
                self.assertEqual(allowed, rt.condition(gate, g))
                if event:
                    rt.answer(S2[event], choice)  # Also execute stale choices after losing eligibility.
                else:
                    rt.effect(field(muster, 'effect'), g)
                self.assertEqual(cash - 10000 * allowed, g['gold_reserves'])
                self.assertEqual([10 + change[0] * allowed, 25 + change[1] * allowed], list(rt.bars.values()))
                self.assertNotIn('change_relations', g)

    def test_ai_muster_retains_reserve_buffer_and_avoids_coup(self):
        rt = self.accession()
        g = rt.country
        chance = field(SUCCESSION_BUTTONS['sb_gaza_succession_muster_button'], 'ai_chance')
        for cash, default, reserves, peril in product((9999, 10000), (False, True), (.39, .40), (79.75, 80)):
            g.update(is_ai=True, gold_reserves=cash, in_default=default, scaled_gold_reserves=reserves)
            rt.bars[BARS[1]] = peril
            expected = cash >= 10000 and not default and reserves >= .40 and peril < 80
            self.assertEqual(50 if expected else 0, rt.calc(chance, g))

    def test_domestic_incidents_fire_once_without_a_patron(self):
        pulse = field(field(CRISIS, 'on_monthly_pulse'), 'effect')
        for choice in (0, 1):
            rt = self.accession(choice=choice)
            g = rt.country
            seen = []
            for month in range(1, 49):
                rt.effect(pulse, g)
                if not g['queue']:
                    continue
                dispatch, = g['queue']
                g['queue'].clear()
                number = int(dispatch['id'].split('.')[1])
                seen.append((month, number))
                self.assertEqual({'id': f'sb_gaza_succession.{number}', 'popup': 'yes'}, dispatch)
                event = S2[number]
                self.assertTrue(rt.condition(field(event, 'trigger'), g))
                rt.effect(field(event, 'immediate'), g)
                if number == 101:
                    self.assertNotIn('sb_gaza_backer', rt.scopes)
                    self.assertFalse(rt.condition(field(event, 'trigger'), g))
                    state = rt.bars.copy()
                    with patch.dict(g['vars'], {PREP: 1}):
                        self.assertTrue(rt.condition(field(event, 'cancellation_trigger'), g))
                        rt.answer(event)
                        self.assertEqual(state, rt.bars)
                    rt.answer(event)
                    rt.answer(event)
                    self.assertNotIn('change_relations', g)
                    self.assertEqual([35, 55], list(rt.bars.values()))
                    self.assertNotIn('sb_gaza_rival_momentum_var', g['vars'])
                else:
                    self.assertEqual(3, len(direct(event, 'option')))
                    with patch.dict(g['vars'], {PREP: 1}):
                        state = rt.bars.copy()
                        self.assertTrue(rt.condition(field(event, 'cancellation_trigger'), g))
                        rt.answer(event)
                        self.assertEqual(state, rt.bars)
            self.assertEqual([(4, 110), (12, 111), (24, 101), (28, 112), (40, 113)], seen)
            self.assertFalse(rt.condition(GATES['sb_gaza_succession_actions_live'], g))

    def test_brother_returns_previews_match_both_caps_and_coup_priority(self):
        for choice, name, suppression, coup, expected in (
                (0, 'strike', 75, 69.75, (100, 99.75)), (0, 'strike', 75, 70, (100, 100)),
                (2, 'fortify', 88, 89.75, (100, 99.75)), (2, 'fortify', 88, 90, (100, 100)),
                (1, 'bribe', 92, 3, (100, 0)), (1, 'bribe', 92, 99, (100, 94))):
            rt = self.accession()
            g = rt.country
            g['vars'][MONTH] = 24
            rt.bars.update(dict(zip(BARS, (suppression, coup))))
            rt.effect(field(S2[101], 'immediate'), g)
            preview = tuple(rt.ref('sb_gaza_' + name + '_' + bar, g) for bar in ('suppression', 'coup'))
            self.assertEqual(expected, preview)
            rt.answer(S2[101], choice)
            self.assertEqual(preview, tuple(rt.bars.values()))
            self.assertEqual(expected[1] == 100, g['vars'].get(RESULT) == 8)
            self.assertEqual(expected[1] == 100, g.get('custom_tooltip') == 'sb_gaza_succession.101.coup.tt')
            self.assertEqual(expected[1] < 100, rt.condition(field(direct(CRISIS, 'outcome')[1], 'trigger'), g))

    def test_24_month_costs_and_eight_or_nine_interdictions_change_the_winner(self):
        for count in (8, 9, 24):
            rt = self.accession()
            g = rt.country
            rt.por['is_ai'] = True
            rt.north['land_borders'] = {'POR'}
            rt.effect(SUCCESSION['sb_gaza_offer_sponsorship'], g)
            self.reply_portugal(rt, 0)
            rt.bars.update(dict(zip(BARS, (76, 60))))
            # Hold domestic drift still to isolate the paid contribution.
            for month in range(1, 25):
                if month == 25 - count:
                    rt.effect(field(SUCCESSION_BUTTONS['sb_gaza_succession_interdict_patron_button'], 'effect'), g)
                rt.effect(SUPPLY_PULSE, g)
            self.assertEqual(18000, 20000 - rt.por['gold_reserves'])
            self.assertEqual(count * 100, 20000 - g['gold_reserves'])
            self.assertEqual([('POR', -1)] * count, g['change_relations'])
            self.assertEqual(72 - count * .25, rt.bars[BARS[1]])
            self.assertTrue(rt.condition(field(S2[101], 'trigger'), g))
            rt.effect(field(S2[101], 'immediate'), g)
            rt.answer(S2[101])
            self.assertEqual(100, rt.bars[BARS[0]])
            self.assertEqual(count == 8, RESULT in g['vars'])
            self.assertEqual(INVOLVEMENT if count == 8 else [], rt.por.get('involvement', []))

    def test_monthly_drift_uses_net_national_support_once(self):
        for radicals, loyalists, suppression, coup in (
                (.2, .2, 0, 0), (.15, .20, .1, 0), (.18, .05, 0, .26),
                (0, .5, .25, 0), (.5, 0, 0, .5), (.1208, .0281, 0, .1854)):
            rt = self.accession(preference=1)
            g = rt.country
            g.update(government_legitimacy=49, country_turmoil=.15, radical_fraction=radicals, loyalist_fraction=loyalists)
            rt.lm['turmoil'] = .25
            rt.add_pop(rt.lm, 1000, 'cu:tsonga', 'peasants')
            rt.lm['pops'][0]['pop_radical_fraction'] = .25
            rt.advance_bars()
            self.assertAlmostEqual(.50 + suppression, rt.bars[BARS[0]])
            self.assertAlmostEqual(45.75 + coup, rt.bars[BARS[1]])
            rt.lm['pops'][0]['culture'] = 'cu:ngoni'
            rt.por['alive'] = False
            g.update(government_legitimacy=75, country_turmoil=.14, radical_fraction=0, loyalist_fraction=0)
            rt.advance_bars()
            self.assertAlmostEqual(1.25 + suppression, rt.bars[BARS[0]])
            self.assertAlmostEqual(46.25 + coup, rt.bars[BARS[1]])
            before = rt.bars.copy()
            self.start_mobilisation(rt)
            rt.advance_bars()
            self.assertEqual(before, rt.bars)

    def run_trajectory(self, preference, choices, buttons):
        # Hold national conditions constant. Run the actual dispatch, option, button and outcome scripts.
        rt = self.accession(preference)
        g = rt.country
        g.update(government_legitimacy=60, country_turmoil=.10, gold_reserves=100000)
        pulse = field(field(CRISIS, 'on_monthly_pulse'), 'effect')
        victory = direct(CRISIS, 'outcome')[1]
        for month in range(1, 49):
            self.assertEqual(49 - month, rt.ref('sb_gaza_succession_months_remaining', g))
            for name in list(g['modifiers']):
                g['modifiers'][name] -= 1
                if g['modifiers'][name] == 0:
                    del g['modifiers'][name]
            rt.advance_bars()
            rt.effect(pulse, g)
            if g['queue'] and RESULT not in g['vars']:
                number = int(g['queue'].pop()['id'].split('.')[1])
                event = S2[number]
                self.assertTrue(rt.condition(field(event, 'trigger'), g))
                rt.effect(field(event, 'immediate'), g)
                options = direct(event, 'option')
                if choices:
                    choice = choices[number]
                else:
                    choice, = [i for i, o in enumerate(options) if direct(o, 'default_option') == ['yes']]
                for gate in direct(options[choice], 'trigger'):
                    self.assertTrue(rt.condition(gate, g))
                rt.answer(event, choice)
            for name, dates in buttons.items():
                if month not in dates:
                    continue
                button = SUCCESSION_BUTTONS['sb_gaza_succession_' + name + '_button']
                self.assertGreaterEqual(dates[1] - dates[0], int(field(field(button, 'cooldown'), 'months')))
                for gate in direct(button, 'visible') + direct(button, 'possible'):
                    self.assertTrue(rt.condition(gate, g))
                rt.effect(field(button, 'effect'), g)
            if rt.condition(field(victory, 'trigger'), g):
                rt.effect(field(victory, 'effect'), g)
                self.assertEqual(24, g['modifiers']['sb_gaza_throne_settled'])
                self.assertIn('sb_gaza_flee', rt.trace)
            if RESULT in g['vars'] or PREP in g['vars']:
                return month, *rt.bars.values(), g['vars'].get(RESULT, PREP)
        self.fail('No resolution or mobilisation at month 48')

    def test_all_twelve_succession_trajectories(self):
        harsh = {110: 0, 111: 0, 101: 0, 112: 0, 113: 1}
        balanced = {110: 2, 111: 0, 101: 2, 112: 1, 113: 1}
        conciliatory = {110: 1, 111: 2, 101: 1, 112: 2, 113: 0}
        # Honoured, uncommitted and defied accessions, in that order.
        for choices, buttons, expected in (
            ({}, {}, [(48, 72, 33, PREP), (48, 62, 48, PREP), (24, 55, 100, 8)]),
            (harsh, {'muster': (2, 20, 38)}, [(24, 100, 80, 1), (28, 100, 100, 8), (24, 87, 100, 8)]),
            (balanced, {'muster': (2, 20), 'indunas': (12, 30)},
             [(28, 100, 32, 1), (30, 100, 35.5, 1), (40, 100, 76, 1)]),
            (conciliatory, {'tributaries': (17, 41)},
             [(48, 36, 1.75, PREP), (48, 26, 1.75, PREP), (48, 19, 3.5, PREP)]),
        ):
            for preference, result in zip((0, 2, 1), expected):
                with self.subTest(preference=preference, actions=buttons):
                    self.assertEqual(result, self.run_trajectory(preference, choices, buttons))
        self.assertEqual((40, 97, 100, 8), self.run_trajectory(1, harsh, {'indunas': (6, 24, 42)}))

    def test_countdown_clamps_and_yields_to_mobilisation_then_active_war(self):
        rt = self.accession()
        g = rt.country
        for month in (0, 47, 48, 49):
            g['vars'][MONTH] = month
            self.assertEqual(max(0, 48 - month), rt.ref('sb_gaza_succession_months_remaining', g))
        for marker, suffix in ((None, '_status'), (PREP, '_mobilising_status'), (ACTIVE, '_war_status')):
            if marker:
                g['vars'][marker] = 1
            self.assertEqual(SUCCESSION_JE + suffix, rt.description(CRISIS, 'status_desc'))

    def test_coup_beats_suppression_on_tie_and_survives_the_ruler_callback(self):
        failure, victory, coup, war, invalid = direct(CRISIS, 'outcome')
        for choice, tie, host in product((0, 1), repeat=3):
            rt = self.accession(choice=choice)
            g = rt.country
            incumbent, rival = g['ruler'], g['vars']['sb_gaza_rival_scope']
            refuge = rt.por if choice else rt.refs['c:SWZ']
            refuge['alive'] = bool(host)
            rt.bars.update(dict(zip(BARS, (100, 99.75))))
            self.assertTrue(rt.condition(field(victory, 'trigger'), g))
            self.assertFalse(rt.condition(field(coup, 'trigger'), g))
            rt.bars.update(dict(zip(BARS, (84 if tie else 10, 90))))
            g['modifiers']['sb_gaza_compromise'] = 3
            rt.trace.clear()
            rt.effect(field(SUCCESSION_BUTTONS['sb_gaza_succession_muster_button'], 'effect'), g)
            self.assertEqual(8, g['vars'][RESULT])
            self.assertIs(g['ruler'], rival)
            self.assertEqual(1, rt.trace.count('sb_gaza_succession_cleanup'))
            self.assertEqual([coup], [o for o in (failure, victory, coup, war, invalid)
                                      if rt.condition(field(o, 'trigger'), g)])
            for name in (MONTH, PREP, ACTIVE, REWORK, 'sb_gaza_selecting_ruler_var', 'sb_gaza_rival_scope'):
                self.assertNotIn(name, g['vars'])
            if host:
                self.assertIs(incumbent['owner'], refuge)
            else:
                self.assertTrue(incumbent['is_in_exile_pool'])
            for state in g['states']:
                radicals = [(c, .05) for c in state['cultures'] if c not in ('cu:ngoni', 'cu:shangaan')]
                self.assertEqual(radicals * 2, state['add_radicals_in_state'])  # Muster and coup.
            self.assertEqual({'sb_gaza_compromise': 12}, g['modifiers'])
            self.assertEqual([dict(id='sb_gaza_succession.102', popup='yes')], g['queue'])
            self.assertEqual('sb_gaza_succession.102.d.coup', rt.description(S2[102]))
            self.assertNotIn('sb_gaza_mobilise_claimant', rt.trace)

    def test_failed_or_invalid_coup_never_exiles_or_announces_a_winner(self):
        for failure in ('dead', 'foreign', 'rejected'):
            rt = self.accession()
            g = rt.country
            incumbent, rival = g['ruler'], g['vars']['sb_gaza_rival_scope']
            if failure == 'dead':
                rival['alive'] = False
            elif failure == 'foreign':
                rival['owner'] = rt.por
            else:
                rt.reject_ruler = rival
            rt.bars[BARS[1]] = 100
            rt.effect(field(field(CRISIS, 'on_monthly_pulse'), 'effect'), g)
            self.assertEqual(int(failure == 'rejected'), rt.trace.count('set_character_as_ruler'))
            self.assertIs(incumbent, g['ruler'])
            self.assertNotIn('sb_gaza_flee', rt.trace)
            self.assertNotIn(RESULT, g['vars'])
            self.assertNotIn('sb_gaza_selecting_ruler_var', g['vars'])
            self.assertFalse(g['modifiers'])
            self.assertFalse(g['queue'])
            self.assertTrue(rt.condition(field(direct(CRISIS, 'outcome')[-1], 'trigger'), g))

    @staticmethod
    def add_igs(country):
        names = ('armed_forces', 'devout', 'industrialists', 'intelligentsia', 'landowners',
                 'petty_bourgeoisie', 'rural_folk', 'trade_unions')
        country['igs'] = []
        for name in names:
            ig = country['ig:ig_' + name] = dict(id=name, vars={}, modifiers={})
            country['igs'].append(ig)

    def start_mobilisation(self, rt):
        g = rt.country
        g['vars'][MONTH] = 47
        rt.effect(field(field(CRISIS, 'on_monthly_pulse'), 'effect'), g)
        self.assertIn(PREP, g['vars'])
        self.assertEqual(48, g['vars'][MONTH])

    def test_an_existing_mobilisation_never_reconstructs_a_defeat_record(self):
        rt = self.accession()
        g = rt.country
        self.add_igs(g)
        self.start_mobilisation(rt)
        del g['vars']['sb_gaza_igs_snapshotted_var']  # 0.23.9 campaign
        rt.effect(SUPPLY_PULSE, g)
        self.assertNotIn('sb_gaza_igs_snapshotted_var', g['vars'])
        g['vars'].update(sb_gaza_dynastic_war_active_var=1, sb_gaza_dynastic_ended_var=1)
        g['igs'][0]['modifiers']['revolution_lost_ig'] = 240
        rt.effect(field(HOOKS['sb_gaza_on_civil_war_won'], 'effect'), g)
        self.assertEqual(240, g['igs'][0]['modifiers']['revolution_lost_ig'])

    def test_deadlock_keeps_the_journal_open_and_failed_split_costs_the_country(self):
        failure, victory, coup, war, invalid = direct(CRISIS, 'outcome')
        self.assertFalse(direct(CRISIS, 'timeout'))
        for single_state in (False, True):
            rt = self.accession()
            g = rt.country
            self.add_igs(g)
            g['igs'][0]['modifiers']['revolution_lost_ig'] = 35
            if single_state:
                rt.transfer(rt.north, rt.por)
            for outcome in (failure, victory, coup, war, invalid):
                self.assertFalse(rt.condition(field(outcome, 'trigger'), g))
            pulse = field(field(CRISIS, 'on_monthly_pulse'), 'effect')
            self.start_mobilisation(rt)
            self.assertNotIn(ACTIVE, g['vars'])
            if not single_state:
                for month in range(12):
                    self.assertEqual(month, g['vars']['sb_gaza_mobilisation_month_var'])
                    self.assertFalse(rt.condition(field(failure, 'trigger'), g))
                    rt.effect(pulse, g)
                for marker in ('sb_gaza_split_pending_var', ACTIVE):
                    with patch.dict(g['vars'], {marker: 1}):
                        self.assertFalse(rt.condition(field(failure, 'trigger'), g))
            self.assertTrue(rt.condition(field(failure, 'trigger'), g))
            rt.effect(field(failure, 'effect'), g)
            self.assertEqual(6, g['vars'][RESULT])
            self.assertEqual((.20, '20', 10000), (g['radicals'], g['capital']['add_devastation'], g['gold_reserves']))
            self.assertEqual({'sb_gaza_compromise': 36}, g['modifiers'])
            self.assertNotIn(PREP, g['vars'])
            self.assertNotIn('coup_event_active', g['vars'])
            self.assertNotIn('sb_gaza_igs_snapshotted_var', g['vars'])
            self.assertNotIn('sb_gaza_prior_defeat_var', g['igs'][0]['vars'])
            self.assertEqual({'revolution_lost_ig': 35}, g['igs'][0]['modifiers'])
            self.assertFalse(rt.condition(field(victory, 'trigger'), g))

    def test_dynastic_revolution_requires_the_named_rival_and_matching_crown(self):
        movement = block('common/political_movements/sb_gaza_succession_movement.txt', 'movement_sb_gaza_succession')
        self.assertEqual('ideology_sb_gaza_contested_crown', field(movement, 'ideology'))
        self.assertEqual('no', field(field(movement, 'creation_trigger'), 'always'))
        possible = field(field(movement, 'revolution'), 'possible')
        for index, suffix in enumerate(('crown', 'social_crown'), 1):
            rt = self.accession()
            g = rt.country
            law = 'law_sb_gaza_contested_' + suffix
            gates = block('common/laws/06_sb_gaza_succession_laws.txt', law)
            self.assertFalse(rt.condition(field(gates, 'can_enact'), g))
            if index == 2:
                g['law'] = 'law_type:law_social_monarchy'
            self.start_mobilisation(rt)
            self.assertEqual(index, g['vars']['sb_gaza_original_monarchy_law_var'])
            self.assertTrue(rt.condition(field(gates, 'can_enact'), g))
            claimant = g['vars']['sb_gaza_rival_scope']
            faction, = g['movements']
            self.assertEqual('movement_sb_gaza_succession', faction['type'])
            self.assertIs(faction, g['vars']['sb_gaza_dynastic_movement_scope'])
            self.assertTrue(rt.condition(field(movement, 'character_support_trigger'), claimant))
            self.assertFalse(rt.condition(field(movement, 'character_support_trigger'), g['ruler']))
            faction['most_desired_law'] = 'law_type:' + law
            self.assertFalse(rt.condition(possible, faction))
            claimant['political_movement'] = faction
            self.assertTrue(rt.condition(possible, faction))
            with patch.dict(faction, most_desired_law='law_type:law_monarchy'):
                self.assertFalse(rt.condition(possible, faction))
            g.update(country_has_monarchy_law=False, law='law_type:' + law)
            g['vars'][ACTIVE] = 1
            self.assertTrue(rt.condition(GATES['sb_gaza_contest_live'], g))
            self.assertFalse(rt.condition(field(direct(CRISIS, 'outcome')[-1], 'trigger'), g))
            self.assertFalse(rt.condition(field(HOOKS['sb_gaza_on_law_activated'], 'trigger'), {'owner': g}))
            self.assertFalse(rt.condition(possible, faction))

    def test_disappearing_dynastic_war_cannot_be_replaced_by_an_unrelated_war_or_grant_victory(self):
        rt = self.accession()
        g = rt.country
        self.start_mobilisation(rt)
        war = dict(type='revolution')
        other = dict(type='revolution')
        g['wars'] = [war, other]
        g['vars'].update(sb_gaza_dynastic_war_active_var=1, sb_gaza_dynastic_war_scope=war,
                         sb_gaza_dynastic_opponent_scope=dict(id='REV', vars={}))
        pulse = field(field(CRISIS, 'on_monthly_pulse'), 'effect')
        rt.effect(pulse, g)
        self.assertIn(ACTIVE, g['vars'])
        g['wars'] = [other]
        rt.effect(pulse, g)
        for marker in (ACTIVE, PREP, RESULT, 'sb_gaza_dynastic_war_scope'):
            self.assertNotIn(marker, g['vars'])
        self.assertFalse(g['queue'])

    def test_war_end_authenticates_the_pair_before_either_winner_can_exile_the_loser(self):
        callbacks = ('on_revolution_start', 'on_revolution_end', 'on_civil_war_won')
        for callback in callbacks:
            handler = 'sb_gaza_' + callback
            self.assertIn((handler, 'bare', handler), field(HOOKS[callback], 'on_actions'))
        start, end, won = [HOOKS['sb_gaza_' + name] for name in callbacks]
        for revolt_wins, host, funded in product((False, True), repeat=3):
            rt = self.accession()
            g = rt.country
            if funded:
                self.offer_portugal(rt)
                self.start_funding(rt)
            self.add_igs(g)
            for ig in g['igs'][::2]:
                ig['modifiers']['revolution_lost_ig'] = 35
            self.start_mobilisation(rt)
            # Additional mobilisation attempts must never recapture this late penalty.
            g['igs'][1]['modifiers']['revolution_lost_ig'] = 240
            self.assertNotIn('sb_gaza_funding_var', rt.por['vars'])
            self.assertEqual(funded, 'sb_gaza_shipped_var' in rt.por['vars'])
            faction, = g['movements']
            incumbent, rival = g['ruler'], g['vars']['sb_gaza_rival_scope']
            rival['political_movement'] = faction
            faction['most_desired_law'] = 'law_type:law_sb_gaza_contested_crown'
            war = dict(type='revolution', political_movement=faction, civil_war_progress=0)
            g['wars'] = [war]  # Native formation is supplied only on the origin.
            rt.effect(SUCCESSION['sb_gaza_mobilise_claimant'], g)
            self.assertEqual(1, war['civil_war_progress'])
            rebel = dict(id='REV', vars={}, movements=[], journal_entries=set(), civil_war_origin_country=g,
                         country_has_monarchy_law=True)
            self.add_igs(rebel)
            rt.scopes = {'root': g, 'target': rebel}
            self.assertFalse(rt.condition(field(start, 'trigger'), g))
            rebel['vars']['civil_war_type_var'] = 'movement_type:movement_sb_gaza_succession'
            self.assertTrue(rt.condition(field(start, 'trigger'), g))
            rt.effect(field(start, 'effect'), g)
            self.assertIs(incumbent, g['ruler'])
            self.assertIs(rival, rebel['ruler'])
            for side in (g, rebel):
                self.assertEqual(side['igs'][::2], [ig for ig in side['igs'] if 'sb_gaza_prior_defeat_var' in ig['vars']])
                self.assertIs(war, side['vars']['sb_gaza_dynastic_war_scope'])
                self.assertFalse(rt.condition(field(won, 'trigger'), side))
            with patch.dict(rebel['vars'], sb_gaza_dynastic_war_scope={}):
                self.assertFalse(rt.condition(field(end, 'trigger'), g))
            self.assertTrue(rt.condition(field(end, 'trigger'), g))
            rt.effect(field(end, 'effect'), g)
            winner, loser = (rebel, incumbent) if revolt_wins else (g, rival)
            refuge = rt.refs['c:SWZ' if revolt_wins else 'c:POR']
            refuge['alive'] = host
            rt.scopes = {'root': winner}
            for ig in winner['igs']:
                ig['modifiers'].setdefault('revolution_lost_ig', 240)
                ig['modifiers']['patronage'] = 7
            self.assertTrue(rt.condition(field(won, 'trigger'), winner))
            self.assertNotIn('involvement', rt.por)
            rt.effect(field(won, 'effect'), winner)
            for n, ig in enumerate(winner['igs']):
                self.assertEqual(n % 2 == 0, 'revolution_lost_ig' in ig['modifiers'])
                self.assertEqual(7, ig['modifiers']['patronage'])
            for side in (g, rebel):
                self.assertNotIn('sb_gaza_igs_snapshotted_var', side['vars'])
                self.assertFalse(any('sb_gaza_prior_defeat_var' in ig['vars'] for ig in side['igs']))
            self.assertEqual(INVOLVEMENT if funded and revolt_wins else [], rt.por.get('involvement', []))
            self.assertFalse(rt.por['vars'])
            for side in (g, rebel):
                self.assertEqual(3 if revolt_wins else 2, side['vars'][RESULT])
                self.assertFalse(rt.condition(field(won, 'trigger'), side))
                self.assertNotIn(ACTIVE, side['vars'])
                self.assertNotIn(PREP, side['vars'])
            self.assertIs(rival if revolt_wins else incumbent, winner['ruler'])
            if host:
                self.assertIs(refuge, loser['owner'])
            else:
                self.assertTrue(loser['is_in_exile_pool'])
            self.assertEqual([dict(id='sb_gaza_succession.102', popup='yes')], winner['queue'])
            self.assertTrue(rt.condition(field(S2[102], 'trigger'), winner))
            rt.effect(field(S2[102], 'immediate'), winner)
            self.assertFalse(rt.condition(field(S2[102], 'trigger'), winner))


class GazaScriptContracts(unittest.TestCase):
    def test_no_retired_modifiers_global_fervour_or_zulu_institution_gates(self):
        symbols = set()
        for definitions_by_id in (GATES, HELPERS, MODS, BUTTONS, SCRIPT_VALUES, SUCCESSION, HOOKS, EVENTS, S2, {JOURNAL: JE, SUCCESSION_JE: CRISIS}):
            for name, nodes in definitions_by_id.items():
                symbols.add(str(name))
                for key, _, value in walk(nodes):
                    symbols.add(key)
                    if isinstance(value, str):
                        symbols.add(value)
        self.assertFalse(symbols.intersection({
            'sb_gaza_narrow_regiments', 'sb_gaza_local_order', 'sb_gaza_collectors',
            'sb_gaza_southern_seat_incorporation', 'sb_gaza_apply_southern_seat',
            'sb_gaza_open_regiments', 'sb_gaza_consolidated_recruitment', 'sb_gaza_intro_sequence_completed_var',
            'add_fervor', 'sb_gaza_ai_incorporate_zambezia', 'je_sb_zulu_kingdom',
        }))
        self.assertFalse([s for s in symbols if s.startswith('sb_institutions_')])

    def test_gaza_events_await_review_and_retain_attributed_quotations(self):
        baseline = json.loads((ROOT / 'tools/reviewed_localization_baseline.json').read_text())['namespaces']
        self.assertEqual(103, len(baseline))
        reviewed = {row['namespace'] for row in baseline}
        for file, prefix, events in (('sb_eastern_sphere', 'sb_gaza', EVENTS),
                                     ('sb_gaza_succession', 'sb_gaza_succession', S2)):
            source = (ROOT / f'localization/english/{file}_l_english.yml').read_text(encoding='utf-8-sig')
            markers = localization_review_classifications(source, [JOURNAL])
            for number in events:
                event = f'{prefix}.{number:03}'
                statuses = [status for kind, key, status, _ in markers if kind == 'event' and key == event]
                self.assertEqual(['TO REVIEW'], statuses, event)
                self.assertNotIn(event, reviewed)
                for suffix in ('.f', '.f.por', '.f.swz') if number == 101 else ('.f',):
                    key = event + suffix
                    line, = [line for line in source.splitlines() if line.strip().startswith(key + ':')]
                    self.assertRegex(line, r':0? ".+"$', key)
                    if events is EVENTS or number == 100 or suffix in ('.f.por', '.f.swz'):
                        self.assertRegex(line, r"\\n'.+'\\n— .+, #italic .+#!", key)

    def test_gaza_english_keys(self):
        eastern = ROOT / 'localization/english/sb_eastern_sphere_l_english.yml'
        succession = ROOT / 'localization/english/sb_gaza_succession_l_english.yml'
        self.assertNotIn('sb_gaza_southern_seat_incorporation', localization_keys(eastern))
        self.assertIn('GZA_FLAVOR_TEXT', localization_keys(ROOT / 'localization/english/sb_l_english.yml'))
        text = eastern.read_text(encoding='utf-8-sig')
        cultures = (ROOT / 'localization/english/sb_cultures_l_english.yml').read_text(encoding='utf-8-sig')
        self.assertIn('shangaan:0 "Shangaan"', cultures)
        self.assertIn('shangaan_tsonga:0 "Machangana"', cultures)
        for key in ('je_sb_consolidating_gaza_seat_tt', 'sb_gaza_010_north_delay_tt'):
            self.assertRegex(text, key + r':0 ".*#v 30 days#!')
        merger = next(line for line in text.splitlines() if line.strip().startswith('sb_gaza_090_tsonga_tt:'))
        for part in ("GetCulture('shangaan_tsonga')", "$language_tsonga$", "#v 1%#!", "GetCulture('tsonga')"):
            self.assertIn(part, merger)
        warning = next(line for line in text.splitlines() if line.strip().startswith('sb_gaza_090_nguni_warning_tt:'))
        self.assertIn("#n Gaza won't be able to form the Nguni nation!#!", warning)
        self.assertIn('sb_gaza.090.a:0 "Our people have come closer together."', text)
        required = {'sb_gaza_010_north_delay_tt', 'sb_gaza_090_tsonga_tt', 'sb_gaza_090_nguni_warning_tt',
                    'sb_gaza_shared_court_tt',
                    'je_sb_consolidating_gaza_seat_tt', 'sb_gaza_compact_required_tt',
                    'sb_gaza_consolidation_diplomatic_plays_blocked_tt', SURGE, LOCK,
                    'sb_gaza_030_keep_regiments_tt',
                    'sb_gaza_050_raid_transfer_tt', 'sb_gaza_050_raid_radicals_tt',
                    'sb_gaza_090_bullhorn_requires_amabutho_tt', 'sb_gaza_nguni_assimilation_drive_tt',
                    BULLHORN, BULLHORN + '_desc',
                    'sb_gaza_settlement_unused_tt', 'sb_gaza_tributary_leakage_tt', 'sb_gaza_frontier_withdrawn_tt'}
        required.update(key + suffix for key in BUTTONS for suffix in ('', '_desc'))
        required.update(MODS)
        for event, suffixes in (
            ('sb_gaza.050', 't d f a'),
            ('sb_gaza_succession.100', 't d d.native d.sole f a b a.tt b.tt native d.direct_north d.direct_south d.tributary_north d.tributary_south'),
            ('sb_gaza_succession.101', 't d f f.por f.swz a b a.tt b.tt d.por d.swz'),
            ('sb_gaza_succession.102', 't d f a b c d.coup'),
        ):
            required.update(event + '.' + suffix for suffix in suffixes.split())
        self.assertEqual(set(), required - localization_keys(eastern) - localization_keys(succession))

    def test_succession_bar_names_precision_countdown_and_choice_previews(self):
        source = (ROOT / 'localization/english/sb_gaza_succession_l_english.yml').read_text(encoding='utf-8-sig')
        lines = dict(re.findall(r'^\s*([\w.]+):\d* "(.+)"$', source, re.M))
        for key, title in zip(BARS, ('Suppression of rival', 'Rival coup progress')):
            self.assertEqual(title, lines[key])
            self.assertIn('[JournalEntry.GetCurrentBarValue(ScriptedProgressBar.Self)|v2]/100', lines[key + '_desc'])
        self.assertIn("ScriptValue('sb_gaza_succession_months_remaining')", lines[SUCCESSION_JE + '_status'])
        self.assertIn('sb_gaza_succession_can_pay_tt', lines)
        choices = [v for k, v in SUCCESSION_BUTTONS.items() if 'interdict' not in k]
        for number in (101, 110, 111, 112, 113):
            choices.extend(direct(S2[number], 'option'))
        for option in choices:
            changes, = nested(option, 'sb_gaza_shift_bars')
            key, = [k for k in nested(option, 'custom_tooltip') if isinstance(k, str) and '.legacy.' not in k and not k.endswith('.coup.tt')]
            expected = [int(n) for _, _, n in changes if n != '0']
            self.assertEqual(expected, list(map(int, re.findall(r'([+-]\d+)#!', lines[key]))), key)

    def test_izinduna_glossary_and_treasury_gain_localisation(self):
        loc = ROOT / 'localization/english'
        glossary = 'glossary_sb_izinduna'
        self.assertEqual([], block('common/glossary/sb_zulu_glossary.txt', glossary))
        self.assertLessEqual({glossary, glossary + '_desc'}, localization_keys(loc / 'sb_zulu_glossary_l_english.yml'))
        eastern = (loc / 'sb_eastern_sphere_l_english.yml').read_text(encoding='utf-8-sig')
        for region in ('lm', 'zambezia'):
            key = 'sb_gaza_izinduna_settlement_' + region + '_button_desc'
            line, = [line for line in eastern.splitlines() if line.strip().startswith(key + ':')]
            self.assertIn("Glossary('glossary_sb_izinduna','izinduna')", line)
            self.assertIn('£500', line)
        self.assertIn("Glossary('glossary_sb_izinduna','induna')", eastern)
        key = 'ADD_TREASURY_EFFECT_FIRST_POSITIVE'
        replacement = loc / 'replace/sb_effects_l_english.yml'
        self.assertEqual({key}, localization_keys(replacement))
        expected = key + ':0 "[COUNTRY.GetNameNoFlag] gets @money!$VALUE|+=$"'
        self.assertIn(expected, replacement.read_text(encoding='utf-8-sig'))
        if GAME:
            vanilla = (GAME / 'localization/english/effects_l_english.yml').read_text(encoding='utf-8-sig')
            self.assertIn(expected.replace('gets @money!', 'gets a @money!'), vanilla)
