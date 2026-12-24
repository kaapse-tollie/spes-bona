"""Exercise the v0.22b review cases at the stored actor, callback and phase boundaries."""
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from tests.test_v022b_pillars_1_to_3 import (
    DOMESTIC, EFFECTS, FRONTIER_EFFECTS, FRONTIER_ON, GOLD, RAID, RAID_TRIGGERS,
    RAND_EFFECTS, RAND_TRIGGERS, TRIGGERS, WAR_EFFECTS, WAR_HOOKS, WAR_TRIGGERS,
    FrontierB123Runtime, RaidRoutingRuntime, RandRuntime, SawRoutingRuntime,
    block, definitions, direct, field, with_parameters,
)

RAID_EFFECTS = definitions('common/scripted_effects/sb_jameson_raid_effects.txt')
RAID_HOOKS = definitions('common/on_actions/sb_jameson_raid_on_actions.txt')
MOVEMENT = 'movement_sb_uitlander'
JAMESON = 'SAF_leander_starr_jameson'
REVOLUTION = field(block('common/political_movements/sb_uitlander_movement.txt', MOVEMENT), 'revolution')
NOW = block('events/sb_south_african_war_events.txt', 'sb_south_african_war.001')
SURROUNDED = block('events/sb_jameson_raid_events.txt', 'sb_jameson_raid.013')
DEADLINE = block('events/sb_jameson_raid_events.txt', 'sb_jameson_raid.900')


def params(body, **values):
    return with_parameters(body, [(name, '=', value) for name, value in values.items()])


def fire(world, hook, root):
    if world.condition(direct(hook, 'trigger')[0] if direct(hook, 'trigger') else [], root):
        world.effect(field(hook, 'effect'), root)


class RecruitmentTests(TestCase):
    def test_each_partition_owner_starts_with_british_even_after_a_refused_wave(self):
        rt = RandRuntime()
        rt.global_vars['sb_rand_english_recruited'] = True  # unassignable legacy receipt
        rt.countries['GBR'] = dict(id='GBR', alive=True, destinations={'LYD', 'ZPB'}, states=[
            dict(state_region={'homelands': {'cu:british'}}, population={'cu:british': 1000})])
        preflight = field(field(RAND_TRIGGERS['sb_rand_labour_available'], 'trigger_if'), 'limit')
        first = field(field(RAND_EFFECTS['sb_rand_attract_white_labour'], 'if'), 'limit')
        with patch.dict(TRIGGERS, RAND_TRIGGERS), patch.dict(EFFECTS, RAND_EFFECTS):
            for tag in ('LYD', 'ZPB'):
                owner = rt.scopes['root'] = dict(id=tag, vars={})
                state = dict(owner=owner, migration_targets=set())
                for accepts in (False, True):
                    self.assertTrue(rt.condition(preflight, state))
                    self.assertTrue(rt.condition(first, state))
                    rt.migration_accepted = accepts
                    rt.effect(RAND_EFFECTS['sb_rand_attract_white_labour'], state)
                    self.assertEqual(accepts, 'cu:british' in state['migration_targets'])
                    self.assertEqual(accepts, 'sb_rand_english_recruited' in owner['vars'])
                self.assertFalse(rt.condition(preflight, state))
                self.assertFalse(rt.condition(first, state))


class RaidWorld(RaidRoutingRuntime):
    def __init__(self):
        super().__init__()
        self.tags.update({tag: dict(id=tag, vars={}) for tag in ('ORA', 'NAL', 'LYD')})
        self.gbr, self.origin, self.rebel = (self.tags[t] for t in ('GBR', 'LYD', 'REV'))
        for tag, country in self.tags.items():
            country.update(alive=tag != 'BSA', wars=[], movements=[], civil_wars=[])
        self.movement = dict(type=MOVEMENT, owner=self.origin, vars={})
        self.origin.update(movements=[self.movement], eligible=True, journal_entries={DOMESTIC})
        self.global_vars.update({GOLD: 1, 'sb_rand_discovery_date': 1,
                                 'sb_bechuanaland_terminal_outcome_british_global_var': 1})
        self.ports = {}
        self.plays = []

    def ref(self, key, scope, prev=None):
        if key.startswith('flag:'):
            return key
        if key == 's:STATE_TRANSVAAL':
            return {'states': [{'owner': self.origin}]}
        if key == 'p:x04FA29.state.owner':
            return self.origin
        if key.startswith('p:'):
            return self.ports.get(key)
        if key == 'c:GBR.power_bloc':
            return self.gbr.get('power_bloc')
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        matched = False
        for node in nodes:
            key, _, value = node
            if key in ('trigger_if', 'trigger_else'):
                if key == 'trigger_if':
                    matched = self.condition(field(value, 'limit'), scope, prev)
                if (key == 'trigger_if') != matched:
                    continue
                ok = self.condition([n for n in value if n[0] != 'limit'], scope, prev)
            elif key in ('any_political_movement', 'any_civil_war', 'any_scope_war', 'any_diplomatic_play'):
                entries = {'any_political_movement': scope.get('movements', []),
                           'any_civil_war': scope.get('civil_wars', []), 'any_scope_war': scope.get('wars', []),
                           'any_diplomatic_play': self.plays}
                ok = any(self.condition(value, item, scope) for item in entries[key])
            elif key in ('sb_uitlander_country_eligible', 'sb_cap_is_self_governing_colony',
                         'is_power_bloc_leader', 'is_war', 'is_ai'):
                attr = 'eligible' if key == 'sb_uitlander_country_eligible' else key
                ok = scope.get(attr, False) == (value == 'yes')
            elif key in ('is_subject_of', 'is_diplomatic_play_enemy_of'):
                attr = 'overlord' if key == 'is_subject_of' else 'enemy'
                ok = scope.get(attr) is self.ref(value, scope) and attr in scope
            elif key == 'country_has_primary_culture':
                ok = value in scope.get('cultures', set())
            else:
                ok = super().condition([node], scope, prev)
            if not ok:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key == 'create_character':
                template = field(value, 'template')
                self.templates_used.add(template)
                self.characters.append(dict(template=template, alive=True, owner=scope))
            elif key in ('random_character', 'random_political_movement'):
                candidates = self.characters if key == 'random_character' else scope['movements']
                for item in candidates:
                    if self.condition(field(value, 'limit'), item, scope):
                        self.effect([n for n in value if n[0] != 'limit'], item, scope)
                        break
            elif key == 'add_journal_entry':
                scope.setdefault('journal_entries', set()).add(field(value, 'type'))
            elif key == 'trigger_event':
                scope.setdefault('dispatches', []).append(value)
            elif key == 'join_power_bloc':
                scope['bloc_leader'] = value
            elif key == 'retire_character':
                scope['retired'] = True
            elif key == 'sb_saw_admit_rearmament':
                scope['rearming'] = True  # Exercised by the war tests.
            elif key == 'add_leverage':
                self.tags['ORA']['leverage'] = self.tags['ORA'].get('leverage', 0) + int(field(value, 'value'))
            elif key == 'add_primary_culture':
                scope.setdefault('cultures', set()).add(value)
            elif key.startswith(('c:', 'p:')):
                target = self.ref(key, scope)
                if target is not None:
                    self.effect(value, target, scope)
            else:
                super().effect([(key, op, value)], scope, prev)

    def month(self):
        fire(self, RAID_HOOKS['sb_jameson_monthly'], self.gbr)


