"""Exercise the convention and legacy federation review cases from the shipped script."""
import unittest

from tests.test_v022b_union_and_federation import (
    CHARTER_EFFECTS, RatificationRuntime, block, definitions, direct, field, with_parameters,
)


UNION = definitions('common/scripted_effects/sb_acts_of_union_effects.txt')
EASTERN = definitions('common/scripted_effects/sb_eastern_sphere_effects.txt')
MONTHLY = definitions('common/on_actions/sb_acts_of_union_on_actions.txt')['sb_au_monthly_pulse']
MIGRATE = definitions('common/on_actions/sb_cap_subject_cleanup_on_actions.txt')['sb_on_migrate_confederation_roster']
COMPANY_MONTHLY = definitions('common/on_actions/sb_rhodesian_venture_on_action_handlers.txt')['sb_on_rhodesian_venture_monthly_pulse_country']
BUTTON = definitions('common/scripted_buttons/sb_acts_of_union_buttons.txt')['sb_au_reconstruction_grant']
EVENTS = 'events/sb_acts_of_union_events.txt'


class ConventionRuntime(RatificationRuntime):
    """Run roster, seat and pact effects with native annexations, retags and optional pact failure."""
    def __init__(self, british_player=False):
        super().__init__()
        self.temporary_lists = {}
        self.reject_pact = False
        self.reject_detach = False
        self.delayed_annex = set()
        self.gbr = self.country_for('GBR', alive=True, is_ai=not british_player,
                                    gold_reserves=100000, country_rank='rank_value:great_power')
        self.global_vars.update(sb_imperial_confederation_scheme_failed_var=1, sb_cape_politics_outcome='flag:balanced')
        self.scopes['root'] = {'id': 'foreign', 'vars': {}}

    def subject(self, tag, human=False, colony=False):
        actor = self.country_for(tag, alive=True, is_ai=not human, overlord=self.gbr, liberty_desire=25,
                                 is_subject_type='subject_type_colony' if colony else 'subject_type_puppet',
                                 is_country_type='colonial' if colony else 'recognized', gold_reserves=0,
                                 gdp=100, country_rank='rank_value:minor_power',
                                 country_has_primary_culture={'cu:anglo_african' if colony else 'cu:boer'})
        if tag == 'NAL' and colony:
            actor['vars']['sb_natalia_british_colony_resolved_var'] = 1
        return actor

    def ref(self, key, scope, prev=None):
        if key == 'root':
            return self.scopes['root']
        if key == 'top_overlord':
            actor = scope.get('overlord')
            while actor and actor.get('overlord'):
                actor = actor['overlord']
            return actor
        if key.startswith('sr:'):
            return key
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        matched = False
        for key, op, val in nodes:
            if key == 'save_temporary_scope_as':
                self.scopes[val] = scope
                passed = True
            elif key == 'is_in_list':
                passed = any(item is scope for item in self.temporary_lists.get(val, []))
            elif key == 'has_inactive_journal_entry':
                passed = val in scope.get('inactive_journal_entries', set())
            elif key == 'any_direct_subject':
                passed = any(actor.get('overlord') is scope and self.condition(val, actor, scope)
                             for actor in self.refs.values())
            elif key in ('any_scope_state', 'any_country') and direct(val, 'count'):
                items = (scope['states'] if key == 'any_scope_state' else
                         [actor for name, actor in self.refs.items() if name.startswith('c:')])
                checks = [n for n in val if n[0] != 'count']
                passed = sum(self.condition(checks, item, scope) for item in items) >= int(field(val, 'count'))
            elif key in ('trigger_if', 'trigger_else_if', 'trigger_else'):
                if key == 'trigger_if':
                    matched = False
                applies = not matched and self.condition(next(iter(direct(val, 'limit')), []), scope, prev)
                passed = not applies or self.condition([n for n in val if n[0] != 'limit'], scope, prev)
                matched |= applies
            elif key == 'is_subject_of':
                passed = self.ref('top_overlord', scope) is self.ref(val, scope)
            elif key == 'can_have_as_subject':
                passed = not (self.reject_pact and self.ref(field(val, 'who'), scope, prev) is self.refs.get('c:BSA'))
            elif key == 'has_company':
                passed = val.replace('company_type:', 'company:') in scope
            elif key in ('is_revolutionary', 'is_secessionist'):
                passed = scope.get(key, False) == (val == 'yes')
            elif key == 'country_tier':
                passed = scope['country_tier'] == val
            elif key in ('var:sb_au_delegation', 'country_rank') and not isinstance(val, list):
                passed = self.ref(key, scope, prev) == self.ref(val, scope, prev)
            else:
                passed = super().condition([(key, op, val)], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, val in self.branches(nodes, scope, prev):
            if key in ('sb_au_monthly_incident', 'sb_au_update_involvement', 'sb_saf_record_imperial_founder',
                       'sb_saf_inherit_member_story', 'sb_apply_responsible_colony_governance_from_overlord',
                       'sb_normalize_afrikaner_primary', 'sb_au_apply_convention_settlements',
                       'sb_bechuanaland_handle_post_open_lifecycle',
                       'sb_rhodesian_venture_install_bsac_executive', 'sb_ensure_leander_starr_jameson'):
                continue  # Other suites cover these presentation, inheritance and incident effects.
            if key in UNION or key in EASTERN or key in CHARTER_EFFECTS:
                body = UNION.get(key, EASTERN.get(key, CHARTER_EFFECTS.get(key)))
                self.effect(with_parameters(body, val) if isinstance(val, list) else body, scope, prev)
            elif key in ('every_country', 'every_direct_subject', 'every_scope_state') or (
                    key == 'every_in_list' and direct(val, 'list')):
                entries = (self.temporary_lists.get(field(val, 'list'), []) if key == 'every_in_list' else
                           scope['states'] if key == 'every_scope_state' else
                           [actor for name, actor in self.refs.items() if name.startswith('c:')
                            and (key == 'every_country' or actor.get('overlord') is scope)])
                gate = next(iter(direct(val, 'limit')), [])
                for item in list(entries):
                    if self.condition(gate, item, scope):
                        self.effect([n for n in val if n[0] not in ('list', 'limit')], item, scope)
            elif key == 'while':
                for _ in range(16):
                    if not self.condition(field(val, 'limit'), scope, prev):
                        break
                    self.effect([n for n in val if n[0] != 'limit'], scope, prev)
                else:
                    raise AssertionError('Founder selection failed to terminate')
            elif key == 'add_to_temporary_list':
                self.temporary_lists.setdefault(val, []).append(scope)
            elif key == 'add_journal_entry':
                name = field(val, 'type')
                assert name not in scope.get('inactive_journal_entries', set())
                assert name not in scope.get('journal_entries', set())
                scope.setdefault('journal_entries', set()).add(name)
            elif key == 'remove_list_variable':
                name, target = field(val, 'name'), self.ref(field(val, 'target'), scope, prev)
                scope[name] = [item for item in scope.get(name, []) if item is not target]
            elif key == 'change_variable' and direct(val, 'subtract'):
                scope['vars'][field(val, 'name')] -= self.ref(field(val, 'subtract'), scope)
            elif key == 'add_treasury' and isinstance(val, list):
                scope['gold_reserves'] += self.calc(val, scope, prev)
            elif key == 'save_temporary_scope_as':
                self.scopes[val] = scope
            elif key in ('country_definition', 'overlord'):
                self.effect(val, self.ref(key, scope), scope)
            elif key == 'play_as':
                dest = self.ref(val, scope)
                assert not scope['is_ai'] and dest['is_ai']
                scope['is_ai'], dest['is_ai'] = True, False
            elif key == 'change_tag':
                self.refs.pop('c:' + scope['id'])
                self.refs['c:' + val] = scope
                scope['id'] = val
            elif key == 'annex_with_incorporation':
                member = self.ref(val, scope)
                assert member['is_ai']
                if member['id'] in self.delayed_annex:
                    continue
                member['alive'] = False
                self.refs.pop('c:' + member['id'])
            elif key == 'transfer_subject':
                self.ref(val, scope)['overlord'] = scope
            elif key == 'sb_apply_responsible_colony_subject_type_from_overlord':
                scope['is_subject_type'] = 'subject_type_sb_responsible_colony'
            elif key == 'change_subject_type' and self.reject_pact and val == 'subject_type_colony':
                continue
            elif key == 'add_primary_culture':
                scope['country_has_primary_culture'].add(val)
            elif key == 'create_diplomatic_pact' and self.reject_pact and field(val, 'type') == 'colony':
                continue
            elif key == 'remove_owned_country' and self.reject_detach:
                continue
            elif key.startswith('company:'):
                self.effect(val, scope[key], scope)
            elif key == 'set_company_state_region':
                scope['state_region'] = val
            elif key == 'add_owned_country':
                target = self.ref(val, scope)
                target['owning_company'] = scope
                scope['owned'].add(target['id'])
            else:
                super().effect([(key, op, val)], scope, prev)

    def run(self, name, actor=None, **params):
        self.effect([(name, '=', [(k, '=', v) for k, v in params.items()] if params else 'yes')], actor or self.gbr)

    def pulse(self, action=MONTHLY):
        self.temporary_lists.clear()
        if self.condition(field(action, 'trigger'), self.scopes['root']):
            self.effect(field(action, 'effect'), self.scopes['root'])

    def answer(self, number, actor, accept=True):
        event = block(EVENTS, f'sb_acts_of_union.{number:03d}')
        option = direct(event, 'option')[0 if accept else 1]
        self.effect([n for n in option if n[0] in ('sb_au_answer_invitation', 'c:GBR')], actor)

    def ratification(self):
        self.gbr['vars'].update(sb_au_phase='flag:ratification', sb_au_territories='flag:exclude',
                                sb_au_franchise='flag:non_racial', sb_au_reconciliation='flag:standard',
                                sb_au_bsa_answer='flag:absent', sb_au_cost=10000)


class ConventionReview(unittest.TestCase):
    def test_ordinary_federal_and_union_founders_need_a_local_settler_primary(self):
        for tag in ('CAP', 'NAL'):
            for culture in ('anglo_african', 'boer', 'cape_dutch', 'afrikaner', 'british', 'french'):
                with self.subTest(tag=tag, culture=culture):
                    rt = ConventionRuntime()
                    actor = rt.subject(tag, colony=True)
                    actor['country_has_primary_culture'] = {'cu:' + culture}
                    region = rt.refs['s:STATE_NATAL'] = {'is_homeland': {'cu:anglo_african'}}
                    actor['capital'] = {'state_region': region}
                    actor['states'] = [actor['capital']]
                    expected = culture not in ('british', 'french')
                    self.assertEqual(expected, rt.condition(rt.triggers['sb_is_imperial_confederation_saf_candidate'], actor))
                    rt.gbr['sb_au_signatories'] = [actor]
                    rt.run('sb_au_select_founder')
                    self.assertEqual(expected, rt.scopes.get('sb_saf_founder') is actor)
                    del actor['overlord']
                    actor['country_tier'] = 'grand_principality'
                    self.assertEqual(expected, rt.condition(rt.triggers['sb_saf_is_ordinary_founder'], actor))

    def test_permanent_loss_prunes_only_original_members_and_expires_invitations(self):
        for loss in ('vanished', 'dead', 'retag', 'foreign'):
            rt = ConventionRuntime()
            cape = rt.subject('CAP', colony=True)
            trn, ora = rt.subject('TRN', human=True), rt.subject('ORA')
            rt.run('sb_au_open_convention')
            rt.ratification()
            rt.gbr['vars']['sb_au_incident_pending'] = 1
            if loss == 'vanished':
                rt.gbr['sb_au_signatories'].remove(trn)
                del rt.refs['c:TRN']
            elif loss == 'dead':
                trn['alive'] = False
            elif loss == 'retag':
                rt.effect([('change_tag', '=', 'NEW')], trn)
                rt.subject('TRN')
            else:
                trn['overlord'] = rt.country_for('FRA')
            rt.pulse()
            self.assertEqual([cape['id'], ora['id']], [a['id'] for a in rt.gbr['sb_au_signatories']])
            self.assertEqual(2, rt.gbr['vars']['sb_au_roster_count'])
            rt.answer(3, trn)
            self.assertNotEqual('flag:accepted', trn['vars'].get('sb_au_consent'))
            del rt.gbr['vars']['sb_au_incident_pending']
            rt.pulse()
            self.assertIn('sb_au_ratified', rt.gbr['vars'])

    def test_lost_core_closes_preparation_and_convention_releasing_ordinary_formation(self):
        for phase in ('preparation', 'franchise', 'ratification'):
            for loss in ('CAP', 'TRN'):
                rt = ConventionRuntime()
                cape, trn = rt.subject('CAP', colony=True), rt.subject('TRN', human=True)
                if phase != 'preparation':
                    rt.run('sb_au_open_convention')
                rt.gbr['vars'].update(sb_au_phase='flag:' + phase, sb_au_issue_pending='flag:' + phase,
                                      sb_au_bsa_answer='flag:offered', sb_au_offer_recipient=cape,
                                      sb_au_incident_pending=1)
                rt.refs['c:' + loss]['alive'] = False
                lock = next(g for g in direct(rt.triggers['sb_can_form_b_saf'], 'NOT') if direct(g, 'c:GBR'))
                self.assertFalse(rt.condition(lock, trn))
                rt.pulse()
                self.assertEqual({'sb_au_closed'}, {k for k in rt.gbr['vars'] if k.startswith('sb_au_')})
                self.assertFalse(rt.gbr['sb_au_signatories'])
                rt.answer(3, trn)
                self.assertNotIn('sb_au_consent', trn['vars'])

    def test_previously_closed_convention_clears_held_invitation_and_incident(self):
        rt = ConventionRuntime()
        rt.subject('CAP', colony=True)
        trn = rt.subject('TRN', human=True)
        rt.run('sb_au_open_convention')
        rt.gbr['vars'].pop('sb_au_phase')
        rt.gbr['vars'].update(sb_au_closed=1, sb_au_incident_pending=1)
        rt.pulse()
        rt.answer(3, trn)
        for choice in direct(block(EVENTS, 'sb_acts_of_union.020'), 'option'):
            rt.effect(field(choice, 'hidden_effect'), rt.gbr)
        self.assertEqual({'sb_au_closed'}, {k for k in rt.gbr['vars'] if k.startswith('sb_au_')})
        self.assertNotIn('sb_au_consent', trn['vars'])
        self.assertFalse(rt.condition(field(MONTHLY, 'trigger'), rt.scopes['root']))

    def test_surviving_albany_can_represent_the_colonies_during_preparation(self):
        rt = ConventionRuntime()
        cape, albany = rt.subject('CAP', colony=True), rt.subject('ABY', colony=True)
        rt.subject('TRN')
        rt.gbr['vars']['sb_au_phase'] = 'flag:preparation'
        del rt.refs['c:CAP']
        cape['alive'] = False
        rt.pulse()
        self.assertIn(albany, rt.gbr['sb_au_signatories'])
        rt.ratification()
        rt.pulse()
        self.assertIn('sb_au_ratified', rt.gbr['vars'])

    def test_implementation_prunes_lost_republic_and_keeps_temporary_absorption_receipt(self):
        rt = ConventionRuntime()
        rt.subject('CAP', colony=True)
        trn, ora = rt.subject('TRN'), rt.subject('ORA')
        rt.run('sb_au_open_convention')
        rt.ratification()
        rt.delayed_annex = {'TRN', 'ORA'}
        rt.pulse()
        self.assertEqual({'cd:TRN', 'cd:ORA'}, set(rt.gbr['sb_au_to_absorb']))
        rt.gbr['vars']['sb_bg_peace_pending'] = 1
        rt.pulse()
        self.assertEqual('flag:implementing', rt.gbr['vars']['sb_au_phase'])
        del rt.gbr['vars']['sb_bg_peace_pending']
        rt.effect([('change_tag', '=', 'NEW')], trn)
        replacement = rt.subject('TRN')
        ora['liberty_desire'] = 26
        rt.delayed_annex.clear()
        rt.pulse()
        self.assertEqual(['cd:ORA'], rt.gbr['sb_au_to_absorb'])
        self.assertTrue(rt.condition(field(BUTTON, 'visible'), rt.gbr))
        rt.run('sb_au_pay_grant', TARGET='c:ORA')
        rt.pulse()
        self.assertTrue(replacement['alive'] and trn['alive'])
        self.assertIn('sb_au_ratified', rt.gbr['vars'])

    def test_lost_implementing_founder_releases_ordinary_formation_even_with_a_surviving_core(self):
        for loss in ('annexed', 'dead', 'retagged', 'replacement', 'foreign', 'missing reference'):
            for entry in ('monthly', 'finish'):
                with self.subTest(loss=loss, entry=entry):
                    rt = ConventionRuntime()
                    cape = rt.subject('CAP', colony=True)
                    cape['gdp'] = 200
                    rt.subject('ABY', colony=True)
                    boer = rt.subject('TRN')
                    rt.delayed_annex = {'ABY', 'TRN'}
                    rt.run('sb_au_open_convention')
                    rt.ratification()
                    rt.pulse()
                    self.assertIs(cape, rt.gbr['vars']['sb_au_union'])
                    self.assertEqual('flag:implementing', rt.gbr['vars']['sb_au_phase'])
                    lock = next(g for g in direct(rt.triggers['sb_can_form_b_saf'], 'NOT') if direct(g, 'c:GBR'))
                    self.assertTrue(rt.condition(lock, boer))
                    if loss == 'annexed':
                        cape['alive'] = False
                        del rt.refs['c:SAF']
                    elif loss == 'dead':
                        cape['alive'] = False
                    elif loss in ('retagged', 'replacement'):
                        rt.effect([('change_tag', '=', 'NEW')], cape)
                        if loss == 'replacement':
                            rt.subject('SAF', colony=True)['vars']['sb_union_south_africa_var'] = 1
                    elif loss == 'foreign':
                        cape['overlord'] = rt.country_for('FRA')
                    else:
                        del rt.gbr['vars']['sb_au_union']
                    self.assertFalse(rt.condition(lock, boer))
                    if entry == 'monthly':
                        rt.pulse()
                    else:
                        rt.run('sb_au_finish_ratification')
                    self.assertEqual({'sb_au_closed'}, {k for k in rt.gbr['vars'] if k.startswith('sb_au_')})
                    self.assertFalse(rt.gbr['sb_au_to_absorb'])
                    self.assertTrue(boer['alive'])
                    self.assertEqual(90000, rt.gbr['gold_reserves'])
                    if loss == 'replacement':
                        self.assertIn('sb_union_south_africa_var', rt.refs['c:SAF']['vars'])

    def test_war_play_and_liberty_desire_keep_seat_and_grant_uses_frozen_roster(self):
        rt = ConventionRuntime()
        rt.subject('CAP', colony=True)
        boer = rt.subject('TRN')
        rt.run('sb_au_open_convention')
        rt.ratification()
        outsider = rt.subject('ORA')
        outsider['liberty_desire'] = 80
        for waiting in ('is_at_war', 'is_active_in_diplomatic_play'):
            boer[waiting] = True
            rt.pulse()
            self.assertIn(boer, rt.gbr['sb_au_signatories'])
            self.assertEqual('flag:ratification', rt.gbr['vars']['sb_au_phase'])
            boer[waiting] = False
        boer['liberty_desire'] = 26
        for phase in ('territories', 'franchise', 'reconciliation', 'accession', 'ratification'):
            rt.gbr['vars']['sb_au_phase'] = 'flag:' + phase
            self.assertTrue(rt.condition(field(BUTTON, 'visible'), rt.gbr))
            self.assertTrue(rt.condition(field(BUTTON, 'possible'), rt.gbr))
        rt.gbr['vars']['sb_au_phase'] = 'flag:ratification'
        rt.pulse()
        self.assertFalse(rt.condition(rt.triggers['sb_au_ready_to_ratify'], rt.gbr))
        rt.run('sb_au_pay_grant', TARGET='c:ORA')
        self.assertEqual(0, outsider['gold_reserves'])
        rt.run('sb_au_pay_grant', TARGET='c:TRN')
        self.assertEqual((16, 20000), (boer['liberty_desire'], boer['gold_reserves']))
        boer['liberty_desire'] = 26
        self.assertFalse(rt.condition(field(BUTTON, 'visible'), rt.gbr))
        rt.run('sb_au_pay_grant', TARGET='c:TRN')
        self.assertEqual(80000, rt.gbr['gold_reserves'])
        del boer['vars']['sb_au_grant_cooldown']  # after 180 days
        rt.run('sb_au_pay_grant', TARGET='c:TRN')
        rt.pulse()
        self.assertIn('sb_au_ratified', rt.gbr['vars'])

    def test_occupied_seats_and_stale_acceptances_leave_excess_humans_separate(self):
        for british_player, humans in [(True, ('CAP', 'TRN')), (False, ('CAP', 'TRN', 'ORA'))]:
            rt = ConventionRuntime(british_player)
            actors = [rt.subject(tag, human=True, colony=(tag == 'CAP')) for tag in humans]
            rt.subject('LYD')  # a consenting Boer core if Britain's only free seat goes to the Cape
            rt.run('sb_au_open_convention')
            accepts = field(direct(block(EVENTS, 'sb_acts_of_union.003'), 'option')[0], 'trigger')
            for i, actor in enumerate(actors):
                self.assertEqual(i < (1 if british_player else 2), rt.condition(accepts, actor))
                rt.answer(3, actor)  # previously open option, including a now-full house
            excess = actors[-1]
            self.assertFalse(excess['is_ai'])
            self.assertEqual('flag:refused', excess['vars']['sb_au_consent'])
            rt.ratification()
            rt.pulse()
            self.assertIn('sb_au_ratified', rt.gbr['vars'])
            self.assertFalse(rt.refs['c:SAF']['is_ai'])
            self.assertFalse(rt.gbr['is_ai'])
            self.assertTrue(excess['alive'])
            self.assertIs(excess['overlord'], rt.gbr)
            self.assertEqual(90000, rt.gbr['gold_reserves'])

    def test_departed_accepted_player_frees_the_last_seat_before_pruning(self):
        accept = field(direct(block(EVENTS, 'sb_acts_of_union.003'), 'option')[0], 'trigger')
        for british_player in (True, False):
            for loss in ('died', 'left Britain', 'retagged'):
                with self.subTest(british_player=british_player, loss=loss):
                    rt = ConventionRuntime(british_player)
                    rt.subject('CAP', colony=True)
                    rt.subject('TRN')
                    departed = rt.subject('ORA', human=True)
                    waiting = rt.subject('LYD', human=True)
                    if not british_player:
                        other = rt.subject('NAL', human=True, colony=True)
                    rt.run('sb_au_open_convention')
                    rt.answer(3, departed)
                    if not british_player:
                        rt.answer(3, other)
                    departed['is_at_war'] = True
                    self.assertFalse(rt.condition(accept, waiting))
                    if loss == 'died':
                        departed['alive'] = False
                    elif loss == 'left Britain':
                        departed['overlord'] = rt.country_for('FRA')
                    else:
                        rt.effect([('change_tag', '=', 'NEW')], departed)
                    self.assertIn(departed, rt.gbr['sb_au_signatories'])
                    self.assertEqual('flag:accepted', departed['vars']['sb_au_consent'])
                    self.assertTrue(rt.condition(accept, waiting))
                    rt.answer(3, waiting)
                    self.assertEqual('flag:accepted', waiting['vars']['sb_au_consent'])

    def test_single_player_founders_and_legacy_overbooked_assents(self):
        for player in ('GBR', 'CAP', 'TRN', 'ORA', 'NAL'):
            rt = ConventionRuntime(british_player=player == 'GBR')
            delegates = [rt.subject(tag, human=tag == player, colony=tag in ('CAP', 'NAL'))
                         for tag in ('CAP', 'TRN', 'ORA', 'NAL')]
            rt.run('sb_au_open_convention')
            for actor in delegates:
                if not actor['is_ai']:
                    rt.answer(3, actor)
            rt.ratification()
            rt.pulse()
            self.assertIn('sb_au_ratified', rt.gbr['vars'], player)
            self.assertEqual(player == 'GBR', rt.refs['c:SAF']['is_ai'])
        for british_player in (True, False):
            rt = ConventionRuntime(british_player)
            actors = [rt.subject(tag, human=True, colony=tag == 'CAP') for tag in ('CAP', 'TRN', 'ORA')]
            rt.subject('LYD')
            rt.run('sb_au_open_convention')
            for actor in actors:
                actor['vars']['sb_au_consent'] = 'flag:accepted'  # pre-upgrade
            rt.ratification()
            rt.pulse()
            self.assertIn('sb_au_ratified', rt.gbr['vars'])
            self.assertEqual(2 if british_player else 1, sum(a['alive'] and a['id'] != 'SAF' for a in actors))

    def test_last_human_seat_preserves_missing_core_in_either_consent_order(self):
        for british_player in (True, False):
            for legacy in (False, True):
                rt = ConventionRuntime(british_player)
                cape = rt.subject('CAP', human=True, colony=True)
                trn, ora = rt.subject('TRN', human=True), rt.subject('ORA', human=True)
                trn['gdp'], ora['gdp'] = 400, 300
                if british_player:
                    rt.subject('LYD')
                rt.run('sb_au_open_convention')
                for actor in (trn, ora, cape):
                    if legacy:
                        actor['vars']['sb_au_consent'] = 'flag:accepted'
                    else:
                        rt.answer(3, actor)
                rt.ratification()
                rt.pulse()
                self.assertIn('sb_au_ratified', rt.gbr['vars'], (british_player, legacy))
                self.assertFalse(rt.gbr['is_ai'])
                self.assertFalse(rt.refs['c:SAF']['is_ai'])
                self.assertEqual(2 if british_player else 1,
                                 sum(a['alive'] and a['id'] != 'SAF' for a in (cape, trn, ora)))
                self.assertTrue(cape is rt.refs['c:SAF'] or not cape['alive'])

    def accession(self):
        rt = ConventionRuntime()
        rt.subject('CAP', colony=True)
        rt.subject('TRN')
        rt.run('sb_au_open_convention')
        rt.ratification()
        bsa = rt.subject('BSA')
        bsa.update(is_subject_type='subject_type_chartered_company', is_country_type='company')
        region = rt.refs['s:STATE_ZAMBEZI'] = {'id': 'Zambezi'}
        bsa['states'].append({'state_region': region, 'vars': {}})
        bsa['owning_company'] = dict(owner=rt.gbr, owned={'BSA'}, is_company_type='company_type:company_sb_british_south_africa_company')
        rt.gbr['company:company_sb_british_south_africa_company'] = bsa['owning_company']
        rt.gbr['modifiers'] = {'sb_british_south_africa_company_charter_slot': 1}
        rt.gbr['vars']['sb_bsac_starting_asset_created_var'] = 1
        rt.gbr['vars'].update(sb_au_bsa_answer='flag:offered', sb_au_offer_recipient=bsa)
        return rt, bsa

    def test_accession_commits_only_after_pact_and_charter_both_confirmed(self):
        rt, bsa = self.accession()
        rt.reject_detach = True
        rt.answer(14, bsa)
        self.assertEqual('flag:transition', rt.gbr['vars']['sb_au_bsa_answer'])
        self.assertNotIn('sb_au_bsa_acceded', bsa['vars'])
        rt.reject_detach, rt.reject_pact = False, True
        rt.pulse()
        self.assertEqual({'BSA'}, bsa['owning_company']['owned'])
        self.assertIs(rt.gbr, bsa['overlord'])
        self.assertEqual('subject_type_chartered_company', bsa['is_subject_type'])
        self.assertIn('sb_british_south_africa_company_charter_slot', rt.gbr['modifiers'])
        self.assertNotIn(bsa, rt.gbr['sb_au_signatories'])
        rt.answer(14, bsa, accept=False)
        self.assertEqual('flag:transition', rt.gbr['vars']['sb_au_bsa_answer'])
        rt.reject_pact = False
        rt.pulse()
        self.assertIn('sb_au_bsa_acceded', bsa['vars'])
        self.assertEqual('flag:accepted', rt.gbr['vars']['sb_au_bsa_answer'])
        self.assertIn('sb_au_ratified', rt.gbr['vars'])
        self.assertNotIn('sb_au_offer_recipient', rt.gbr['vars'])
        self.assertIn('sb_au_rhodesian_charter_settled', rt.gbr['vars'])
        self.assertNotIn('sb_british_south_africa_company_charter_slot', rt.gbr['modifiers'])

    def test_level_one_puppet_and_crown_land_must_convert_before_enrolment(self):
        for pact in ('subject_type_puppet', 'subject_type_crown_land'):
            for already_enrolled in (False, True):
                with self.subTest(pact=pact, already_enrolled=already_enrolled):
                    rt, bsa = self.accession()
                    bsa.pop('owning_company')['owned'].clear()
                    bsa.update(is_subject_type=pact, is_country_type='colonial')
                    rt.gbr['vars']['sb_au_incident_pending'] = 1
                    self.assertFalse(rt.condition(rt.triggers['sb_au_bsa_colony_installed'], bsa))
                    rt.reject_pact = True
                    if already_enrolled:
                        rt.run('sb_au_enrol_signatory', bsa)
                        bsa['vars']['sb_au_bsa_acceded'] = 1
                        rt.gbr['vars']['sb_au_bsa_answer'] = 'flag:accepted'
                        del rt.gbr['vars']['sb_au_offer_recipient']
                        rt.pulse()
                    else:
                        rt.answer(14, bsa)
                    self.assertEqual('flag:transition', rt.gbr['vars']['sb_au_bsa_answer'])
                    self.assertNotIn(bsa, rt.gbr['sb_au_signatories'])
                    rt.reject_pact = False
                    rt.pulse()
                    self.assertEqual('subject_type_colony', bsa['is_subject_type'])
                    self.assertEqual('flag:accepted', rt.gbr['vars']['sb_au_bsa_answer'])
                    self.assertEqual([bsa], [s for s in rt.gbr['sb_au_signatories'] if s is bsa])

    def test_human_rhodesia_with_no_free_seat_keeps_its_charter(self):
        rt, bsa = self.accession()
        rt.gbr['is_ai'] = bsa['is_ai'] = rt.refs['c:CAP']['is_ai'] = False
        self.assertFalse(rt.condition(field(direct(block(EVENTS, 'sb_acts_of_union.014'), 'option')[0], 'trigger'), bsa))
        rt.answer(14, bsa)
        self.assertIn('sb_au_ratified', rt.gbr['vars'])
        self.assertEqual('flag:refused', rt.gbr['vars']['sb_au_bsa_answer'])
        self.assertEqual({'BSA'}, bsa['owning_company']['owned'])
        self.assertTrue(bsa['alive'])

    def test_lost_core_invalidates_held_accession_and_grant_before_the_monthly_pulse(self):
        rt, bsa = self.accession()
        rt.refs['c:CAP']['alive'] = False
        rt.refs['c:TRN']['liberty_desire'] = 26
        self.assertTrue(rt.condition(field(block(EVENTS, 'sb_acts_of_union.014'), 'cancellation_trigger'), bsa))
        rt.answer(14, bsa)
        rt.run('sb_au_pay_grant', TARGET='c:TRN')
        self.assertEqual(100000, rt.gbr['gold_reserves'])
        self.assertEqual({'BSA'}, bsa['owning_company']['owned'])
        rt.pulse()
        self.assertIn('sb_au_closed', rt.gbr['vars'])

    def test_failed_or_legacy_pact_expires_without_blocking_ratification(self):
        for stuck, legacy in [('pact', False), ('company', False), ('pact', True)]:
            rt, bsa = self.accession()
            rt.reject_pact, rt.reject_detach = stuck == 'pact', stuck == 'company'
            if legacy:
                rt.gbr['vars']['sb_au_bsa_answer'] = 'flag:accepted'
                bsa['vars']['sb_au_bsa_acceded'] = 1
                rt.run('sb_au_enrol_signatory', bsa)
                bsa.pop('owning_company')['owned'].clear()
                bsa.pop('overlord')
                bsa.update(is_subject_type=None, is_country_type='colonial')
                rt.gbr['vars']['sb_au_rhodesian_charter_settled'] = 1
                rt.gbr['modifiers'].clear()
            else:
                rt.answer(14, bsa)
            for retry in (1, 2):
                rt.pulse()
                self.assertEqual(retry, rt.gbr['vars']['sb_au_bsa_retries'])
                self.assertNotIn(bsa, rt.gbr['sb_au_signatories'])
                self.assertEqual(100000, rt.gbr['gold_reserves'])
            rt.pulse()
            self.assertEqual('flag:absent', rt.gbr['vars']['sb_au_bsa_answer'])
            self.assertIn('sb_au_ratified', rt.gbr['vars'])
            self.assertTrue(bsa['alive'])
            self.assertNotIn('sb_au_bsa_acceded', bsa['vars'])
            self.assertIs(rt.gbr, bsa.get('overlord'))
            self.assertEqual('subject_type_chartered_company', bsa['is_subject_type'])
            self.assertEqual('company', bsa['is_country_type'])
            self.assertNotIn('sb_au_rhodesian_charter_settled', rt.gbr['vars'])
            rt.scopes['root'] = rt.gbr
            rt.pulse(COMPANY_MONTHLY)
            self.assertEqual({'BSA'}, bsa['owning_company']['owned'])
            self.assertIn('sb_british_south_africa_company_charter_slot', rt.gbr['modifiers'])

    def test_accession_retry_respects_an_intervening_foreign_overlord(self):
        rt, bsa = self.accession()
        rt.reject_pact = True
        rt.answer(14, bsa)
        foreign = bsa['overlord'] = rt.country_for('FRA')
        bsa.pop('owning_company')['owned'].clear()
        rt.reject_pact = False
        for _ in range(3):
            rt.pulse()
        rt.scopes['root'] = rt.gbr
        rt.pulse(COMPANY_MONTHLY)
        self.assertIs(foreign, bsa['overlord'])
        self.assertNotIn('owning_company', bsa)
        self.assertEqual('flag:absent', rt.gbr['vars']['sb_au_bsa_answer'])
        self.assertIn('sb_au_ratified', rt.gbr['vars'])

    def test_delagoa_reopens_only_for_the_recipient_without_either_record(self):
        name = 'je_sb_delagoa_route_to_sea'
        rt = ConventionRuntime()
        inactive, removed, active = (rt.subject(tag) for tag in ('TRN', 'ORA', 'ZPB'))
        inactive['inactive_journal_entries'] = {name}
        active['journal_entries'] = {name}
        for region in ('TRANSVAAL', 'EAST_TRANSVAAL', 'NORTHERN_TRANSVAAL'):
            rt.refs['s:STATE_' + region] = {'states': [{'owner': c} for c in (inactive, removed, active)]}
        opening = direct(EASTERN['sb_delagoa_route_monthly_open_check'], 'if')[-1]
        recipients = field(opening, 'every_country')
        rt.effect([('every_country', '=', recipients)], rt.scopes['root'])
        self.assertNotIn('journal_entries', inactive)
        self.assertEqual({name}, removed['journal_entries'])
        self.assertEqual({name}, active['journal_entries'])

    def test_confederation_awaits_automatic_activation_without_legacy_completion(self):
        name = 'je_sb_confederate_southern_africa'
        journal = block('common/journal_entries/1-09_sb_eastern_sphere.txt', name)
        rt = ConventionRuntime()
        del rt.global_vars['sb_imperial_confederation_scheme_failed_var']
        rt.global_vars['sb_imperial_confederation_scheme_unlocked_var'] = 1
        founder, member = rt.subject('CAP', colony=True), rt.subject('ORA')
        for actor, region in ((founder, 'STATE_CAPE_COLONY'), (member, 'STATE_VRYSTAAT')):
            actor['owns_entire_state_region'] = {region}
            actor['capital'] = {'state_region': rt.refs.setdefault('s:' + region, {}), 'vars': {}}
            actor['states'] = [actor['capital']]
        founder['journal_entries'] = set()
        founder['inactive_journal_entries'] = {name}
        gates = [field(journal, key) for key in ('is_shown_when_inactive', 'possible')]
        for gate in gates:
            self.assertFalse(rt.condition(gate, founder))
        rt.run('sb_imperial_confederation_form_saf')
        self.assertIs(founder, rt.refs['c:SAF'])
        self.assertIn('sb_confederated_south_africa_var', founder['vars'])
        self.assertEqual(['cd:ORA'], founder['sb_saf_founding_members'])
        self.assertEqual(['cd:ORA'], founder['sb_saf_outstanding_members'])
        self.assertIs(founder, member['overlord'])
        self.assertIn('sb_imperial_confederation_scheme_resolved_var', rt.global_vars)
        self.assertNotIn(name, founder['journal_entries'])

        self.assertFalse(rt.condition(rt.triggers['sb_saf_legacy_federation_complete'], founder))
        # Even loss of the pact before the first native evaluation leaves the roster binding.
        member['overlord'] = rt.gbr
        self.assertFalse(rt.condition(rt.triggers['sb_saf_legacy_federation_complete'], founder))
        rt.pulse(MIGRATE)
        self.assertNotIn('sb_federated_south_africa_var', founder['vars'])
        if all(rt.condition(gate, founder) for gate in gates):
            founder['inactive_journal_entries'].remove(name)
            founder['journal_entries'].add(name)
        self.assertIn(name, founder['journal_entries'])
        self.assertFalse(rt.condition(field(field(journal, 'outcome'), 'trigger'), founder))

    def test_legacy_completion_uses_route_and_evidence_without_enrolling_british_bystanders(self):
        for evidence in ('closed journal', 'global', 'reward', 'two states', 'sixteen cores', 'all cores',
                         'incomplete', 'modern', 'ordinary', 'union'):
            rt = ConventionRuntime()
            saf = rt.subject('SAF', colony=True)
            outsider = rt.subject('TRN')
            if evidence != 'ordinary':
                saf['vars']['sb_union_south_africa_var' if evidence == 'union' else 'sb_confederated_south_africa_var'] = 1
            if evidence in ('global', 'reward', 'two states', 'sixteen cores', 'all cores', 'incomplete'):
                saf['journal_entries'] = {'je_sb_confederate_southern_africa'}
            if evidence == 'global':
                rt.global_vars['sb_imperial_confederation_completed_global_var'] = 1
            if evidence == 'reward':
                saf['modifiers'] = {'sb_confederated_south_africa_unified': 1}
            if evidence in ('two states', 'global'):
                saf['states'] = [{'region': 'sr:region_southern_africa'} for _ in range(2)]
                saf['owns_entire_state_region'] = {'STATE_CAPE_COLONY', 'STATE_EASTERN_CAPE'}
            if evidence in ('sixteen cores', 'all cores'):
                cores = direct(field(rt.triggers['sb_controls_any_complete_southern_africa_state'], 'OR'),
                               'owns_entire_state_region')
                self.assertEqual(17, len(set(cores)))
                saf['owns_entire_state_region'] = set(cores if evidence == 'all cores' else cores[:-1])
            if evidence == 'modern':
                saf['vars']['sb_saf_roster_initialised'] = 1
                saf['sb_saf_founding_members'] = saf['sb_saf_outstanding_members'] = ['cd:ORA']
            rt.pulse(MIGRATE)
            completed = evidence in ('closed journal', 'reward', 'all cores')
            self.assertEqual(completed, 'sb_federated_south_africa_var' in saf['vars'], evidence)
            self.assertEqual(completed, rt.condition(rt.triggers['sb_saf_has_absorbed_founding_roster'], saf), evidence)
            if evidence in ('two states', 'global', 'incomplete', 'sixteen cores'):
                self.assertIn('je_sb_confederate_southern_africa', saf['journal_entries'])
                self.assertNotIn('sb_saf_roster_initialised', saf['vars'])
            self.assertIs(outsider['overlord'], rt.gbr)
            self.assertNotIn('cd:TRN', saf.get('sb_saf_founding_members', []))

    def test_unfinished_legacy_roster_contains_only_existing_constituents(self):
        rt = ConventionRuntime()
        saf = rt.subject('SAF', colony=True)
        saf['vars']['sb_confederated_south_africa_var'] = 1
        saf['journal_entries'] = {'je_sb_confederate_southern_africa'}
        constituent, outsider = rt.subject('ORA'), rt.subject('TRN')
        constituent.update(overlord=saf, is_subject_type='subject_type_sb_confederal_state')
        rt.pulse(MIGRATE)
        self.assertEqual(['cd:ORA'], saf['sb_saf_founding_members'])
        self.assertIs(outsider['overlord'], rt.gbr)
        self.assertNotIn('sb_federated_south_africa_var', saf['vars'])
