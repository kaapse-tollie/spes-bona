"""WP-B123 source-executed thresholds, scope handoffs, and native script contracts."""
import re
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from tests.test_1_14_war_goal_contracts import object_block
from tests.test_gold_technology_gates import GoldRuntime
from tests.test_zulu_court_politics import CourtRuntime, EFFECTS, TRIGGERS, definitions, with_parameters
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import ROOT, statements

JOURNALS = definitions('common/journal_entries/1-16_sb_south_african_war.txt')
DOMESTIC = 'je_sb_uitlander_question'
RAID = 'je_sb_jameson_raid'
REARM = 'je_sb_republican_rearmament'
RAND = 'STATE_TRANSVAAL'
GOLD = 'sb_resource_transvaal_gold_dynamite_added_var'
RAND_EFFECTS = definitions('common/scripted_effects/sb_uitlander_effects.txt')
RAND_TRIGGERS = definitions('common/scripted_triggers/sb_uitlander_triggers.txt')
RAID_TRIGGERS = definitions('common/scripted_triggers/sb_jameson_raid_triggers.txt')
WAR_TRIGGERS = definitions('common/scripted_triggers/sb_south_african_war_triggers.txt')
WAR_HOOKS = definitions('common/on_actions/sb_south_african_war_on_actions.txt')
WAR_EFFECTS = definitions('common/scripted_effects/sb_south_african_war_effects.txt')
CULTURES = ('british', 'welsh', 'ashkenazi', 'anglo_african', 'scottish',
            'north_german', 'south_german', 'australian', 'dutch', 'yankee')


def direct(nodes, key):
    return [value for name, _, value in nodes if name == key]


def nested(nodes, key):
    for name, _, value in nodes:
        if name == key:
            yield value
        if isinstance(value, list):
            yield from nested(value, key)


class RandRuntime(CourtRuntime):
    """Extend the existing script fixture with only the native queries used here."""
    def __init__(self):
        super().__init__([])
        self.countries = {}
        self.cultures = {}
        self.day = 100
        self.migration_accepted = True

    def ref(self, key, scope, prev=None):
        if key == 'root':
            return self.scopes['root']
        if key == 'game_date':
            return self.day
        if key.startswith('c:'):
            return self.countries.get(key[2:])
        if key.startswith('cu:'):
            return self.cultures.setdefault(key, {'id': key})
        if key.startswith(('s:', 'ig:', 'law_type:', 'unit_type:')):
            return key
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        matched = False
        for node in nodes:
            key, op, value = node
            if key in ('trigger_if', 'trigger_else_if', 'trigger_else'):
                if key == 'trigger_if':
                    matched = False
                if matched:
                    continue
                if key == 'trigger_else' or self.condition(field(value, 'limit'), scope, prev):
                    matched = True
                    valid = self.condition([n for n in value if n[0] != 'limit'], scope, prev)
                else:
                    continue
            elif key in ('country_has_primary_culture', 'has_state_in_state_region'):
                attribute = 'primaries' if key == 'country_has_primary_culture' else 'regions'
                valid = value in scope[attribute]
            elif key in ('is_country_type', 'has_active_production_method', 'is_building_type',
                         'has_unit_type', 'pop_employment_building_group', 'has_discrimination_trait_group'):
                valid = scope.get(key) == value
            elif key == 'culture' and not isinstance(value, list):
                valid = scope['culture'] is self.ref(value, scope)
            elif key in ('any_scope_building', 'any_military_formation', 'any_combat_unit',
                         'any_political_movement'):
                valid = any(self.condition(value, obj, scope) for obj in scope.get(key, []))
            elif key in ('is_subject', 'is_in_same_power_bloc', 'building_has_goods_shortage',
                         'is_insurrectionary', 'is_army', 'is_ai', 'is_player', 'sb_jameson_mission_live',
                         'sb_jameson_mission_context_valid'):
                if key == 'is_in_same_power_bloc':
                    valid = scope.get('bloc') == value
                else:
                    valid = bool(scope.get(key)) == (value == 'yes')
            elif key == 'army_power_projection' and isinstance(value, list):
                assert op == ">=", op
                valid = scope[key] >= self.calc(value, scope)
            elif key == 'is_mass_migration_target_for_culture':
                valid = value in scope['migration_targets']
            elif key == 'country_can_have_mass_migration_to':
                valid = self.ref(value, scope)['id'] in scope.get('destinations', ())
            elif key == 'is_homeland':
                valid = value in scope['homelands']
            elif key == 'population_by_culture':
                valid = scope['population'].get(field(value, 'target'), 0) > 0
            elif key == 'this' and isinstance(scope, dict) and scope.get('id', '').startswith('cu:'):
                valid = scope is self.ref(value, scope)
            else:
                valid = super().condition([node], scope, prev)
            if not valid:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == 'create_mass_migration':
                assert self.ref(field(value, 'origin'), scope) is not None
                if self.migration_accepted:
                    scope['migration_targets'].add(field(value, 'culture'))
            elif key == 'random_country':
                eligible = [obj for obj in self.countries.values()
                            if self.condition(field(value, 'limit'), obj, scope)]
                if eligible:
                    self.effect([n for n in value if n[0] != 'limit'], eligible[0], scope)
            elif key == 'save_temporary_scope_as':
                self.scopes[value] = scope
            elif key == 'c:ORA' and node[1] == '?=':
                if 'ORA' in self.countries:
                    self.effect(value, self.countries['ORA'], scope)
            elif key == 'add_journal_entry':
                journal = field(value, 'type')
                assert journal not in scope['journal_entries']
                assert not direct(JOURNALS[journal], 'is_shown_when_inactive')
                scope['journal_entries'].add(journal)
                self.effect(field(JOURNALS[journal], 'immediate'), scope)
            elif key in ('c:GBR', 'owner'):
                self.effect(value, self.ref(key, scope, prev), scope)
            else:
                super().effect([node], scope, prev)


