"""Check the 1.15 port against captured pre-port contracts and current native code.

These assertions preserve source behaviour; native outcome evaluation and GUI
rendering remain DP's engine checks.
"""
import hashlib
import json
from pathlib import Path
import re
import unittest

from tests.je_outcomes import outcome_nodes
from tests.test_not_grouping import walk
from tests.test_zulu_institutions_laws import statements
from tools.check_override_inventory import extract_braced_object, top_level_matches
from tools.validate import DEFAULT_CMF_ROOT, find_game_root

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = json.loads((ROOT / 'Docs/compatibility/evidence/1_15_0_journal_implementation/contracts.json').read_text())
GAME = find_game_root(None)
CHIEFDOMS_AMENDMENTS = json.loads((ROOT/'Docs/compatibility/chiefdoms_journal_amendments_2026_11_10.json').read_text())

# WP-B123 extends admission and monthly territory to LJT and NRD. Its only
# terminal change permits the verified Transvaal protectorate to retain the JE.
# The founding journal also aligns Landowners after the frontier law packages.
FRONTIER_TREK_RETAINED_FIELDS = "cd32c1820e0d334c4dad95d02fc8a0fcbbc46272b3c605ffecf005dad1aa2a36"
FRONTIER_TREK_INVALID_TRIGGER = "84fd066389d0bae6ad065ea00aa83ba70a922c7e8e0558fcc1c980b3601fbd44"
# Sotho-Tswana nationhood also requires National Supremacy at completion.
SOTHO_TSWANA_COMPLETE_EFFECT = "63e70a372911bcccd03643565d7af2cac296c2931868425722d83bc507520520"
SOTHO_TSWANA_COMPLETE_TRIGGER = "3d72d701402c106c5efd2c43bd302078bdbe0b18f091f2bd7e39280878e9464f"
SOTHO_TSWANA_RETAINED_FIELDS = "fab0ae82e4ccf971a1b00ebe3f10edf8c8640617c875d566c6b9918efce3ecf6"
# Basotho victory retains .310 and leaves nationhood to Potential JE activation.
BST_VICTORY_EFFECT = "1c1a3e3fb905dc6ad7c9b7b83ca6e6e4c5987cf04126e23139827b48fb15b1a9"
# Only the old active-marker removal becomes guarded route retirement.
ZPB_CRACKDOWN_EFFECTS = {
    "complete": "8ebaa596022a911e7cd7e6ebceb6d0d8502b76b7c82ed62c37bc85752b8eec34",
    "invalid": "57db60300299563229c67398e3eba1f69f8b2ad774f89dfe218062965bfa106b",
    "timeout": "326b0b04250fec9ac3d0dbe97210e3e62f1a5bbf1ea0d44a3876bcd0b207d5b3",
}
# The policy report replaces the old score chain and retains the other 1.15 fields.
RETIRED_CONSOLIDATION_FIELDS = "02f86461117848ff1b3e08bd8b3cdbe83f41b29e2f35f0456b39493a411509cb"
# The retired entry no longer writes a separate consolidation receipt.
RETIRED_CONSOLIDATION_COMPLETE_EFFECT = "c589bb0edbc0526e4208cbd0bb9f759682130186ccad3ceeed754e09a1e74720"
# The 4-Act Namibia survey rework updates only status_desc and on_monthly_pulse on je_sb_map_namibian_coast.
COASTAL_SURVEY_RETAINED_FIELDS = "48f6539b44dc070b6a794e4d289fb526bc91b3b46fdebb1feb6c85720b3b4912"
# Playtest polish: hide internal variable guards in je_sb_delagoa_route_to_sea preview,
# and hide terminal participant-removal cleanup in je_sb_imperial_confederation_scheme.
DELAGOA_RETAINED_FIELDS = "76d2e45ec270226fb26663fa11816fcff7a0a8820da1f01333859afc464445c4"
# Gaza starts before the intro, so pending acknowledgement no longer invalidates it.
GAZA_RETAINED_FIELDS = "6c4345fbb171373d67fb09e94a626c0af0ac2ec9e12cc92d9f25e068f4e96358"
GAZA_OUTCOMES = {
    # The seat tooltip now includes the wait after moving the court north.
    ("complete", "trigger_sha256"): "650f2ec7ec2ff2887a292292835325234fe24f785f02f14cf42db3942ad29eb9",
    ("fail", "trigger_sha256"): "a26013848ef9b5156b56a144e068b6f5282ac8eac9be16cc84ac680cb5236728",
    ("invalid", "trigger_sha256"): "e2699cf69f10e5e9a34978ab1b5cb5ac3ace23a96ff2f1ff83db9a44f9cf39d3",
}
# WP-B5 replaces the annual expansion button and the seventeen-region test
# with named constituent decisions and requires a verified early settlement.
CONFEDERAL_RETAINED_FIELDS = "8b60062d362a2a0bf9f319589fbd5d0f462b6373151acc41633f04f099d41fea"
CONFEDERAL_ROSTER_TRIGGER = "d652dafde641208f4884199c0631747e4967521848461cea01b9554fd17f4590"
IMPERIAL_CONFEDERATION_RETAINED_FIELDS = "5587dd8bc69ab6ba0bdbd22f6ff4017b7e8e3dafddbdc75ad0cfd58dce6367ba"
IMPERIAL_CONFEDERATION_OUTCOMES = {
    ("complete", "trigger_sha256"): "11178f5f0efcf7b55af0e588e8257df5a9a620af232d98c3fddb27dd06cee4a4",
    ("complete", "effect_sha256"): "4327532ebcc463f420fdab216703d52015d5e2c4ce43faadd58c4a935d79d444",
    ("fail", "trigger_sha256"): "33f9e3e829f0f08296206d8960b705d5585e32ca890c3e39fd387fc3c1ea3a2f",
    ("fail", "effect_sha256"): "049be8c6380939db8cda073ce136dd614db5c134f0554d46d3b62bc4b20284bb",
}
# Bechuanaland Corridor bilateral Boers-vs-Britain mode (hidden bar widget,
# dynamic status_desc, unblocked british_aligned outcomes, bilateral outcome trigger),
# British power-bloc victory highlight, and invalidation edge-case fixes.
BECHUANALAND_CORRIDOR_RETAINED_FIELDS = "d6a5b6e5fcb6dca8ca3ed7dc2fe6efa60537cc77aeab6132ed04709f1571e7d0"
BECHUANALAND_CORRIDOR_OUTCOMES = {
    # The current Warren reservation replaces the old British-alignment marker.
    ("complete", "trigger_sha256"): "d400ce677eac475fc624825bec6bdb97b16ece96af806c4ed3cdf8b0c00c1126",
    ("complete", "effect_sha256"): "f121d279ab6efe65b73270f279ad979649bfb366cd71ceba187ad2b01ba4e584",
    ("fail", "trigger_sha256"): "59e74fdb0b046338e442b56e4b0ba660cc339b07aae45b154eddef3c7c9d425a",
    ("fail", "event_outcome_desc_sha256"): "d675dfca3b941b53b497f2153be5e00ee18b64916551b4ce86e2b8aac0161fe8",
    ("invalid", "trigger_sha256"): "dd79170914d7d7af39692440780ced57d8e9e51b09fb973919e29e02acb277f2",
    ("invalid", "effect_sha256"): "631cf4bebe784ed58354cf9bc6a7d1c03d45b167185a6d1f491cb5bddfa989eb",
}
COASTAL_SURVEY_OUTCOMES = {
    ("complete", "effect_sha256"): "1416f16f609db3665cbcc207829b2bb9dfc75d965270697102fe40c7f97189a5",
    ("complete", "event_outcome_desc_sha256"): "bebca4527248e8bd11ccf05a8290d94aa46ec0272d8ab14a53732be068a9d0d4",
    ("invalid", "effect_sha256"): "b4a825b9ecc2c6d17a2e9fb65f040d0cb308e54d15ab5035d4d3e41ac0181c16",
    ("invalid", "trigger_sha256"): "04025796c1033673dd95345cf3e61e38bfaca4beab3040be402b039afa86b6d6",
}
# Guard container access in status_desc, keep settled participants through outcome delivery,
# and present DLC-style amaKhosi + uSuthu (with conditional Boer Commitment) outcomes.
ZULULAND_CHIEFDOMS_RETAINED_FIELDS = "54de32bfa653cddbd9af8fb0b66a5f6217845d819d4340cfa07a729ffa5d387e"
# The second successful Orange Free State journal opens the prestige event.
ORA_PRESTIGE_COMPLETION_EFFECTS = {
    'je_sb_griqualand_west_migrant_labour': '38f357a6b667d7b812bf4d7fce7c77bd685d00910d280ae9f87724a0bfa3fa9b',
    'je_sb_settle_drakensberg': '1baf333775f7c4c7581408cfb8426710ec2ae566378822f0ca8481b30aec52b7',
}
# Both unity entries require independent partners. Since 0.23.13 their own subjection only pauses them.
# The SAR name now determines Transvaal's prestige independently of Lydenburg.
TRANSVAAL_UNITY_RETAINED_FIELDS = "b26ade93bb27c7898e088aae370dfbfe46d37542b35f4c492312a5910be02d50"
TRANSVAAL_UNITY_OUTCOMES = {
    ("complete", "effect_sha256"): "5f9fc298304414d379a7f3cb77c9f0a6cb89c7ce0107732f5a2189f062d3b9a9",
    ("invalid", "trigger_sha256"): "d16896560a46c693f44e198f859c92db9a319d8cc38e8ea26955248b6618402e",
}
ZPB_UNITY_RETAINED_FIELDS = "04aa425b781cfd5e96db5509a5ad1467b7887ef4a6b0c73c90476f9c5a376389"
ZPB_UNITY_OUTCOMES = {
    ("complete", "effect_sha256"): "1f23a5a67ce9a43b167fd92efdd0c7c9eb587c9a0ae95cf6e9390ebdab3b0ff1",
    ("complete", "trigger_sha256"): "c1085c72207ebb8b35f053bd33a3307d6b5e6335407cf64ba8488a95ef9e48a1",
    ("invalid", "trigger_sha256"): "f193ee9880f56810cbe9a6b34d9046c725eb980a16cfc715fa491162f5cdc88c",
}
# The original Cape monthly sequence with only the two Internal Security factors removed.
CAPE_BALANCE_RETAINED_FIELDS = "b68d204c419a1ca5a68110d1fffd472715f255efe27cb32f616a807decb8b5a5"


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def definition(path, key):
    source = path.read_text(encoding='utf-8-sig')
    pattern = re.compile(r'^(?:(?:TRY_)?REPLACE:)?' + re.escape(key) + r'\s*=\s*\{', re.M)
    matches = top_level_matches(pattern, source)
    assert len(matches) == 1, key
    return statements(extract_braced_object(source, matches[0].start()))