class RaidRecoveryTests(TestCase):
    def setUp(self):
        corridor = definitions('common/scripted_triggers/sb_bechuanaland_corridor_triggers.txt')
        self.enterContext(patch.dict(TRIGGERS, corridor | RAND_TRIGGERS | WAR_TRIGGERS | RAID_TRIGGERS))
        self.enterContext(patch.dict(EFFECTS, RAID_EFFECTS))

    def test_admission_creates_once_in_actual_sponsor_after_non_organiser_checks(self):
        for cape, used, grace in product((False, True), repeat=3):
            with self.subTest(cape=cape, used=used, grace=grace):
                w = RaidWorld()
                w.tags['CAP'].update(overlord=w.gbr, sb_cap_is_self_governing_colony=cape)
                w.characters.append(dict(template='SAF_cecil_rhodes', owner=w.tags['CAP'], alive=False))
                if used:
                    w.templates_used.add(JAMESON)
                if grace:
                    w.global_vars['sb_rand_raid_grace'] = 1
                w.month()
                w.month()
                created = [p for p in w.characters if p['template'] == JAMESON]
                self.assertEqual(int(not used and not grace), len(created))
                sponsor = w.tags['CAP'] if cape else w.gbr
                self.assertIs(w.global_vars.get('sb_jameson_sponsor'), sponsor if created else None)
                if created:
                    self.assertIs(created[0]['owner'], sponsor)
                    self.assertIn(RAID, sponsor['journal_entries'])

    def test_last_organiser_dies_at_incident_or_window_execution(self):
        for recheck in ('sb_jameson_open_window', 'sb_jameson_reconcile_campaign'):
            w = RaidWorld()
            w.month()
            w.characters[0]['alive'] = False
            self.assertFalse(w.condition(RAID_TRIGGERS['sb_jameson_mission_live'], w.gbr))
            w.effect(RAID_EFFECTS[recheck], w.gbr)
            self.assertNotIn('sb_jameson_sponsor', w.global_vars)
            self.assertNotIn('sb_jameson_revolt_window', w.origin['vars'])
            w.gbr['is_ai'] = True
            self.assertTrue(w.condition(WAR_TRIGGERS['sb_saw_fallback_due'], w.gbr))

    def test_the_last_day_of_the_window_is_judged_on_that_day(self):
        for state, failed in (('quiet', True), ('rising', False), ('play', False), ('no organiser', False),
                              ('ineligible', False), ('closed', False)):
            with self.subTest(state):
                w = RaidWorld()
                w.month()
                w.effect(RAID_EFFECTS['sb_jameson_open_window'], w.gbr)
                (queued,) = [event for event in w.origin['dispatches'] if field(event, 'id') == 'sb_jameson_raid.900']
                self.assertEqual('182', field(queued, 'days'))
                self.assertTrue(w.condition(field(DEADLINE, 'trigger'), w.origin))  # Or the game would not even queue it.
                if state in ('rising', 'play'):
                    w.global_vars['sb_jameson_rebels' if state == 'rising' else 'sb_jameson_play_bound'] = w.rebel
                w.characters[0]['alive'] = state != 'no organiser'
                w.origin['eligible'] = state != 'ineligible'
                if state == 'closed':
                    w.effect(RAID_EFFECTS['sb_jameson_close_campaign'], w.gbr)
                arrives = w.condition(field(DEADLINE, 'trigger'), w.origin)
                self.assertEqual(state not in ('rising', 'play', 'closed'), arrives)
                if arrives:
                    w.effect(field(DEADLINE, 'immediate'), w.origin)
                self.assertEqual(state in ('rising', 'play'), 'sb_jameson_sponsor' in w.global_vars)
                if failed:  # A reform in the last days of the month comes too late.
                    w.origin['eligible'] = False
                    w.month()
                self.assertEqual(failed, 'sb_jameson_raid_failed_global_var' in w.global_vars)
                self.assertEqual(failed, 'rearming' in w.origin)
                accounts = [event for event in w.gbr.get('dispatches', []) if field(event, 'id') == 'sb_jameson_raid.010']
                self.assertEqual(int(failed), len(accounts))
        # A save from before 0.23.14 waits for the on-action. It must still exist, and lead to the same event.
        self.assertEqual([('effect', '=', [('trigger_event', '=', [('id', '=', 'sb_jameson_raid.900')])])],
                         RAID_HOOKS['sb_jameson_window_expired'])

    def test_the_closed_window_fails_a_quiet_raid_but_never_a_rising_still_being_fought(self):
        for rising in (None, 'play', 'war'):
            with self.subTest(rising=rising):
                w = RaidWorld()
                w.month()
                w.effect(RAID_EFFECTS['sb_jameson_open_window'], w.gbr)
                w.month()
                if rising:
                    play = dict(id='rising', is_war=rising == 'war')
                    w.global_vars.update(sb_jameson_rebels=w.rebel, sb_jameson_rising_play=play, sb_jameson_play_bound=1)
                    w.plays = [play]
                    w.origin.update(enemy=w.rebel, wars=[dict(diplomatic_play=play)] if rising == 'war' else [])
                self.assertIn('sb_jameson_sponsor', w.global_vars)
                del w.origin['vars']['sb_jameson_revolt_window']  # 182 days have passed.
                w.month()
                w.month()
                self.assertEqual(bool(rising), 'sb_jameson_sponsor' in w.global_vars)
                self.assertEqual(not rising, 'sb_jameson_raid_failed_global_var' in w.global_vars)
                self.assertEqual(not rising, 'rearming' in w.origin)
                accounts = [field(event, 'id') for event in w.gbr.get('dispatches', []) if direct(event, 'id')]
                self.assertEqual(int(not rising), accounts.count('sb_jameson_raid.010'))

    def test_only_consecutive_missing_months_cancel_planning(self):
        w = RaidWorld()
        w.month()
        w.origin['movements'].clear()
        w.month()
        w.month()
        self.assertEqual(2, w.gbr['vars']['sb_jameson_missing_months'])
        replacement = dict(w.movement)
        w.origin['movements'].append(replacement)
        w.effect(RAID_EFFECTS['sb_jameson_reconcile_mission_movement'], w.gbr)
        self.assertIs(w.global_vars['sb_jameson_movement'], replacement)
        self.assertNotIn('sb_jameson_missing_months', w.gbr['vars'])
        w.origin['movements'].clear()
        for month in (1, 2, 3):
            w.month()
            self.assertEqual(month < 3, 'sb_jameson_sponsor' in w.global_vars)
        self.assertNotIn('sb_jameson_missing_months', w.gbr['vars'])
        self.assertNotIn('sb_jameson_raid_succeeded_global_var', w.global_vars)

    def test_native_gate_only_opens_for_reserved_movement_and_survives_a_bound_rising(self):
        w = RaidWorld()
        w.month()
        gate = field(REVOLUTION, 'possible')
        self.assertFalse(w.condition(gate, w.movement))
        w.effect(RAID_EFFECTS['sb_jameson_open_window'], w.gbr)
        self.assertTrue(w.condition(gate, w.movement))
        self.assertFalse(w.condition(gate, dict(w.movement)))
        w.origin['vars'].clear()
        w.characters[0]['alive'] = False
        self.assertFalse(w.condition(gate, w.movement))
        w.global_vars['sb_jameson_rebels'] = w.rebel
        self.assertTrue(w.condition(gate, w.movement))

    def test_exact_live_play_war_end_backdown_and_external_annexation(self):
        trigger = field(RAID_HOOKS['sb_jameson_on_play_closed'], 'trigger')
        self.assertEqual(('exists', '=', 'global_var:sb_jameson_rising_play'), trigger[0])
        for ending in ('play', 'war', 'backdown', 'war_end', 'native_end', 'removed', 'annexed'):
            with self.subTest(ending=ending):
                w = RaidWorld()
                w.month()
                w.characters[0]['alive'] = False
                play = dict(id='rising', is_war=False)
                other = dict(id='another war', is_war=False)
                w.global_vars.update(sb_jameson_rebels=w.rebel, sb_jameson_rising_play=play, sb_jameson_play_bound=1)
                w.plays = [other, play]
                w.origin.update(enemy=w.rebel, wars=[dict(diplomatic_play=other)])
                fire(w, RAID_HOOKS['sb_jameson_on_play_closed'], other)
                self.assertNotIn('sb_jameson_rising_closed', w.global_vars)
                if ending in ('war', 'war_end'):
                    play['is_war'] = True
                    w.origin['wars'].append(dict(diplomatic_play=play))
                if ending in ('backdown', 'war_end'):
                    hook = 'on_diplo_play_back_down' if ending == 'backdown' else 'on_war_end'
                    self.assertIn('sb_jameson_on_play_closed', str(RAID_HOOKS[hook]))
                    fire(w, RAID_HOOKS['sb_jameson_on_play_closed'], play)
                    self.assertNotIn('sb_jameson_revolution_ended', w.global_vars)
                elif ending == 'native_end':
                    w.scopes['target'] = w.rebel
                    fire(w, RAID_HOOKS['sb_jameson_on_revolution_end'], w.origin)
                    w.month()  # A simultaneous pulse still gives the native winner its callback.
                    self.assertIn('sb_jameson_sponsor', w.global_vars)
                    del w.global_vars['sb_jameson_revolution_ended']  # its one-day lifetime ends
                elif ending == 'removed':
                    w.plays.remove(play)
                elif ending == 'annexed':
                    w.rebel['alive'] = False
                w.month()
                self.assertEqual(ending in ('play', 'war'), 'sb_jameson_sponsor' in w.global_vars)
                self.assertNotIn('sb_jameson_raid_succeeded_global_var', w.global_vars)

    def test_legacy_independent_victory_is_domestic_and_closes_only_its_raid(self):
        for same_origin, rebel_wins in product((False, True), repeat=2):
            w = RaidWorld()
            w.month()
            origin = w.origin if same_origin else w.tags['XXX']
            w.scopes['target'] = w.rebel
            w.rebel['vars']['civil_war_type_var'] = 'movement_type:movement_sb_uitlander'
            fire(w, RAID_HOOKS['sb_uitlander_on_independent_end'], origin)
            w.rebel['vars'].pop('civil_war_type_var')  # Vanilla's winner processing clears it.
            fire(w, RAID_HOOKS['sb_uitlander_on_independent_win'], w.rebel if rebel_wins else origin)
            self.assertEqual(rebel_wins, 'sb_uitlander_settled' in w.rebel['vars'])
            self.assertEqual(not (same_origin and rebel_wins), 'sb_jameson_sponsor' in w.global_vars)
            self.assertNotIn('sb_jameson_raid_succeeded_global_var', w.global_vars)
            if rebel_wins:
                self.assertEqual({'law_type:law_racial_segregation', 'law_type:law_wealth_voting'}, w.rebel['laws'])

    def test_winner_bloc_settlement_retries_coasts_and_awards_leverage_once(self):
        cape_port, eastern_port, natal_port = [
            'p:' + field(block('map_data/state_regions/04_subsaharan_africa.txt', region), 'port').strip('"') + '.state.owner'
            for region in ('STATE_CAPE_COLONY', 'STATE_EASTERN_CAPE', 'STATE_NATAL')
        ]
        for cape, eastern, natal, ora_aligned in product((False, True), repeat=4):
            w = RaidWorld()
            w.gbr.update(is_power_bloc_leader=True, power_bloc={'id': 'British Empire'})
            w.global_vars.update(sb_jameson_rebels=w.origin, sb_jameson_revolution_ended=1)
            w.tags['CAP'].update(overlord=w.gbr)
            w.tags['NAL'].update(bloc_leader='c:GBR')
            foreign = w.tags['XXX']
            w.ports = {cape_port: w.tags['CAP'] if cape else foreign, eastern_port: w.gbr if eastern else foreign,
                       natal_port: w.tags['NAL'] if natal else foreign}
            if ora_aligned:
                w.tags['ORA']['overlord'] = w.gbr
            fire(w, RAID_HOOKS['sb_jameson_on_winner'], w.origin)
            self.assertIs(w.global_vars['sb_jameson_rand_winner'], w.origin)
            for _ in range(2):
                if w.condition(field(SURROUNDED, 'trigger'), w.tags['ORA']):
                    w.effect(field(SURROUNDED, 'immediate'), w.tags['ORA'])
                    w.effect(field(SURROUNDED, 'immediate'), w.tags['ORA'])
            controls_coasts = (cape or eastern) and natal
            self.assertEqual(200 if controls_coasts and not ora_aligned else 0, w.tags['ORA'].get('leverage', 0))
            if not ora_aligned:
                w.ports.update({cape_port: w.gbr, natal_port: w.gbr})
                w.global_vars[GOLD] = 0
                w.global_vars['sb_jameson_raid_started_global_var'] = 1
                w.month()
                self.assertEqual(not controls_coasts, bool(w.tags['ORA'].get('dispatches')))


    def test_the_news_for_oranje_uses_the_ports_as_they_stand_a_day_later(self):
        check = field(RAID_HOOKS['sb_jameson_check_ora_settlement'], 'effect')
        ports = ['p:' + field(block('map_data/state_regions/04_subsaharan_africa.txt', region), 'port').strip('"') + '.state.owner'
                 for region in ('STATE_CAPE_COLONY', 'STATE_NATAL')]
        for encircled in (False, True):
            w = RaidWorld()
            w.gbr['is_power_bloc_leader'] = True
            w.origin['bloc_leader'] = 'c:GBR'
            w.global_vars['sb_jameson_rand_winner'] = w.origin
            w.ports = dict.fromkeys(ports, w.gbr if encircled else w.tags['XXX'])
            w.effect(check, w.gbr)
            self.assertEqual(['sb_jameson_raid.013'] * encircled, [field(e, 'id') for e in w.tags['ORA'].get('dispatches', [])])