class RandAndRaidTests(TestCase):
    def setUp(self):
        self.world = RandRuntime()
        triggers = patch.dict(TRIGGERS, RAND_TRIGGERS | RAID_TRIGGERS | WAR_TRIGGERS)
        effects = patch.dict(EFFECTS, RAND_EFFECTS | WAR_EFFECTS)
        triggers.start()
        effects.start()
        self.addCleanup(triggers.stop)
        self.addCleanup(effects.stop)
        self.country = dict(id='TRN', vars={}, alive=True, regions={RAND}, primaries={'cu:boer'})
        self.world.global_vars[GOLD] = True

    def test_gold_clock_only_after_western_dynamite_and_never_refreshes(self):
        world = GoldRuntime()
        discoverer = world.add_country('ORA', ['dynamite'])
        world.hold(discoverer, 'STATE_EAST_TRANSVAAL')
        world.fire('on_acquired_technology', discoverer)
        self.assertNotIn('sb_rand_discovery_date', world.global_vars)
        world.hold(discoverer, RAND)
        discoverer['game_date'] = 18500101
        world.fire('on_acquired_technology', discoverer)
        self.assertEqual(18500101, world.global_vars['sb_rand_discovery_date'])
        del world.global_vars['sb_rand_raid_grace']
        discoverer['game_date'] += 30000
        world.fire('on_monthly_pulse')
        self.assertNotIn('sb_rand_raid_grace', world.global_vars)
        self.assertEqual(18500101, world.global_vars['sb_rand_discovery_date'])
        clock = definitions('common/scripted_effects/sb_resource_technology_gates_effects.txt')
        settings = {field(v, 'name'): dict((k, val) for k, _, val in v)
                    for v in nested(clock['sb_ensure_rand_discovery_clock'], 'set_global_variable')}
        self.assertEqual('18', settings['sb_rand_raid_grace']['months'])
        self.assertEqual('13', settings['sb_saw_fallback_wait']['years'])

    def test_admission_per_partition_including_subjects_and_bloc_members(self):
        self.assertFalse(direct(JOURNALS[DOMESTIC], 'is_shown_when_inactive'))
        self.assertEqual([('sb_uitlander_country_eligible', '=', 'yes'),
                          ('NOT', '=', [('has_variable', '=', 'sb_uitlander_settled')])],
                         field(JOURNALS[DOMESTIC], 'possible'))
        for culture, subject, bloc in product(('boer', 'afrikaner', 'british'), (True, False),
                                              (None, 'c:GBR')):
            self.country.update(primaries={'cu:' + culture}, is_subject=subject, bloc=bloc,
                                any_political_movement=[{'type': 'movement_sb_uitlander'}])
            with self.subTest(culture=culture, subject=subject, bloc=bloc):
                self.assertEqual(culture != 'british', self.world.condition(
                    field(JOURNALS[DOMESTIC], 'possible'), self.country))
                self.assertEqual(culture != 'british' and not subject and bloc is None,
                                 self.world.condition(RAID_TRIGGERS['sb_jameson_rand_target_eligible'],
                                                      self.country))
        self.country.update(primaries={'cu:boer'}, regions={'STATE_EAST_TRANSVAAL'})
        self.assertFalse(self.world.condition(field(JOURNALS[DOMESTIC], 'possible'), self.country))

    def test_uitlander_caller_rechecks_the_partition_owner_and_settlement(self):
        partitions = field(RAND_EFFECTS['sb_admit_rand_owners'], 's:STATE_TRANSVAAL')
        caller = field(partitions, 'every_scope_state')
        for eligible, settled, active in product((False, True), repeat=3):
            with self.subTest(eligible=eligible, settled=settled, active=active):
                owner = dict(self.country, regions={RAND} if eligible else set(), states=[], movements=[],
                             vars={'sb_uitlander_settled': 1} if settled else {},
                             journal_entries={DOMESTIC} if active else set())
                self.assertEqual(eligible and not settled,
                                 self.world.condition(field(JOURNALS[DOMESTIC], 'possible'), owner))
                self.world.effect(caller, {'owner': owner})
                self.assertEqual(active or (eligible and not settled), DOMESTIC in owner['journal_entries'])
                self.assertNotIn('journal_entries', self.world.scopes['root'])

    def test_rearmament_admission_rejects_missing_failure_ineligible_and_terminal_owners(self):
        self.world.countries['GBR'] = self.world.scopes['root'] = dict(id='GBR', alive=True, vars={})
        failed = 'sb_jameson_raid_failed_global_var'
        for failure, eligible, admitted, complete in product((False, True), repeat=4):
            with self.subTest(failure=failure, eligible=eligible, admitted=admitted, complete=complete):
                if failure:
                    self.world.global_vars[failed] = 1
                else:
                    self.world.global_vars.pop(failed, None)
                owner = dict(self.country, is_subject=not eligible, army_power_projection=15,
                             vars={}, journal_entries=set())
                if admitted:
                    owner['vars']['sb_rearmament_admitted'] = 1
                if complete:
                    owner['vars']['sb_rearmament_complete'] = 1
                self.assertEqual(eligible and admitted and not complete,
                                 self.world.condition(field(JOURNALS[REARM], 'possible'), owner))
                before = owner['vars'].copy()
                self.world.effect(WAR_EFFECTS['sb_saw_admit_rearmament'], owner)
                if failure and eligible and not admitted and not complete:
                    self.assertEqual({REARM}, owner['journal_entries'])
                    self.assertIs(owner, self.world.scopes['sb_boer_principal'])
                    self.assertEqual(15, owner['vars']['sb_rearmament_baseline'])
                    self.assertTrue(self.world.condition(field(JOURNALS[REARM], 'possible'), owner))
                else:
                    self.assertFalse(owner['journal_entries'])
                    self.assertEqual(before, owner['vars'])
                self.assertFalse(self.world.scopes['root']['vars'])

    def test_peaceful_franchise_and_association_are_independent(self):
        for citizenship, voting, association in product(
            ('national_supremacy', 'racial_segregation', 'cultural_exclusion', 'multicultural'),
            ('landed_voting', 'wealth_voting', 'census_voting', 'universal_suffrage'),
            ('combination_acts', 'right_to_associate', 'factory_councils')
        ):
            self.country['laws'] = {'law_type:law_' + v for v in (citizenship, voting, association)}
            with self.subTest(laws=self.country['laws']):
                self.assertEqual(citizenship != 'national_supremacy' and voting != 'landed_voting',
                                 self.world.condition(RAND_TRIGGERS['sb_uitlander_franchise_settled'],
                                                      self.country))
                self.assertEqual(association != 'combination_acts', self.world.condition(
                    RAND_TRIGGERS['sb_uitlander_free_association'], self.country))

    def test_employed_european_or_anglo_african_miners_only(self):
        for culture, group, region in product(('boer', 'afrikaner', 'anglo_african', 'welsh', 'sotho'),
                                               ('bg_mining', 'bg_gold_fields', 'bg_agriculture'),
                                               (RAND, 'STATE_EAST_TRANSVAAL')):
            obj = self.world.ref('cu:' + culture, {})
            if culture in ('boer', 'afrikaner', 'welsh'):
                obj['has_discrimination_trait_group'] = 'heritage_group_european'
            pop = dict(culture=obj, state={'state_region': 's:' + region}, pop_employment_building_group=group)
            expected = culture in ('welsh', 'anglo_african') and region == RAND and group != 'bg_agriculture'
            with self.subTest(pop=culture, group=group, region=region):
                self.assertEqual(expected, self.world.condition(RAND_TRIGGERS['sb_uitlander_mining_pop'], pop))

    @staticmethod
    def english_origin(tag):
        return dict(id=tag, alive=True, destinations={'TRN'}, states=[
            {'state_region': {'homelands': {'cu:british'}}, 'population': {'cu:british': 1500}}
        ])

    def test_first_migration_can_use_another_english_homeland_when_britain_is_blocked(self):
        self.world.scopes['root'] = self.country
        for tag in ('GBR', 'ENG'):
            self.world.countries[tag] = self.english_origin(tag)
        self.world.countries['GBR']['destinations'].clear()
        state = dict(owner=self.country, migration_targets=set())
        body = with_parameters(RAND_EFFECTS['sb_rand_start_migration'], [('CULTURE', '=', 'british')])
        self.world.effect(body, state)
        self.assertIs(self.world.countries['ENG'], self.world.scopes['sb_rand_origin'])
        self.assertEqual({'cu:british'}, state['migration_targets'])

    def test_first_migration_receipt_requires_new_target(self):
        self.world.scopes['root'] = self.country
        self.world.countries['GBR'] = self.english_origin('GBR')
        state = dict(owner=self.country, migration_targets=set())
        body = with_parameters(RAND_EFFECTS['sb_rand_start_migration'], [('CULTURE', '=', 'british')])
        for native_accepts in (False, True):
            self.world.migration_accepted = native_accepts
            self.world.effect(body, state)
            self.assertEqual(native_accepts, 'sb_rand_english_recruited' in self.country['vars'])
            self.assertEqual(native_accepts, 'sb_rand_labour_cooldown' in self.country['vars'])
        del self.country['vars']['sb_rand_labour_cooldown']
        self.world.effect(body, state)
        self.assertNotIn('sb_rand_labour_cooldown', self.country['vars'])
        branch = field(RAND_EFFECTS['sb_rand_attract_white_labour'], 'if')
        self.assertEqual('british', field(field(branch, 'sb_rand_start_migration'), 'CULTURE'))

    def test_entire_weighted_pool_and_ineligible_rows(self):
        rows = field(field(RAND_EFFECTS['sb_rand_attract_white_labour'], 'else'), 'random_list')
        pool = {int(weight): tuple(nested(field(row, 'trigger'), 'CULTURE')) for weight, _, row in rows}
        self.assertEqual({124: ('british', 'welsh'), 33: ('ashkenazi',), 30: ('anglo_african',),
                          29: ('scottish',), 23: ('north_german', 'south_german'), 9: ('australian',),
                          8: ('dutch',), 6: ('yankee',)}, pool)
        for _, _, row in rows:
            released = tuple(v for k in ('sb_rand_start_migration', 'sb_rand_recruit_from_pair')
                             for body in direct(row, k) for _, _, v in body)
            self.assertEqual(tuple(nested(field(row, 'trigger'), 'CULTURE')), released)
        self.assertEqual(set(CULTURES), set(nested(field(RAND_TRIGGERS['sb_rand_labour_available'],
                                                        'trigger_else'), 'CULTURE')))
        allowed = RAND_TRIGGERS['sb_rand_can_recruit_culture']
        self.assertIn('root', list(nested(allowed, 'culture_can_have_mass_migration_to_country')))
        self.assertTrue(list(nested(allowed, 'sb_rand_migration_origin')))

    def test_concessions_reach_correct_recipients_for_the_remaining_term(self):
        mods = definitions('common/static_modifiers/sb_uitlander_modifiers.txt')
        for name, stat, value in (
                ('burgher_allowance', 'state_boer_standard_of_living_add', '1'),
                ('afrikaner_allowance', 'state_afrikaner_standard_of_living_add', '1'),
                ('second_rate_cost', 'country_standard_of_living_second_rate_citizen_add', '-1'),
                ('concession_attraction', 'political_movement_pop_attraction_mult', '0.25')):
            self.assertEqual(value, field(mods['sb_uitlander_' + name], stat))
        buttons = definitions('common/scripted_buttons/sb_uitlander_buttons.txt')
        concessions = buttons['je_sb_concessions_to_burghers_button']
        self.assertEqual('24', field(field(concessions, 'cooldown'), 'months'))
        remaining = definitions('common/script_values/sb_uitlander_values.txt')['sb_rand_concession_days_left']
        self.country['vars']['sb_rand_concession_until'] = self.world.day + 40
        self.assertEqual(40, self.world.calc(remaining, {'owner': self.country}))
        updated = RAND_EFFECTS['sb_uitlander_update_movement_modifiers']
        self.assertEqual(['sb_rand_concession_days_left'], list(nested(updated, 'days')))

    def test_doornkop_wins_simultaneous_thresholds(self):
        for infiltration, peril in product((99, 100), (4, 5)):
            je = {f'"scripted_bar_progress(sb_jameson_{key})"': n for key, n in
                  [('infiltration', infiltration), ('peril', peril)]}
            self.world.scopes['journal_entry'] = je
            self.country.update(sb_jameson_mission_live=True, sb_jameson_mission_context_valid=True)
            active = [i for i, out in enumerate(direct(JOURNALS[RAID], 'outcome'))
                      if self.world.condition(field(out, 'trigger'), self.country)]
            self.assertEqual([0] if peril == 5 else [1] if infiltration == 100 else [], active)

    def test_six_monthly_mission_incidents(self):
        pool = field(field(JOURNALS[RAID], 'on_monthly_pulse'), 'random_events')
        self.assertEqual([f'sb_jameson_raid.{i:03}' for i in range(20, 26)], direct(pool, '10'))
        source = (ROOT / 'events/sb_jameson_raid_events.txt').read_text(encoding='utf-8-sig')
        events = {i: statements(object_block(source, f'sb_jameson_raid.{i:03}'))
                  for i in (1, 10, 11, 12, 13, *range(20, 26))}
        for i in range(20, 26):
            event = events[i]
            self.assertEqual('9', field(field(event, 'cooldown'), 'months'))
            self.assertEqual(2, len(direct(event, 'option')))
            self.assertTrue(list(nested(event, 'sb_jameson_incident_available')))
            self.assertEqual('no', field(field(event, 'cancellation_trigger'), 'sb_jameson_incident_available'))
        for i, expected in {
            20: [(12, 1), (0, -1)],
            21: [(10, 1), (5, 0)],
            22: [(10, 1), (0, -1)],
            23: [(0, -1), (6, 1)],
            24: [(8, 1), (0, 0)],
            25: [(18, 2), (-6, -1)],
        }.items():
            for option, delta in zip(direct(events[i], 'option'), expected, strict=True):
                changes = {field(bar, 'name'): int(field(bar, 'value')) for bar in nested(option, 'add_progress')}
                with self.subTest(option=field(option, 'name')):
                    self.assertEqual(delta, (changes.get('sb_jameson_infiltration', 0), changes.get('sb_jameson_peril', 0)))
                    self.assertEqual(bool(delta[0]), bool(list(nested(option, 'sb_jameson_update_agitation'))))
        self.assertEqual('-5000', field(direct(events[23], 'option')[0], 'add_treasury'))

    def test_revolt_window_applies_activism_on_the_movement_and_expires_on_the_target(self):
        effects = definitions('common/scripted_effects/sb_jameson_raid_effects.txt')
        modifiers = definitions('common/static_modifiers/sb_jameson_raid_modifiers.txt')
        movement = field(effects['sb_jameson_update_agitation'], 'global_var:sb_jameson_movement')
        scaled = field(movement, 'add_modifier')
        gain = float(field(modifiers[field(scaled, 'name')], 'political_movement_radicalism_add'))
        multiplier = field(scaled, 'multiplier')
        journal = field(field(multiplier, 'global_var:sb_jameson_sponsor'), 'je:' + RAID)
        self.assertEqual('"scripted_bar_progress(sb_jameson_infiltration)"', field(journal, 'add'))
        self.assertEqual([0, 0.125, 0.25], [bar * gain / int(field(multiplier, 'divide')) for bar in (0, 50, 100)])
        window = field(effects['sb_jameson_open_window'], 'if')
        agitation = field(field(window, 'global_var:sb_jameson_movement'), 'add_modifier')
        self.assertEqual('182', field(agitation, 'days'))
        self.assertEqual('0.50', field(modifiers[field(agitation, 'name')], 'political_movement_radicalism_add'))
        target = field(window, 'global_var:sb_jameson_target')
        lease = field(target, 'set_variable')
        self.assertEqual(('sb_jameson_revolt_window', '182'), (field(lease, 'name'), field(lease, 'days')))
        expiry, = (event for event in direct(target, 'trigger_event') if direct(event, 'on_action'))
        self.assertEqual(('sb_jameson_window_expired', '182'), (field(expiry, 'on_action'), field(expiry, 'days')))
        self.assertEqual(['cu:anglo_african'], list(nested(effects['sb_uitlander_settle_revolution'], 'add_primary_culture')))
        self.assertEqual(['c:GBR'], list(nested(effects['sb_jameson_reconcile_bloc_settlement'], 'join_power_bloc')))
        source = (ROOT / 'events/sb_jameson_raid_events.txt').read_text(encoding='utf-8-sig')
        surrounded = statements(object_block(source, 'sb_jameson_raid.013'))
        bloc, = nested(field(surrounded, 'immediate'), 'c:GBR.power_bloc')
        leverage = field(bloc, 'add_leverage')
        self.assertEqual(('c:ORA', '200'), (field(leverage, 'target'), field(leverage, 'value')))

    def test_zero_baseline_then_doubled_equipped_regular_army(self):
        barrack = {'is_building_type': 'building_barrack'}
        army = {'is_army': True, 'any_combat_unit': [{'has_unit_type': 'unit_type:combat_unit_type_line_infantry'}]}
        self.country.update(army_power_projection=0, any_scope_building=[barrack], any_military_formation=[army])
        for projection, expected in ((0, None), (20, 20), (39, 20), (40, 20)):
            self.country['army_power_projection'] = projection
            self.world.effect(WAR_EFFECTS['sb_saw_record_baseline'], self.country)
            self.assertEqual(expected, self.country['vars'].get('sb_rearmament_baseline'))
            self.assertEqual(projection == 40, self.world.condition(WAR_TRIGGERS['sb_saw_army_ready'], self.country))
        for bad in ({'building_has_goods_shortage': True}, {'has_active_production_method': 'pm_no_organization'},
                    {'has_active_production_method': 'pm_samurai_training'}):
            self.country['any_scope_building'] = [barrack, barrack | bad]
            self.assertFalse(self.world.condition(WAR_TRIGGERS['sb_saw_army_ready'], self.country))
        self.country['any_scope_building'] = []
        self.assertFalse(self.world.condition(WAR_TRIGGERS['sb_saw_army_ready'], self.country))
        self.country['any_scope_building'] = [barrack]
        for units in ([], army['any_combat_unit'] + [{'has_unit_type': 'unit_type:combat_unit_type_irregular_infantry'}]):
            self.country['any_military_formation'] = [army | {'any_combat_unit': units}]
            self.assertFalse(self.world.condition(WAR_TRIGGERS['sb_saw_army_ready'], self.country))

    def test_fallback_only_ai_britain_and_no_active_raid_or_existing_war(self):
        self.world.global_vars.update(sb_rand_discovery_date=100)
        for ai, blocker in product((True, False), (None, 'sb_saw_fallback_wait', 'sb_saw_started',
                                                   'sb_jameson_sponsor', 'sb_jameson_raid_succeeded_global_var')):
            self.world.countries['GBR'] = {'id': 'GBR', 'is_ai': ai}
            if blocker:
                self.world.global_vars[blocker] = True
            self.assertEqual(ai and blocker is None, self.world.condition(
                WAR_TRIGGERS['sb_saw_fallback_due'], self.country))
            self.world.global_vars.pop(blocker, None)
        queued = field(field(WAR_EFFECTS['sb_saw_queue_british_fallback'], 'if'), 'limit')
        delivery = WAR_HOOKS['sb_saw_deliver_british_fallback']
        delivered = field(delivery, 'trigger')
        for guard in (queued, delivered):
            self.assertEqual('yes', field(field(guard, 'c:GBR'), 'is_ai'))
        self.assertEqual('c:GBR', field(delivered, 'this'))
        self.assertEqual('yes', field(field(field(field(field(delivery, 'effect'), 'c:GBR'), 'if'), 'limit'), 'is_ai'))
        self.assertIn('yes', nested(WAR_EFFECTS['sb_saw_launch_instant_war'], 'sb_saw_create_british_play'))
        launch = WAR_EFFECTS['sb_saw_create_british_play']
        self.world.scopes['sb_boer_principal'] = self.country
        ora = {'id': 'ORA', 'alive': True, 'vars': {}, 'primaries': {'cu:boer'}}
        self.world.countries['ORA'] = ora
        for ai, pact in product((False, True), repeat=2):
            ora['is_player'] = not ai
            ora['vars'] = {'sb_saw_promised_defender': self.country} if pact else {}
            chosen, = [war for key, _, war in self.world.branches(launch, self.world.countries['GBR'])
                       if key == 'create_diplomatic_play']
            self.assertEqual(('dp_sb_south_african_war', 'scope:sb_boer_principal'),
                             tuple(field(chosen, k) for k in ('type', 'target_country')))
            self.assertNotIn('yes', direct(chosen, 'war'))
            self.assertEqual(ai and pact, bool(list(nested(chosen, 'add_target_backers'))))
            if ai and pact:
                self.assertIn('c:ORA', str(field(chosen, 'add_target_backers')))

    def test_regime_terms_are_frozen_then_applied_only_on_enforcement(self):
        goal = definitions('common/war_goal_types/sb_boer_regime_change.txt')['sb_boer_regime_change']
        self.assertEqual('custom', field(goal, 'kind'))
        self.assertTrue(list(nested(field(goal, 'on_enforced'), 'sb_install_boer_regime_settlement')))
        settlement = WAR_EFFECTS['sb_install_boer_regime_settlement']
        self.assertEqual(['var:sb_boer_regime_franchise', 'law_type:law_parliamentary_republic',
                          'law_type:law_racial_segregation'], list(nested(settlement, 'activate_law')))
        register = WAR_EFFECTS['sb_saw_register_regime_demand']
        self.assertFalse(list(nested(register, 'activate_law')))
        demand, = (arm for arm in direct(register, 'if') if list(nested(arm, 'add_war_goal')))
        reservation, = (arm for arm in direct(register, 'if') if list(nested(arm, 'set_variable')))
        self.assertIn('law_type:law_command_economy', list(nested(field(reservation, 'limit'), 'has_law_or_variant')))
        self.assertEqual('scope:sb_reform_play', field(field(demand, 'limit'), 'var:sb_boer_regime_play'))
        self.assertEqual({'sb_boer_regime_play', 'sb_boer_regime_franchise'}, set(nested(demand, 'remove_variable')))
        for arm in direct(settlement, 'if'):
            for law in direct(arm, 'activate_law'):
                self.assertEqual([law], list(nested(field(arm, 'limit'), 'has_law')))
        self.assertTrue({'law_type:law_wealth_voting', 'law_type:law_census_voting'}
                        <= set(nested(register, 'value')))


