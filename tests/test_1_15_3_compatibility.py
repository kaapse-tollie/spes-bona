"""Release evidence and effective Vanilla, CMF and SB definitions for 1.15.3."""
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest

from tests.test_zulu_institutions_laws import child, read, statements
from tools import check_1_15_3_target as target, cmf_patch
from tools.check_override_inventory import extract_braced_object, find_object
from tools.validate import CMF_ID, find_game_root

ROOT = Path(__file__).resolve().parents[1]
GAME = find_game_root(None)
CMF = ROOT.parent / "Community Mod Framework"
COVERAGE = json.loads((target.OUTPUT.parent / "coverage_review.json").read_bytes())


def political_strength(law):
    return [row for row in statements(child(law, "modifier")) if "_pol_str_" in row[0]]


def history_blocks(root):
    states = find_object(read(root, "common/history/states/00_states.txt"), "STATES")
    return {
        match[2]: extract_braced_object(states, match.start(1))
        for match in re.finditer(r"(?m)^\s*(s:(STATE_\w+))\s*=\s*\{", states)
    }


class DepotTests(unittest.TestCase):
    def test_release_metadata_and_reviewed_manifest_identify_the_same_target(self):
        report = json.loads(target.OUTPUT.read_bytes())
        self.assertEqual(target.depot._manifest_summary(target.OLD), report["old_manifest"])
        self.assertEqual(target.depot._manifest_summary(target.NEW), report["new_manifest"])
        self.assertEqual(("1.15.3", "27028128", 529341, 8621285068416742654),
                         (target.NEW.game_version, target.NEW.steam_build, target.NEW.depot_id, target.NEW.manifest_id))
        metadata = json.loads(read(ROOT, ".metadata/metadata.json"))
        self.assertEqual("1.15.3", metadata["supported_game_version"])
        self.assertRegex(read(ROOT, "descriptor.mod"), r'(?m)^supported_version="1\.15\.3"$')
        self.assertEqual(["1.68.*"], [r["version"] for r in metadata["relationships"] if r["id"] == CMF_ID])

    def test_retained_manifest_pair_reproduces_the_reviewed_bytes(self):
        if not target.depot.default_manifest_path(target.OLD).is_file():
            self.skipTest("Historical 1.15.2 manifest unavailable")
        rebuilt = target.depot.normalized_json(target.build_delta()).encode()
        self.assertEqual(target.OUTPUT.read_bytes(), rebuilt)
        self.assertEqual(target.REPORT_SHA256, hashlib.sha256(rebuilt).hexdigest())

    def test_substituting_another_valid_path_in_the_report_fails(self):
        if GAME is None or not target.depot.default_manifest_path(target.NEW).is_file():
            self.skipTest("Victoria 3 1.15.3 game root or current Steam manifest unavailable")
        data = json.loads(target.OUTPUT.read_bytes())
        data["entries"][0] = data["entries"][1]
        with tempfile.TemporaryDirectory() as directory:
            altered = Path(directory) / "report.json"
            altered.write_text(target.depot.normalized_json(data))
            with self.assertRaisesRegex(ValueError, "report SHA-256 mismatch"):
                target.verify_current_target(GAME, report_path=altered)

    def test_depot_paths_and_change_types_reproduce_the_pinned_digest(self):
        entries = json.loads(target.OUTPUT.read_bytes())["entries"]
        changes = {e["path"]: {"added": "A", "changed": "M"}[e["change"]] for e in entries}
        self.assertEqual(552, len(changes))
        self.assertEqual([], COVERAGE["core_only"])
        changes.update(dict.fromkeys(COVERAGE["digest_only"], "M"))
        self.assertEqual(556, len(changes))
        digest = ["# Game File Changes 1.15.3",
                  "**Only the following filetypes are included:** txt, gui, yml, asset, profile, md"]
        digest.extend(f" - **{action}** {path}" for path, action in sorted(changes.items()))
        self.assertEqual(COVERAGE["digest_files_sha256"], hashlib.sha256("\n".join(digest).encode()).hexdigest())