class WarWorld(SawRoutingRuntime):
    """Native indexes keep separate demands for each phase, holder, target and partition."""
    def __init__(self):
        super().__init__()
        self.scopes['sb_boer_principal'] = self.tags['TRN']
        self.global_vars.clear()
        self.treaty_accepted = True
        self.treaty_attempts = []
        self.open_plays, self.wars, self.trace = [], [], []
        self.miss_first = False
        self.demands = {'play': [], 'war': []}
        for country in self.tags.values():
            country.update(treaties=[], wars=set(), opponents=set(), army_power_projection=5)

    def condition(self, nodes, scope, prev=None):
        matched = False
        for key, op, value in nodes:
            if key in ('trigger_if', 'trigger_else'):
                if key == 'trigger_if':
                    matched = self.condition(field(value, 'limit'), scope, prev)
                if (key == 'trigger_if') != matched:
                    continue
                ok = self.condition([n for n in value if n[0] != 'limit'], scope, prev)
            elif key in ('any_scope_treaty', 'any_scope_article'):
                ok = any(self.condition(value, x, scope)
                         for x in scope['treaties' if key == 'any_scope_treaty' else 'articles'])
            elif key == 'binds':
                ok = self.ref(value, scope)['id'] in scope['parties']
            elif key == 'has_type':
                ok = scope['type'] == value
            elif key in ('is_player', 'is_ai', 'sb_uitlander_country_eligible', 'sb_has_boer_or_afrikaner_primary'):
                default = scope['id'] in ('TRN', 'ORA', 'NRP') and key.startswith('sb_')
                ok = scope.get(key, default) == (value == 'yes')
            elif key == 'sb_uitlander_franchise_settled':
                ok = scope.get(key, False) == (value == 'yes')
            elif key == 'is_in_same_power_bloc':
                ok = scope.get('bloc') == value
            elif key == 'is_subject_of':
                ok = scope.get('overlord') is self.ref(value, scope)
            elif key in ('has_war_with', 'is_diplomatic_play_enemy_of'):
                ok = self.ref(value, scope)['id'] in scope['wars' if key == 'has_war_with' else 'opponents']
            elif key in ('initiator_is', 'target_is'):
                ok = scope[key[:-3]] is self.ref(value, scope)
            elif key in ('has_play_goal', 'has_war_goal'):
                phase = 'play' if key == 'has_play_goal' else 'war'
                ok = any(goal[1] == value for goal in self.demands[phase]) and (scope is self.play or scope is self.play.get('war'))
            elif key in ('play_participant_has_war_goal_of_type_against', 'war_participant_has_war_goal_of_type_against'):
                phase = key.split('_')[0]
                self.trace.append((phase, 'query'))
                triple = (scope['id'], field(value, 'type'), self.ref(field(value, 'target'), scope)['id'])
                ok = any(goal[:3] == triple for goal in self.demands[phase])
            elif key == 'is_war_participant':
                ok = self.ref(value, scope)['id'] in scope['participants']
            elif key == 'any_scope_war':
                ok = any(scope['id'] in war['participants'] and self.condition(value, war, scope) for war in self.wars)
            elif key == 'has_claim_by':
                ok = self.ref(value, scope)['id'] in scope.get('claims', ())
            elif key == 'is_target_of_wargoal':
                ok = any(goal[3] == scope['id'] for goal in self.demands['war'])
            else:
                ok = super().condition([(key, op, value)], scope, prev)
            if not ok:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key == 'create_treaty':
                self.treaty_attempts.append(value)
                if self.treaty_accepted:
                    parties = {self.ref(field(value, k), scope)['id'] for k in ('first_country', 'second_country')}
                    for tag in parties:
                        self.tags[tag]['treaties'].append(dict(parties=parties, articles=[{'type': 'defensive_pact'}]))
            elif key == 'create_diplomatic_play':
                self.trace.append(('create', field(value, 'type')))
                if self.miss_first:
                    self.miss_first = False
                else:
                    self.open_plays.append(self.play)
                    if direct(value, 'add_target_backers'):
                        self.play['defenders'].append(self.tags['ORA'])
            elif key in ('every_diplomatic_play', 'every_scope_war', 'ordered_scope_target_ally'):
                entries = {'every_diplomatic_play': self.open_plays, 'every_scope_war': self.wars,
                           'ordered_scope_target_ally': self.play['defenders']}[key]
                eligible = [item for item in entries if self.condition(field(value, 'limit'), item, scope)]
                if key == 'ordered_scope_target_ally':
                    eligible.sort(key=lambda x: x[field(value, 'order_by')], reverse=True)
                    eligible = eligible[:1]
                for item in eligible:
                    self.effect([n for n in value if n[0] not in ('limit', 'order_by', 'position', 'check_range_bounds')], item, scope)
            elif key == 'set_war':
                self.trace.append(('escalate', scope['id']))
                scope['is_war'] = True
                self.open_plays.remove(scope)
                self.make_war()
                self.demands['war'], self.demands['play'] = self.demands['play'], []
            elif key in ('target', 'diplomatic_play') or key.startswith('c:'):
                self.effect(value, self.ref(key, scope), scope)
            elif key == 'sb_saw_reconcile_war_goals':
                # Isolate launch ordering from the full territorial schedule, exercised separately.
                self.effect(params(WAR_EFFECTS['sb_saw_add_country_goal'], HOLDER='c:GBR', TYPE='make_protectorate',
                                   TARGET='scope:sb_boer_principal', PRIMARY='yes'), scope)
            elif key in ('sb_saw_add_country_goal', 'sb_saw_add_state_demand'):
                self.effect(params(WAR_EFFECTS[key], **{k: v for k, _, v in value}), scope)
            elif key == 'add_war_goal':
                phase = 'war' if scope.get('is_war') else 'play'
                state = direct(value, 'target_state')
                self.demands[phase].append((self.ref(field(value, 'holder'), scope)['id'], field(value, 'type'),
                                            self.ref(field(value, 'target_country'), scope)['id'],
                                            self.ref(state[0], scope)['id'] if state else None))
                self.trace.append((phase, 'add'))
            elif key == 'remove_war_goal':
                phase = 'war' if scope.get('is_war') else 'play'
                holders = ([scope['initiator']] + scope['attackers'] if field(value, 'who') == 'initiator'
                           else [scope['target']] + scope['defenders'])
                for goal in self.demands[phase]:
                    if goal[1] == field(value, 'type') and goal[0] in {c['id'] for c in holders}:
                        self.demands[phase].remove(goal)
                        break
            elif key == 'while':
                for _ in range(8):
                    if not self.condition(field(value, 'limit'), scope):
                        break
                    self.effect([n for n in value if n[0] != 'limit'], scope)
                else:
                    raise AssertionError('partition repair failed to converge')
            elif key == 'remove_list_variable':
                scope[field(value, 'name')].remove(self.ref(field(value, 'target'), scope))
            elif key == 'clear_global_variable_list':
                self.global_vars.pop(value, None)
            elif key == 'change_global_variable':
                self.global_vars[field(value, 'name')] += int(field(value, 'add'))
            elif key == 'sb_saw_snapshot_bsa_continent':
                if field(value, 'CONTINENT') == 'africa':
                    self.global_vars.setdefault('sb_saw_bsa_provinces', []).append('BSA land')
            elif key == 'add_target_backers':
                scope['defenders'].append(self.tags['ORA'])
            elif key == 'add_journal_entry':
                scope.setdefault('journals', set()).add(field(value, 'type'))
            else:
                super().effect([(key, op, value)], scope, prev)

    def make_war(self):
        self.play['is_war'] = True
        self.play['war'] = dict(diplomatic_play=self.play, participants=set(self.tags))
        self.wars.append(self.play['war'])


