"""Full native-body parity around the narrow SB compatibility additions."""
from pathlib import Path
import re
import unittest

from tools.check_override_inventory import extract_braced_object, find_object
from tools.validate import find_game_root
from tests.test_usuthu_movement_contest import parse

ROOT = Path(__file__).resolve().parents[1]
GAME = find_game_root(None)


@unittest.skipIf(GAME is None, "installed Vanilla sources unavailable")
class OverlayContracts(unittest.TestCase):
    def test_journal_panels_require_a_country_before_cmf_queries_groups_and_buttons(self):
        hud = (GAME / 'gui/ingame_hud.gui').read_text(encoding='utf-8-sig')
        cmf = ROOT.parent / 'Community Mod Framework/gui'
        detail = (cmf / 'com_gui_journal_entry.gui').read_text(encoding='utf-8-sig')
        overview = (cmf / 'com_gui_journal.gui').read_text(encoding='utf-8-sig')
        self.assertIn('using = information_panels\n', hud)
        self.assertIn('GuiScope.SetRoot(AccessPlayer.MakeScope)', detail)
        self.assertIn('datamodel = "[JournalEntry.GetScriptedButtons]"', detail)
        self.assertIn("ComJournalGroupSGui('com_international_organization_journal_entry_group_sgui')", overview)

        header = 'template information_panels {'
        native = extract_braced_object(hud, hud.index(header))
        overlay = (ROOT / 'gui/zzz_sb_journal_entry_panel.gui').read_text(encoding='utf-8-sig')
        panel = extract_braced_object(overlay, overlay.index(header))
        guard = extract_braced_object(panel, panel.index('hbox = {'))
        self.assertIn('visible = "[AccessPlayer.IsValid]"', guard)
        panels = 'journal_entry_panel = {}\n\tjournal_panel = {}'
        self.assertIn(panels.replace('\n\t', '\n\t\t'), guard)
        self.assertEqual(native, panel.replace(guard, panels))

    def test_shared_outliner_row_keeps_cmf_spacing_and_sb_bar_visibility(self):
        source = (ROOT / 'gui/zzz_sb_international_situation_outliner.gui').read_text(encoding='utf-8-sig')
        cmf = (ROOT.parent / 'Community Mod Framework/gui/00_com_outliner_ongoing_types.gui').read_text(encoding='utf-8-sig')
        header = 'type com_outliner_entry = journal_entry'
        self.assertEqual([header], re.findall(r'\btype\s+\w+\s*=\s*\w+', source))
        actual = extract_braced_object(source, source.index(header))
        expected = extract_braced_object(cmf, cmf.index(header))
        spacing = 'blockoverride "progressbars_spacing" { spacing = 6 }'
        bar_visibility = (
            'visible = "[And( Not( IsDataModelEmpty( JournalEntry.GetScriptedProgressBars ) ), '
            "Not( JournalEntry.MakeScope.Var('sb_bechuanaland_hide_influence_bar_var').IsSet ) )]\""
        )
        cmf_bar_visibility = 'visible = "[Not( IsDataModelEmpty( JournalEntry.GetScriptedProgressBars ) )]"'
        self.assertEqual(1, actual.count(spacing))
        self.assertEqual(1, actual.count(bar_visibility))
        # Both the visibility expression and native action-count text query scripted buttons.
        guard = 'blockoverride "flowcontainer_properties" {\n\t\t\tvisible = "[AccessPlayer.IsValid]"'
        self.assertIn(guard, actual)
        actual = actual.replace(guard, 'blockoverride "flowcontainer_properties" {')
        expected, count = re.subn(
            r'blockoverride "progressbars_spacing"\s*\{\s*spacing = 6\s*\}', spacing, expected
        )
        self.assertEqual(1, count)
        self.assertEqual(expected, actual.replace(bar_visibility, cmf_bar_visibility))
        organization = "ComJournalEntryGroupSGui('com_international_organization_journal_entry_group_sgui')"
        situation = "ComJournalEntryGroupSGui('com_international_situation_journal_entry_group_sgui')"
        placements = {
            'outliner_journal_entries': (f'Not({organization})', f'Not({situation})'),
            'com_outliner_international_situations_container': (f'Not({organization})', situation),
            'com_outliner_international_organization_entries_container': (organization, f'Not({situation})'),
        }
        for container, (org_filter, situation_filter) in placements.items():
            with self.subTest(container=container):
                body = extract_braced_object(cmf, cmf.index(f'type {container} ='))
                call = 'com_outliner_entry = {'
                self.assertEqual(1, body.count(call))
                row = extract_braced_object(body, body.index(call))
                visibility = f'And4(JournalEntry.IsValid,JournalEntry.IsPinnedInOutliner,{org_filter},{situation_filter})'
                self.assertIn(f'visible="[{visibility}]"', ''.join(row.split()))
                self.assertNotIn('progressbars_spacing', row)
        native = (GAME / 'gui/outliner_ongoing_types.gui').read_text(encoding='utf-8-sig')
        native = extract_braced_object(native, native.index('type outliner_journal_entry ='))
        self.assertRegex(native, r'blockoverride "progressbars_spacing"\s*\{\s*spacing = 6\s*\}')

    def test_frontier_colonisation_preserves_both_native_enactment_hooks(self):
        native = find_object((GAME / "common/laws/01_colonial_affairs.txt").read_text(encoding="utf-8-sig"), "law_frontier_colonization")
        body = find_object((ROOT / "common/laws/00_sb_governance_principles.txt").read_text(encoding="utf-8-sig"), "law_frontier_colonization", directive="REPLACE")
        branch = re.search(r"AND\s*=\s*\{\s*sb_has_boer_or_afrikaner_primary\s*=\s*yes", body)
        self.assertIsNotNone(branch)
        delta = extract_braced_object(body, branch.start())
        for tag in ("TRN", "ZPB", "LYD", "NAL"):
            self.assertIn(f"cd:{tag}", delta)
        body = body.replace(delta, "", 1).replace("REPLACE:", "", 1)
        self.assertEqual(parse(native), parse(body))

    def test_social_mobility_preserves_native_country_gate_and_ai(self):
        # Egalitarianism is the only difference in either form of the decree.
        for key in ("decree_promote_social_mobility", "decree_promote_social_mobility_tsarpoints"):
            with self.subTest(decree=key):
                native = find_object((GAME / "common/decrees/00_decree.txt").read_text(encoding="utf-8-sig"), key)
                body = find_object((ROOT / "common/decrees/zz_sb_institutions_social_mobility.txt").read_text(encoding="utf-8-sig"), key, directive="REPLACE")
                body, count = re.subn(r"unlocking_technologies\s*=\s*\{\s*egalitarianism\s*\}", "", body)
                self.assertEqual(1, count)
                # A nested block of the same name would not unlock the decree.
                self.assertRegex(find_object((ROOT / "common/decrees/zz_sb_institutions_social_mobility.txt").read_text(encoding="utf-8-sig"),
                                             key, directive="REPLACE"), r"(?m)^(?:\t| )unlocking_technologies")
                self.assertEqual(parse(re.sub(r"unlocking_technologies\s*=\s*\{[^}]*\}", "", native)), parse(body.removeprefix("REPLACE:")))


if __name__ == "__main__":
    unittest.main()