class RaidRoutingRuntime(CourtRuntime):
    def __init__(self):
        super().__init__([])
        self.characters = []
        self.templates_used = set()
        self.tags = {tag: {'id': tag, 'vars': {}} for tag in ('CAP', 'GBR', 'BSA', 'TRN', 'REV', 'XXX')}

    def ref(self, key, scope, prev=None):
        if key.startswith('c:'):
            return self.tags.get(key[2:])
        if key.startswith('movement_type:'):
            return key
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key == 'any_character':
                result = any(self.condition(value, char, scope) for char in self.characters)
            elif key == 'sb_jameson_has_living_organiser':
                result = self.condition(RAID_TRIGGERS[key], scope, prev) == (value == 'yes')
            elif key == 'is_template_used':
                result = value in self.templates_used
            elif key in ('is_subject', 'sb_uitlander_franchise_settled'):
                result = scope.get(key, False) == (value == 'yes')
            elif key == 'has_state_in_state_region':
                result = value in scope.get('land', set())
            elif key == 'is_in_same_power_bloc':
                result = scope.get('bloc_leader') == value
            elif key == 'is_diplomatic_play_type':
                result = value == scope['type']
            else:
                result = super().condition([node], scope, prev)
            if not result:
                return False
        return True


class JamesonRouting(TestCase):
    hooks = definitions('common/on_actions/sb_jameson_raid_on_actions.txt')
    effects = definitions('common/scripted_effects/sb_jameson_raid_effects.txt')
    checks = definitions('common/scripted_triggers/sb_jameson_raid_triggers.txt')

    def test_living_organiser_and_character_uniqueness(self):
        rt = RaidRoutingRuntime()
        eligible = self.checks['sb_jameson_has_living_organiser']
        create = field(field(self.effects['sb_ensure_leander_starr_jameson'], 'if'), 'limit')
        host = rt.tags['BSA']
        person = dict(alive=True, template='SAF_cecil_rhodes', owner=rt.tags['XXX'])
        rt.characters = [person]
        self.assertFalse(rt.condition(eligible, host))
        for tag in ('CAP', 'GBR', 'BSA'):
            person['owner'] = rt.tags[tag]
            self.assertTrue(rt.condition(eligible, host))
        person['owner'] = rt.tags['XXX']
        person['template'] = 'SAF_leander_starr_jameson'
        self.assertTrue(rt.condition(eligible, host))
        self.assertFalse(rt.condition(create, host))
        person['alive'] = False
        self.assertFalse(rt.condition(eligible, host))
        rt.templates_used.add(person['template'])
        self.assertFalse(rt.condition(create, host))
        rt.templates_used.clear()
        rt.global_vars['sb_jameson_ever_created_global_var'] = True
        self.assertFalse(rt.condition(create, host))
        rt.global_vars.clear()
        self.assertTrue(rt.condition(create, host))
        charter = definitions('common/scripted_effects/sb_rhodesian_venture_effects.txt')
        setup = charter['sb_rhodesian_venture_finalize_bsac_company_setup']
        self.assertTrue(any(('c:BSA', '=', [('sb_ensure_leander_starr_jameson', '=', 'yes')]) in arm
                            for key, _, arm in setup if key == 'if'))

    def test_bound_revolution_play_expiry_and_final_pair(self):
        rt = RaidRoutingRuntime()
        rt.characters.append(dict(template='SAF_leander_starr_jameson', alive=True))
        origin, rebel, other = (rt.tags[t] for t in ('TRN', 'REV', 'XXX'))
        rt.scopes['root'] = rt.tags['GBR']
        rt.scopes['target'] = rebel
        rebel['land'] = {'STATE_TRANSVAAL'}  # Allocation took the Rand away from the origin.
        origin['vars']['sb_jameson_revolt_window'] = True
        rebel.update(civil_war_origin_country=origin, vars={'civil_war_type_var': 'movement_type:movement_sb_uitlander'})
        rt.global_vars['sb_jameson_target'] = origin

        def admits(hook, scope):
            return rt.condition(field(self.hooks['sb_jameson_' + hook], 'trigger'), scope)

        self.assertTrue(admits('on_revolution_start', origin))
        self.assertFalse(admits('on_revolution_start', other))
        origin['sb_uitlander_franchise_settled'] = True
        self.assertFalse(admits('on_revolution_start', origin))
        origin['sb_uitlander_franchise_settled'] = False
        rebel['vars']['civil_war_type_var'] = 'movement_type:movement_liberal'
        self.assertFalse(admits('on_revolution_start', origin))
        rebel['vars']['civil_war_type_var'] = 'movement_type:movement_sb_uitlander'
        play = {'type': 'dp_revolution', 'initiator': rebel, 'target': origin}
        self.assertFalse(admits('on_play_start', play))
        self.assertTrue(admits('window_expired', origin))
        rt.global_vars['sb_jameson_rebels'] = rebel
        self.assertTrue(admits('on_play_start', play))
        for wrong in (dict(type='dp_conquer_state'), dict(initiator=other), dict(target=other)):
            self.assertFalse(admits('on_play_start', dict(play, **wrong)))
        self.assertFalse(admits('window_expired', origin))
        rt.global_vars['sb_jameson_play_bound'] = True
        self.assertFalse(admits('window_expired', origin))
        self.assertFalse(admits('on_winner', rebel))
        rt.scopes['target'] = other
        self.assertFalse(admits('on_revolution_end', origin))
        rt.scopes['target'] = rebel
        self.assertTrue(admits('on_revolution_end', origin))
        rt.global_vars['sb_jameson_revolution_ended'] = True
        self.assertFalse(admits('on_winner', other))
        for winner, expected in ((rebel, 'set_global_variable'), (origin, 'sb_jameson_record_failure')):
            self.assertTrue(admits('on_winner', winner))
            effects = list(rt.branches(self.effects['sb_jameson_resolve_victory'], winner))
            self.assertIn(expected, [key for key, _, _ in effects])
            if winner is rebel:
                self.assertIn(('sb_uitlander_settle_revolution', '=', 'yes'), effects)
                self.assertEqual(direct(self.effects['sb_uitlander_settle_revolution'], 'activate_law'),
                                 ['law_type:law_racial_segregation', 'law_type:law_wealth_voting'])

    def test_each_failure_has_its_own_account(self):
        event = block('events/sb_jameson_raid_events.txt', 'sb_jameson_raid.010')
        for part, suffix in (('title', 't'), ('desc', 'd')):
            cases = field(field(event, part), 'first_valid')
            shown = {field(value, 'trigger')[0]: field(value, 'desc') for key, _, value in cases if key == 'triggered_desc'}
            self.assertEqual({('global_var:sb_jameson_failure_reason', '=', 'flag:' + reason):
                              'sb_jameson_raid.010.' + prefix + suffix for reason, prefix in
                              (('timeout', 'timeout_'), ('defeated', 'defeated_'), ('doornkop', ''))}, shown)
            self.assertEqual(('desc', '=', 'sb_jameson_raid.010.' + suffix), cases[-1])

    def test_failure_opens_rearmament_on_rand_owner_only(self):
        self.assertEqual([[('always', '=', 'yes')]], direct(JOURNALS[REARM], 'activation_description'))
        self.assertFalse(direct(JOURNALS[REARM], 'is_shown_when_inactive'))
        admission = field(WAR_EFFECTS['sb_saw_admit_rearmament'], 'if')
        self.assertEqual(REARM, field(field(admission, 'add_journal_entry'), 'type'))
        failure = field(self.effects['sb_jameson_record_failure'], 'if')
        awards = field(field(failure, 'global_var:sb_jameson_target'), 'if')
        self.assertIn(('sb_saw_admit_rearmament', '=', 'yes'), awards)
        self.assertNotIn(('sb_saw_admit_rearmament', '=', 'yes'), failure)
        sponsor = field(failure, 'global_var:sb_jameson_sponsor')
        self.assertEqual('sb_jameson_raid.010', field(field(sponsor, 'trigger_event'), 'id'))
        self.assertLess(failure.index(('set_global_variable', '=', 'sb_jameson_raid_failed_global_var')),
                        next(i for i, row in enumerate(failure) if row[0] == 'global_var:sb_jameson_target'))