def before_settler_primary_gate(nodes):
    """Diamond labour gained one eligibility gate in 0.23.11; every earlier field stays pinned."""
    gate = ('sb_has_anglo_african_or_boer_primary', '=', 'yes')
    moved = ('NOT', '=', [('p:x68B5E8.state.owner', '=', 'root')])
    result, found = [], 0
    for key, op, value in nodes:
        if (key, op, value) == gate or (key, value) == ('hidden_trigger', [gate]):
            found += 1
            continue
        if (key, value) == ('OR', [moved, (gate[0], '=', 'no')]):
            result.append(moved)
            found += 1
            continue
        if isinstance(value, list):
            value, inner = before_settler_primary_gate(value)
            found += inner
        result.append((key, op, value))
    return result, found


def settler_gate_paths(nodes, path=()):
    """Every place a gate stands, so that one cannot move while the count stays the same."""
    for index, (key, _, value) in enumerate(nodes):
        here = path + (key if key not in ('if', 'outcome') else f'{key}{sum(n[0] == key for n in nodes[:index])}',)
        if key == 'sb_has_anglo_african_or_boer_primary':
            yield '/'.join(path), value
        elif isinstance(value, list):
            yield from settler_gate_paths(value, here)


def before_culture_split(nodes):
    """Compare the unchanged 1.15 contracts after folding successor-aware predicates into their historical form."""
    previous = {
        'sb_has_boer_or_afrikaner_primary': 'country_has_primary_culture',
        'sb_is_republican_homeland': 'is_homeland',
        'sb_add_republican_homeland': 'add_homeland',
    }
    result = []
    for key, op, value in nodes:
        if key in previous and (op, value) == ('=', 'yes'):
            result.append((previous[key], '=', 'cu:boer'))
        elif key == 'custom_tooltip' and isinstance(value, list) and ('text', '=', 'sb_republican_settler_share_10_tt') in value:
            result.extend(before_culture_split([n for n in value if n[0] != 'text']))
        elif key == 'sb_republican_settler_share':
            result.append(('culture_percent_state', '=', [('target', '=', 'cu:boer'), ('value', op, value)]))
        else:
            result.append((key, op, before_culture_split(value) if isinstance(value, list) else value))
    return result


