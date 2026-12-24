"""Check formation requirements, founding events and country-scoped subject labels offline."""
import re
import unittest

from tests.test_nguni_formation import JE
from tests.test_sotho_tswana_formation import FormationRuntime, JOURNAL
from tests.test_v022b_pillars_1_to_3 import direct, nested
from tests.test_zulu_court_politics import definitions, with_parameters
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import CMF, GAME, ROOT, statements


def localisation(root=ROOT):
    entries = {}
    for path in sorted((root / 'localization/english').rglob('*.yml')):
        entries.update(re.findall(r'^\s*([\w.\-]+):\d*\s*"(.*)"', path.read_text(encoding='utf-8-sig'), re.M))

    def expand(text):  # One line can quote another.
        return re.sub(r'\$(sb_[\w.]+)\$', lambda m: expand(entries[m[1]]) if m[1] in entries else m[0], text)
    return {key: expand(text) for key, text in entries.items()}


def reading_length(text):
    """Roughly what the player reads. Formatting goes and every name counts as twelve letters."""
    text = re.sub(r'#tooltippable;tooltip:\S+ ', '', text)
    text = re.sub(r"\[[^\]]*\]|\$[\w.]+\$", 'x' * 12, text)
    return len(re.sub(r'#(?:indent_newline:\d+|\w+) |#!', '', text))


def exposed_checks(nodes, triggers, path=()):
    for key, _, value in nodes:
        # A trigger_if limit only picks which requirement is shown.
        if key in ('custom_tooltip', 'hidden_trigger') or key == 'limit' and path[-1:] == ('trigger_if',):
            continue
        if (key.split('.')[-1] in ('has_variable', 'has_global_variable', 'container_exists')
                or 'var:' in key or isinstance(value, str) and 'var:' in value):
            yield ' -> '.join((*path, key))
        if key in triggers:
            if key in path:
                raise AssertionError(f'Recursive scripted trigger: {key}')
            body = triggers[key]
            if isinstance(value, list):
                body = with_parameters(body, value)
            yield from exposed_checks(body, triggers, (*path, key))
        elif isinstance(value, list):
            yield from exposed_checks(value, triggers, (*path, key))