class WarReviewTests(TestCase):
    def test_ora_compact_established_verified_or_left_to_the_player(self):
        for existing, player, accepts in product((None, 'alliance', 'defensive_pact'), (False, True), (False, True)):
            w = WarWorld()
            ora = w.tags['ORA']
            ora['is_player'] = player
            if existing:
                ora['treaties'].append(dict(parties={'TRN', 'ORA'}, articles=[dict(type=existing)]))
            w.global_vars['sb_jameson_raid_failed_global_var'] = 1
            w.treaty_accepted = accepts
            w.effect(WAR_EFFECTS['sb_saw_admit_rearmament'], w.tags['TRN'])
            self.assertIn('je_sb_republican_rearmament', w.tags['TRN']['journals'])
            self.assertEqual(int(not player and not existing), len(w.treaty_attempts))
            self.assertEqual(not player and bool(existing or accepts), 'sb_saw_promised_defender' in ora['vars'])
            if w.treaty_attempts:
                self.assertEqual('no', field(w.treaty_attempts[0], 'is_draft'))
                self.assertEqual([('{', 'bare', [('article', '=', 'defensive_pact')])],
                                 field(w.treaty_attempts[0], 'articles_to_create'))
        for attrs in ({'overlord': 'GBR'}, {'overlord': 'CAP'}, {'bloc': 'c:GBR'}, {'wars': {'TRN'}}, {'alive': False}):
            w = WarWorld()
            if 'overlord' in attrs:
                lord = w.tags[attrs['overlord']]
                attrs = dict(overlord=lord, top_overlord=lord)
            w.tags['ORA'].update(attrs)
            w.effect(WAR_EFFECTS['sb_saw_reserve_ora_defence'], w.tags['GBR'])
            self.assertEqual([], w.treaty_attempts)

    def test_expired_pact_renewed_on_either_british_launch_path(self):
        for instant in (False, True):
            w = WarWorld()
            w.tags['ORA']['vars']['sb_saw_promised_defender'] = w.tags['TRN']
            if instant:
                w.effect(WAR_EFFECTS['sb_saw_launch_instant_war'], w.tags['TRN'])
            else:
                delivery = field(WAR_HOOKS['sb_saw_deliver_british_fallback'], 'effect')
                w.tags['GBR']['is_ai'] = True
                w.global_vars['sb_rand_discovery_date'] = 1
                w.effect(delivery, w.tags['GBR'])
            self.assertEqual(1, len(w.treaty_attempts))
            self.assertIn(w.tags['ORA'], w.play['defenders'])
            self.assertEqual(instant, w.play.get('is_war', False))

    def test_a_waiting_fallback_is_dropped_when_something_changed_overnight(self):
        delivery = field(WAR_HOOKS['sb_saw_deliver_british_fallback'], 'effect')
        for change in (None, 'raid', 'war', 'player', 'dispute', 'bloc'):
            with self.subTest(change=change):
                w = WarWorld()
                britain, target = w.tags['GBR'], w.tags['TRN']
                britain['is_ai'] = change != 'player'
                w.global_vars['sb_rand_discovery_date'] = 1
                if change in ('raid', 'war'):
                    w.global_vars[{'raid': 'sb_jameson_sponsor', 'war': 'sb_saw_started'}[change]] = britain
                elif change == 'dispute':
                    target['opponents'].add('GBR')
                elif change == 'bloc':
                    target['bloc'] = 'c:GBR'
                w.effect(delivery, britain)
                self.assertEqual(int(change is None), w.trace.count(('create', 'dp_sb_south_african_war')))
                self.assertEqual(int(change is None), len(w.treaty_attempts))

    def test_initial_and_retry_play_configure_then_escalate_exactly_once(self):
        for refused in (False, True):
            w = WarWorld()
            w.tags['ORA']['is_player'] = True
            w.miss_first = refused
            other = dict(w.play, id='unrelated', target=w.tags['CAP'])
            w.open_plays.append(other)
            w.effect(WAR_EFFECTS['sb_saw_launch_instant_war'], w.tags['TRN'])
            fire(w, WAR_HOOKS['sb_saw_verify_instant_launch'], w.tags['GBR'])
            fire(w, WAR_HOOKS['sb_saw_verify_instant_launch'], w.tags['GBR'])
            self.assertEqual(1 + refused, w.trace.count(('create', 'dp_sb_south_african_war')))
            self.assertEqual(1, w.trace.count(('escalate', 'SAW')))
            self.assertLess(w.trace.index(('play', 'add')), w.trace.index(('escalate', 'SAW')))
            self.assertEqual([other], w.open_plays)
            self.assertEqual(1, len(w.demands['war']))
            self.assertNotIn('sb_saw_instant_requested', w.tags['TRN']['vars'])

    def test_already_active_war_uses_war_goal_index_and_fills_only_missing_demand(self):
        for exists in (False, True):
            w = WarWorld()
            w.tags['ORA']['is_player'] = True
            w.tags['TRN']['vars']['sb_saw_instant_requested'] = 1
            w.make_war()
            demand = ('GBR', 'make_protectorate', 'TRN', None)
            if exists:
                w.demands['war'].append(demand)
            fire(w, WAR_HOOKS['sb_saw_verify_instant_launch'], w.tags['GBR'])
            self.assertEqual([demand], w.demands['war'])
            self.assertEqual(not exists, ('war', 'add') in w.trace)
            self.assertNotIn(('play', 'query'), w.trace)
            self.assertNotIn(('escalate', 'SAW'), w.trace)
            self.assertFalse(any(k == 'create' for k, _ in w.trace))

    def test_held_now_or_never_closes_without_launch_or_approval_cost(self):
        for confrontation in ('wars', 'opponents'):
            w = WarWorld()
            boer = w.tags['TRN']
            boer['vars']['sb_rearmament_complete'] = 1
            self.assertTrue(w.condition(field(NOW, 'trigger'), boer))
            boer[confrontation].add('GBR')
            self.assertTrue(w.condition(field(NOW, 'cancellation_trigger'), boer))
            attack, wait = direct(NOW, 'option')
            self.assertFalse(w.condition(field(attack, 'trigger'), boer))
            w.effect(field(attack, 'hidden_effect'), boer)
            self.assertEqual([], w.trace)
            self.assertFalse(w.condition(field(field(wait, 'if'), 'limit'), boer))

    def test_annexation_moves_to_best_remaining_claimant_and_can_deliver_noord(self):
        for change in ('abandon', 'switch', 'goal removed', 'still live'):
            w = WarWorld()
            trn, ora, nrp, bsa = (w.tags[k] for k in ('TRN', 'ORA', 'NRP', 'BSA'))
            ora['army_power_projection'], nrp['army_power_projection'] = 30, 20
            w.play.update(defenders=[ora, nrp], attackers=[bsa])
            w.global_vars['sb_saw_play'] = w.play
            annex = params(WAR_EFFECTS['sb_saw_add_frontier_annexation'], TAG='BSA', LAND='bsa')
            for stage in range(2):
                w.effect(WAR_EFFECTS['sb_saw_select_claimant'], w.play)
                w.effect(annex, w.play)
                if stage == 0:
                    self.assertIs(ora, w.global_vars['sb_saw_bsa_recipient'])
                    if change in ('abandon', 'switch'):
                        w.play['defenders'].remove(ora)
                    if change == 'switch':
                        w.play['attackers'].append(ora)
                    if change != 'still live':
                        w.demands['play'].clear()
                    if change in ('still live', 'goal removed'):
                        nrp['army_power_projection'] = 40
            holder = ora if change == 'still live' else nrp
            self.assertIs(holder, w.global_vars['sb_saw_bsa_recipient'])
            self.assertEqual(['BSA land'], w.global_vars['sb_saw_bsa_provinces'])
            self.assertEqual([(holder['id'], 'annex_country', 'BSA', None)], w.demands['play'])
            w.scopes.update(actor=holder, target=bsa)
            fire(w, WAR_HOOKS['sb_saw_final_goal'], trn)
            bsa['alive'] = False
            w.provinces = [dict(state=dict(owner=holder))]
            fire(w, WAR_HOOKS['sb_saw_deliver_bsa_footprint'], holder)
            self.assertEqual([holder['id']], w.awards)

    def test_partition_removal_and_side_switch_rebuild_exact_state_targets(self):
        trigger = field(WAR_HOOKS['sb_saw_refresh_removed_terms'], 'trigger')
        self.assertEqual(('exists', '=', 'global_var:sb_saw_play'), trigger[0])
        w = WarWorld()
        ora, cap = w.tags['ORA'], w.tags['CAP']
        w.play.update(defenders=[ora], attackers=[cap])
        w.global_vars['sb_saw_play'] = w.play
        states = [dict(id=name, owner=cap, vars={}) for name in ('Griqualand West', 'Bechuanaland')]
        schedule = WAR_EFFECTS['sb_saw_reconcile_war_goals']
        prepare = schedule[:next(i for i, n in enumerate(schedule) if n[0] == 'target')]
        for action, claimant in [('initial', 'ORA'), ('on_wargoal_removed', 'ORA'), ('on_diplo_play_switch_sides', 'TRN')]:
            if action != 'initial':
                self.assertIn('sb_saw_refresh_removed_terms', str(WAR_HOOKS[action]))
                w.demands['play'].pop()  # another demand of the same type against CAP survives
                if claimant == 'TRN':
                    w.play['defenders'].remove(ora)
                    w.play['attackers'].append(ora)
                fire(w, WAR_HOOKS['sb_saw_refresh_removed_terms'], w.play)
                w.effect(prepare, w.play)
            for _ in range(2):
                for state in states:
                    w.effect(params(WAR_EFFECTS['sb_saw_add_state_demand'], HOLDER='c:' + claimant), state)
            self.assertCountEqual([(claimant, 'conquer_state', 'CAP', s['id']) for s in states], w.demands['play'])
            for state in states:
                self.assertEqual([w.tags[claimant]], state['sb_saw_state_claimants'])

    def test_war_frontier_reservation_follows_actual_remaining_participants(self):
        w = WarWorld()
        trn, ora, nrp, bsa = (w.tags[k] for k in ('TRN', 'ORA', 'NRP', 'BSA'))
        trn['army_power_projection'], ora['army_power_projection'], nrp['army_power_projection'] = 20, 30, 10
        w.play.update(defenders=[ora, nrp], attackers=[bsa])
        w.global_vars['sb_saw_play'] = w.play
        w.make_war()
        annex = params(WAR_EFFECTS['sb_saw_add_frontier_annexation'], TAG='BSA', LAND='bsa')
        for departed, expected in [((), ora), (('ORA', 'TRN'), nrp), (('NRP',), None)]:
            w.play['war']['participants'].difference_update(departed)  # DP backer list still includes them.
            w.demands['war'] = [g for g in w.demands['war'] if g[0] not in departed]
            w.effect(WAR_EFFECTS['sb_saw_select_claimant'], w.play)
            w.effect(annex, w.play)
            self.assertIs(expected, w.global_vars.get('sb_saw_bsa_recipient'))
            self.assertEqual([(expected['id'], 'annex_country', 'BSA', None)] if expected else [], w.demands['war'])