class JournalMigrationTests(unittest.TestCase):
    def test_every_authored_trigger_effect_and_nonterminal_contract_is_preserved(self):
        self.assertEqual(27, len(CONTRACTS['journals']))
        for record in CONTRACTS['journals']:
            if record.get('native_rebase'):
                continue
            with self.subTest(journal=record['key']):
                nodes = before_culture_split(definition(ROOT / record['file'], record['key']))
                if record['key'] == 'je_sb_griqualand_west_migrant_labour':
                    self.assertEqual([('possible', 'yes'), ('on_monthly_pulse/effect/if0/limit', 'yes'),
                                      ('on_monthly_pulse/effect/if1/limit', 'yes'), ('outcome0/trigger/hidden_trigger', 'yes'),
                                      ('outcome1/trigger/OR', 'no')], list(settler_gate_paths(nodes)))
                    nodes, gates = before_settler_primary_gate(nodes)
                    self.assertEqual(5, gates)
                self.assertEqual([('activation_description', '=', [('always', '=', 'yes')])],
                                 [n for n in nodes if n[0] == 'activation_description'])
                amendment = CHIEFDOMS_AMENDMENTS.get(record['key'])
                if amendment:
                    self.assertEqual(record['retained_fields_sha256'], amendment['prior_retained_fields_sha256'])
                retained_fields = amendment['retained_fields_sha256'] if amendment else record['retained_fields_sha256']
                if record['key'] == 'je_sb_consolidation_of_south_west_africa':
                    retained_fields = RETIRED_CONSOLIDATION_FIELDS
                elif record['key'] == 'je_sb_map_namibian_coast':
                    retained_fields = COASTAL_SURVEY_RETAINED_FIELDS
                elif record['key'] == 'je_sb_imperial_confederation_scheme':
                    retained_fields = IMPERIAL_CONFEDERATION_RETAINED_FIELDS
                elif record['key'] == 'je_sb_confederate_southern_africa':
                    retained_fields = CONFEDERAL_RETAINED_FIELDS
                elif record['key'] == 'je_sb_delagoa_route_to_sea':
                    retained_fields = DELAGOA_RETAINED_FIELDS
                elif record['key'] == 'je_sb_consolidating_gaza':
                    retained_fields = GAZA_RETAINED_FIELDS
                elif record['key'] == 'je_sb_great_trek':
                    retained_fields = FRONTIER_TREK_RETAINED_FIELDS
                elif record['key'] == 'je_sb_bechuanaland_corridor':
                    retained_fields = BECHUANALAND_CORRIDOR_RETAINED_FIELDS
                elif record['key'] == 'je_sb_zululand_chiefdoms':
                    retained_fields = ZULULAND_CHIEFDOMS_RETAINED_FIELDS
                elif record['key'] == 'je_sb_zpb_unity':
                    retained_fields = ZPB_UNITY_RETAINED_FIELDS
                elif record['key'] == 'je_sb_transvaal_unity':
                    retained_fields = TRANSVAAL_UNITY_RETAINED_FIELDS
                elif record['key'] == 'je_sb_sotho_tswana_nation':
                    # Potential visibility and, since 0.23.12, an unthemed group that the plain list
                    # shows are the only changes to the pre-port fields.
                    self.assertIn(('group', '=', 'je_group_foreign_affairs'), nodes)
                    nodes = [('group', '=', 'je_group_historical_content') if n[0] == 'group' else n for n in nodes]
                    self.assertEqual(retained_fields, digest([n for n in nodes if n[0] not in
                                     ('outcome', 'activation_description', 'is_shown_when_inactive')]))
                    retained_fields = SOTHO_TSWANA_RETAINED_FIELDS
                self.assertEqual(retained_fields,
                                 digest([n for n in nodes if n[0] not in ('outcome', 'activation_description')]))
                if record['key'] == 'je_sb_cape_politics':
                    # The authorised playtest correction splits this dispatcher
                    # into five previews. The captured dispatcher remains pinned
                    # here; test_1850_playtest_fixes executes both forms across
                    # overlapping conditions and compares ordered effects.
                    self.assertEqual(6, sum(k == 'outcome' for k, _, _ in nodes))
                    old = statements((ROOT / 'Docs/compatibility/evidence/1_15_0_playtest_1850_fixes_2026_11_07/cape_completion_before.txt').read_text())
                    nodes = [n for n in nodes if n[0] != 'outcome'] + [
                        ('outcome', '=', old), ('outcome', '=', outcome_nodes(nodes, 'invalid'))]
                if record['key'] == 'je_sb_zululand_chiefdoms':
                    outcomes = [v for k, _, v in nodes if k == 'outcome']
                    self.assertEqual(3, len(outcomes))
                    self.assertIn(('header', '=', 'je_sb_zululand_chiefdoms_amakhosi_header'), outcomes[0])
                    self.assertIn(('effect_header', '=', 'je_sb_zululand_chiefdoms_amakhosi_effects_header'), outcomes[0])
                    self.assertIn(('conclusion_desc', '=', 'je_sb_zululand_chiefdoms_amakhosi_conclusion'), outcomes[0])
                    self.assertIn(('header', '=', 'je_sb_zululand_chiefdoms_usuthu_header'), outcomes[1])
                    self.assertIn(('effect_header', '=', 'je_sb_zululand_chiefdoms_usuthu_effects_header'), outcomes[1])
                    self.assertIn(('conclusion_desc', '=', 'je_sb_zululand_chiefdoms_usuthu_conclusion'), outcomes[1])
                    usuthu_desc = dict((k, v) for k, _, v in outcomes[1])['event_outcome_desc']
                    self.assertIn('je_sb_zululand_chiefdoms_usuthu_boer_committed_outcome_tt', str(usuthu_desc))
                    self.assertIn('je_sb_zululand_chiefdoms_usuthu_outcome_tt', str(usuthu_desc))
                    reason = ('has_global_variable', '=', 'sb_chiefs_house_extinct_var')
                    zib_reason = ('c:NAL', '?=', [('has_variable', '=', 'sb_zululand_zibhebhu_victory_var')])
                    crown_reason = ('c:NAL', '?=', [('has_variable', '=', 'sb_zululand_crown_restored_victory_var')])
                    drop = [('NOT', '=', [reason]), ('NOT', '=', [zib_reason]), ('NOT', '=', [crown_reason])]
                    def prior_invalid(ns):
                        return [(k, op, prior_invalid(v) if isinstance(v, list) else v)
                                for k, op, v in ns if (k, op, v) not in drop]
                    nodes = [n for n in nodes if n[0] != 'outcome'] + [('outcome', '=', prior_invalid(outcomes[2]))]
                self.assertEqual(len(record['outcomes']), sum(n[0] == 'outcome' for n in nodes))
                self.assertEqual([outcome_nodes(nodes, e['kind']) for e in record['outcomes']], [v for k, _, v in nodes if k == 'outcome'])
                for expected in record['outcomes']:
                    fields = {k: v for k, _, v in outcome_nodes(nodes, expected['kind'])}
                    for key, value in expected.items():
                        if key.endswith('_sha256'):
                            field = key.removesuffix('_sha256')
                            if record['key'] == 'je_sb_map_namibian_coast':
                                value = COASTAL_SURVEY_OUTCOMES.get((expected['kind'], key), value)
                            elif (record['key'] == 'je_sb_consolidation_of_south_west_africa'
                                  and (expected['kind'], key) == ('complete', 'effect_sha256')):
                                value = RETIRED_CONSOLIDATION_COMPLETE_EFFECT
                            elif record['key'] == 'je_sb_imperial_confederation_scheme':
                                value = IMPERIAL_CONFEDERATION_OUTCOMES.get((expected['kind'], key), value)
                            elif record['key'] == 'je_sb_consolidating_gaza':
                                value = GAZA_OUTCOMES.get((expected['kind'], key), value)
                            elif record['key'] == 'je_sb_confederate_southern_africa' and field == 'trigger':
                                value = CONFEDERAL_ROSTER_TRIGGER
                            elif record['key'] == 'je_sb_confederate_southern_africa' and field == 'effect':
                                receipt = ('set_variable', '=', 'sb_federated_south_africa_var')
                                self.assertEqual(fields[field].count(receipt), 1)
                                self.assertEqual(value, digest([n for n in fields[field] if n != receipt]))
                                continue
                            elif record['key'] == 'je_sb_great_trek' and (expected['kind'], key) == ('invalid', 'trigger_sha256'):
                                value = FRONTIER_TREK_INVALID_TRIGGER
                            elif (record['key'] == 'je_sb_sotho_tswana_nation'
                                  and (expected['kind'], key) == ('complete', 'trigger_sha256')):
                                value = SOTHO_TSWANA_COMPLETE_TRIGGER
                            elif (record['key'] == 'je_sb_sotho_tswana_nation'
                                  and (expected['kind'], key) == ('complete', 'effect_sha256')):
                                value = SOTHO_TSWANA_COMPLETE_EFFECT
                            elif (record['key'] == 'je_sb_bst_ora_frontier'
                                  and (expected['kind'], key) == ('fail', 'effect_sha256')):
                                value = BST_VICTORY_EFFECT
                            elif record['key'] == 'je_sb_zpb_crackdown' and key == 'effect_sha256':
                                value = ZPB_CRACKDOWN_EFFECTS[expected['kind']]
                            elif record['key'] == 'je_sb_bechuanaland_corridor':
                                value = BECHUANALAND_CORRIDOR_OUTCOMES.get((expected['kind'], key), value)
                            elif record['key'] == 'je_sb_zpb_unity':
                                value = ZPB_UNITY_OUTCOMES.get((expected['kind'], key), value)
                            elif (record['key'] in ORA_PRESTIGE_COMPLETION_EFFECTS
                                  and (expected['kind'], key) == ('complete', 'effect_sha256')):
                                value = ORA_PRESTIGE_COMPLETION_EFFECTS[record['key']]
                            elif record['key'] == 'je_sb_transvaal_unity':
                                value = TRANSVAAL_UNITY_OUTCOMES.get((expected['kind'], key), value)
                            if record['key'] == 'je_sb_bst_ora_frontier' and expected['kind'] == 'complete':
                                if field == 'event_outcome_desc':
                                    self.assertNotIn(field, fields)  # Single-choice presentation, checked separately.
                                    continue
                                if field == 'effect':
                                    def without_preview(ns):
                                        return [(k, op, without_preview(v) if isinstance(v, list) else v)
                                                for k, op, v in ns if k != 'show_as_tooltip']
                                    self.assertEqual(value, digest(without_preview(fields[field])))
                                    continue
                            if record['key'] == 'je_sb_natal_indenture_program_v2' and expected['kind'] == 'complete' and field == 'effect':
                                # Completion discloses Indentured Indian Status removal while hiding raw cost removals inside hidden_effect.
                                self.assertEqual(2, len(fields[field]))
                                self.assertEqual('if', fields[field][0][0])
                                self.assertIn(('custom_tooltip', '=', 'sb_natal_indenture_complete_removes_status_tt'), fields[field][0][2])
                                self.assertEqual('hidden_effect', fields[field][1][0])
                                self.assertEqual(value, digest(fields[field][1][2]))
                                continue
                            self.assertEqual(value, digest(fields[field]), (record['key'], expected['kind'], key))
                        elif key in ('header', 'effect_header'):
                            self.assertEqual(value, fields[key])

    def test_sotho_tswana_nation_activates_only_through_its_potential_entry(self):
        journal = ROOT / 'common/journal_entries/1-07_sb_bst_frontier.txt'
        for path in (journal, ROOT / 'common/on_actions/sb_bst_on_actions.txt'):
            source = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig'))
            self.assertNotRegex(source, r'\badd_journal_entry\s*=\s*\{[^{}]*\btype\s*=\s*je_sb_sotho_tswana_nation\b')
        nation = definition(journal, 'je_sb_sotho_tswana_nation')
        for key in ('is_shown_when_inactive', 'possible'):
            self.assertIn(('country_definition', '=', 'cd:BST'), next(v for k, _, v in nation if k == key))
        victory = outcome_nodes(definition(journal, 'je_sb_bst_ora_frontier'), 'fail')
        self.assertEqual(['sb_bst_frontier.310'], [v for k, _, v in walk(victory) if k == 'id'])

    def test_no_legacy_callbacks_and_every_outcome_has_required_shape(self):
        legacy = {'complete', 'fail', 'invalid', 'on_complete', 'on_fail', 'on_invalid', 'on_timeout',
                  'custom_completion_header', 'custom_failure_header', 'custom_on_completion_header', 'custom_on_failure_header',
                  'event_outcome_completed_desc', 'event_outcome_failed_desc'}
        for record in CONTRACTS['journals']:
            nodes = definition(ROOT / record['file'], record['key'])
            self.assertIn('activation_description', [k for k, _, _ in nodes], record['key'])
            self.assertFalse(legacy.intersection(k for k, _, _ in nodes), record['key'])
            for key, _, value in nodes:
                if key != 'outcome':
                    continue
                fields = {k: v for k, _, v in value}
                flags = {k for k, _, _ in fields.get('flags', [])}
                self.assertIn('conclusion_desc', fields)
                self.assertIn('effect', fields)
                if 'timeout' in flags:
                    self.assertNotIn('trigger', fields)
                else:
                    self.assertIn('trigger', fields)
                if 'invalid_outcome' in flags:
                    self.assertIn('hidden', flags)
                if 'hidden' not in flags:
                    self.assertIn('header', fields)
                    self.assertIn('effect_header', fields)

    def test_shared_corridor_settles_once_and_institutions_only_invalidate(self):
        corridor = definition(ROOT / 'common/journal_entries/1-11_sb_bechuanaland_corridor.txt', 'je_sb_bechuanaland_corridor')
        for kind in ('complete', 'fail', 'invalid'):
            self.assertNotIn('effect_all_involved', {k for k, _, _ in outcome_nodes(corridor, kind)})
        zulu = definition(ROOT / 'common/journal_entries/1-03_sb_zulu_kingdom.txt', 'je_sb_zulu_kingdom')
        self.assertEqual(1, sum(k == 'outcome' for k, _, _ in zulu))
        self.assertTrue(outcome_nodes(zulu, 'invalid'))

    def test_bar_arithmetic_and_order_are_unchanged(self):
        styling = {'double_sided_bad', 'progress_texture', 'background_texture', 'glow_texture', 'glow_line_texture', 'marker'}
        self.assertEqual(4, sum(r['custom'] for r in CONTRACTS['bars']))
        for record in CONTRACTS['bars']:
            nodes = definition(ROOT / record['file'], record['key'])
            retained_fields = record['retained_fields_sha256']
            if record['key'] == 'sb_cape_balance_bar':
                retained_fields = CAPE_BALANCE_RETAINED_FIELDS
                # Compare the native first-match chains against the original if/else_if
                # contract, including every limit, sign, label, amount and position.
                monthly = next(v for k, _, v in nodes if k == 'monthly_progress')
                original = []
                # The retired and elected bureaucracy laws cannot be active together.
                elected = [('has_law', '=', 'law_type:law_elected_bureaucrats')]
                for key, op, branch in monthly:
                    if key in ('if', 'else_if'):
                        original.append((key, op, branch))
                        continue
                    self.assertEqual('progress_condition', key)
                    kind = 'else_if' if branch[0] == ('limit', '=', elected) else 'if'
                    while True:
                        original.append((kind, op, branch[:2]))
                        if len(branch) == 2:
                            break
                        (fallback,) = branch[2:]
                        self.assertEqual('else', fallback[0])
                        kind, op, branch = 'else_if', fallback[1], fallback[2]
                monthly[:] = original
            if record['key'] == 'sb_zululand_chiefdom_balance_bar':
                # 12 November: activism is a single red fill in both the full JE
                # and CMF outliner. Keep the historical arithmetic contract.
                self.assertIn(('default_bad', '=', 'yes'), nodes)
                self.assertFalse(styling.intersection(k for k, _, _ in nodes))
                nodes.remove(('default_bad', '=', 'yes'))
                widget = (ROOT / 'gui/sb_zululand_chiefdoms_progress_bars.gui').read_text()
                self.assertIn('visible = "[ScriptedProgressBar.IsDefaultBad]"', widget)
                self.assertNotIn('ScriptedProgressBar.IsDynamic', widget)
            if record['key'] == 'sb_firearms_adoption_bar':
                # Weekly market-supply progress mirrors on_weekly_pulse (+60/260) so native
                # bar tooltips report live progress instead of "No progress currently".
                weekly = [n for n in nodes if n[0] == 'weekly_progress']
                self.assertEqual(1, len(weekly))
                nodes = [n for n in nodes if n[0] != 'weekly_progress']
            if record['key'] == 'sb_bechuanaland_boer_swa_influence_bar':
                # Actor-named monthly_progress hover lines also guard on global actor scopes
                # so blank country names can never appear if an actor drops out between ticks.
                guard = [
                    ('has_global_variable', '=', 'sb_bechuanaland_boer_actor_global_scope'),
                    ('has_global_variable', '=', 'sb_bechuanaland_swa_overlord_global_scope'),
                ]
                def strip_hover_guards(ns):
                    return [(k, op, strip_hover_guards(v) if isinstance(v, list) else v)
                            for k, op, v in ns if (k, op, v) not in guard]
                nodes = strip_hover_guards(nodes)
            self.assertEqual(retained_fields, digest([n for n in nodes if n[0] not in styling]), record['key'])
            fields = {k: v for k, _, v in nodes}
            self.assertNotIn('double_sided_bad', fields)
            if record['custom'] and record['key'] != 'sb_zululand_chiefdom_balance_bar':
                self.assertEqual('yes', fields['marker'])
                if GAME:
                    for key in ('progress_texture', 'background_texture', 'glow_texture', 'glow_line_texture'):
                        self.assertTrue((GAME / fields[key].strip('"')).is_file(), fields[key])

    @unittest.skipUnless(GAME, 'requires installed Vanilla')
    def test_monarchy_is_current_native_except_the_two_boer_guards(self):
        native = definition(GAME / 'common/journal_entries/00_abolish_monarchy.txt', 'je_abolish_monarchy')
        sb = definition(ROOT / 'common/journal_entries/zz_sb_abolish_monarchy_override.txt', 'je_abolish_monarchy')
        sb.remove(('possible', '=', [('NOT', '=', [('sb_has_boer_or_afrikaner_primary', '=', 'yes')])]))
        invalid = outcome_nodes(sb, 'invalid')
        trigger = next(v for k, _, v in invalid if k == 'trigger')
        self.assertEqual('OR', trigger[0][0])
        self.assertEqual(('sb_has_boer_or_afrikaner_primary', '=', 'yes'), trigger[0][2][0])
        trigger[:] = trigger[0][2][1:]
        self.assertEqual(native, sb)

    def test_bechuanaland_dynamic_bar_has_effective_cmf_fallback(self):
        cmf = (ROOT.parent / 'Community Mod Framework/gui/com_gui_progressbars.gui').read_text(encoding='utf-8-sig')
        for name in ('com_journal_entry_progress_bars', 'com_journal_outliner_progress_bars'):
            with self.subTest(renderer=name):
                renderer = extract_braced_object(cmf, cmf.index(f'type {name} ='))
                fallback = re.search(r'container\s*=\s*\{\s*visible\s*=\s*"\[Not\(ComProgressBar.IsSet\)\]"', renderer)
                self.assertIsNotNone(fallback)
                native = extract_braced_object(renderer, fallback.start())
                self.assertEqual(1, native.count('scripted_progressbar_dynamic = {'))
                self.assertIn('visible = "[ScriptedProgressBar.IsDynamic]"', native)
                dynamic = extract_braced_object(native, native.index('scripted_progressbar_dynamic = {'))
                self.assertIn('ScriptedProgressBar.GetPeriodicProgressBreakdown', dynamic)
                styled = extract_braced_object(renderer, renderer.index('com_progressbar_dynamic = {'))
                self.assertIn('And(ScriptedProgressBar.IsDynamic, Not(ComProgressBarBaseColor.IsSet))', styled)
        self.assertNotIn('ScriptedProgressBar.IsDoubleSidedBad', (ROOT / 'gui/sb_zululand_chiefdoms_progress_bars.gui').read_text())