class CompatibilityTests(unittest.TestCase):
    @unittest.skipIf(GAME is None, "Victoria 3 game root unavailable")
    def test_five_army_reforms_use_native_flat_bonuses_and_the_firearms_gate(self):
        vanilla = read(GAME, "common/laws/00_army_model.txt")
        sb = read(ROOT, "common/laws/zz_sb_customary_army_reform.txt")
        for key in ("law_peasant_levies", "law_warrior_caste", "law_professional_army",
                    "law_national_militia", "law_mass_conscription"):
            with self.subTest(law=key):
                law = find_object(sb, key, directive="REPLACE")
                native_strength = political_strength(find_object(vanilla, key))
                expected = COVERAGE["army_law_review"]["flat_political_strength"][key]
                self.assertCountEqual([(k, "=", v) for k, v in expected.items()], native_strength)
                self.assertEqual(native_strength, political_strength(law))
                self.assertTrue(all(k.endswith("_pol_str_add") for k in expected))
                gate = child(law, "can_enact")
                self.assertIn(("custom_tooltip", "=", [
                    ("text", "=", "sb_firearms_army_reform_locked_tt"),
                    ("sb_can_reform_customary_army", "=", "yes"),
                ]), statements(gate))

    def test_custom_levies_grant_the_approved_flat_bonuses(self):
        for filename, key, bonuses in (
            ("03_sb_amabutho_system.txt", "law_sb_amabutho_system", ("15", "2", "5")),
            ("04_sb_chiefly_levy.txt", "law_sb_chiefly_levy", ("10", "1", "2.5")),
        ):
            with self.subTest(law=key):
                law = find_object(read(ROOT, "common/laws/" + filename), key)
                expected = [(f"country_{pop}_pol_str_add", "=", value)
                            for pop, value in zip(("officers", "soldiers", "aristocrats"), bonuses)]
                self.assertCountEqual(expected, political_strength(law))

    @unittest.skipIf(GAME is None, "Victoria 3 game root unavailable")
    def test_state_history_preserves_every_regional_block_and_inherits_the_native_changes(self):
        sb, native = history_blocks(ROOT), history_blocks(GAME)
        # A1 homelands, the Ndebele start in Eastern Transvaal and their later retreat.
        preserved = COVERAGE["state_history"]["preserved_sb_history_block_sha256"] | {
            "STATE_MOCAMBIQUE": "45374d30c950b4748537d129eec993b814043234ff858c3de1d2c6eb3706aeaf",
            "STATE_NORTHERN_TRANSVAAL": "a098fc72f34fc227cde72fe2dcc840cb1b8024bbf62716c8111a3687ae042fdd",
            "STATE_TRANSVAAL": "9386d346ea316634d39ddd111fa65bf37b977e7a8e7f0095e07e3b8b9049fbc4",
            "STATE_ZAMBEZI": "567acbdc4b1b3c72d9d3450e88ffcc6d773738f85086cf16cd5130b87e6cd590",
            "STATE_ZAMBEZIA": "08616a0f7e9899b81e2c04c8f1af256a161d211183a2b8bf3ff3804e8dc4e66d",
            "STATE_ZAMBIA": "72d198328a940a1f3c1876970a28af300bfa68e3fcb6ba3674bdf0d74df5bdee",
        }
        self.assertEqual((682, 676, 21), (len(sb), len(native), len(preserved)))
        self.assertEqual(set(preserved), {k for k in sb.keys() | native.keys() if sb.get(k) != native.get(k)})
        for key, digest in preserved.items():
            self.assertEqual(digest, hashlib.sha256(sb[key].encode()).hexdigest(), key)
        for state, cultures in (("STATE_ZAMBEZI", "shona tonga"), ("STATE_ZAMBEZIA", "chewa cuwabo ngoni sena shona")):
            self.assertEqual(["cu:" + c for c in cultures.split()],
                             [v for k, _, v in statements(sb[state]) if k == "add_homeland"], state)
        for state in ("STATE_KASHMIR", "STATE_PASHTUNISTAN"):
            self.assertEqual(1, statements(sb[state]).count(("add_homeland", "=", "cu:kho")), state)
        owners = []
        for key, _, state in statements(sb["STATE_SOUTH_AUSTRALIA"]):
            if key == "create_state":
                fields = {k: v for k, _, v in state}
                owners.extend(fields["country"] for province, _, _ in fields["owned_provinces"]
                              if province == "xD67B75")
        self.assertEqual(["c:SAS"], owners)

    @unittest.skipIf(GAME is None, "Victoria 3 game root unavailable")
    def test_dominion_keys_match_the_reconstructed_1_15_2_source(self):
        proof = COVERAGE["dominion_source_reconstruction"]
        current = (GAME / proof["path"]).read_bytes()
        omit = {i for lo, hi in proof["removed_1_15_3_line_ranges_inclusive"] for i in range(lo, hi + 1)}
        old = b"".join(line for i, line in enumerate(current.splitlines(keepends=True), 1) if i not in omit)
        self.assertEqual(proof["old_file_sha256"], hashlib.sha256(old).hexdigest())
        self.assertEqual(proof["file_sha256"], hashlib.sha256(current).hexdigest())
        rows = COVERAGE["localisation_in_changed_sources"]
        self.assertEqual({"become_dominion_desc", "dominion_desc", "dominion_pact_desc"}, {r["key"] for r in rows})
        for row in rows:
            pattern = rb"(?m)^[ \t]*" + row["key"].encode() + rb":[^\r\n]*"
            for source in (current, old):
                line, = re.findall(pattern, source)
                self.assertEqual(row["native_line_sha256"], hashlib.sha256(line).hexdigest(), row["key"])

    @unittest.skipIf(GAME is None or not CMF.is_dir(), "Victoria 3 game root or CMF installation unavailable")
    def test_two_trigger_payloads_and_eleven_release_parties_match_the_installed_tree(self):
        patch = cmf_patch.load_patch()
        self.assertEqual(("1.68.2", "sb-1.15.3-r2"), (patch["base_tag"], patch["revision"]))
        self.assertEqual({"common/scripted_triggers/ycom_ideology_trigger_overrides.txt",
                          "common/scripted_triggers/com_progress_bar_triggers.txt"},
                         {e["path"] for e in patch["files"]})
        payload_root = cmf_patch.DEFAULT_MANIFEST.parent / "files"
        self.assertEqual({e["path"] for e in patch["files"]},
                         {p.relative_to(payload_root).as_posix() for p in payload_root.rglob("*") if p.is_file()})
        self.assertEqual(14, len(patch["upstream_contracts"]))
        cmf_patch.verify_install(CMF)
        parties = {
            p.stem: p for p in (CMF / "common/parties").glob("*_party.txt")
            if (GAME / "common/parties" / p.name).is_file()
        }
        self.assertEqual(11, len(parties))
        self.assertEqual(set(parties), {r["party"] for r in COVERAGE["cmf_party_review"]})
        for row in COVERAGE["cmf_party_review"]:
            party = row["party"]
            self.assertEqual(row["cmf_release_sha256"], hashlib.sha256(parties[party].read_bytes()).hexdigest(), party)

    @unittest.skipIf(GAME is None or not CMF.is_dir(), "Victoria 3 game root or CMF installation unavailable")
    def test_native_cmf_and_sb_outliner_rows_each_set_six_point_spacing(self):
        for root, path, header in (
            (GAME, "gui/outliner_ongoing_types.gui", "type outliner_journal_entry ="),
            (CMF, "gui/00_com_outliner_ongoing_types.gui", "type com_outliner_entry ="),
            (ROOT, "gui/zzz_sb_international_situation_outliner.gui", "type com_outliner_entry ="),
        ):
            source = read(root, path)
            row = extract_braced_object(source, source.index(header))
            spacing = re.findall(r'blockoverride "progressbars_spacing"\s*\{\s*spacing\s*=\s*(\d+)\s*\}', row)
            self.assertEqual(["6"], spacing, path)


if __name__ == "__main__":
    unittest.main()
