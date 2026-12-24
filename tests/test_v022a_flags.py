"""Constitutional flags, founder evidence and country names, executed from SB script."""
from pathlib import Path
import re
import unittest
from unittest.mock import patch

from tests.je_outcomes import outcome_nodes
from tests.test_1_14_war_goal_contracts import object_block
from tests.test_zulu_court_politics import CourtRuntime, EFFECTS, TRIGGERS, definitions
from tests.test_zulu_frontier_followup import field
from tests.test_zulu_institutions_laws import CMF, GAME, ROOT, statements
from tools.check_override_inventory import top_level_matches

FLAGS = 'common/flag_definitions/sb_flag_definitions.txt'
NAMES = 'common/dynamic_country_names/sb_dynamic_names.txt'
ARMS = 'common/coat_of_arms/coat_of_arms/sb_countries.txt'
TAGS = 'common/country_definitions/sb_countries.txt'
FORMED = 'common/on_actions/sb_cap_subject_cleanup_on_actions.txt'
CAPE_LAWS = 'common/on_actions/sb_cape_law_on_actions.txt'
CAPE_EVENTS = 'events/sb_cape_events.txt'
EASTERN = 'common/scripted_effects/sb_eastern_sphere_effects.txt'
FOUNDER, SETTLEMENT = 'sb_saf_flag_founder', 'sb_saf_flag_settlement'
OUTCOME, CQF = 'sb_cape_politics_outcome', 'sb_cape_cqf_ever_passed'
NATAL = 'sb_natalia_british_colony_resolved_var'
CONFED, FEDERAL = 'sb_confederated_south_africa_var', 'sb_federated_south_africa_var'
FULL = 'amendment_sb_cape_qualified_franchise'
RESTRICTED = 'amendment_sb_restricted_cape_qualified_franchise'
FORM_HANDLER = 'sb_on_saf_flag_country_formed'
BOER = ('ORA', 'TRN', 'ZPB', 'LYD', 'KLR', 'SGO', 'NRP', 'LJT', 'NRD')
COLOURS = {'liberal': 'SB_SAF_1910_red', 'moderate': 'SAF', 'settler': 'SB_SAF_1927_five_colour'}
TRIGGER_SCRIPT = definitions('common/scripted_triggers/sb_saf_flag_triggers.txt')
TRIGGER_SCRIPT.update(definitions('common/scripted_triggers/sb_cape_triggers.txt'))
EFFECT_SCRIPT = definitions('common/scripted_effects/sb_saf_flag_effects.txt')


def source(path, key, base=ROOT):
    text = (base / path).read_text(encoding='utf-8-sig')
    return statements(object_block(text, key))


def entries(nodes, key):
    return [v for k, _, v in nodes if k == key]