FRONTIER_EFFECTS = 'common/scripted_effects/sb_frontier_republics_effects.txt'
FRONTIER_TREK = 'common/journal_entries/1-02_sb_great_trek.txt'
FRONTIER_ON = 'common/on_actions/sb_frontier_republics_on_actions.txt'


class FrontierB123Runtime(CourtRuntime):
    def __init__(self):
        super().__init__([])
        self.tags = {key: {'id': key, 'alive': True, 'vars': {}} for key in ('ORA', 'TRN', 'LYD', 'ZPB', 'NRD', 'LJT', 'SWA')}
        self.provinces = {}
        self.partition = None
        self.herero_swa = None

    def ref(self, key, scope, prev=None):
        if key.startswith(('c:', 'p:')):
            token, _, rest = key.partition('.')
            table = self.tags if key.startswith('c:') else self.provinces
            entry = table.get(token[2:])
            return self.ref(rest, entry, prev) if entry is not None and rest else entry
        if key == 's:STATE_ZAMBEZI.region_state:TRN':
            return self.partition
        if key == 's:STATE_HEREROLAND.region_state:SWA':
            return self.herero_swa
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key == 'is_target_in_global_variable_list':
                target = self.ref(field(value, 'target'), scope)
                passed = any(item is target for item in self.global_vars.get(field(value, 'name'), []))
            elif key == 'sb_controls_west_transvaal_core':
                passed = self.condition(block('common/scripted_triggers/sb_great_trek_triggers.txt', key), scope, prev)
            elif key in ('owns_entire_state_region', 'has_state_in_state_region', 'has_claim', 'has_technology_researched'):
                passed = value in scope.get(key, set())
            elif key == 'any_country':
                passed = any(self.condition(value, tag, scope) for tag in self.tags.values() if tag['alive'])
            elif key == 'any_neighbouring_state':
                passed = any(self.condition(value, state, scope) for state in scope['neighbours'])
            elif key == 'is_subject':
                passed = (scope.get('overlord') is not None) == (value == 'yes')
            elif key == 'is_direct_subject_of':
                passed = scope.get('overlord') is self.ref(value, scope, prev)
            elif key == 'state_region':
                passed = scope.get(key) == value
            elif key in ('can_have_subjects', 'is_under_colonization', 'is_insurrectionary',
                         'is_at_war', 'is_active_in_diplomatic_play', 'is_player'):
                passed = scope.get(key, False) == (value == 'yes')
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True