class FormationTooltipTests(unittest.TestCase):
    def test_no_exposed_checks_in_formations_or_journal_outcomes(self):
        triggers = {}
        for root in (GAME, CMF, ROOT):
            if root:
                for path in sorted((root / 'common/scripted_triggers').rglob('*.txt')):
                    source = path.read_text(encoding='utf-8-sig')
                    for name, _, body in statements('triggers = {\n' + source + '\n}'):
                        if isinstance(body, list):
                            triggers[name.split(':')[-1]] = body
        formations = definitions('common/country_formation/sb_formable_countries.txt')
        formations.update(definitions('common/country_formation/sb_mza_union.txt'))
        self.assertLessEqual({'NGN', 'STA', 'MZA', 'AZA'}, set(formations))
        for tag, formation in formations.items():
            for possible in direct(formation, 'possible'):
                self.assertEqual([], list(exposed_checks(possible, triggers)), tag)
        for tag, journal in (('STA', JOURNAL), ('NGN', JE)):
            for outcome in direct(journal, 'outcome'):
                for trigger in direct(outcome, 'trigger'):
                    self.assertEqual([], list(exposed_checks(trigger, triggers)), tag)

    def test_consequences_stay_out_of_mzansi_requirements_and_short_in_azanias(self):
        def tooltips(source, name):
            body = definitions(f'common/scripted_triggers/{source}.txt')[name]
            return [(field(tip, 'text'), ('always', '=', 'yes') in tip) for tip in direct(body, 'custom_tooltip')]
        self.assertFalse([text for text, always in tooltips('sb_mza_union', 'sb_mza_can_form') if always])
        journal = definitions('common/journal_entries/sb_mza_union.txt')['je_sb_mza_union']
        conclusion = field(direct(journal, 'outcome')[0], 'conclusion_desc')
        text = localisation()
        self.assertIn(text['sb_mza_union_effects_tt'], text[conclusion])
        azania = tooltips('sb_azania_triggers', 'sb_aza_can_form')
        self.assertEqual(['sb_aza_form_tt'], [key for key, always in azania if always])
        self.assertLessEqual({'sb_aza_culture_tt', 'sb_aza_land_tt'}, {key for key, _ in azania})
        lines = text['sb_aza_form_tt'].split('\\n')
        self.assertEqual(2, len(lines))
        # The warning reads the same before the founding as in the event that reports it.
        self.assertEqual(text['sb_aza_backlash_tt'], lines[1])
        self.assertIn('#n 100#!', lines[1])

    def test_requirement_rows_stay_short(self):
        text = localisation()
        triggers = {**definitions('common/scripted_triggers/sb_mza_union.txt'),
                    **definitions('common/scripted_triggers/sb_azania_triggers.txt')}
        formations = definitions('common/country_formation/sb_formable_countries.txt')
        rows = {'NGN': formations['NGN'], 'STA': formations['STA'], 'AZA': triggers['sb_aza_can_form'],
                'MZA': triggers['sb_mza_can_form'] + triggers['sb_mza_union_requirements'] + triggers['sb_mza_core_footholds']}
        for tag, nodes in rows.items():
            keys = {field(row, 'text') for row in nested(nodes, 'custom_tooltip')}
            self.assertGreater(len(keys), 4, tag)
            for key in keys:
                for line in text[key].split('\\n'):
                    self.assertLessEqual(reading_length(line), 130, key)

    def test_hover_details_exist_and_need_no_script_context(self):
        # A hover opened from inside another tooltip has no ROOT, SCOPE or THIS (UI-03).
        text = localisation()
        anchors = {key for value in text.values() for key in re.findall(r'#tooltippable;tooltip:([\w.\-]+) ', value)}
        self.assertLessEqual({'sb_nguni_peoples_tt', 'sb_nguni_outside_fold_tt', 'sb_mza_land_tt',
                              'sb_mza_conversion_rates_tt', 'sb_aza_backlash_detail_tt'}, anchors)
        for key in sorted(anchors):
            self.assertIn(key, text)
            self.assertNotRegex(text[key], r'\b(?:ROOT|SCOPE|THIS|PREV)\b', key)

    def test_a_founding_already_applied_is_only_reported(self):
        # Mzansi and Azania take effect when the tag changes, but the popup can stay open for months.
        union = definitions('common/scripted_effects/sb_mza_union.txt')['sb_mza_synthesis']
        founding = field(block('events/sb_azania_events.txt', 'sb_aza.001'), 'immediate')
        native = {'add_modifier', 'activate_law', 'create_political_movement'}
        for path, event, applied, lines, extra in (
                ('events/sb_formation_events.txt', 'sb_formation.040', union,
                 ['sb_mza_union_claims_tt', 'sb_mza_union_culture_tt', 'sb_mza_union_conversion_tt'],
                 {'sb_mza_replaced_bonus': ['sb_mza_replaced_bonus_tt'], 'sb_mza_new_prestige': []}),
                ('events/sb_azania_events.txt', 'sb_aza.001', founding,
                 ['sb_aza_homelands_tt', 'sb_aza_backlash_tt'], {'sb_aza_new_law': []})):
            with self.subTest(event=event):
                option, = direct(block(path, event), 'option')
                branches = {field(field(branch, 'limit'), 'exists').removeprefix('scope:'): branch
                            for branch in direct(option, 'if')}
                shown = lambda nodes: [effect for tip in direct(nodes, 'show_as_tooltip') for effect in tip]
                # Every native effect of the founding is shown once, on its own terms, and nothing else is.
                self.assertEqual([node for node in applied if node[0] in native], shown(option))
                saved = {field(branch, 'save_scope_as'): [node for node in branch if node[0] in native]
                         for branch in direct(applied, 'if') if direct(branch, 'save_scope_as')}
                self.assertEqual(saved, {scope: shown(branch) for scope, branch in branches.items()})
                self.assertEqual(lines, direct(option, 'custom_tooltip'))
                self.assertEqual(extra, {scope: direct(branch, 'custom_tooltip') for scope, branch in branches.items()})
                for nodes, frame in ((option, {'name', 'default_option', 'if'}), *((b, {'limit'}) for b in branches.values())):
                    self.assertLessEqual({key for key, _, _ in nodes}, {'show_as_tooltip', 'custom_tooltip'} | frame)

    def test_founding_claims_in_the_events_match_the_claims_made(self):
        text = localisation()
        for path, effect, line, ours in (
                ('sb_nguni_effects', 'sb_nguni_apply_formation_inheritance', 'sb_ngn_founding_claims_tt', {'STATE_ZULULAND'}),
                ('sb_mza_union', 'sb_mza_complete_union', 'sb_mza_union_claims_tt', set())):
            nodes = definitions(f'common/scripted_effects/{path}.txt')[effect]
            made = {key[2:] for body in (nodes, *direct(nodes, 'if')) for key, _, value in body
                    if key.startswith('s:STATE_') and direct(value, 'add_claim')}
            self.assertEqual(made - ours, set(re.findall(r'\$(STATE_\w+)\$', text[line])))
        # A Maseko subject brings the claim on Zambezia even when we hold nothing there.
        self.assertIn('Maseko', text['sb_ngn_founding_claims_tt'].split('$STATE_ZAMBEZIA$')[1])

    def test_guard_follows_nested_helpers_and_stops_at_tooltip_boundaries(self):
        triggers = {
            'outer': statements('outer = { NOT = { inner = yes } }'),
            'inner': statements("""inner = {
                has_global_variable = pending
                container_exists = state
                var:progress >= 1
                exists = root.var:client
                custom_tooltip = { text = condition_tt has_variable = covered }
            }"""),
        }
        source = statements("""possible = {
            has_variable = pending
            outer = no
            hidden_trigger = { outer = yes }
            custom_tooltip = { text = covered_tt outer = yes }
        }""")
        self.assertEqual(['has_variable', 'outer -> NOT -> inner -> has_global_variable',
                          'outer -> NOT -> inner -> container_exists', 'outer -> NOT -> inner -> var:progress',
                          'outer -> NOT -> inner -> exists'], list(exposed_checks(source, triggers)))

    def test_subject_labels_follow_the_founders_recognition(self):
        selectors = definitions('common/customizable_localization/sb_formation_custom_loc.txt')
        rt = FormationRuntime()
        for recognition, level_one, initial in (('recognized', 'puppet', 'protectorate'),
                                                 ('unrecognized', 'vassal', 'tributary')):
            country = rt.bst(recognition)
            for prefix, expected in (('sb_level_one_subject_', level_one), ('sb_initial_client_subject_', initial)):
                selector = selectors[prefix + 'concept']
                self.assertEqual('country', field(selector, 'type'))
                choice = next(row for row in direct(selector, 'text')
                              if all(rt.condition(gate, country) for gate in direct(row, 'trigger')))
                self.assertEqual(prefix + expected, field(choice, 'localization_key'))