class FlagRuntime(CourtRuntime):
    def __init__(self):
        super().__init__([])
        self.countries = {}

    def country_for(self, tag, subject=None):
        country = dict(id=tag, vars={}, ancestry=set(), primary=set(), subject=subject, movements=[])
        self.countries[tag] = country
        return country

    def retag(self, country, tag):
        old = country['id']
        del self.countries[old]
        country['ancestry'].add(old)
        country['id'] = tag
        self.countries[tag] = country

    def ref(self, key, scope, prev=None):
        if key.startswith(('cd:', 'flag:')):
            return key
        if key.startswith('c:'):
            return self.countries.get(key[2:])
        if key == 'country_definition':
            return 'cd:' + scope['id']
        if key == 'root':
            return self.scopes['root']
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        matched = False
        for node in nodes:
            key, op, value = node
            if key == 'trigger_if':
                matched = self.condition(field(value, 'limit'), scope, prev)
                valid = not matched or self.condition([n for n in value if n[0] != 'limit'], scope, prev)
            elif key == 'trigger_else':
                valid = matched or self.condition(value, scope, prev)
            elif key == 'country_definition' and isinstance(value, list):
                valid = self.condition(value, self.ref(key, scope), scope)
            elif key == 'was_formed_from':
                valid = value in scope['ancestry']
            elif key == 'country_has_primary_culture':
                valid = value in scope['primary']
            elif key == 'is_subject':
                valid = (scope['subject'] is not None) == (value == 'yes')
            elif key == 'is_subject_type':
                valid = scope['subject'] == value
            elif key == 'is_subject_of':
                valid = scope.get('overlord') == value
            elif key == 'has_amendment':
                valid = value.removeprefix('amendment_type:') in scope['amendments']
            elif key.startswith('coa_def_'):
                valid = key in self.scopes['actor'].get('vanilla_flags', ())
            elif key.startswith(('var:', 'global_var:', 'scope:')) and not isinstance(value, list):
                lhs, rhs = self.ref(key, scope, prev), self.ref(value, scope, prev)
                valid = lhs is not None and (lhs is rhs if isinstance(lhs, dict) else lhs == rhs)
            else:
                valid = super().condition([node], scope, prev)
            if not valid:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == 'add_amendment':
                scope['amendments'].add(field(value, 'type'))
            elif key == 'save_temporary_scope_as':
                self.scopes[value] = scope
            elif key in ('active_law:lawgroup_citizenship', 'currently_enacting_law'):
                law = scope.get(key)
                if law is not None:
                    self.effect(value, law, scope)
            else:
                super().effect([node], scope, prev)

    def dispatch(self, path, hook, handler, root):
        assert handler in [k for k, _, _ in field(source(path, hook), 'on_actions')]
        self.scopes = {'root': root}
        action = source(path, handler)
        if self.condition(field(action, 'trigger'), root):
            self.effect(field(action, 'effect'), root)

    def select(self, path, tag, actor, preview=False, release=False):
        self.scopes = {'root': 'cd:' + tag, 'actor': actor}
        if preview or release:
            self.scopes['initiator'] = actor
            if release:
                self.scopes['overlord'] = actor
            elif actor.get('overlord'):
                self.scopes['overlord'] = self.ref(actor['overlord'], actor)
        else:
            self.scopes['target'] = actor
        key = ('REPLACE:' if tag in ('NAL', 'SAF') else '') + tag
        candidates = []
        for _, _, rule in source(path, key):
            values = {k: v for k, _, v in rule}
            if self.condition(values.get('trigger', []), self.scopes['root']):
                candidates.append((int(values['priority']), values.get('coa', values.get('name'))))
        return max(candidates)