def script_blocks(root, folder):
    for path in sorted((root / 'common' / folder).rglob('*.txt')):
        source = path.read_text(encoding='utf-8-sig')
        for key, _, nodes in statements('file = {\n' + source + '\n}'):
            if isinstance(nodes, list):
                yield key.split(':')[-1], nodes


def english(root):
    entries = {}
    line = re.compile(r'^[ \t]*([\w.-]+):\d*[ \t]*"(.*?)"[ \t]*(?:#.*)?$', re.M)
    for path in sorted((root / 'localization/english').rglob('*.yml')):
        entries.update(line.findall(path.read_text(encoding='utf-8-sig')))
    return entries


class JournalPresentationTests(unittest.TestCase):
    reference = re.compile(r'\$([\w.-]+)(?:\|[^$]+)?\$')

    @classmethod
    def setUpClass(cls):
        cls.sb = english(ROOT)
        vanilla = english(GAME) if GAME else {}
        cls.loc = vanilla | cls.sb
        cls.header_loc = vanilla | english(DEFAULT_CMF_ROOT) | cls.sb
        cls.custom = dict(script_blocks(ROOT, 'customizable_localization'))
        cls.modifiers = {key for root in (ROOT, GAME) if root for key, _ in script_blocks(root, 'static_modifiers')}
        cls.headers, cls.descriptions = [], []
        for journal, nodes in script_blocks(ROOT, 'journal_entries'):
            for field, _, block in walk(nodes):
                if field == 'outcome':
                    cls.headers.extend((journal, key.strip('"')) for k, _, key in block if k == 'header')
                elif field == 'event_outcome_desc':
                    cls.descriptions.extend((journal, key.strip('"')) for k, _, key in walk(block)
                                            if k == 'desc' and isinstance(key, str))

    def check_header(self, key):
        self.assertNotRegex(key, r'\.\d+\.t$')
        text = self.header_loc.get(key)
        if not GAME and text is None and key in ('je_standard_completion_header', 'je_standard_failure_header',
                                                 'JOURNAL_ENTRY_TIMEOUT'):
            return
        self.assertIsNotNone(text, key)
        custom = re.findall(r"GetCustom\('([\w.-]+)'\)", text)
        if custom:
            for name in custom:
                branches = [v for k, _, v in walk(self.custom.get(name, [])) if k == 'localization_key']
                self.assertTrue(branches, name)
                for branch in branches:
                    self.check_header(branch.strip('"'))
            return
        self.assertRegex(text, r'#(?:b|bold|title)\b', key)
        if key != 'JOURNAL_ENTRY_TIMEOUT' or key in self.sb:
            # Vanilla closes #title after the line break. SB also uses the reverse order.
            self.assertRegex(text, r'\\n(?:#!)*$', key)

    def test_outcome_headers_are_bold_and_separate_from_the_checklist(self):
        self.assertTrue(self.headers)
        for journal, key in self.headers:
            with self.subTest(journal=journal, header=key):
                self.check_header(key)

    def expand(self, key, parents=()):
        self.assertNotIn(key, parents)
        text = self.loc.get(key)
        self.assertIsNotNone(text, key)

        def replace(match):
            ref = match[1]
            # Keep modifier labels intact so the hover must describe the displayed modifier.
            if ref in self.sb and ref not in self.modifiers:
                return self.expand(ref, parents + (key,))
            if GAME and not ref.isupper():
                self.assertTrue(ref in self.loc, f'{key}: missing localisation for {ref}')
            return match[0]

        return self.reference.sub(replace, text)

    def test_outcome_descriptions_link_countries_and_matching_static_modifiers(self):
        prefix = '#tooltippable;tooltip:[GetPlayer.GetTooltipTag],'
        wrapper = re.compile(re.escape(prefix) + r'([\w.-]+)\s+(.+?)#!')
        getter = re.compile(r"\[GetStaticModifier\('([\w.-]+)'\)\.(GetName|GetDesc)(?:\|[^]]+)?\]")

        def check_tooltip(match):
            key, label = match.groups()
            calls = getter.findall(self.expand(key))
            self.assertTrue(calls, key)
            modifier = calls[0][0]
            self.assertEqual({(modifier, 'GetName'), (modifier, 'GetDesc')}, set(calls), key)
            if GAME or modifier != 'modifier_failed_expedition':
                self.assertTrue(modifier in self.modifiers, f'{key}: unknown static modifier {modifier}')
            for displayed in self.reference.findall(label) + [m for m, _ in getter.findall(label)]:
                self.assertEqual(modifier, displayed, key)
            return ''

        self.assertTrue(self.descriptions)
        for journal, key in self.descriptions:
            with self.subTest(journal=journal, description=key):
                if not GAME and key == 'event_effects_1848.2_tt' and key not in self.sb:
                    continue
                text = self.expand(key)
                if key == 'event_effects_sb_gaza.090_tt':
                    self.assertIn(prefix + 'sb_gaza_shared_court_tt $sb_gaza_shared_court$#!', text)
                    self.assertIn(prefix + 'sb_gaza_nguni_assimilation_drive_tt $sb_gaza_nguni_assimilation_drive$#!', text)
                self.assertNotRegex(text, r'\[ROOT\.GetCountry\.Get(?:NameNoFormatting|AdjectiveNoFormatting|NameNoFlag)\b')
                bare = wrapper.sub(check_tooltip, text)
                self.assertNotIn(prefix, bare)
                self.assertFalse([mod for mod, call in getter.findall(bare) if call == 'GetName'])
                self.assertFalse(self.modifiers.intersection(self.reference.findall(bare)))


if __name__ == '__main__':
    unittest.main()
