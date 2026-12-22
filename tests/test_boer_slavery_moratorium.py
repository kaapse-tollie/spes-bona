"""Exercise convention and abolition script. Native delivery and expiry need DP replay."""
import unittest

from tests.test_v022b_pillars_1_to_3 import direct, nested
from tests.test_v022b_union_and_federation import SettlementRuntime
from tests.test_zulu_court_politics import definitions
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import GAME, ROOT, read, statements
from tools.check_override_inventory import find_object
from tools.validate import LOC_KEY_RE

LOCK = 'sb_boer_convention_slavery_moratorium'
BAN = 'law_type:law_slavery_banned'
INDENTURE = 'law_type:law_discrete_inboekstelsel'
VARIANT = 'ideology_sb_pro_inboekstelsel'
VANILLA = {'ideology_pro_slavery', 'ideology_pro_slavery_colonial'}
IDENTITY = 'ideology_sb_volksraad_elitism'
APPLY = 'sb_apply_boer_pro_inboekstelsel_ideology'
ACCEPT = 'sb_apply_boer_convention_acceptance'
FRONTIER = 'sb_open_trn_zpb_frontier_unity_path'
EVENTS = 'events/sb_boer_conventions_events.txt'
ABOLITION = 'events/sb_boer_conventions_events.txt'
ON_ACTIONS = 'common/on_actions/sb_on_actions.txt'
ON_ACTION_HANDLERS = 'common/on_actions/sb_boer_story_on_action_handlers.txt'
LAW_GROUP = 'common/law_groups/zz_sb_slavery_law_group.txt'
SWITCH = 'switch_from_colonial_slavery_to_pro_slavery'
SWITCH_FILE = 'common/scripted_effects/zz_sb_slavery_ideology_effects.txt'
EFFECTS = definitions('common/scripted_effects/sb_treaty_effects.txt')
TRIGGERS = definitions('common/scripted_triggers/sb_boer_conventions_triggers.txt')
SLAVERY = set(nested(TRIGGERS['sb_has_any_slavery_law'], 'has_law'))


def choice(number, letter):
    event = f'sb_boer_conventions.{number}'
    return next(o for o in direct(block(EVENTS, event), 'option') if field(o, 'name') == f'{event}.{letter}')


class ConventionRuntime(SettlementRuntime):
    def ref(self, key, scope, prev=None):
        if key == 'root':
            return self.scopes['root']
        if key.startswith('law_type:'):
            return key
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            # 1.15.3 resolves these nested type blocks as building_type at load time.
            if key in ('currently_enacting_law.type', 'type') and isinstance(value, list):
                raise AssertionError(f'Cannot enter a law_type through {key}')
            if key == 'is_same_law_group_as':
                passed = scope in SLAVERY | {BAN} and value in SLAVERY | {BAN}
            elif key == 'is_enacting_law':
                passed = self.ref('currently_enacting_law.type', scope) == value
            elif key == 'has_amendment':
                passed = value in scope['amendments']
            elif key == 'has_ideology':
                passed = value.removeprefix('ideology:') in scope['ideologies']
            elif key == 'any_interest_group':
                passed = any(self.condition(value, ig, scope) for ig in scope['igs'])
            else:
                passed = super().condition([node], scope, prev)
            if not passed:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == 'add_ideology':
                assert value not in scope['ideologies']
                scope['ideologies'].add(value)
            elif key == 'remove_ideology':
                scope['ideologies'].remove(value)
            elif key == APPLY:
                self.effect(EFFECTS[key], scope, prev)
            elif key == SWITCH:
                self.effect(block(SWITCH_FILE, 'REPLACE:' + SWITCH), scope, prev)
            elif key == 'custom_tooltip':
                self.effect([n for n in value if n[0] != 'text'], scope, prev)
            elif key == 'save_temporary_scope_as':
                self.scopes[value] = scope
            else:
                super().effect([node], scope, prev)