class DorslandWorld(FrontierB123Runtime):
    def __init__(self, player):
        super().__init__()
        self.swa, self.ljt = self.tags['SWA'], self.tags['LJT']
        self.ljt.update(is_player=player, country_rank=0, has_state_in_state_region={'STATE_HEREROLAND'})
        self.swa.update(aggressive_diplomatic_plays_permitted=True)
        self.ljt['vars']['sb_ljt_dorsland_origin_var'] = 1
        self.parcel = dict(state_region='s:STATE_HEREROLAND', owner=self.ljt)
        self.ljt['states'] = [self.parcel]
        self.herero_swa = dict(neighbours=[self.parcel])
        self.provinces['x7AC3ED'] = {'state': {'owner': self.swa}}
        self.annexations, self.challenges = [], []
        self.challenge_created = True

    def ref(self, key, scope, prev=None):
        if key == 's:STATE_HEREROLAND.region_state:LJT':
            return self.parcel
        if key in ('relations_threshold:cordial', 'rank_value:insignificant_power'):
            return 1
        if key in ('"relations(c:LJT)"', '"relations(c:SWA)"'):
            return scope.get(key, 0)
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key in ('aggressive_diplomatic_plays_permitted', 'is_treaty_port'):
                ok = scope.get(key, False) == (value == 'yes')
            elif key in ('has_truce_with', 'is_diplomatic_play_ally_of', 'is_in_same_power_bloc', 'has_claim_by', 'binds', 'has_type'):
                ok = value in scope.get(key, set())
            elif key in ('any_scope_treaty', 'any_scope_article'):
                ok = any(self.condition(value, obj, scope) for obj in scope.get(key, ()))
            elif key == 'is_subject_of':
                ok = scope.get('overlord') is self.ref(value, scope)
            elif key in ('initiator_is', 'target_is'):
                ok = scope[key[:-3]] is self.ref(value, scope)
            elif key == 'is_diplomatic_play_type':
                ok = scope['type'] == value
            else:
                ok = super().condition([(key, op, value)], scope, prev)
            if not ok:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key == 'annex':
                self.annexations.append(self.ref(value, scope)['id'])
                self.ref(value, scope)['alive'] = False
            elif key == 'create_diplomatic_play':
                if self.challenge_created:
                    play = dict(initiator=scope, target=self.ref(field(value, 'target_country'), scope),
                                type=field(value, 'type'))
                    self.challenges.append((play['type'], direct(value, 'target_state')))
                    fire(self, block(FRONTIER_ON, 'sb_on_dorsland_challenge'), play)
            elif key == 'target':
                self.effect(value, self.ref(key, scope), scope)
            elif key == 'sb_frontier_absorb_dorsland_republic':
                self.effect(block(FRONTIER_EFFECTS, key), scope)
            else:
                super().effect([(key, op, value)], scope, prev)

    def month(self):
        monthly = field(block(FRONTIER_ON, 'sb_on_frontier_republics_monthly'), 'effect')
        self.effect(field(monthly, 'c:SWA'), self.swa)