class FrontierRepublicsWPB123(TestCase):
    def test_dorsland_namaqualand_claims_and_malaria_prevention(self):
        decision = block('common/decisions/sb_namibia_decisions.txt', 'decision_sb_sponsor_dorsland_trek')
        for researched, claim_h, claim_n, taker in product((False, True), (False, True), (False, True), ('TRN', 'ORA')):
            with self.subTest(researched=researched, hereroland=claim_h, namaqualand=claim_n, taker=taker):
                rt = FrontierB123Runtime()
                rt.tags['LJT']['alive'] = False
                country = rt.tags[taker]
                if researched:
                    country['has_technology_researched'] = {'malaria_prevention'}
                rt.tags['SWA']['has_claim'] = ({'s:STATE_HEREROLAND'} if claim_h else set()) | ({'s:STATE_NAMAQUALAND'} if claim_n else set())
                shown = rt.condition(field(decision, 'is_shown'), country)
                possible = rt.condition(field(decision, 'possible'), country)
                self.assertEqual(taker == 'TRN' and researched and not claim_n, shown and possible)
        self.assertIn(('province', '=', 'p:x59AF4D'), field(field(field(decision, 'when_taken'), 'hidden_effect'), 'create_country'))

    def test_noord_creation_requires_actual_colony_and_boer_outcome(self):
        condition = field(field(block(FRONTIER_EFFECTS, 'sb_frontier_try_found_nrd'), 'if'), 'limit')
        for terminal, colony, existing, can_have_subjects in product((False, True), repeat=4):
            rt = FrontierB123Runtime()
            if terminal:
                rt.global_vars['sb_bechuanaland_terminal_outcome_boer_global_var'] = True
            rt.tags['NRD']['alive'] = existing
            rt.tags['TRN']['can_have_subjects'] = can_have_subjects
            rt.partition = {'is_under_colonization': colony, 'state_region': 's:STATE_ZAMBEZI'}
            rt.tags['TRN']['states'] = [rt.partition, {'state_region': 's:STATE_TRANSVAAL'}]
            with self.subTest(terminal=terminal, colony=colony, existing=existing, eligible_sponsor=can_have_subjects):
                self.assertEqual(terminal and colony and not existing and can_have_subjects, rt.condition(condition, rt.tags['TRN']))
        # Even with a won corridor and an active colony, the transfer cannot
        # consume TRN's last state and erase the intended overlord.
        rt.tags['NRD']['alive'] = False
        rt.tags['TRN']['states'] = [rt.partition]
        self.assertFalse(rt.condition(condition, rt.tags['TRN']))
        hook = block(FRONTIER_ON, 'sb_on_noord_republiek_colony')
        self.assertEqual('yes', field(field(field(hook, 'effect'), 'owner'), 'sb_frontier_try_found_nrd'))
        terminal = block('common/scripted_effects/sb_bechuanaland_corridor_effects.txt', 'sb_bechuanaland_record_boer_swa_terminal_outcome')
        self.assertIn(('sb_frontier_try_found_nrd', '=', 'yes'), field(field(terminal, 'else'), 'c:TRN'))
        confirm = str(block(FRONTIER_EFFECTS, 'sb_frontier_confirm_nrd_protectorate'))
        for token in ('subject_type_protectorate', 'subject_type_sb_nrp_protectorate', 'sb_nrp_is_trn_protectorate'):
            self.assertIn(token, confirm)
        self.assertLess(confirm.index('sb_nrp_is_trn_protectorate'), confirm.index('sb_noord_republiek_founded'))

    def test_transvaal_succession_with_foreign_root_and_both_locks(self):
        condition = field(field(block(FRONTIER_EFFECTS, 'sb_frontier_try_transvaal_succession'), 'if'), 'limit')
        for tag, owns, trn_alive, crackdown, ora_pending in product(('LYD', 'ZPB', 'NRD'), (False, True), (False, True), (False, True), (False, True)):
            rt = FrontierB123Runtime()
            rt.tags['TRN']['alive'] = trn_alive
            if owns:
                rt.tags[tag]['owns_entire_state_region'] = {'STATE_TRANSVAAL'}
            if crackdown:
                rt.containers['sb_zpb_crackdown_generation_state'] = {}
            if ora_pending:
                rt.tags['ORA']['vars']['sb_trn_v2_spawn_pending_var'] = True
            with self.subTest(tag=tag, owns=owns, trn_alive=trn_alive, crackdown=crackdown, ora_pending=ora_pending):
                self.assertEqual(tag in ('LYD', 'ZPB') and owns and not (trn_alive or crackdown or ora_pending),
                                 rt.condition(condition, rt.tags[tag]))

    def test_hereroland_absorption_never_takes_saw_restoration(self):
        condition = field(field(block(FRONTIER_EFFECTS, 'sb_frontier_absorb_dorsland_republic'), 'if'), 'limit')
        for established, restored, swa_in_herero, ljt_in_herero, touch in product((False, True), repeat=5):
            rt = FrontierB123Runtime()
            ljt_partition = {'state_region': 's:STATE_HEREROLAND', 'owner': rt.tags['LJT']}
            rt.herero_swa = {'neighbours': [ljt_partition] if touch else []} if swa_in_herero else None
            rt.tags['LJT']['states'] = [ljt_partition] if ljt_in_herero else []
            if swa_in_herero:
                rt.provinces['x7AC3ED'] = {'state': {'owner': rt.tags['SWA']}}
            if established:
                rt.tags['LJT']['vars']['sb_ljt_dorsland_origin_var'] = 1
            if restored:
                rt.tags['LJT']['vars']['sb_ljt_saw_restored_var'] = 1
            for tag, in_region in (('SWA', swa_in_herero), ('LJT', ljt_in_herero)):
                if in_region:
                    rt.tags[tag]['has_state_in_state_region'] = {'STATE_HEREROLAND'}
            with self.subTest(ordinary=established, restored=restored, swa=swa_in_herero, ljt=ljt_in_herero, touch=touch):
                self.assertEqual(established and not restored and swa_in_herero and ljt_in_herero and touch,
                                 rt.condition(condition, rt.tags['SWA']))

    def test_trek_foundation_and_both_stage_rewards(self):
        self.assertIn(('RATIO', '=', '0.025'), field(field(field(block(FRONTIER_EFFECTS, 'sb_frontier_settle_trek_republic'), 'c:CAP'), 'every_scope_state'), 'sb_move_cape_dutch_trek_slice'))
        migration = 'common/scripted_effects/sb_trek_migration.txt'
        stage = field(block(migration, 'sb_great_trek_stage_item_boer_slice_reward'), 'if')
        for tag, event_id, region in (('LJT', '047', 'HEREROLAND'), ('NRD', '048', 'ZAMBEZI')):
            self.assertTrue(FrontierB123Runtime().condition(field(stage, 'limit'), {'id': tag}))
            je = str(block(FRONTIER_TREK, 'je_sb_great_trek'))
            for token in ('cd:' + tag, 'sb_great_trek.' + event_id, 'STATE_' + region):
                self.assertIn(token, je)
            option = str(field(block('events/sb_great_trek_events.txt', 'sb_great_trek.' + event_id), 'option'))
            self.assertIn('sb_great_trek_finalize_republic', option)
            if tag == 'LJT':
                self.assertIn('sb_ljt_lijdensrust_var', option)
        self.assertIn(('RATIO', '=', '0.025'), field(field(field(field(stage, 'hidden_effect'), 'c:CAP'), 'every_scope_state'), 'sb_move_cape_dutch_trek_slice'))
        self.assertEqual('yes', field(block(migration, 'sb_great_trek_final_boer_slice_reward'), 'sb_great_trek_stage_item_boer_slice_reward'))

    def test_saw_capital_preference_has_an_owned_alternative(self):
        select = block(FRONTIER_EFFECTS, 'sb_frontier_select_saw_seed')
        rank = field(select, 'ordered_in_global_list')
        self.assertEqual([('state.owner', '=', 'scope:sb_frontier_award_holder')], field(rank, 'limit'))
        self.assertEqual('0', field(rank, 'position'))
        preferred = field(field(field(rank, 'order_by'), 'if'), 'limit')
        self.assertEqual([('state.state_region', '=', 's:$CAPITAL$')], preferred)
        for tag, list_name, region in (('ljt', 'swa', 'HEREROLAND'), ('nrd', 'bsa', 'ZAMBEZI')):
            founding = field(block(FRONTIER_EFFECTS, 'sb_saw_settle_' + tag + '_footprint'), 'if')
            receipts = field(field(founding, 'limit'), 'any_in_global_list')
            self.assertEqual({'variable', 'state.owner'}, {name for name, _, _ in receipts})
            self.assertEqual('sb_saw_' + list_name + '_provinces', field(receipts, 'variable'))
            self.assertEqual('STATE_' + region, field(field(founding, 'sb_frontier_select_saw_seed'), 'CAPITAL'))
            self.assertEqual('scope:sb_frontier_saw_seed', field(field(founding, 'create_country'), 'province'))

    def test_pact_fallback_checks_actual_subjecthood_after_native_attempt(self):
        confirm = block(FRONTIER_EFFECTS, 'sb_frontier_confirm_nrd_protectorate')
        order = field(field(field(confirm, 'if'), 'c:TRN'), 'if')
        native, fallback = [args for key, _, args in order if key == 'if']
        self.assertEqual('protectorate', field(field(native, 'create_diplomatic_pact'), 'type'))
        self.assertEqual('sb_nrp_protectorate', field(field(fallback, 'create_diplomatic_pact'), 'type'))
        self.assertEqual('no', field(field(field(fallback, 'limit'), 'c:NRD'), 'is_subject'))

    def test_saw_parcel_dispatch_matches_map_and_only_awards_matching_receipts(self):
        map_text = (ROOT / 'map_data/state_regions/04_subsaharan_africa.txt').read_text(encoding='utf-8-sig')
        parcels = 'common/scripted_effects/sb_frontier_republics_parcels.txt'
        transfer = block(parcels, 'sb_frontier_transfer_awarded_parcel')
        group = block(parcels, 'sb_frontier_transfer_eight_parcels')
        dispatch = block(parcels, 'sb_frontier_deliver_split_saw_state')
        region_codes = {}
        for _, _, branch in dispatch:
            if ('sb_frontier_deliver_remote_bsa_partition', '=', 'yes') in branch:
                self.assertEqual([('c:$RECIPIENT$', '=', 'c:NRD')], field(branch, 'limit'))
                continue
            region = field(field(branch, 'limit'), 'this').removeprefix('s:STATE_')
            ids = []
            for name, _, args in branch:
                if name == 'sb_frontier_transfer_awarded_parcel':
                    ids.append(field(args, 'PROVINCE'))
                elif name == 'sb_frontier_transfer_eight_parcels':
                    ids.extend(field(params, 'PROVINCE') for _, _, params in with_parameters(group, args))
            region_codes[region] = ids
        self.assertEqual(set(region_codes), {'HEREROLAND', 'NAMAQUALAND', 'ZAMBEZI', 'ZAMBIA', 'ZAMBEZIA', 'BOTSWANA',
                                             'LOURENCO_MARQUES', 'NORTHERN_TRANSVAAL', 'EAST_ANGOLA', 'KATANGA', 'KAZEMBE'})
        for region, ids in region_codes.items():
            definition = re.search(rf'^STATE_{region} = \{{.*?\n    provinces = \{{([^}}]+)', map_text, re.M | re.S)
            self.assertCountEqual(ids, re.findall(r'x[0-9A-F]{6}', definition[1]), region)
        for receipted, current_owner in product((False, True), ('TRN', 'ORA', 'LJT')):
            rt = FrontierB123Runtime()
            province = {'state': {'owner': rt.tags[current_owner]}}
            rt.provinces['x59AF4D'] = province
            rt.global_vars['sb_saw_swa_provinces'] = [province] if receipted else []
            rt.scopes['sb_frontier_award_holder'] = rt.tags['TRN']
            params = [('PROVINCE', '=', 'x59AF4D'), ('RECIPIENT', '=', 'LJT'), ('LIST', '=', 'sb_saw_swa_provinces')]
            effects = list(rt.branches(with_parameters(transfer, params), {'id': 'STATE_HEREROLAND'}))
            self.assertEqual(receipted and current_owner == 'TRN', bool(effects))

    def test_ljt_admission_and_handover_respect_the_actual_claimant(self):
        trigger = block('common/scripted_triggers/sb_frontier_republics_triggers.txt', 'sb_frontier_ljt_can_receive_award')
        war = definitions('common/scripted_effects/sb_south_african_war_effects.txt')
        for nodes, name in ((war['sb_saw_add_frontier_annexation'], 'sb_saw_claimant'),
                            (block(FRONTIER_EFFECTS, 'sb_saw_settle_ljt_footprint'), 'sb_frontier_award_holder')):
            self.assertIn([('CLAIMANT', '=', 'scope:' + name)], list(nested(nodes, 'sb_frontier_ljt_can_receive_award')))
            for alive, overlord in product((False, True), (None, 'ORA', 'TRN', 'SWA')):
                rt = FrontierB123Runtime()
                rt.scopes[name] = rt.tags['ORA']
                recipient = rt.tags['LJT']
                recipient.update(alive=alive, overlord=rt.tags.get(overlord))
                check = with_parameters(trigger, [('CLAIMANT', '=', 'scope:' + name)])
                with self.subTest(hook=name, alive=alive, overlord=overlord):
                    self.assertEqual(alive and overlord in (None, 'ORA'), rt.condition(check, recipient))

    def test_remote_parcels_cover_the_rest_of_the_installed_land_map(self):
        from tools.generate_frontier_parcels import REGIONAL, WORLD, effective_land_map, world_parcel_script
        from tools.validate import find_game_root

        game = find_game_root(None)
        if not game:
            self.skipTest('installed map required')
        parcels, regions = effective_land_map(game)
        local_states = set(re.findall(r'\bthis = s:(STATE_[A-Z0-9_]+)', REGIONAL.read_text(encoding='utf-8-sig')))
        self.assertEqual(WORLD.read_text(encoding='utf-8-sig'), world_parcel_script(parcels, regions))
        bodies = definitions(WORLD.relative_to(ROOT))
        entry = bodies.pop('sb_frontier_deliver_remote_bsa_partition')
        covered = set()
        for _, _, route in entry:
            region = field(field(route, 'limit'), 'region').removeprefix('sr:')
            handler, = [name for name, _, _ in route if name != 'limit']
            for _, _, branch in bodies.pop(handler):
                state = field(field(branch, 'limit'), 'this').removeprefix('s:')
                self.assertNotIn(state, covered | local_states)
                self.assertIn(state, regions[region])
                colours = []
                for name, _, arguments in branch:
                    if name == 'sb_frontier_bsa_eight_parcels':
                        colours.extend(field(arguments, slot) for slot in 'ABCDEFGH')
                    elif name == 'sb_frontier_bsa_parcel':
                        colours.append(field(arguments, 'PROVINCE'))
                self.assertCountEqual(colours, parcels[state], state)
                covered.add(state)
        self.assertEqual({}, bodies)
        self.assertEqual(set(parcels), covered | local_states)
        wrappers = definitions(REGIONAL.relative_to(ROOT))
        for name, effect, slots in (
            ('sb_frontier_bsa_eight_parcels', 'sb_frontier_transfer_eight_parcels', list('ABCDEFGH')),
            ('sb_frontier_bsa_parcel', 'sb_frontier_transfer_awarded_parcel', ['PROVINCE']),
        ):
            args = field(wrappers[name], effect)
            self.assertEqual('NRD', field(args, 'RECIPIENT'))
            self.assertEqual('sb_saw_bsa_provinces', field(args, 'LIST'))
            for slot in slots:
                self.assertEqual('$' + slot + '$', field(args, slot))

        # Every generated region must also enter the pre-annexation snapshot
        # exactly once, including Central America and Oceania.
        from tools.check_override_inventory import extract_top_level_blocks
        geography = {}
        for base in (game, ROOT):
            for path in sorted((base / 'common/geographic_regions').glob('*.txt')):
                source = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig')).replace('REPLACE:', '')
                geography.update(extract_top_level_blocks(source))
        goals = block('common/scripted_effects/sb_south_african_war_effects.txt', 'sb_saw_add_frontier_annexation')
        snapshots = [field(args, 'CONTINENT') for args in nested(goals, 'sb_saw_snapshot_bsa_continent')]
        includes = [region for continent in snapshots for region in re.findall(r'sr:(region_[a-z_]+)', geography['geographic_region_' + continent])]
        self.assertCountEqual(regions.keys(), includes)