@patch.dict(TRIGGERS, TRIGGER_SCRIPT)
@patch.dict(EFFECTS, EFFECT_SCRIPT)
class ConstitutionalFlags(unittest.TestCase):
    def test_native_cape_preview_and_formation_use_same_evidence(self):
        evidence = (
            ('liberal', None, False, 'liberal'), ('settler', None, True, 'settler'),
            ('balanced', 'sb_cape_liberal_resolved_var', True, 'moderate'),
            ('timeout', 'sb_cape_settler_victory_var', True, 'moderate'),
            (None, 'sb_cape_liberal_resolved_var', False, 'liberal'),
            (None, 'sb_cape_settler_victory_var', True, 'settler'),
            (None, 'sb_cape_compromise_victory_var', True, 'moderate'),
            (None, 'sb_cape_franchise_weakened_var', False, 'liberal'),
            (None, None, True, 'liberal'), (None, None, False, 'moderate'),
        )
        for outcome, receipt, passed, expected in evidence:
            with self.subTest(outcome=outcome, receipt=receipt, passed=passed):
                rt = FlagRuntime()
                cape = rt.country_for('CAP')
                if outcome:
                    rt.global_vars[OUTCOME] = 'flag:' + outcome
                if receipt:
                    cape['vars'][receipt] = 1
                if passed:
                    rt.global_vars[CQF] = 1
                self.assertEqual(rt.select(FLAGS, 'SAF', cape, preview=True)[1], COLOURS[expected])
                rt.retag(cape, 'SAF')
                rt.dispatch(FORMED, 'on_country_formed', FORM_HANDLER, cape)
                self.assertEqual(cape['vars'][FOUNDER], 'cd:CAP')
                self.assertEqual(cape['vars'][SETTLEMENT], 'flag:' + expected)
                rt.global_vars[OUTCOME] = 'flag:settler' if expected != 'settler' else 'flag:liberal'
                rt.dispatch(FORMED, 'on_country_formed', FORM_HANDLER, cape)
                self.assertEqual(rt.select(FLAGS, 'SAF', cape)[1], COLOURS[expected])

    def test_imperial_founder_uses_cape_evidence_before_the_selected_retag(self):
        route = object_block((ROOT / EASTERN).read_text(encoding='utf-8-sig'), 'sb_imperial_confederation_form_saf')
        retags = re.findall(r'(\w+) = yes\s+change_tag = SAF', route)
        self.assertEqual(len(retags), route.count('change_tag = SAF'))
        self.assertEqual(len(retags), 1)
        route_helper, = retags
        for founder_tag in ('TRN', 'CAP'):
            with self.subTest(founder=founder_tag):
                rt = FlagRuntime()
                rt.scopes['root'] = london = rt.country_for('GBR')
                cape = rt.country_for('CAP')
                founder = cape if founder_tag == 'CAP' else rt.country_for(founder_tag)
                london['vars']['sb_cape_settler_victory_var'] = 1
                cape['active_law:lawgroup_citizenship'] = {'amendments': {RESTRICTED}}
                rt.effect(EFFECT_SCRIPT[route_helper], founder)
                self.assertEqual(rt.global_vars[CQF], 1)
                self.assertNotIn(SETTLEMENT, london['vars'])
                self.assertEqual(founder['vars'][FOUNDER], 'cd:' + founder_tag)
                self.assertEqual(founder['vars'][SETTLEMENT], 'flag:liberal')
                rt.retag(founder, 'SAF')
                rt.countries.pop('CAP', None)
                rt.global_vars[OUTCOME] = 'flag:settler'
                founder['vars'][CONFED] = 1
                rt.dispatch(FORMED, 'on_country_formed', FORM_HANDLER, founder)
                self.assertEqual(rt.select(FLAGS, 'SAF', founder), (2120, COLOURS['liberal']))

    def test_retagging_the_last_boer_keeps_the_imperial_journal_open_until_pacts_settle(self):
        journal = source('common/journal_entries/1-09_sb_eastern_sphere.txt', 'je_sb_imperial_confederation_scheme')
        success = field(outcome_nodes(journal, 'complete'), 'trigger')
        fail = field(outcome_nodes(journal, 'fail'), 'trigger')
        route = definitions('common/scripted_triggers/sb_eastern_sphere_triggers.txt')
        # A single republic signs. Fix unrelated failure inputs while allowing
        # its tag, the founder receipt and the installed-pacts receipt to change.
        fixture = {key: route[key] for key in ('sb_imperial_confederation_has_formed_saf',
                   'sb_should_be_involved_in_imperial_confederation', 'sb_is_imperial_confederation_owner')}
        fixture.update({
            'sb_is_imperial_confederation_participant': [('country_definition', '=', 'cd:TRN')],
            'sb_imperial_confederation_has_live_boer_participant': [('exists', '=', 'c:TRN')],
            'sb_imperial_confederation_sea_access_failure_ready': [('always', '=', 'no')],
            'sb_imperial_confederation_britain_at_war_with_participant': [('always', '=', 'no')],
            'sb_imperial_confederation_bound_subject_escaped': [('always', '=', 'no')],
        })
        rt = FlagRuntime()
        britain, founder = rt.country_for('GBR'), rt.country_for('TRN')
        britain['alive'] = founder['alive'] = True
        rt.global_vars['sb_imperial_confederation_scheme_unlocked_var'] = 1
        with patch.dict(TRIGGERS, fixture):
            self.assertFalse(rt.condition(fail, britain))
            rt.retag(founder, 'SAF')
            self.assertTrue(rt.condition(fail, britain))  # Other SAF routes cannot claim this settlement.
            founder['vars'][CONFED] = 1
            self.assertTrue(rt.condition(field(journal, 'possible'), britain))
            for actor in (britain, founder):
                self.assertTrue(rt.condition(field(journal, 'should_be_involved'), actor))
            self.assertFalse(rt.condition(success, britain))
            self.assertFalse(rt.condition(fail, britain))
            rt.global_vars['sb_imperial_confederation_scheme_resolved_var'] = 1
            self.assertTrue(rt.condition(success, britain))
            self.assertFalse(rt.condition(fail, britain))
            founder['vars'] = {FEDERAL: 1}
            self.assertTrue(rt.condition(success, britain))
            self.assertFalse(rt.condition(fail, britain))

    def test_native_founders_and_immediate_intermediate_identity(self):
        for tag in (*BOER, 'NAL', 'ABY', 'GBR'):
            with self.subTest(tag=tag):
                rt = FlagRuntime()
                actor = rt.country_for(tag)
                actor['primary'] = {'cu:boer', 'cu:british'}
                rt.dispatch(FORMED, 'on_state_owner_change', 'sb_on_saf_founder_gains_state', {'owner': actor})
                expected = 'settler' if tag in BOER else 'moderate'
                self.assertEqual(rt.select(FLAGS, 'SAF', actor, preview=True),
                                 (2130 if expected == 'settler' else 2110, COLOURS[expected]))
                rt.retag(actor, 'SAF')
                actor['primary'] = {'cu:afrikaner'}
                rt.dispatch(FORMED, 'on_country_formed', FORM_HANDLER, actor)
                self.assertEqual(actor['vars'][FOUNDER], 'cd:' + tag)
                self.assertEqual(actor['vars'][SETTLEMENT], 'flag:' + expected)
                self.assertEqual(rt.select(FLAGS, 'SAF', actor),
                                 (2130 if expected == 'settler' else 2110, COLOURS[expected]))

        for old, new, path, expected in (
            ('KLR', 'NAL', 'sb_trek_migration.txt', 'moderate'),
            ('ZPB', 'TRN', 'sb_treaty_effects.txt', 'settler'),
        ):
            rt = FlagRuntime()
            actor = rt.country_for(old)
            actor['vars'][FOUNDER] = 'cd:' + old
            text = (ROOT / 'common/scripted_effects' / path).read_text(encoding='utf-8-sig')
            helper = re.search(r'change_tag = ' + new + r'\s+(\w+) = yes', text)[1]
            rt.retag(actor, new)
            rt.effect(EFFECT_SCRIPT[helper], actor)
            rt.retag(actor, 'SAF')
            rt.dispatch(FORMED, 'on_country_formed', FORM_HANDLER, actor)
            self.assertEqual(actor['vars'][FOUNDER], 'cd:' + new)
            self.assertEqual(actor['vars'][SETTLEMENT], 'flag:' + expected)

    def test_responsible_colonies_dominions_and_federation(self):
        for form in ('subject_type_sb_responsible_colony', 'subject_type_sb_responsible_colony_monarchy'):
            rt = FlagRuntime()
            saf = rt.country_for('SAF', form)
            saf['vars'][SETTLEMENT] = 'flag:liberal'
            saf['vanilla_flags'] = {'coa_def_communist_flag_trigger'}
            self.assertEqual(rt.select(FLAGS, 'SAF', saf), (2100, 'SAF'))
            for stage in (CONFED, FEDERAL, 'sb_union_south_africa_var'):
                saf['vars'][stage] = 1
                self.assertEqual(rt.select(FLAGS, 'SAF', saf), (2120, COLOURS['liberal']))
                del saf['vars'][stage]
        for form in ('subject_type_dominion', 'subject_type_sb_dominion'):
            rt = FlagRuntime()
            saf = rt.country_for('SAF', form)
            rt.country_for('CAP')['vars']['sb_cape_settler_victory_var'] = 1
            rt.dispatch(FORMED, 'on_yearly_pulse_country', FORM_HANDLER, saf)
            self.assertEqual(rt.select(FLAGS, 'SAF', saf), (2130, COLOURS['settler']))
            saf['subject'] = 'subject_type_puppet'
            saf['vanilla_flags'] = {'coa_def_communist_flag_trigger'}
            self.assertEqual(rt.select(FLAGS, 'SAF', saf), (1500, 'SAF_communist'))
        rt = FlagRuntime()
        saf = rt.country_for('SAF')
        saf['vars'][CONFED] = 1
        self.assertEqual(rt.select(NAMES, 'SAF', saf)[0], 10)
        completion = source('common/journal_entries/1-09_sb_eastern_sphere.txt', 'je_sb_confederate_southern_africa')
        effect = field(field(completion, 'outcome'), 'effect')
        self.assertIn(('set_variable', '=', FEDERAL), effect)
        rt.effect([node for node in effect if node[0] in ('set_variable', 'add_modifier')], saf)
        saf['modifiers'].clear()
        self.assertEqual(rt.select(NAMES, 'SAF', saf), (20, 'dyn_c_sb_federation_of_southern_africa'))
        self.assertEqual(rt.select(FLAGS, 'SAF', saf), (2110, 'SAF'))

    def test_legacy_loaded_union_recovers_only_identifiable_founders(self):
        for ancestry, founder, settlement in (
            ({'KLR', 'NAL'}, 'cd:NAL', 'moderate'), ({'ZPB', 'TRN'}, 'cd:TRN', 'settler'),
            ({'CAP', 'ORA'}, None, 'moderate'), (set(), None, 'moderate'),
        ):
            with self.subTest(ancestry=ancestry):
                rt = FlagRuntime()
                actor = rt.country_for('SAF')
                actor['ancestry'] = ancestry
                rt.global_vars[OUTCOME] = 'flag:liberal'
                rt.dispatch(FORMED, 'on_yearly_pulse_country', FORM_HANDLER, actor)
                self.assertEqual(actor['vars'].get(FOUNDER), founder)
                self.assertEqual(actor['vars'][SETTLEMENT], 'flag:' + settlement)
        # A legacy federation with the reward still active keeps its name afterwards.
        actor['vars'][CONFED] = 1
        actor['modifiers'] = {'sb_confederated_south_africa_unified': 1}
        rt.dispatch(FORMED, 'on_yearly_pulse_country', FORM_HANDLER, actor)
        actor['modifiers'].clear()
        self.assertEqual(rt.select(NAMES, 'SAF', actor)[0], 20)

    def test_franchise_passage_direct_grant_and_failed_bill(self):
        for tag in ('CAP', 'ABY'):
            for amendment in (FULL, RESTRICTED):
                rt = FlagRuntime()
                owner = rt.country_for(tag)
                law = {'owner': owner, 'amendments': {amendment}}
                rt.dispatch(CAPE_LAWS, 'on_law_activated', 'sb_on_cape_cqf_law_activated', law)
                self.assertEqual(CQF in rt.global_vars, tag == 'CAP')
                rt.global_vars.clear()
                rt.effect(field(source('common/amendments/sb_amendments.txt', amendment), 'on_activate'), owner)
                self.assertEqual(CQF in rt.global_vars, tag == 'CAP')
                law['amendments'].clear()
                rt.dispatch(CAPE_LAWS, 'on_law_activated', 'sb_on_cape_cqf_law_activated', law)
                self.assertEqual(CQF in rt.global_vars, tag == 'CAP')

        for event, link, passed in (('sb_cape.130', 'currently_enacting_law', False),
                                    ('sb_cape.205', 'active_law:lawgroup_citizenship', True)):
            rt = FlagRuntime()
            cape = rt.country_for('CAP')
            cape[link] = {'owner': cape, 'amendments': set()}
            option = field(source(CAPE_EVENTS, event), 'option')
            rt.effect([n for n in option if n[0] in (link, 'if', 'set_global_variable', 'hidden_effect')], cape)
            self.assertEqual(cape[link]['amendments'], {FULL})
            self.assertEqual(CQF in rt.global_vars, passed)
            del cape[link]
            rt.retag(cape, 'SAF')
            rt.dispatch(FORMED, 'on_country_formed', FORM_HANDLER, cape)
            self.assertEqual(cape['vars'][SETTLEMENT], 'flag:liberal' if passed else 'flag:moderate')

    def test_natal_frontier_names_and_flags(self):
        rt = FlagRuntime()
        natal = rt.country_for('NAL', 'subject_type_colony')
        natal['overlord'] = 'c:GBR'
        natal['vars'][NATAL] = 1
        for priority, flag, name in (
            (320, 'NAL_subject_GBR', 'dyn_c_sb_natal_colony'),
            (2110, 'SB_NAL_independent', 'dyn_c_sb_natal'),
            (1, 'NAL', 'dyn_c_sb_natalia'),
        ):
            self.assertEqual(rt.select(FLAGS, 'NAL', natal), (priority, flag))
            self.assertEqual(rt.select(NAMES, 'NAL', natal)[1], name)
            if natal['subject']:
                natal.update(subject=None, overlord=None)
            else:
                natal['vars'].clear()
        ljt = rt.country_for('LJT')
        self.assertEqual(rt.select(NAMES, 'LJT', ljt)[1], 'LJT')
        ljt['vars']['sb_ljt_lijdensrust_var'] = 1
        self.assertEqual(rt.select(NAMES, 'LJT', ljt)[1], 'dyn_c_sb_lijdensrust')
        for tag, coa in (('LJT', 'GER'), ('NRD', 'TRN_trek'), ('NRP', 'NRP')):
            country = rt.country_for(tag)
            for subject in (None, 'subject_type_protectorate'):
                country['subject'] = subject
                self.assertEqual(rt.select(FLAGS, tag, country), (1 if tag == 'NRP' and subject else 2100, coa))
            for rule in entries(source(FLAGS, tag), 'flag_definition'):
                self.assertEqual(field(rule, 'subject_canton'), coa)
        self.assertEqual(rt.select(FLAGS, 'SAF', rt.country_for('TRN'), release=True)[0], 1)

    def test_frontier_definitions_and_procedural_assets(self):
        for tag, capital in (('LJT', 'STATE_HEREROLAND'), ('NRD', 'STATE_ZAMBEZI')):
            definition = source(TAGS, tag)
            self.assertEqual([field(definition, name) for name in ('country_type', 'tier', 'capital')],
                             ['unrecognized', 'city_state', capital])
            self.assertEqual(field(definition, 'cultures'), [('boer', 'bare', 'boer')])
            pattern = re.compile(r'^(?:\w+:)?' + tag + r'\s*=\s*\{', re.M)
            owners = []
            for base in (ROOT, CMF, GAME):
                if base:
                    for path in (base / 'common/country_definitions').glob('*.txt'):
                        owners.extend([path] * len(top_level_matches(pattern, path.read_text(encoding='utf-8-sig'))))
            self.assertEqual(owners, [ROOT / TAGS])
        red = source(ARMS, COLOURS['liberal'])
        self.assertEqual(field(red, 'color1'), '"red"')
        self.assertEqual(field(field(red, 'sub'), 'parent'), '"sub_GBR_uk"')
        self.assertEqual([field(e, 'color1') for e in entries(red, 'colored_emblem')
                          if field(e, 'texture') == '"ce_star_04.dds"'], ['"white"', '"blue_light"'])
        five = source(ARMS, COLOURS['settler'])
        stripe, top, bottom = entries(five, 'colored_emblem')
        self.assertEqual([field(five, 'color1'), field(stripe, 'color1'), field(stripe, 'color2'),
                          field(top, 'color1'), field(bottom, 'color1')],
                         ['"red"', '"white"', '"blue"', '"green"', '"orange"'])
        for panel, y in ((top, 0.25), (bottom, 0.75)):
            instance = field(panel, 'instance')
            self.assertAlmostEqual(float(field(instance, 'scale')[0][0]), 2/7, places=4)
            self.assertEqual(float(field(instance, 'position')[1][0]), y)
        natal = source(ARMS, 'SB_NAL_independent')
        self.assertEqual(field(natal, 'color1'), '"blue"')
        self.assertFalse(entries(natal, 'sub'))
        textures = [field(emblem, 'texture') for emblem in entries(natal, 'colored_emblem')]
        self.assertEqual(textures[-1], '"ce_coa_saf_wildebeests.dds"')
        self.assertFalse(any('crown' in texture or 'letter' in texture for texture in textures))

    @unittest.skipUnless(GAME, 'installed Vanilla assets and flag definitions required')
    def test_installed_textures_and_vanilla_fallbacks(self):
        for coa in (COLOURS['liberal'], COLOURS['settler'], 'SB_NAL_independent', 'NRP'):
            for key, _, value in source(ARMS, coa):
                if key == 'pattern':
                    folder, filename = 'patterns', value
                elif key in ('colored_emblem', 'textured_emblem'):
                    folder, filename = key + 's', field(value, 'texture')
                else:
                    continue
                asset = Path('gfx/coat_of_arms') / folder / filename.strip('"')
                self.assertTrue(any((base / asset).is_file() for base in (GAME, ROOT)), asset)
        vanilla = 'common/flag_definitions/00_flag_definitions.txt'
        saf = entries(source(FLAGS, 'REPLACE:SAF'), 'flag_definition')
        self.assertEqual([v for v in saf if int(field(v, 'priority')) < 2100],
                         entries(source(vanilla, 'SAF', GAME), 'flag_definition'))
        responsible = next(v for v in saf if field(v, 'priority') == '2100')
        self.assertEqual(field(responsible, 'coa_with_overlord_canton'), 'SAF_ensign')
        self.assertEqual(field(responsible, 'allow_overlord_canton'), 'yes')
        default = entries(source(vanilla, 'DEFAULT', GAME), 'flag_definition')
        self.assertLess(max(int(field(v, 'priority')) for v in default), 2100)
        for coa in ('GER', 'TRN_trek', 'SAF_ensign'):
            self.assertTrue(source('common/coat_of_arms/coat_of_arms/02_countries.txt', coa, GAME))