class DorslandReviewTests(TestCase):
    def test_cordial_relations_block_the_challenge_at_each_tier(self):
        for direct_score, overlord_score, top_score in product((0, 1), repeat=3):
            w = DorslandWorld(True)
            patron, senior = w.tags['ORA'], w.tags['TRN']
            w.ljt.update(overlord=patron, top_overlord=senior)
            patron.update(overlord=senior, top_overlord=senior)
            w.swa.update(overlord=senior, top_overlord=senior)
            w.swa['"relations(c:LJT)"'] = direct_score
            patron['"relations(c:SWA)"'] = overlord_score
            senior['"relations(c:SWA)"'] = top_score
            w.month()
            self.assertEqual(not any((direct_score, overlord_score, top_score)), bool(w.challenges))

    def test_absorption_requires_windhoek_adjacency_an_enclave_and_peace_for_both(self):
        for player, blocker in product((False, True), ('outpost', 'disconnected', 'outside', 'overlord',
                                                        'SWA war', 'LJT war', 'SWA play', 'LJT play', 'restored')):
            with self.subTest(player=player, blocker=blocker):
                w = DorslandWorld(player)
                if blocker == 'outpost':
                    w.provinces['x7AC3ED']['state']['owner'] = w.ljt
                elif blocker == 'disconnected':
                    w.herero_swa['neighbours'].clear()
                elif blocker == 'outside':
                    w.ljt['states'].append(dict(state_region='s:STATE_NAMAQUALAND'))
                elif blocker == 'overlord':
                    w.ljt['overlord'] = w.tags['ORA']
                elif blocker == 'restored':
                    w.ljt['vars']['sb_ljt_saw_restored_var'] = 1
                else:
                    tag, status = blocker.split()
                    w.tags[tag]['is_at_war' if status == 'war' else 'is_active_in_diplomatic_play'] = True
                w.month()
                self.assertEqual(([], []), (w.annexations, w.challenges))
        w = DorslandWorld(False)
        w.month()
        self.assertEqual(['LJT'], w.annexations)
        self.assertIn('sb_ljt_absorbed_by_swa', w.global_vars)
        self.assertEqual([], w.challenges)

    def test_human_can_contest_once_after_a_native_play_actually_starts(self):
        hereroland = ['s:STATE_HEREROLAND.region_state:LJT']
        for rank, claim, expected, states in ((0, True, 'dp_annex_war', []), (2, False, 'dp_conquer_state', hereroland),
                                              (2, True, 'dp_return_state', hereroland)):
            w = DorslandWorld(True)
            w.ljt['country_rank'] = rank
            w.parcel['has_claim_by'] = {'c:SWA'} if claim else set()
            w.challenge_created = False
            w.month()
            fire(w, block(FRONTIER_ON, 'sb_on_dorsland_challenge'), dict(initiator=w.tags['TRN'], target=w.ljt, type=expected))
            self.assertNotIn('sb_ljt_swa_challenged_var', w.ljt['vars'])
            w.challenge_created = True
            w.month()
            w.month()
            self.assertEqual([(expected, states)], w.challenges)
            self.assertIn('sb_ljt_swa_challenged_var', w.ljt['vars'])
            self.assertEqual([], w.annexations)
        for claim in (set(), {'c:SWA'}):
            w = DorslandWorld(True)
            w.ljt['country_rank'] = 2
            w.parcel.update(has_claim_by=claim, is_treaty_port=True)
            w.month()
            self.assertEqual([], w.challenges)
        for block_play in ({'aggressive_diplomatic_plays_permitted': False}, {'has_truce_with': {'c:LJT'}},
                           {'is_diplomatic_play_ally_of': {'c:LJT'}}, {'"relations(c:LJT)"': 1},
                           {'any_scope_treaty': [dict(binds={'c:LJT'}, any_scope_article=[dict(has_type={'alliance'})])]}):
            w = DorslandWorld(True)
            w.swa.update(block_play)
            w.month()
            self.assertEqual(([], []), (w.annexations, w.challenges))
            self.assertNotIn('sb_ljt_swa_challenged_var', w.ljt['vars'])