class SawRoutingRuntime(CourtRuntime):
    def __init__(self):
        super().__init__([])
        self.tags = {tag: {'id': tag, 'alive': True, 'vars': {}} for tag in ('GBR', 'TRN', 'ORA', 'CAP', 'BSA', 'SWA', 'SGO', 'NAL', 'TSW', 'ZUL', 'NRP', 'BST', 'SWZ')}
        self.play = {'id': 'SAW', 'type': 'dp_sb_south_african_war', 'initiator': self.tags['GBR'],
                     'target': self.tags['TRN'], 'defenders': [], 'attackers': [], 'vars': {}}
        self.scopes.update(root=self.tags['GBR'], actor=self.tags['ORA'], target=self.tags['BSA'],
                           diplomatic_play=self.play, sb_saw_play=self.play)
        self.global_vars.update(sb_saw_play=self.play, sb_saw_bsa_recipient=self.tags['ORA'], sb_saw_bsa_target=self.tags['BSA'])
        self.awards = []
        self.provinces = []
        self.queued = []
        self.goals = set()
        self.requested = []

    def ref(self, key, scope, prev=None):
        if key.startswith('c:'):
            tag, _, tail = key[2:].partition('.')
            obj = self.tags.get(tag)
            return self.ref(tail, obj) if tail and obj else obj
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        matched = False
        for node in nodes:
            key, _, value = node
            if key in ('trigger_if', 'trigger_else'):
                if key == 'trigger_if':
                    matched = self.condition(field(value, 'limit'), scope, prev)
                elif matched:
                    continue
                if key == 'trigger_if' and not matched:
                    continue
                passed = self.condition([n for n in value if n[0] != 'limit'], scope, prev)
            elif key == 'NAND':
                passed = not self.condition(value, scope, prev)
            elif key == 'is_war':
                passed = scope.get('is_war', False) == (value == 'yes')
            elif key == 'save_temporary_scope_as':
                self.scopes[value] = scope
                passed = True
            elif key in WAR_TRIGGERS:
                query = WAR_TRIGGERS[key]
                if isinstance(value, list):
                    passed = self.condition(with_parameters(query, value), scope, prev)
                else:
                    passed = self.condition(query, scope, prev) == (value == 'yes')
            elif key == 'has_play_goal':
                passed = value in scope.get('goal_types', ())
            elif key == 'play_participant_has_war_goal_of_type_against':
                other = self.ref(field(value, 'target'), scope, prev)
                passed = (scope['id'], field(value, 'type'), other['id']) in self.goals
            elif key == 'has_claim':
                passed = value in scope.get('claims', ())
            elif key in ('is_subject', 'sb_bechuanaland_subject_can_be_transferred'):
                passed = bool(scope.get('overlord')) == (value == 'yes')
            elif key == 'can_transfer_subject':
                passed = self.ref(value, scope, prev)['id'] in scope.get('transferable', ())
            elif key in ('any_scope_initiator_ally', 'any_scope_target_ally'):
                sides = scope['attackers' if key == 'any_scope_initiator_ally' else 'defenders']
                passed = any(self.condition(value, country, scope) for country in sides)
            elif key == 'any_in_global_list':
                if field(value, 'variable') != 'sb_saw_bsa_provinces':
                    raise AssertionError(value)
                conditions = [n for n in value if n[0] != 'variable']
                passed = any(self.condition(conditions, province, scope) for province in self.provinces)
            elif key == 'is_diplomatic_play_type':
                passed = scope['type'] == value
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key == 'save_temporary_scope_as':
                self.scopes[value] = scope
            elif key == 'sb_saw_add_country_goal':
                self.requested.append((self.ref(field(value, 'HOLDER'), scope)['id'], field(value, 'TYPE'),
                                       self.ref(field(value, 'TARGET'), scope)['id']))
                if field(value, 'TYPE') != getattr(self, 'rejected', None):
                    self.goals.add(self.requested[-1])
                    self.play.setdefault('goal_types', set()).add(field(value, 'TYPE'))
            elif key == 'sb_saw_add_state_demand':
                self.requested.append((self.ref(field(value, 'HOLDER'), scope)['id'], 'state demand', scope['id']))
            elif key == 'add_war_goal':
                self.requested.append((self.ref(field(value, 'holder'), scope)['id'], field(value, 'type'),
                                       self.ref(field(value, 'target_country'), scope)['id']))
            elif key == 'change_infamy':
                scope['infamy'] = scope.get('infamy', 0) + int(value)
            elif key == 'sb_saw_settle_nrd_footprint':
                self.awards.append(scope['id'])
            elif key == 'trigger_event':
                self.queued.append((scope['id'], field(value, 'on_action')))
            elif key in WAR_EFFECTS:
                body = with_parameters(WAR_EFFECTS[key], value) if isinstance(value, list) else WAR_EFFECTS[key]
                self.effect(body, scope, prev)
            elif key.startswith('scope:'):
                self.effect(value, self.ref(key, scope, prev), scope)
            else:
                super().effect([(key, op, value)], scope, prev)