class BoerSlaveryTests(unittest.TestCase):
    def setUp(self):
        self.rt = ConventionRuntime()
        self.rt.triggers.update(TRIGGERS)
        self.trn = self.rt.country_for('TRN', alive=True, laws={BAN})
        self.zpb = self.rt.country_for('ZPB', alive=True)
        self.ora = self.rt.country_for('ORA', alive=True, laws={INDENTURE})

    def test_neutral_lock_and_independent_vanilla_vetoes(self):
        modifier = block('common/static_modifiers/sb_boer_conventions_modifiers.txt', LOCK)
        self.assertEqual(['icon'], [key for key, _, _ in modifier])
        gate = field(block(LAW_GROUP, 'REPLACE:lawgroup_slavery'), 'change_allowed_trigger')
        for modifiers in ({LOCK}, {'forced_slavery_ban'}, {LOCK, 'forced_slavery_ban'}, set()):
            self.trn['modifiers'] = modifiers
            self.assertEqual(not modifiers, self.rt.condition(gate, self.trn))

    def test_all_acceptances_block_reinstatement_without_restarting_abolition(self):
        for number in (140, 141, 161):
            self.assertEqual(['yes'], direct(choice(number, 'a'), ACCEPT))
            self.assertFalse(list(nested(choice(number, 'b'), ACCEPT)))
        self.assertEqual(5, len(SLAVERY))
        for actor in (self.ora, self.trn):
            for pending in [*SLAVERY, BAN, 'law_type:law_national_militia', None]:
                actor['currently_enacting_law'] = {'type': pending} if pending else None
                actions = list(self.rt.branches(EFFECTS[ACCEPT], actor))
                self.assertEqual(pending in SLAVERY, bool(direct(actions, 'cancel_enactment')))
                self.assertEqual([] if BAN in actor['laws'] else [BAN], direct(actions, 'activate_law'))
                self.assertEqual([[('name', '=', LOCK), ('years', '=', '20')]], direct(actions, 'add_modifier'))
        for number in (160, 162):
            self.assertEqual([BAN], direct(choice(number, 'a'), 'activate_law'))

    def test_frontier_unity_and_held_refusal_respect_current_signatory(self):
        self.assertIn(FRONTIER, [k for k, _, _ in self.rt.branches(choice(143, 'b'), self.trn)])
        self.assertIn('yes', direct(choice(140, 'b'), FRONTIER))
        for locked in (True, False):
            self.trn['modifiers'] = {LOCK} if locked else set()
            for path in (EFFECTS[FRONTIER], choice(161, 'b')):
                actions = list(self.rt.branches(path, self.trn))
                self.assertEqual([] if locked else [INDENTURE], direct(actions, 'activate_law'))
                self.assertEqual(not locked, bool(direct(actions, 'sb_add_expanded_inboekstelsel_amendment')))
            queue = list(self.rt.branches(EFFECTS['sb_queue_gbr_highveld_slavery_response'], self.trn))
            self.assertEqual(not locked, bool(direct(queue, 'set_variable')))
            unity = list(self.rt.branches(EFFECTS[FRONTIER], self.trn))
            self.assertEqual('je_sb_zpb_unity', field(field(unity, 'add_journal_entry'), 'type'))

    def test_conquest_checks_the_surviving_country_before_retag(self):
        self.trn['alive'] = False
        state = dict(owner=self.zpb, vars={'sb_zpb_crackdown_frozen_contested_state_var': 1})
        generation = dict(vars={'sb_zpb_crackdown_generation_active_var': 1,
                                'sb_zpb_crackdown_contested_state_scope': state})
        self.zpb['vars'].update(sb_zpb_crackdown_total_conquest_route_var=1,
                                sb_zpb_crackdown_generation_scope=generation, sb_zpb_crackdown_trn_scope=self.trn)
        for locked in (True, False):
            self.zpb['modifiers'] = {LOCK} if locked else set()
            self.trn['modifiers'] = set() if locked else {LOCK}
            actions = list(self.rt.branches(EFFECTS['sb_zpb_assume_transvaal_after_crackdown_victory'], self.zpb))
            self.assertEqual(['TRN'], direct(actions, 'change_tag'))
            self.assertEqual(not locked, bool(direct(actions, 'activate_law')))
            self.assertEqual(not locked, bool(direct(actions, 'sb_add_expanded_inboekstelsel_amendment')))

    def test_martinus_checks_ora_even_with_an_unrestricted_trn(self):
        sync = block('common/scripted_effects/sb_martinus_confederation_effects.txt', 'sb_martinus_sync_ora_laws_to_trn')
        self.rt.scopes['root'] = self.trn
        self.ora.update(overlord=self.trn, is_subject_type='subject_type_sb_boer_confederal_partner')
        army = 'law_type:law_national_militia'
        for law in SLAVERY | {BAN}:
            for locked in (True, False):
                self.trn.update(laws={law, army}, modifiers=set() if locked else {LOCK})
                expanded = {'amendment_type:amendment_sb_expanded_inboekstelsel'} if law == INDENTURE else set()
                self.trn['active_law:lawgroup_slavery'] = {'amendments': expanded}
                self.ora['modifiers'] = {LOCK} if locked else set()
                actions = list(self.rt.branches(sync, self.trn))
                expected = {army}
                if law == BAN or (not locked and law != 'law_type:law_colonial_slavery'):
                    expected.add(INDENTURE if law == 'law_type:law_legacy_slavery' else law)
                self.assertEqual(expected, set(nested(actions, 'activate_law')))
                self.assertEqual(bool(expanded) and not locked,
                                 bool(list(nested(actions, 'sb_add_expanded_inboekstelsel_amendment'))))

    def test_liberation_rechecks_the_republic_before_laws_and_amendments(self):
        restore = block('common/scripted_effects/sb_boer_guerrilla_effects.txt', 'sb_bg_restore_republic')
        records = direct(restore, 'every_in_list')
        law_actions = field(records[0], 'scope:sb_bg_republic')
        amendment = field(field(records[-1], 'scope:sb_bg_republic'), 'every_active_law')
        amendment_guard = field(field(amendment, 'limit'), 'OR')
        self.rt.scopes['sb_bg_republic'] = self.ora
        self.ora['laws'] = set()
        for law in SLAVERY | {BAN, 'law_type:law_national_militia'}:
            self.rt.scopes['sb_bg_law_type'] = law
            active = {'type': law}
            self.ora['active_law:lawgroup_slavery'] = active if law in SLAVERY | {BAN} else {'type': BAN}
            for locked in (True, False):
                self.ora['modifiers'] = {LOCK} if locked else set()
                self.rt.scopes['root']['modifiers'] = set() if locked else {LOCK}
                actions = list(self.rt.branches(law_actions, self.ora))
                self.assertEqual(not locked or law not in SLAVERY, bool(direct(actions, 'activate_law')))
                self.assertEqual(not locked or law not in SLAVERY | {BAN},
                                 self.rt.condition([('OR', '=', amendment_guard)], active))

    def test_ora_startup_after_global_history_and_foreign_root_idempotence(self):
        history = field(block('common/history/countries/ora - oranje.txt', 'COUNTRIES'), 'c:ORA')
        self.assertLess(history.index(('activate_law', '=', INDENTURE)), history.index((APPLY, '=', 'yes')))
        delivery = field(history, 'trigger_event')
        self.assertEqual('1', field(delivery, 'days'))
        event = block(EVENTS, field(delivery, 'id'))
        self.assertEqual('yes', field(event, 'hidden'))
        self.rt.effect(EFFECTS[APPLY], self.ora)  # Missing IG is optional.
        ig = self.ora['ig:ig_landowners'] = {'ideologies': {IDENTITY}}
        self.rt.effect(EFFECTS[APPLY], self.ora)
        ig['ideologies'].update(VANILLA)
        self.rt.effect(field(event, 'immediate'), self.ora)
        self.rt.effect(EFFECTS[APPLY], self.ora)
        self.assertEqual({VARIANT, IDENTITY}, ig['ideologies'])
        for laws, modifiers in (({BAN}, set()), ({INDENTURE}, {LOCK})):
            self.ora.update(laws=laws, modifiers=modifiers)
            ig['ideologies'] = VANILLA.copy()
            self.rt.effect(EFFECTS[APPLY], self.ora)
            self.assertEqual(VANILLA, ig['ideologies'])

    def test_law_reactivation_uses_the_landowners_owner_and_preserves_vanilla_elsewhere(self):
        law = block('common/laws/02_sb_inboekstelsel_slavery.txt', 'law_discrete_inboekstelsel')
        self.ora['ig:ig_landowners'] = ig = dict(owner=self.ora, ideologies={'ideology_pro_slavery_colonial'})
        self.rt.effect(field(law, 'on_activate'), self.ora)
        self.assertEqual({VARIANT}, ig['ideologies'])
        self.ora['laws'] = {'law_type:law_slave_trade'}
        self.rt.effect([(SWITCH, '=', 'yes')], ig)
        self.assertEqual({VARIANT}, ig['ideologies'])
        other = self.rt.country_for('BRZ', laws={'law_type:law_legacy_slavery'})
        other['ig:ig_landowners'] = dict(owner=other, ideologies={'ideology_pro_slavery_colonial'})
        self.rt.effect([(SWITCH, '=', 'yes')], other['ig:ig_landowners'])
        self.assertEqual({'ideology_pro_slavery'}, other['ig:ig_landowners']['ideologies'])

    def test_only_imperialists_liberation_front_and_removable_variant_take_slavery_stances(self):
        stances = {key: dict((k, v) for k, _, v in field(body, 'lawgroup_slavery'))
                   for path in (ROOT / 'common/ideologies').glob('*.txt')
                   for key, body in definitions(path).items() if direct(body, 'lawgroup_slavery')}
        self.assertEqual({VARIANT, 'ideology_sb_imperialist', 'ideology_sb_imperialist_leader',
                          'ideology_sb_azanian_liberation'}, set(stances))
        self.assertEqual({
            'law_slavery_banned': 'strongly_approve',
            'law_colonial_slavery': 'strongly_disapprove',
            'law_debt_slavery': 'strongly_disapprove',
            'law_slave_trade': 'strongly_disapprove',
            'law_legacy_slavery': 'strongly_disapprove',
        }, stances['ideology_sb_azanian_liberation'])
        self.assertEqual('strongly_approve', stances['ideology_sb_imperialist']['law_slavery_banned'])
        law = block('common/laws/02_sb_inboekstelsel_slavery.txt', 'law_discrete_inboekstelsel')
        self.assertEqual('strongly_approve', stances[VARIANT][field(law, 'parent')])
        self.assertNotIn('law_discrete_inboekstelsel', stances[VARIANT])
        self.assertEqual('strongly_disapprove', stances[VARIANT]['law_slavery_banned'])
        for law in ('law_slave_trade', 'law_debt_slavery', 'law_colonial_slavery'):
            self.assertIn(stances[VARIANT][law], ('neutral', 'disapprove'))

    def test_bcm_eligibility_does_not_open_the_cape_or_expand_amendment_access(self):
        gate = TRIGGERS['sb_is_inboekstelsel_eligible_country']
        bcm, cap = self.rt.country_for('BCM'), self.rt.country_for('CAP')
        self.assertTrue(self.rt.condition(gate, bcm))
        self.assertFalse(self.rt.condition(TRIGGERS['sb_is_boer_inboekstelsel_country'], bcm))
        self.assertFalse(self.rt.condition(gate, cap))
        cap['vars']['sb_cape_settler_victory_var'] = 1
        self.assertTrue(self.rt.condition(gate, cap))

    def test_both_abolition_options_remove_variant_after_the_wait(self):
        event = block(ABOLITION, 'sb_boer_conventions.164')
        self.assertIn('sb_on_inboekstelsel_abolition_yearly_events', read(ROOT, ON_ACTIONS))
        handler = block(ON_ACTION_HANDLERS, 'sb_on_inboekstelsel_abolition_yearly_events')
        self.assertEqual('20', field(field(handler, 'random_events'), 'chance_to_happen'))
        self.assertEqual('sb_boer_conventions.164', field(field(handler, 'random_events'), '1'))
        for option in direct(event, 'option'):
            ig = {'ideologies': {VARIANT, IDENTITY}}
            self.trn['igs'] = [ig]
            self.trn['vars']['slavery_recently_abolished'] = 1
            self.assertFalse(self.rt.condition(field(event, 'trigger'), self.trn))
            self.trn['vars'].clear()
            self.assertTrue(self.rt.condition(field(event, 'trigger'), self.trn))
            # Does not double-fire while an IG holds Vanilla pro-slavery.
            self.trn['igs'].append({'ideologies': {'ideology_pro_slavery'}})
            self.assertFalse(self.rt.condition(field(event, 'trigger'), self.trn))
            self.trn['igs'] = [ig]
            selection = field(field(event, 'immediate'), 'random_interest_group')
            self.assertTrue(self.rt.condition(field(selection, 'limit'), ig))
            cleanup = field(self.rt.branches(option, self.trn), 'every_interest_group')
            for group in self.trn['igs']:
                if self.rt.condition(field(cleanup, 'limit'), group):
                    self.rt.effect([n for n in cleanup if n[0] != 'limit'], group)
            self.assertEqual({IDENTITY}, ig['ideologies'])
            self.assertFalse(self.rt.condition(field(event, 'trigger'), self.trn))

    def test_held_abolition_popup_cancels_and_both_answers_are_inert_after_reinstatement(self):
        event = block(ABOLITION, 'sb_boer_conventions.164')
        self.trn['igs'] = [{'ideologies': {VARIANT}}]
        self.assertTrue(self.rt.condition(field(event, 'trigger'), self.trn))
        for option, consequence in zip(direct(event, 'option'), ('add_modifier', 'add_radicals'), strict=True):
            effects = [n for n in option if n[0] not in ('name', 'default_option')]
            self.trn['laws'] = {BAN}
            valid = list(self.rt.branches(effects, self.trn))
            self.assertEqual(['scope:slaver_ig', consequence, 'every_interest_group'], [k for k, _, _ in valid])
            self.trn['laws'] = {INDENTURE}
            self.assertEqual([], list(self.rt.branches(effects, self.trn)))
        self.assertTrue(self.rt.condition(field(event, 'cancellation_trigger'), self.trn))
        self.trn['laws'] = {BAN}
        self.assertFalse(self.rt.condition(field(event, 'cancellation_trigger'), self.trn))

    @unittest.skipUnless(GAME, 'requires installed Vanilla scripts')
    def test_upstream_parity_except_the_lock_and_the_new_ideology(self):
        source = find_object(read(GAME, 'common/law_groups/00_laws.txt'), 'lawgroup_slavery')
        replacement = find_object(read(ROOT, LAW_GROUP), 'REPLACE:lawgroup_slavery')
        self.assertEqual('REPLACE:' + source, replacement.replace(f'\t\tNOT = {{\n\t\t\thas_modifier = {LOCK}\n\t\t}}\n', ''))
        switch = block(SWITCH_FILE, 'REPLACE:' + SWITCH)
        vanilla = statements(find_object(read(GAME, 'common/scripted_effects/00_victoria_ip4_scripted_effects.txt'), SWITCH))
        self.assertEqual(vanilla, [switch[0], *field(switch, 'else')])

    def test_abolition_event_uses_its_own_localisation_and_art(self):
        event_id = 'sb_boer_conventions.164'
        event = block(ABOLITION, event_id)
        keys = [field(event, key) for key in ('title', 'desc', 'flavor')]
        keys.extend(field(option, 'name') for option in direct(event, 'option'))
        self.assertEqual([f'{event_id}.{suffix}' for suffix in ('t', 'd', 'f', 'a', 'b')], keys)
        english = read(ROOT, 'localization/english/sb_boer_conventions_l_english.yml')
        self.assertLessEqual(set(keys), set(LOC_KEY_RE.findall(english)))
        self.assertEqual('"unspecific_politicians_arguing"', field(field(event, 'event_image'), 'video'))
        self.assertEqual('"gfx/interface/icons/event_icons/event_scales.dds"', field(event, 'icon'))