class SouthAfricanWarRoutingTests(TestCase):
    def test_regional_claimants_must_be_on_the_named_side_of_this_play(self):
        runtime = SawRoutingRuntime()
        runtime.play['attackers'] = [runtime.tags['CAP']]
        runtime.play['defenders'] = [runtime.tags['ORA']]
        for side, members in [('british', {'GBR', 'CAP'}), ('boer', {'TRN', 'ORA'})]:
            for tag in runtime.tags:
                script = with_parameters(WAR_TRIGGERS['sb_saw_' + side + '_side'], [('COUNTRY', '=', 'c:' + tag)])
                with self.subTest(side=side, tag=tag):
                    self.assertEqual(runtime.condition(script, runtime.play), tag in members)

    def test_infamy_is_charged_only_once_to_each_participating_republic(self):
        schedule = WAR_EFFECTS['sb_saw_reconcile_war_goals']
        for tag, expected in [('TRN', 20), ('ORA', 5)]:
            rt = SawRoutingRuntime()
            country_body, = [body for body in nested(schedule, 'c:' + tag) if list(nested(body, 'change_infamy'))]
            rt.effect(country_body, rt.tags[tag])
            rt.effect(country_body, rt.tags[tag])
            self.assertEqual(expected, rt.tags[tag]['infamy'])

    def test_territorial_schedule_holders_and_actual_partition_targets(self):
        schedule = WAR_EFFECTS['sb_saw_reconcile_war_goals']
        self.assertEqual({'c:CAP', 'c:NAL', 'c:ORA', 'c:TSW', 'c:SGO'},
                         {field(demand, 'SUBJECT') for demand in nested(schedule, 'sb_saw_add_subject_demand')})
        self.assertEqual({'BSA', 'SWA'}, {field(demand, 'TAG') for demand in nested(schedule, 'sb_saw_add_frontier_annexation')})
        local_annex = [demand for demand in nested(schedule, 'sb_saw_add_country_goal') if field(demand, 'TYPE') == 'annex_country']
        self.assertEqual([('c:ORA', 'c:BST')], [(field(demand, 'HOLDER'), field(demand, 'TARGET')) for demand in local_annex])
        for partition, expected in [('s:STATE_GRIQUALAND_WEST', 'c:ORA'),
                                    ('s:STATE_ZULULAND', 'scope:sb_british_zulu_claimant'),
                                    ('s:STATE_ZULULAND.region_state:ZUL', 'scope:sb_boer_zulu_claimant'),
                                    ('s:STATE_ZULULAND.region_state:NAL', 'scope:sb_boer_zulu_claimant'),
                                    ('s:STATE_EAST_TRANSVAAL.region_state:SWZ', 'scope:sb_saw_zar')]:
            branch, = nested(schedule, partition)
            demand, = nested(branch, 'sb_saw_add_state_demand')
            self.assertEqual(expected, field(demand, 'HOLDER'), partition)

    def test_subject_terms_require_both_enemy_participants_and_check_recipient(self):
        for tag, active, lord_active, transferable in product(('CAP', 'NAL', 'TSW', 'SGO', 'ORA'), (False, True), (False, True), (False, True)):
            rt = SawRoutingRuntime()
            rt.scopes['sb_saw_claimant'] = rt.tags['TRN']
            rt.tags[tag]['overlord'] = rt.tags['BSA']
            rt.tags['TRN']['transferable'] = [tag] if transferable else []
            rt.play['attackers'] = ([rt.tags[tag]] if active else []) + ([rt.tags['BSA']] if lord_active else [])
            rt.effect(with_parameters(WAR_EFFECTS['sb_saw_add_subject_demand'], [('SUBJECT', '=', 'c:' + tag)]), rt.play)
            kind = 'transfer_subject' if transferable and tag != 'SGO' else 'liberate_subject'
            self.assertEqual(rt.requested, [('TRN', kind, tag)] if active and lord_active else [], tag)

    def test_rejected_native_subject_transfer_falls_back_to_liberation(self):
        rt = SawRoutingRuntime()
        rt.scopes['sb_saw_claimant'] = rt.tags['TRN']
        rt.tags['CAP']['overlord'] = rt.tags['GBR']
        rt.tags['TRN']['transferable'] = ['CAP']
        rt.play['attackers'] = [rt.tags['CAP']]
        rt.rejected = 'transfer_subject'
        rt.effect(with_parameters(WAR_EFFECTS['sb_saw_add_subject_demand'], [('SUBJECT', '=', 'c:CAP')]), rt.play)
        self.assertEqual([('TRN', 'transfer_subject', 'CAP'), ('TRN', 'liberate_subject', 'CAP')], rt.requested)
        self.assertEqual({('TRN', 'liberate_subject', 'CAP')}, rt.goals)

    def test_zululand_annexation_requires_the_tracked_province_and_retirement(self):
        for holder, defeated, receipt in [('TRN', 'NRP', 'sb_saw_inherited_nrp'), ('NAL', 'ZUL', 'sb_saw_natal_annexed_zululand')]:
            for extinct, received in product((True, False), repeat=2):
                rt = SawRoutingRuntime()
                rt.tags[defeated]['alive'] = not extinct
                rt.tags[holder]['vars']['sb_saw_zululand_annexation_probe'] = {'state': {'owner': rt.tags[holder if received else 'ORA']}}
                rt.effect(field(WAR_HOOKS['sb_saw_record_zulu_frontier_annexation'], 'effect'), rt.tags[holder])
                self.assertEqual(extinct and received, receipt in rt.tags[holder]['vars'])

    def test_corridor_lodges_return_and_reciprocal_revocation_only_for_existing_claims(self):
        rt = SawRoutingRuntime()
        rt.scopes['sb_saw_play'] = rt.play
        rt.scopes['partition'] = {'id': 'SGO partition'}
        params = [('CLAIMANT', '=', 'c:CAP'), ('OWNER', '=', 'c:SGO'), ('PARTITION', '=', 'scope:partition')]
        query = with_parameters(WAR_EFFECTS['sb_saw_add_corridor_terms'], params)
        rt.effect(query, rt.play)
        self.assertEqual([], rt.requested)
        rt.tags['CAP']['claims'] = ['s:STATE_BECHUANALAND']
        rt.effect(query, rt.play)
        self.assertEqual([('CAP', 'state demand', 'SGO partition'), ('SGO', 'revoke_claim', 'CAP')], rt.requested)

    def test_residual_demand_uses_live_goals_on_this_play_held_by_its_boer_side(self):
        rt = SawRoutingRuntime()
        rt.play['defenders'] = [rt.tags['ORA']]
        rt.play['attackers'] = [rt.tags['CAP']]
        query = WAR_TRIGGERS['sb_saw_boer_side_has_substantive_demand']
        for holder, target, kind, in_play, expected in [
            ('TRN', 'CAP', 'transfer_subject', True, True), ('ORA', 'CAP', 'return_state', True, True),
            ('CAP', 'ORA', 'return_state', True, False), ('ORA', 'SWA', 'annex_country', True, False),
            ('TRN', 'CAP', 'transfer_subject', False, False), ('TRN', 'GBR', 'humiliation', True, False),
        ]:
            rt.goals = {(holder, kind, target)}
            rt.play['goal_types'] = [kind] if in_play else []
            self.assertEqual(expected, rt.condition(query, rt.play), (holder, target, kind, in_play))

    def test_white_peace_timers_other_plays_and_other_final_terms_cannot_release_republics(self):
        final = WAR_HOOKS['sb_saw_final_goal']
        self.assertNotIn('on_wargoal_enforced_by_timer', WAR_HOOKS)
        self.assertNotIn('sb_saw_final_goal', str(WAR_HOOKS['sb_saw_play_closed']))
        for right_play, right_actor, right_target in product([False, True], repeat=3):
            runtime = SawRoutingRuntime()
            if not right_play:
                runtime.scopes['diplomatic_play'] = dict(runtime.play, id='unrelated')
            if not right_actor:
                runtime.scopes['actor'] = runtime.tags['TRN']
            if not right_target:
                runtime.scopes['target'] = runtime.tags['SWA']
            if runtime.condition(field(final, 'trigger'), runtime.scopes['root']):
                runtime.effect(field(final, 'effect'), runtime.scopes['root'])
            with self.subTest(right_play=right_play, right_actor=right_actor, right_target=right_target):
                self.assertEqual(runtime.queued, [('ORA', 'sb_saw_deliver_bsa_footprint')] if all((right_play, right_actor, right_target)) else [])

    def test_final_annexation_needs_territorial_receipt_on_recipient_and_is_idempotent(self):
        for final, surviving, owns_province, receiver in product((False, True), (False, True), (False, True), ('TRN', 'ORA')):
            runtime = SawRoutingRuntime()
            if final:
                runtime.global_vars['sb_saw_bsa_enforced'] = 1
            runtime.tags['BSA']['alive'] = surviving
            runtime.provinces = [{'state': {'owner': runtime.tags['ORA' if owns_province else 'GBR']}}]
            recipient = runtime.tags[receiver]
            delivery = field(WAR_HOOKS['sb_saw_deliver_bsa_footprint'], 'effect')
            runtime.effect(delivery, recipient)
            runtime.effect(delivery, recipient)
            with self.subTest(final=final, surviving=surviving, owns_province=owns_province, receiver=receiver):
                self.assertEqual(runtime.awards, ['ORA'] if final and not surviving and owns_province and receiver == 'ORA' else [])
