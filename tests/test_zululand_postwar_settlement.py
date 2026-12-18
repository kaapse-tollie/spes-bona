from pathlib import Path
import re
import unittest

from tests.test_not_grouping import definition, field
from tests.test_v022b_union_and_federation import SettlementRuntime
from tests.test_zulu_court_politics import definitions
from tools import validate


ROOT = Path(__file__).resolve().parents[1]
ZULULAND_PROVINCES = {
    "xBE6FEE",
    "x1A084B",
    "xBFA16B",
    "x9E9742",
    "x88FAD4",
    "x904EBE",
    "x41C070",
    "xE882CE",
    "xE1E455",
}
GREATER_NRP_PROVINCES = {
    "xE1E455",
    "xE882CE",
    "xBE6FEE",
    "x904EBE",
    "x9E9742",
}
REDUCED_NRP_PROVINCES = {"xE1E455", "xE882CE"}


def text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8-sig")


def object_block(path: str, name: str) -> str:
    source = text(path)
    match = re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{", source, re.MULTILINE)
    if match is None:
        raise AssertionError(f"missing {name} in {path}")
    return validate.extract_braced(source, match.start())


def nested_blocks(source: str, name: str) -> list[str]:
    return [
        validate.extract_braced(source, match.start())
        for match in re.finditer(
            rf"^\s*{re.escape(name)}\s*=\s*\{{", source, re.MULTILINE
        )
    ]


def option(event: str, name: str) -> str:
    for block in nested_blocks(event, "option"):
        if re.search(rf"\bname\s*=\s*{re.escape(name)}\b", block):
            return block
    raise AssertionError(f"missing option {name}")


def province_values(source: str) -> set[str]:
    match = re.search(r"\bprovinces\s*=\s*\{([^}]*)\}", source, re.DOTALL)
    if match is None:
        raise AssertionError("missing provinces list")
    return set(re.findall(r"x[0-9A-F]{6}", match.group(1)))


class BritishHandoff(SettlementRuntime):
    pending = "sb_zululand_postwar_handoff_pending_var"
    delay = "sb_zululand_postwar_handoff_not_before_var"
    popup = "sb_zululand_postwar_handoff_event_open_var"
    resolved = "sb_zululand_postwar_handoff_resolved_var"
    royal = "sb_british_zulu_preannex_royal_house_archived_var"
    klip = "sb_klip_river_secession_settlement_pending_var"
    territory = "STATE_ZULULAND"
    script = "common/scripted_effects/sb_zululand_settlement_effects.txt"
    monthly = definition(script, "sb_zululand_postwar_monthly_housekeeping")
    queue = definition(script, "sb_zululand_queue_british_handoff")
    event = definition("events/sb_zululand_settlement_events.txt", "sb_zululand_settlement.001")
    choices = [field(v, "hidden_effect") for k, _, v in event if k == "option"]

    def __init__(self):
        super().__init__()
        self.triggers.update(definitions("common/scripted_triggers/sb_zululand_settlement_triggers.txt"))
        self.gbr = self.scopes["root"] = self.country_for("GBR", alive=True)
        self.nal = self.country_for("NAL", alive=True, overlord=self.gbr)
        self.nal["vars"]["sb_natalia_british_colony_resolved_var"] = 1
        self.zul = self.country_for("ZUL", alive=True, overlord=self.gbr, is_ai=True,
                                    owns_entire_state_region={self.territory})
        self.region = self.refs["s:STATE_ZULULAND"] = dict(id=self.territory)
        self.set_owners(self.zul)
        self.foreign = self.country_for("FRA", alive=True, owns_entire_state_region={self.territory})
        self.gbr["vars"].update({self.pending: 1, self.royal: 1})
        self.global_vars["sb_zululand_archived_technologies"] = ["flintlock_rifles"]
        self.calls = []
        self.day = 0
        self.popup_expires = None
        self.arrival = None

    def set_owners(self, *owners):
        self.owner = owners[0] if owners else None
        for state in self.region.get("states", []):
            state["owner"]["states"].remove(state)
        self.region["states"] = []
        for owner in owners:
            state = dict(state_region=self.region, owner=owner)
            self.region["states"].append(state)
            owner["states"].append(state)

    def ref(self, key, scope, prev=None):
        if key == "p:xBE6FEE.state.owner":
            return self.owner
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            key, _, value = node
            if key == "is_subject_of":
                overlord = scope.get("overlord")
                while overlord and overlord is not self.ref(value, scope):
                    overlord = overlord.get("overlord")
                if not overlord:
                    return False
            elif not super().condition([node], scope, prev):
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == "set_variable" and isinstance(value, list) and field(value, "name") == self.popup:
                self.popup_expires = self.day + int(field(value, "days"))
            if key == "trigger_event" and field(value, "id") == "sb_zululand_settlement.001":
                assert self.eligible("trigger")
                self.arrival = self.day + int(field(value, "days"))
            if key == "sb_zululand_queue_british_handoff":
                self.effect(self.queue, scope)
            elif key in ("sb_zululand_handoff_to_natal", "sb_zululand_apply_direct_british_administration"):
                self.calls.append(key)
            elif key != "sb_zululand_refresh_research_archive":
                super().effect([node], scope, prev)

    def pulse(self):
        self.effect(self.monthly, self.gbr)

    def eligible(self, key):
        return self.condition(field(self.event, key), self.gbr)

    def advance_to(self, day):
        for self.day in range(self.day + 1, day + 1):
            if self.day == self.popup_expires:
                self.gbr["vars"].pop(self.popup)
            if self.day == self.arrival and self.eligible("trigger"):
                self.effect(field(self.event, "immediate"), self.gbr)


class BritishHandoffTests(unittest.TestCase):
    def test_war_before_arrival_leaves_only_the_dispatch_watchdog(self):
        r = BritishHandoff()
        r.pulse()
        self.assertEqual(1, r.arrival)
        r.gbr["is_at_war"] = True
        r.advance_to(1)
        self.assertFalse(r.eligible("trigger"))
        self.assertEqual(7, r.popup_expires)
        r.advance_to(7)
        self.assertNotIn(r.popup, r.gbr["vars"])
        self.assertIn(r.pending, r.gbr["vars"])

        r.advance_to(30)
        r.gbr["is_at_war"] = False
        r.pulse()
        self.assertEqual(["sb_zululand_settlement.001"] * 2, r.gbr["events"])
        self.assertEqual(37, r.popup_expires)
        r.advance_to(31)
        self.assertEqual(31 + 120, r.popup_expires)
        r.advance_to(60)
        r.pulse()
        self.assertFalse(r.eligible("cancellation_trigger"))
        self.assertEqual(2, len(r.gbr["events"]))

    def test_only_a_nonempty_region_of_settled_foreign_owners_retires_the_handoff(self):
        for second in ("TRN", "GBR", "NAL", "ZUL", "subject", "war", "play", "empty"):
            with self.subTest(second=second):
                r = BritishHandoff()
                gza = r.country_for("GZA", alive=True)
                trn = r.country_for("TRN", alive=True, is_at_war=second == "war",
                                    is_active_in_diplomatic_play=second == "play")
                if second == "subject":
                    trn["overlord"] = r.gbr
                r.zul["owns_entire_state_region"].clear()
                if second != "ZUL":
                    del r.refs["c:ZUL"]
                if second == "empty":
                    r.set_owners()
                else:
                    r.set_owners(gza, r.refs.get("c:" + second, trn))
                lost = second == "TRN"
                self.assertEqual(lost, r.condition(r.triggers["sb_zululand_postwar_handoff_permanently_lost"], r.gbr))
                r.pulse()
                self.assertEqual(lost, r.pending not in r.gbr["vars"])
                self.assertNotIn("events", r.gbr)

    def test_confirmed_losses_retire_only_the_reservation_and_invalidate_both_answers(self):
        for loss in ("missing Natal", "dead Natal", "foreign Natal", "foreign Zulu", "annexed", "protectorate"):
            with self.subTest(loss=loss):
                r = BritishHandoff()
                r.pulse()
                self.assertTrue(r.eligible("trigger"))
                if loss == "missing Natal":
                    del r.refs["c:NAL"]
                elif loss == "dead Natal":
                    r.nal["alive"] = False
                elif loss == "foreign Natal":
                    r.nal["overlord"] = r.foreign
                elif loss == "foreign Zulu":
                    r.zul["overlord"] = r.foreign
                elif loss == "annexed":
                    del r.refs["c:ZUL"]
                    r.set_owners(r.foreign)
                else:
                    r.zul.update(overlord=r.nal, is_subject_type="subject_type_protectorate")
                self.assertTrue(r.eligible("cancellation_trigger"))
                self.assertFalse(r.eligible("trigger"))
                for answer in r.choices:
                    r.effect(answer, r.gbr)
                self.assertEqual([], r.calls)
                r.gbr["vars"][r.delay] = 1
                r.pulse()
                self.assertEqual({r.royal: 1}, r.gbr["vars"])
                self.assertEqual(["flintlock_rifles"], r.global_vars["sb_zululand_archived_technologies"])
                self.assertEqual(["sb_zululand_settlement.001"], r.gbr["events"])

    def test_temporary_blockers_recover_without_a_second_historical_wait(self):
        for actor, key, value in (("nal", "overlord", None), ("zul", "overlord", None),
                                  ("gbr", "is_at_war", True), ("nal", "is_active_in_diplomatic_play", True),
                                  ("zul", "is_at_war", True), ("zul", "owns_entire_state_region", set()),
                                  ("nal", "vars", {BritishHandoff.klip: 1, "sb_natalia_british_colony_resolved_var": 1}),
                                  ("nal", "vars", {})):
            with self.subTest(actor=actor, key=key, value=value):
                r = BritishHandoff()
                country = getattr(r, actor)
                old = country.get(key)
                country[key] = value
                r.pulse()
                self.assertEqual({r.pending: 1, r.royal: 1}, r.gbr["vars"])
                self.assertNotIn("events", r.gbr)
                country[key] = old
                r.pulse()
                r.pulse()
                self.assertEqual(["sb_zululand_settlement.001"], r.gbr["events"])
                self.assertTrue(r.eligible("trigger"))
                self.assertFalse(r.eligible("cancellation_trigger"))

    def test_hamu_residual_land_overrides_the_capital_and_requires_confirmed_loss(self):
        r = BritishHandoff()
        r.global_vars["sb_hamu_nrp_founded_var"] = 1
        r.zul["owns_entire_state_region"].clear()
        r.owner = r.country_for("NRP", alive=True)
        r.pulse()
        self.assertTrue(r.eligible("trigger"))  # Live British subject with residual land.
        del r.refs["c:ZUL"]
        self.assertFalse(r.eligible("cancellation_trigger"))  # No captured footprint yet.
        residual = dict(owner=r.gbr)
        r.gbr["sb_hamu_residual_land"] = [dict(state=residual), dict(state=dict(owner=r.foreign))]
        self.assertTrue(r.eligible("trigger"))
        self.assertFalse(r.eligible("cancellation_trigger"))
        r.owner.update(overlord=r.gbr, is_ai=True)
        residual["owner"] = r.owner  # NRP land is excluded even under Britain.
        self.assertFalse(r.eligible("trigger"))
        self.assertTrue(r.eligible("cancellation_trigger"))
        residual["owner"] = r.foreign
        self.assertTrue(r.eligible("cancellation_trigger"))
        r.pulse()
        self.assertEqual({r.royal: 1}, r.gbr["vars"])

    def test_annexed_land_and_partial_normalisation_wait_for_confirmed_control(self):
        r = BritishHandoff()
        r.zul.update(overlord=r.nal, is_subject_type="subject_type_puppet")
        r.pulse()
        self.assertIn(r.pending, r.gbr["vars"])
        self.assertNotIn("events", r.gbr)
        del r.refs["c:ZUL"]
        r.set_owners(r.foreign, r.gbr)
        r.foreign["owns_entire_state_region"].clear()
        r.pulse()
        self.assertIn(r.pending, r.gbr["vars"])
        r.set_owners(r.gbr)
        r.gbr["owns_entire_state_region"] = {r.territory}
        r.pulse()
        self.assertTrue(r.eligible("trigger"))
        self.assertFalse(r.eligible("cancellation_trigger"))

    def test_stale_choice_requires_a_current_unresolved_reservation_even_after_control_returns(self):
        for change in ("withdrawn", "resolved", "expired", "Klip"):
            with self.subTest(change=change):
                r = BritishHandoff()
                r.pulse()
                for answer in r.choices:
                    r.effect(answer, r.gbr)
                self.assertEqual(["sb_zululand_handoff_to_natal", "sb_zululand_apply_direct_british_administration"], r.calls)
                r.calls.clear()
                if change == "resolved":
                    r.gbr["vars"][r.resolved] = 1
                elif change == "Klip":
                    r.nal["vars"][r.klip] = 1
                else:
                    del r.gbr["vars"][r.pending if change == "withdrawn" else r.popup]
                self.assertFalse(r.eligible("trigger"))
                self.assertEqual(change != "Klip", r.eligible("cancellation_trigger"))
                for answer in r.choices:
                    r.effect(answer, r.gbr)
                self.assertEqual([], r.calls)


class ZululandPostwarSettlementTests(unittest.TestCase):
    def test_british_handoff_restores_the_full_zululand_state_atomically(self):
        path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        normalize = object_block(path, "sb_zululand_normalize_live_subject_for_natal")
        restore = object_block(path, "sb_zululand_restore_protectorate_for_natal")
        direct = object_block(path, "sb_zululand_apply_direct_british_administration")
        event = object_block("events/sb_zululand_settlement_events.txt", "sb_zululand_settlement.001")
        trigger = object_block(
            "common/scripted_triggers/sb_zululand_settlement_triggers.txt",
            "sb_zululand_under_british_postwar_control",
        )
        releasable = object_block("common/country_creation/sb_releasable_countries.txt", "ZUL")

        self.assertEqual(ZULULAND_PROVINCES, province_values(direct))
        self.assertIn("type = protectorate", normalize)
        self.assertNotIn("sb_natal_schedule_zulu_settlement = yes", normalize)
        self.assertIn("sb_natal_schedule_zulu_settlement = yes", object_block(path, "sb_zululand_handoff_to_natal"))
        self.assertNotIn("set_owner_of_provinces", normalize)

        self.assertIn("save_scope_as = sb_zululand_restoration_state", restore)
        self.assertIn("state = scope:sb_zululand_restoration_state", restore)
        self.assertIn("sb_natal_apply_restored_zulu_baseline = yes", restore)
        self.assertIn("sb_zululand_normalize_live_subject_for_natal = yes", restore)
        self.assertIn("sb_hamu_republic_founded = yes", restore)
        self.assertIn("province = scope:sb_hamu_release_province", restore)
        self.assertNotIn("set_owner_of_provinces", restore)
        self.assertNotIn("subject_shell", restore)

        self.assertEqual(2, trigger.count("owns_entire_state_region = STATE_ZULULAND"))
        self.assertIn("STATE_NATAL", releasable)
        self.assertIn("STATE_ZULULAND", releasable)
        self.assertIn("add_radicals = { value = 0.25 culture = cu:zulu }", direct)
        self.assertIn("sb_natal_create_zulu_national_movement = yes", direct)
        self.assertIn("sb_zululand_handoff_to_natal = yes", option(event, "sb_zululand_settlement.001.a"))
        direct_option = option(event, "sb_zululand_settlement.001.b")
        self.assertIn("is_player = yes", direct_option)
        self.assertIn("sb_zululand_apply_direct_british_administration = yes", direct_option)

        housekeeping = object_block(path, "sb_zululand_postwar_monthly_housekeeping")
        self.assertIn(
            "NOT = { has_variable = sb_zululand_postwar_handoff_event_open_var }",
            housekeeping,
        )
        self.assertIn(
            "name = sb_zululand_postwar_handoff_event_open_var days = 7",
            housekeeping,
        )
        self.assertIn(
            "name = sb_zululand_postwar_handoff_event_open_var days = 120",
            nested_blocks(event, "immediate")[0],
        )
        event_preamble = event.split("option =", 1)[0]
        self.assertNotIn(
            "remove_variable = sb_zululand_postwar_handoff_event_open_var",
            event_preamble,
        )
        for effect in (
            "sb_zululand_handoff_to_natal",
            "sb_zululand_apply_direct_british_administration",
        ):
            self.assertIn(
                "remove_variable = sb_zululand_postwar_handoff_event_open_var",
                object_block(path, effect),
            )

        event_source = text("events/sb_zululand_settlement_events.txt")
        effect_source = text(path)
        self.assertNotIn("sb_zululand_settlement.002", event_source)
        self.assertNotIn("sb_zululand_subject_shell_pending_var", effect_source)

    def test_natal_administration_event_routes_to_three_distinct_settlements(self):
        event = object_block("events/sb_natal_interwar_events.txt", "sb_natal_interwar.030")
        direct_option = option(event, "sb_natal_interwar.030.a")
        chiefdom_option = option(event, "sb_natal_interwar.030.b")
        crown_option = option(event, "sb_natal_interwar.030.c")
        effects_path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        direct = object_block(effects_path, "sb_zululand_choose_direct_natal_administration")
        chiefdoms = object_block(effects_path, "sb_zululand_choose_thirteen_chiefdoms")
        crown = object_block(effects_path, "sb_zululand_choose_subordinate_crown")

        self.assertIn("sb_zululand_choose_direct_natal_administration = yes", direct_option)
        self.assertIn("custom_tooltip = sb_natal_interwar.030.a.tt", direct_option)
        self.assertIn("hidden_effect = {", direct_option)
        self.assertIn("sb_zululand_choose_thirteen_chiefdoms = yes", chiefdom_option)
        self.assertIn("sb_zululand_choose_subordinate_crown = yes", crown_option)
        self.assertEqual(2, event.count("add = -1000"))
        self.assertEqual(1, event.count("add = 1000"))

        self.assertIn("annex = c:ZUL", direct)
        self.assertIn("add_radicals = { value = 0.25 culture = cu:zulu }", direct)
        self.assertIn("sb_natal_create_annexation_zulu_movement = yes", direct)
        self.assertIn("sb_zululand_begin_natal_incorporation = yes", direct)

        scheduler = object_block(
            "common/scripted_effects/sb_natal_interwar_effects.txt",
            "sb_natal_schedule_zulu_settlement",
        )
        self.assertIn(
            "NOT = { has_variable = sb_natal_zulu_settlement_event_open_var }",
            scheduler,
        )
        self.assertIn(
            "name = sb_natal_zulu_settlement_event_open_var days = 120",
            scheduler,
        )
        for branch in (direct, chiefdoms, crown):
            self.assertIn(
                "remove_variable = sb_natal_zulu_settlement_event_open_var",
                branch,
            )

        self.assertIn("change_subject_type = subject_type_sb_zulu_chiefdoms", chiefdoms)
        self.assertEqual(2, chiefdoms.count("add_radicals = { value = 0.05 culture = cu:zulu }"))
        self.assertIn("sb_zululand_mark_and_exile_royal_house = yes", chiefdoms)
        self.assertIn("sb_zululand_open_chiefdoms_situation = yes", chiefdoms)

        self.assertIn("change_subject_type = subject_type_protectorate", crown)
        self.assertNotIn("sb_zululand_restore_preannexation_royal_house = yes", crown)
        self.assertEqual(1, crown.count("add_loyalists = { value = 0.10 culture = cu:zulu }"))
        self.assertNotIn("incorporation", crown)

    def test_british_annexation_preserves_and_restores_the_actual_zulu_crown(self):
        effects_path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        archive = object_block(
            effects_path, "sb_zululand_archive_preannexation_royal_house"
        )
        restore = object_block(
            effects_path, "sb_zululand_restore_preannexation_royal_house"
        )
        discard = object_block(
            effects_path, "sb_zululand_discard_preannexation_royal_house_archive"
        )
        baseline = object_block(
            "common/scripted_effects/sb_natal_interwar_effects.txt",
            "sb_natal_apply_restored_zulu_baseline",
        )
        hooks_path = "common/on_actions/sb_diplomatic_play_on_action_handlers.txt"
        started = object_block(hooks_path, "sb_on_spes_bona_diplomatic_play_started")
        back_down = object_block(hooks_path, "sb_on_spes_bona_diplo_play_back_down")
        enforced = object_block(hooks_path, "sb_on_spes_bona_wargoal_enforced")
        war_end = object_block(hooks_path, "sb_on_spes_bona_war_end")

        self.assertIn("name = sb_zululand_preannexation_ruler_scope_var", archive)
        self.assertIn("name = sb_zululand_preannexation_heir_scope_var", archive)
        self.assertIn("value = scope:sb_zululand_preannexation_ruler_scope", archive)
        self.assertIn("value = scope:sb_zululand_preannexation_heir_scope", archive)
        self.assertNotIn("exile_character", archive)

        self.assertIn("exists = var:sb_zululand_preannexation_ruler_scope_var", restore)
        self.assertIn("exists = var:sb_zululand_preannexation_heir_scope_var", restore)
        self.assertIn("transfer_character = PREV", restore)
        self.assertIn("sb_zulu_install_summoned_claimant_as_ruler = yes", restore)
        self.assertIn("sb_zulu_assign_new_heir_scope = yes", restore)
        for variable in (
            "sb_zululand_preannexation_ruler_scope_var",
            "sb_zululand_preannexation_heir_scope_var",
            "sb_zululand_preannexation_royal_house_archived_var",
            "sb_zululand_preannexation_mbuyazi_line_var",
            "sb_zululand_preannexation_cetshwayo_line_var",
        ):
            self.assertIn(f"remove_variable = {variable}", discard)
        self.assertNotIn("sb_zulu_install_summoned_claimant_as_ruler", discard)
        self.assertNotIn("sb_zulu_assign_new_heir_scope", discard)
        self.assertNotIn("sb_zululand_restore_preannexation_royal_house = yes", baseline)
        creation = object_block(effects_path, "sb_zululand_restore_protectorate_for_natal")
        self.assertGreater(creation.index("sb_zululand_restore_preannexation_royal_house = yes"),
                           creation.index("sb_zululand_normalize_live_subject_for_natal = yes"))

        started_routes = [
            block
            for block in nested_blocks(started, "if")
            if "sb_zululand_archive_preannexation_royal_house = yes" in block
        ]
        self.assertGreaterEqual(len(started_routes), 1)
        started_route = min(started_routes, key=len)
        self.assertIn("is_diplomatic_play_type = dp_annex_war", started_route)
        self.assertIn("scope:initiator ?=", started_route)
        self.assertIn("country_definition = cd:GBR", started_route)
        self.assertIn("scope:target ?= { country_definition = cd:ZUL is_country_alive = yes }", started_route)
        self.assertIn("sb_anglo_zulu_pressure_launch_lease_var", started_route)
        self.assertIn("sb_port_natal_british_annex_launch_lease_var", started_route)
        self.assertIn("sb_british_zulu_snapshot_annex_target_states = yes", started_route)
        self.assertIn("sb_british_zulu_backdown_finalizer_pending_var", back_down)
        self.assertIn("id = sb_anglo_zulu.099 days = 1", back_down)
        self.assertNotIn("sb_zululand_restore_preannexation_royal_house = yes", back_down)

        # OB1 timer enforcement is reversible. The crown snapshot is taken once
        # when the exact play starts, never again from a goal-enforcement callback.
        self.assertNotIn(
            "sb_zululand_archive_preannexation_royal_house = yes", enforced
        )
        self.assertIn("root = { is_diplomatic_play_type = dp_annex_war }", war_end)
        self.assertIn("scope:actor ?= { sb_zululand_british_postwar_owner = yes }", war_end)
        self.assertIn(
            "sb_zululand_discard_preannexation_royal_house_archive = yes",
            war_end,
        )
        self.assertNotIn("sb_zululand_restore_preannexation_royal_house = yes", war_end)

    def test_direct_annexation_archives_and_restores_the_named_dynastic_line(self):
        path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        direct = object_block(path, "sb_zululand_choose_direct_natal_administration")
        archive = object_block(path, "sb_zululand_archive_preannexation_royal_house")
        restore = object_block(path, "sb_zululand_restore_secession_dynasty")

        self.assertLess(
            direct.index("sb_zululand_archive_preannexation_royal_house = yes"),
            direct.index("annex = c:ZUL"),
        )
        self.assertIn("sb_zululand_preannexation_mbuyazi_line_var", archive)
        self.assertIn("sb_zululand_preannexation_cetshwayo_line_var", archive)
        ordinary_restore = object_block(path, "sb_zululand_restore_preannexation_royal_house")
        self.assertIn("remove_variable = sb_zululand_preannexation_mbuyazi_line_var", ordinary_restore)
        self.assertIn("remove_variable = sb_zululand_preannexation_cetshwayo_line_var", ordinary_restore)
        self.assertIn("sb_zululand_preannexation_ruler_scope_var", restore)
        self.assertIn("sb_zululand_preannexation_heir_scope_var", restore)
        self.assertIn("ZUL_mbuyazi_successor", restore)
        self.assertIn("ZUL_dinuzulu_heir", restore)
        self.assertIn("sb_zulu_install_summoned_claimant_as_ruler = yes", restore)
        self.assertNotIn("sb_zululand_restore_preannexation_royal_house = yes", restore)

    def test_chiefdoms_relation_and_situation_are_locked_and_shared(self):
        subject = object_block(
            "common/subject_types/sb_subject_types.txt", "subject_type_sb_zulu_chiefdoms"
        )
        action = object_block(
            "common/diplomatic_actions/sb_subject_relationships.txt", "sb_zulu_chiefdoms"
        )
        journal = object_block(
            "common/journal_entries/1-14_sb_zululand_chiefdoms.txt",
            "je_sb_zululand_chiefdoms",
        )
        involved = object_block(
            "common/scripted_triggers/sb_zululand_settlement_triggers.txt",
            "sb_zululand_chiefdoms_involved_actor",
        )

        self.assertIn("autonomy_level = 1", subject)
        self.assertIn("can_start_own_diplomatic_plays = no", subject)
        self.assertIn("use_for_release_country = no", subject)
        self.assertNotIn("higher_autonomy_subject_type_alternatives", subject)
        self.assertNotIn("lower_autonomy_subject_type_alternatives", subject)
        self.assertIn("actor_can_break = { always = no }", action)
        self.assertIn("target_can_break = { always = no }", action)

        self.assertIn("scripted_progress_bar = sb_zululand_chiefdom_balance_bar", journal)
        self.assertIn("scripted_progress_bar = sb_zululand_boer_commitment_bar", journal)
        self.assertEqual(11, journal.count("scripted_button ="))
        for country in ("NAL", "GBR"):
            self.assertIn(f"country_definition = cd:{country}", involved)
        self.assertIn("this = global_var:sb_zululand_live_zul_scope", involved)
        self.assertIn("sb_zululand_trn_is_eligible_participant = yes", involved)

        runtime = object_block(
            "common/scripted_triggers/sb_zululand_settlement_triggers.txt",
            "sb_zululand_chiefdoms_runtime_valid",
        )
        housekeeping = object_block(
            "common/scripted_effects/sb_zululand_settlement_effects.txt",
            "sb_zululand_chiefdoms_monthly_housekeeping",
        )
        self.assertIn("global_var:sb_zululand_live_zul_scope ?= { is_country_alive = yes }", runtime)
        self.assertIn("limit = { sb_zululand_chiefdoms_runtime_valid = yes }", housekeeping)
        self.assertIn("sb_chiefs_evaluate_contest = yes", housekeeping)

    def test_prerogative_tooltip_reads_real_country_without_advancing_bar(self):
        ui = text("gui/sb_zululand_chiefdoms_progress_bars.gui")
        loc = text("localization/english/sb_zululand_settlement_l_english.yml")
        self.assertIn("GetCurrentBarProgress", ui)
        self.assertIn("ScriptValue('sb_usuthu_activism')", loc)
        self.assertNotIn("ScriptValue('sb_zululand_live_drift')", loc)
        self.assertIn("GetScriptValueDesc('sb_zululand_monthly_commitment')", loc)
        bar = object_block("common/scripted_progress_bars/sb_progress_bars.txt", "sb_zululand_chiefdom_balance_bar")
        self.assertNotIn("monthly_progress", bar)
        for mutation in ("set_variable", "change_variable", "set_bar_progress"):
            self.assertNotIn(mutation, text("common/script_values/sb_zululand_drift_values.txt"))

    def test_political_resolution_replaces_deadline_and_instant_activism(self):
        path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        create = object_block(path, "sb_zululand_create_chiefdoms_container")
        terminal = object_block("common/scripted_effects/sb_chiefdoms_contest_effects.txt", "sb_chiefs_evaluate_contest")
        self.assertIn("name = sb_zululand_boer_commitment_var value = 0", create)
        self.assertNotIn("sb_prerogative_var", terminal)
        self.assertNotIn("political_movement_support", terminal)
        self.assertIn("sb_chiefs_active_split = yes",terminal)
        self.assertIn("political_movement_radicalism >= 1",terminal)
        self.assertIn("sb_chiefs_review_due = yes",terminal)
        for old in ("sb_zululand_contest_deadline_var","political_movement_radicalism >= 0.99"):
            self.assertNotIn(old,text(path))

    def test_actions_target_native_movement_and_remaining_refugees(self):
        path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        mods = "common/static_modifiers/sb_modifiers.txt"
        self.assertIn("country_expenses_add = 500", object_block(mods, "sb_zululand_chief_patronage_cost"))
        self.assertIn("political_movement_pop_attraction_mult = 0.50", object_block("common/static_modifiers/sb_zululand_political_modifiers.txt", "sb_zululand_chiefly_patronage"))
        self.assertIn("political_movement_radicalism_add = -0.20", object_block(mods, "sb_usuthu_policing"))
        self.assertIn("political_movement_radicalism_add = 0.20", object_block(mods, "sb_usuthu_volunteers"))
        self.assertNotIn("sb_zululand_relaxed_hut_tax_transfer", text(mods) + text(path))
        drift = object_block(path, "sb_zululand_apply_monthly_commitment")
        self.assertNotIn("add_liberty_desire", drift)
        for amount in (2, 3):
            self.assertIn(f"name = sb_zululand_boer_commitment_var add = {amount}", drift)
        unload = object_block(path, "sb_zululand_unload_zulu_refugees")
        self.assertIn("population_ratio = 0.20", unload)
        self.assertLess(unload.index("move_partial_pop"), unload.index("add_loyalists = { value = 0.20 culture = cu:zulu }"))
        self.assertNotIn("add_radicals", unload)
        self.assertNotIn("sb_natal_apply_repealed_shepstone_consequences = yes", unload)
        self.assertNotIn("sb_natal_sync_repealed_shepstone_zulu_movement_attraction", unload)
        self.assertNotIn("sb_natal_shepstone_repealed_var", unload)
        self.assertNotIn("sb_shepstone_repeal_colonial_garrison_opposition", unload)
        self.assertIn("cu:zulu = { add_fervor = 5 }", unload)
        self.assertIn("remove_amendment = yes", unload)
        self.assertIn("political_movement_pop_attraction_mult = 0.20", object_block("common/static_modifiers/sb_zululand_political_modifiers.txt", "sb_zululand_refugee_recruitment"))
        unload_btn = object_block("common/scripted_buttons/sb_zululand_chiefdoms_buttons.txt", "je_sb_zululand_unload_refugees_button")
        unload_effect = unload_btn[unload_btn.index("effect = {"):]
        self.assertLess(unload_effect.index("custom_tooltip = sb_chiefs_repeal_tt"), unload_effect.index("custom_tooltip = je_sb_zululand_unload_refugees_effect_tt"))
        self.assertNotIn("sb_chiefs_repeal_attraction_tt", unload_effect)
        self.assertNotIn("sb_chiefs_garrison_tt", unload_effect)
        self.assertIn("sb_chiefs_fervour_tt", unload_effect)
        settlement_loc = text("localization/english/sb_zululand_settlement_l_english.yml")
        self.assertIn('sb_chiefs_repeal_tt:0 "#bold Repeal the Shepstone System.#!"', settlement_loc)
        self.assertIn("#v 20%#!", next(line for line in settlement_loc.splitlines() if "sb_chiefs_refugee_attraction_tt:" in line))
        # Post-Anglo-Zulu Shepstone Crown Colony lock & protectorate/direct-annex decisions.
        shep = object_block("common/amendments/sb_amendments.txt", "amendment_sb_shepstone_system")
        self.assertIn("sb_zululand_nal_is_self_governing = yes", shep)
        self.assertIn("text = sb_natal_shepstone_crown_colony_lock_tt", shep)
        prot_dec = object_block("common/decisions/sb_natal_interwar_decisions.txt", "decision_sb_natal_unload_refugees_protectorate")
        self.assertIn("has_variable = sb_natal_gradual_zulu_restoration_var", prot_dec)
        self.assertIn("has_variable = sb_hamu_residual_handoff_var", prot_dec)
        self.assertIn("sb_natal_unload_zulu_refugees_protectorate = yes", prot_dec)
        prot_eff = object_block(path, "sb_natal_unload_zulu_refugees_protectorate")
        self.assertIn("has_variable = sb_hamu_residual_handoff_var", prot_eff)
        self.assertIn("cu:zulu = { add_fervor = 5 }", prot_eff)
        self.assertNotIn("sb_natal_shepstone_repealed_var", prot_eff)
        self.assertNotIn("sb_natal_sync_repealed_shepstone_zulu_movement_attraction", prot_eff)
        annex_dec = object_block("common/decisions/sb_natal_interwar_decisions.txt", "decision_sb_natal_repeal_shepstone_direct_annex")
        self.assertIn("has_variable = sb_zululand_direct_natal_administration_var", annex_dec)
        self.assertIn("has_variable = sb_natal_zulu_restoration_resolved_var", annex_dec)
        self.assertIn("legitimacy >= legitimacy_to_repeal_amendment", annex_dec)
        self.assertIn("sb_natal_repeal_shepstone_direct_annex = yes", annex_dec)
        annex_eff = object_block(path, "sb_natal_repeal_shepstone_direct_annex")
        self.assertIn("has_variable = sb_natal_zulu_restoration_resolved_var", annex_eff)
        self.assertIn("legitimacy >= legitimacy_to_repeal_amendment", annex_eff)
        self.assertIn("remove_amendment = yes", annex_eff)
        self.assertIn("sb_natal_schedule_shepstone_repeal_response = yes", annex_eff)
        restore_shep = object_block("common/scripted_effects/sb_natal_interwar_effects.txt", "sb_natal_restore_shepstone_system")
        self.assertIn("remove_variable = sb_natal_shepstone_repeal_response_resolved_var", restore_shep)
        bribe_commit = object_block(path, "sb_zululand_add_bribe_commitment")
        self.assertIn("sb_zululand_apply_chiefdoms_progress_to_all = yes", bribe_commit)
        valid = object_block("common/scripted_triggers/sb_natal_interwar_triggers.txt", "sb_natal_indenture_program_is_valid")
        self.assertIn("OR = { sb_natal_has_shepstone_system = yes has_journal_entry = je_sb_natal_indenture_program_v2 }", valid)

    def test_incidents_change_mobilization_and_named_alignment_without_death_lottery(self):
        events_path = "events/sb_zululand_settlement_events.txt"
        effects_path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        self.assertNotIn("sb_zululand_settlement.113 =",text(events_path))
        self.assertNotIn("sb_zululand_claimant_is_killed",text(effects_path))
        self.assertIn("days = 60",object_block(effects_path,"sb_zululand_set_followup_incident_wait"))
        for side in ("royal","chiefly"):
            self.assertIn(f"sb_zululand_{side}_mobilization = yes",object_block(events_path,"sb_zululand_settlement.110"))
            self.assertIn(f"sb_court_align_{side} = yes",object_block(events_path,"sb_zululand_settlement.112"))
        from unittest.mock import patch
        from tests.test_chiefdoms_refinement import Contest, T, defs, entity, source
        from tests.test_zulu_institutions_laws import statements
        from tools.check_override_inventory import find_object
        defection_stmts = statements(find_object(source(events_path), "sb_zululand_settlement.112"))
        options = [body for key, _, body in defection_stmts if key == "option"]
        self.assertEqual(2, len(options))
        live_opt, stale_opt = options
        self.assertIn(("name", "=", "sb_zululand_settlement.112.a"), live_opt)
        self.assertIn(("name", "=", "sb_zululand_settlement.112.b"), stale_opt)
        # Verify visible (top-level, non-hidden_effect) custom_tooltip on every outcome branch and no hidden_trigger inside if/limit.
        live_if = [body for key, _, body in live_opt if key == "if"]
        live_else = [body for key, _, body in live_opt if key == "else"]
        self.assertEqual(1, len(live_if))
        self.assertEqual(1, len(live_else))
        self.assertFalse(any(key == "hidden_trigger" for key, _, _ in dict((k, b) for k, _, b in live_if[0])["limit"]))
        self.assertIn(("custom_tooltip", "=", "sb_zululand_settlement.112.a.chiefs"), live_if[0])
        self.assertIn(("custom_tooltip", "=", "sb_zululand_settlement.112.a.royals"), live_else[0])
        self.assertIn(("custom_tooltip", "=", "sb_zululand_settlement.112.a.no_change"), stale_opt)
        loc = text("localization/english/sb_zululand_settlement_l_english.yml")
        loc_map = {
            m.group(1): m.group(2)
            for m in re.finditer(r'^\s*([A-Za-z0-9_.\-]+):0\s*"([^"]+)"', loc, re.M)
        }
        for key in (
            "sb_zululand_settlement.112.t",
            "sb_zululand_settlement.112.t.stale",
            "sb_zululand_settlement.112.d.stale",
            "sb_zululand_settlement.112.b",
            "sb_zululand_settlement.112.a.chiefs",
            "sb_zululand_settlement.112.a.royals",
            "sb_zululand_settlement.112.a.no_change",
        ):
            self.assertIn(key, loc_map)
        for stale_key in (
            "sb_zululand_settlement.112.t.stale",
            "sb_zululand_settlement.112.d.stale",
            "sb_zululand_settlement.112.b",
            "sb_zululand_settlement.112.a.no_change",
        ):
            self.assertNotIn("[", loc_map[stale_key])
            self.assertNotIn("]", loc_map[stale_key])
        sched = object_block(effects_path, "sb_zululand_schedule_next_incident")
        self.assertIn("sb_zululand_contest_interventions_available = yes", sched)
        self.assertIn("sb_zululand_defection_candidate = yes", sched)
        # Runtime check against the event's actual title, desc, option triggers, and hidden_effect guards.
        from tests.test_chiefdoms_refinement import E
        def resolve_first_valid(rt, field_name):
            block = next(b for k, _, b in defection_stmts if k == field_name)
            fv = next(b for k, _, b in block if k == "first_valid")
            for k, _, b in fv:
                if k == "triggered_desc":
                    trig = next(v for tk, _, v in b if tk == "trigger")
                    if rt.condition(trig, rt.nal):
                        return next(v for tk, _, v in b if tk == "desc")
                elif k == "desc":
                    return b
            raise AssertionError(f"No matching desc in {field_name}")
        def option_trigger(opt):
            trig = next(b for k, _, b in opt if k == "trigger")
            ht = [b for k, _, b in trig if k == "hidden_trigger"]
            return ht[0] if ht else trig
        live_if_hidden = next(b for k, _, b in live_if[0] if k == "hidden_effect")
        live_else_hidden = next(b for k, _, b in live_else[0] if k == "hidden_effect")
        align_effects = {
            "sb_court_align_chiefly": [("set_variable", "=", [("name", "=", "sb_court_alignment_var"), ("value", "=", "-1")])],
            "sb_court_align_royal": [("set_variable", "=", [("name", "=", "sb_court_alignment_var"), ("value", "=", "1")])],
            "sb_institutions_recalculate": [],
        }
        with patch.dict(T, defs("common/scripted_triggers/sb_court_politics_triggers.txt")), patch.dict(E, align_effects):
            rt = Contest()
            chief = entity("chief", alive=True, age=36, owner=rt.zul, is_in_exile_pool=False, is_in_void=False)
            chief["vars"].update(
                sb_court_registered_var=1,
                sb_court_home_scope=rt.zul,
                sb_court_representative_var=1,
                sb_court_represented_weight_var=10,
                sb_court_alignment_var=0,
            )
            rt.nal["vars"]["sb_zululand_defector_scope"] = chief
            self.assertEqual("sb_zululand_settlement.112.t", resolve_first_valid(rt, "title"))
            self.assertEqual("sb_zululand_settlement.112.d.usuthu", resolve_first_valid(rt, "desc"))
            self.assertTrue(rt.condition(option_trigger(live_opt), rt.nal))
            self.assertFalse(rt.condition(option_trigger(stale_opt), rt.nal))
            for bidder in (rt.nal, rt.trn):
                bidder["vars"]["sb_zululand_bribe_target_scope"] = chief
                self.assertEqual("sb_zululand_settlement.112.t.stale", resolve_first_valid(rt, "title"))
                self.assertEqual("sb_zululand_settlement.112.d.stale", resolve_first_valid(rt, "desc"))
                self.assertFalse(rt.condition(option_trigger(live_opt), rt.nal))
                self.assertTrue(rt.condition(option_trigger(stale_opt), rt.nal))
                rt.effect(live_if_hidden, rt.nal)
                rt.effect(live_else_hidden, rt.nal)
                self.assertEqual(0, chief["vars"]["sb_court_alignment_var"])
                bidder["vars"].pop("sb_zululand_bribe_target_scope")
            rt.nal["vars"]["sb_zululand_defection_zibhebhu_var"] = 1
            self.assertEqual("sb_zululand_settlement.112.d.zibhebhu", resolve_first_valid(rt, "desc"))
            rt.effect(live_if_hidden, rt.nal)
            self.assertEqual(-1, chief["vars"]["sb_court_alignment_var"])
            self.assertEqual("sb_zululand_settlement.112.t.stale", resolve_first_valid(rt, "title"))
            self.assertEqual("sb_zululand_settlement.112.d.stale", resolve_first_valid(rt, "desc"))
            self.assertFalse(rt.condition(option_trigger(live_opt), rt.nal))
            self.assertTrue(rt.condition(option_trigger(stale_opt), rt.nal))
        aid=object_block(effects_path,"sb_zululand_accept_boer_appeal")
        self.assertIn("sb_zululand_move_boer_volunteers_to_zululand = yes",aid)
        self.assertIn("name = sb_zululand_boer_commitment_var add = 20",aid)
        self.assertIn("sb_zululand_royal_mobilization = yes",aid)

    def test_terminal_outcomes_and_permanent_owned_state_rewards_are_distinct(self):
        path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        outcome=object_block(path,"sb_zululand_finalize_political_contest")
        self.assertIn("sb_chiefs_normalize_settled_subject = yes",outcome)
        self.assertIn("change_subject_type = subject_type_puppet",object_block(path,"sb_chiefs_normalize_settled_subject"))
        self.assertIn("sb_court_install_royal_claimant = yes",outcome)
        self.assertIn("has_variable = sb_zululand_boer_committed_var",outcome)
        self.assertIn("sb_nrp_create_greater_republic = yes",outcome)
        self.assertNotIn("annex =",outcome)
        incorporation=object_block(path,"sb_zululand_apply_post_annex_incorporation")
        self.assertIn("every_scope_state",incorporation)
        self.assertIn("state_region = s:STATE_ZULULAND",incorporation)
        self.assertNotIn("is_country_alive",incorporation)
        self.assertNotIn("months =",incorporation)
        for key,value in (("zibhebhu","0.50"),("crown","0.10")):
            self.assertIn(f"state_incorporation_speed_mult = {value}",object_block("common/static_modifiers/sb_modifiers.txt",f"sb_zululand_{key}_incorporation_legacy"))
        owner=object_block("common/on_actions/sb_regional_on_action_handlers.txt","sb_on_zululand_incorporation_state_owner_change")
        self.assertIn("remove_modifier = sb_zululand_zibhebhu_incorporation_legacy",owner)
        self.assertIn("sb_zululand_apply_post_annex_incorporation = yes",owner)

    def test_natal_incorporation_request_uses_the_normal_ai_interaction(self):
        effects_path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        begin = object_block(effects_path, "sb_zululand_begin_natal_incorporation")
        check = object_block(effects_path, "sb_zululand_check_natal_incorporation")

        self.assertIn(
            "set_variable = sb_zululand_incorporation_requested_var", begin
        )
        self.assertNotIn("start_incorporation", begin + check)
        self.assertIn("incorporation_progress > 0", check)
        self.assertIn("set_variable = sb_zululand_incorporation_started_var", check)
        self.assertIn("owner = root", check)
        self.assertIn("is_incorporated = no", check)
        self.assertIn("is_incorporated = yes", check)
        self.assertIn("id = sb_zululand_settlement.130", check)

    def test_claimant_return_preserves_identity_and_national_movement_setup(self):
        effects=text("common/scripted_effects/sb_zululand_settlement_effects.txt")
        old_effects=text("common/scripted_effects/sb_natal_interwar_effects.txt")
        returned=object_block("common/scripted_effects/sb_zululand_settlement_effects.txt","sb_zululand_return_exiled_claimant")
        self.assertIn("sb_chiefs_return_family = yes",returned)
        self.assertIn("sb_chiefs_appoint_spokesperson = yes",returned)
        self.assertNotIn("create_character",returned)
        self.assertNotIn("sb_zululand_prepare_crown_successor",effects)
        self.assertNotIn("sb_natal_ensure_zulu_restoration_agitator",old_effects)
        self.assertIn("create_political_movement",old_effects)
        self.assertIn("add_movement_enthusiasm_modifier = yes",old_effects)

    def test_every_natal_foundation_route_seeds_the_normal_zulu_movement_once(self):
        boer_setup = object_block(
            "common/scripted_effects/sb_natalia_effects.txt",
            "sb_apply_natalia_boer_republic_setup",
        )
        british_setup = object_block(
            "common/scripted_effects/sb_natalia_colony_effects.txt",
            "sb_apply_british_natal_colony_setup",
        )
        for setup in (boer_setup, british_setup):
            self.assertIn("sb_natal_zulu_movement_seeded_var", setup)
            self.assertIn("sb_natal_create_zulu_national_movement = yes", setup)

    def test_nieuwe_republiek_uses_only_the_agreed_zululand_footprints(self):
        path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        create = object_block(path, "sb_nrp_create_greater_republic")
        finalize = object_block(path, "sb_nrp_finalize_greater_republic")
        cutback = object_block(path, "sb_nrp_accept_boundary_cutback")
        setup = object_block(path, "sb_nrp_apply_boer_republic_setup")
        ranch = object_block(path, "sb_nrp_seed_livestock_ranch")
        fallback = object_block(
            "events/sb_zululand_settlement_events.txt",
            "sb_zululand_settlement.201",
        )
        relocate_one = object_block(path, "sb_nrp_return_building_type_to_zul")
        relocate = object_block(path, "sb_nrp_return_inherited_buildings_to_zul")
        reduced = object_block(
            "common/scripted_triggers/sb_zululand_settlement_triggers.txt",
            "sb_nrp_is_reduced_republic",
        )
        trek = object_block("common/journal_entries/1-02_sb_great_trek.txt", "je_sb_great_trek")

        self.assertEqual(GREATER_NRP_PROVINCES, province_values(finalize))
        self.assertNotIn("STATE_NATAL", finalize)
        returned = province_values(object_block(path, "sb_nrp_return_boundary_districts"))
        self.assertEqual(GREATER_NRP_PROVINCES - REDUCED_NRP_PROVINCES, returned)
        # Natal acknowledges the cutback and TRN answers the later union petition.
        # Both predicates must read Vryheid's land even with either foreign event root.
        from tests.test_zulu_later_court import LaterCourtRuntime
        from tests.test_zulu_institutions_laws import statements
        greater = object_block("common/scripted_triggers/sb_zululand_settlement_triggers.txt",
                               "sb_nrp_is_greater_republic")
        rt = LaterCourtRuntime()
        nrp = rt.countries["c:NRP"] = {"id": "NRP", "vars": {}}
        for root in (rt.country, rt.countries["c:NAL"], rt.sponsor, nrp):
            rt.scopes["root"] = root
            for owned in (GREATER_NRP_PROVINCES, REDUCED_NRP_PROVINCES, set()):
                for province in GREATER_NRP_PROVINCES:
                    rt.provinces[province]["state"]["owner"] = nrp if province in owned else rt.country
                self.assertEqual(owned == GREATER_NRP_PROVINCES, rt.condition(statements(greater), nrp))
                self.assertEqual(owned == REDUCED_NRP_PROVINCES, rt.condition(statements(reduced), nrp))
        self.assertIn("origin = c:TRN", create)
        self.assertIn("on_created = {", create)
        self.assertIn("c:NAL = { sb_nrp_finalize_greater_republic = yes }", create)
        self.assertIn(
            "trigger_event = { id = sb_zululand_settlement.201 days = 1 popup = no }",
            create,
        )
        self.assertIn("has_variable = sb_nrp_setup_pending_var", fallback)
        self.assertIn("sb_nrp_finalize_greater_republic = yes", fallback)
        self.assertIn("sb_apply_boer_republic_spawn_setup = yes", setup)
        self.assertIn("add_journal_entry = { type = je_sb_great_trek }", setup)
        self.assertIn("building = building_livestock_ranch", ranch)
        self.assertNotIn("building_maize_farm", ranch + setup)
        self.assertIn("has_building = $BUILDING$", relocate_one)
        self.assertEqual(2, relocate_one.count("is_building_type = $BUILDING$"))
        self.assertEqual(2, relocate_one.count("remove_building = $BUILDING$"))
        self.assertIn("building = $BUILDING$", relocate_one)
        self.assertIn("value = PREV.level", relocate_one)
        self.assertIn(
            "level = scope:sb_nrp_setup_actor.var:sb_nrp_relocated_building_levels_var",
            relocate_one,
        )
        self.assertNotIn(".type", relocate_one + relocate)
        inherited_types = set(re.findall(r"BUILDING\s*=\s*(building_[a-z0-9_]+)", relocate))
        self.assertTrue(
            {
                "building_tooling_workshop",
                "building_paper_mill",
                "building_chemical_plant",
                "building_shipyard",
                "building_arms_industry",
                "building_artillery_foundry",
                "building_livestock_ranch",
                "building_sugar_plantation",
                "building_banana_plantation",
                "building_barrack",
                "building_logging_camp",
                "building_fishing_wharf",
                "building_port",
                "building_construction_sector",
                "building_diamond_mine",
            }.issubset(inherited_types)
        )
        self.assertIn("sb_nrp_return_inherited_buildings_to_zul = yes", finalize)
        self.assertLess(
            finalize.index("sb_nrp_return_inherited_buildings_to_zul = yes"),
            finalize.index("sb_nrp_apply_boer_republic_setup = yes"),
        )
        self.assertLess(
            finalize.index("sb_nrp_apply_boer_republic_setup = yes"),
            finalize.index("sb_nrp_seed_livestock_ranch = yes"),
        )
        self.assertNotIn("create_building", finalize)
        self.assertNotIn("remove_building", finalize)
        self.assertIn("country_definition = cd:NRP", trek)
        self.assertIn("owns_entire_state_region = STATE_ZULULAND", trek)
        self.assertIn("id = sb_great_trek.046", trek)

    def test_rebellion_nrp_waits_for_the_secession_result_before_boundary_action(self):
        path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        finalize = object_block(path, "sb_nrp_finalize_greater_republic")
        handlers = object_block(
            "common/on_actions/sb_natal_interwar_on_action_handlers.txt",
            "sb_on_natal_zulu_secession_end",
        )

        self.assertIn("sb_nrp_direct_annexation_rebellion_pending_var", finalize)
        self.assertIn("sb_nrp_direct_annexation_rebellion_var", finalize)
        self.assertIn("exists = s:STATE_ZULULAND.region_state:NAL", finalize)
        direct_branch = finalize[finalize.index("sb_nrp_direct_annexation_rebellion_pending_var") :]
        self.assertIn("NOT = { global_var:sb_zululand_live_zul_scope ?= { is_country_alive = yes } }", direct_branch)
        self.assertIn("sb_nrp_boundary_not_before_var days = 30", direct_branch)
        self.assertGreaterEqual(
            finalize.count("remove_variable = sb_nrp_direct_annexation_rebellion_pending_var"),
            2,
        )
        self.assertIn("remove_variable = sb_nrp_direct_annexation_rebellion_var", handlers)
        self.assertIn("remove_variable = sb_nrp_boundary_pending_var", handlers)
        self.assertIn("sb_nrp_boundary_pending_var", handlers)
        self.assertIn("sb_nrp_boundary_not_before_var days = 30", handlers)
        self.assertIn("id = sb_zululand_settlement.209 days = 30 popup = no", handlers)

    def test_resolved_union_petition_is_not_scheduled_again(self):
        monthly = object_block(
            "common/scripted_effects/sb_zululand_settlement_effects.txt",
            "sb_nrp_monthly_housekeeping",
        )
        scheduler = next(block for block in nested_blocks(monthly, "if")
                         if "id = sb_zululand_settlement.220" in block)
        self.assertIn(
            "NOT = { has_variable = sb_nrp_union_petition_lapsed_var }",
            nested_blocks(scheduler, "limit")[0],
        )
        response = object_block("events/sb_zululand_settlement_events.txt", "sb_zululand_settlement.221")
        self.assertIn("flavor = sb_zululand_settlement.221.f", response)
        self.assertNotIn("custom_tooltip = sb_zululand_settlement.221.a.tt", response)
        refusal = next(block for block in nested_blocks(response, "option")
                       if "is_player = yes" in block)
        self.assertIn("set_variable = sb_nrp_union_petition_lapsed_var", refusal)
        self.assertIn("remove_variable = sb_nrp_union_petition_response_pending_var", refusal)
        # NRP protectorate fallback action must declare a diplomatic action texture.
        nrp_pact = object_block("common/diplomatic_actions/sb_subject_relationships.txt", "sb_nrp_protectorate")
        self.assertIn('texture = "gfx/interface/icons/diplomatic_action_icons/protectorate_15.dds"', nrp_pact)

    def test_chiefdoms_outcomes_apply_before_notification_and_do_not_repeat(self):
        path="events/sb_zululand_settlement_events.txt"
        for event_id in (110,112):
            self.assertIn("sb_zululand_chiefdoms_runtime_valid = yes",object_block(path,f"sb_zululand_settlement.{event_id}"))
        for event_id in (120,121,122,123):
            event=object_block(path,f"sb_zululand_settlement.{event_id}")
            self.assertIn("NOT = { has_variable = sb_zululand_result_notice_seen_var }",event)
            self.assertEqual(1,len(nested_blocks(event,"option")))
            self.assertNotIn("sb_zululand_finalize_",event)

    def test_resolution_has_no_unagreed_incident_or_unrelated_peace_gate(self):
        check=object_block("common/scripted_effects/sb_chiefdoms_contest_effects.txt","sb_chiefs_evaluate_contest")
        for unwanted in ("is_at_war","is_active_in_diplomatic_play","months_var","event_spacing_var","skirmish_fired_var","legitimacy"):
            self.assertNotIn(unwanted,check)
        self.assertIn("sb_zululand_chiefdoms_situation_active = yes",check)

    def test_boundary_timers_ai_safety_and_return_state_goals_are_fixed(self):
        path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        finalize = object_block(path, "sb_nrp_finalize_greater_republic")
        cutback = object_block(path, "sb_nrp_accept_boundary_cutback")
        strength = object_block(path, "sb_nrp_calculate_boundary_strength")
        roll = object_block(path, "sb_nrp_roll_boundary_response")
        goals = object_block(path, "sb_nrp_add_boundary_war_goals")
        support = object_block(path, "sb_nrp_accept_defence_request")
        decline = object_block(path, "sb_nrp_decline_defence_request")
        housekeeping = object_block(path, "sb_nrp_monthly_housekeeping")
        monthly = object_block(
            "common/on_actions/sb_regional_on_action_handlers.txt",
            "sb_on_eastern_sphere_monthly_pulse_country",
        )

        self.assertIn("sb_nrp_boundary_not_before_var days = 30", finalize)
        self.assertIn("id = sb_zululand_settlement.209 days = 30", finalize)
        self.assertIn("sb_nrp_union_wait_var months = 24", cutback)
        self.assertNotIn("sb_nrp_union_wait_var months = 36", cutback)
        self.assertNotIn("sb_nrp_accelerate_union_after_zululand_annexation", text(path))
        self.assertNotIn("sb_nrp_union_accelerated_var", housekeeping)
        self.assertIn("country_definition = cd:NRP", monthly)

        for threshold, chance in (
            ("0.50", "5"),
            ("0.75", "15"),
            ("1", "35"),
            ("1.50", "60"),
        ):
            self.assertRegex(
                strength,
                rf"sb_nrp_strength_ratio_var < {threshold}[\s\S]*?sb_nrp_refusal_chance_var value = {chance}",
            )
        self.assertIn("sb_nrp_refusal_chance_var value = 80", strength)
        self.assertIn("c:ORA.army_power_projection", strength)
        self.assertIn("c:TRN.army_power_projection", strength)
        self.assertIn("c:GBR.army_power_projection", strength)
        self.assertIn("multiply = 0.10", strength)
        self.assertIn("sb_nrp_subject_hard_safety = yes", roll)
        self.assertIn("sb_nrp_dynamic_hard_safety = yes", roll)
        self.assertIn("random_list = { 50 =", roll)

        self.assertEqual(3, goals.count("type = return_state"))
        self.assertIn("target_country = c:NRP", goals)
        self.assertIn("target_country = global_var:sb_zululand_live_zul_scope", goals)
        self.assertIn("sb_nrp_launch_boundary_confrontation = yes", support)
        deferred_pact = object_block(path, "sb_nrp_commit_deferred_defence_pact")
        self.assertIn("sb_nrp_deferred_defence_pact_pending_var", deferred_pact)
        self.assertIn("type = sb_boer_confederal_partner", deferred_pact)
        self.assertIn("is_at_war = no", deferred_pact)
        self.assertIn("is_active_in_diplomatic_play = no", deferred_pact)
        self.assertIn("sb_nrp_trn_defence_declined_pending_var", decline)
        self.assertIn("sb_nrp_launch_boundary_confrontation = yes", decline)
        started_boundary = object_block(path, "sb_nrp_configure_started_boundary_play")
        self.assertIn("change_relations = { country = c:NRP value = -50 }", started_boundary)
        self.assertIn("has_type = defensive_pact", started_boundary)
        self.assertNotIn("add_initiator_backers = { c:GBR }", goals)

        union_event = object_block(
            "events/sb_zululand_settlement_events.txt",
            "sb_zululand_settlement.221",
        )
        accept = option(union_event, "sb_zululand_settlement.221.a")
        refuse = option(union_event, "sb_zululand_settlement.221.b")
        self.assertIn("default_option = yes", accept)
        self.assertIn("ai_chance = { base = 100 }", accept)
        self.assertIn("is_player = yes", refuse)

    def test_nrp_union_refusal_and_boundary_launch_receipts_are_generation_safe(self):
        effects_path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        union_event = object_block(
            "events/sb_zululand_settlement_events.txt", "sb_zululand_settlement.221"
        )
        player_refusal = option(union_event, "sb_zululand_settlement.221.b")
        stale_defence = next(
            block
            for block in nested_blocks(
                object_block(
                    "events/sb_zululand_settlement_events.txt",
                    "sb_zululand_settlement.211",
                ),
                "option",
            )
            if "NOT = { AND =" in block
        )
        roll = object_block(effects_path, "sb_nrp_roll_boundary_response")
        refusal = object_block(effects_path, "sb_nrp_refuse_boundary_demand")
        cleanup = object_block(effects_path, "sb_nrp_clear_boundary_confrontation_runtime")
        configured = object_block(effects_path, "sb_nrp_configure_started_boundary_play")

        # A Clausewitz object may have only one trigger key. The refusal is
        # available only to a living independent player TRN with a live receipt.
        self.assertEqual(1, player_refusal.count("trigger ="))
        self.assertIn("is_player = yes", player_refusal)
        self.assertIn("sb_nrp_union_petition_response_pending_var", player_refusal)

        # The shared AI receipt is created only after this refusal is delivered,
        # then every stale/cancel route removes it before another request can use it.
        self.assertNotIn("sb_nrp_shared_refusal_commitment_var", roll)
        self.assertIn("sb_nrp_shared_refusal_commitment_var", refusal)
        self.assertIn("if = { limit = { is_ai = yes }", refusal)
        self.assertIn("remove_variable = sb_nrp_shared_refusal_commitment_var", stale_defence)
        self.assertIn("c:TRN ?=", cleanup)
        self.assertIn("remove_variable = sb_nrp_shared_refusal_commitment_var", cleanup)

        transient_start = validate.extract_braced(
            configured,
            configured.index("else_if = {", configured.index("A real leased root")),
        )
        permanent_loss = validate.extract_braced(
            configured,
            configured.index("else_if = {", configured.index("durable route authority")),
        )
        # A leased real root with political authority but wrong target shape is
        # unbound and retryable: only its lease/scaffolding is cleared.
        self.assertIn("sb_nrp_boundary_current_political_authority = yes", transient_start)
        self.assertIn("remove_variable = sb_nrp_boundary_launch_lease_var", transient_start)
        self.assertNotIn("sb_nrp_clear_boundary_confrontation_runtime", transient_start)
        self.assertNotIn("sb_nrp_add_boundary_war_goals", transient_start)
        self.assertNotIn("sb_nrp_trn_defence_accepted_pending_var", transient_start)
        self.assertNotIn("sb_nrp_trn_defence_declined_pending_var", transient_start)
        # Lost political authority takes the central terminal cleanup and leaves
        # the unbound engine play without a route receipt or mutation authority.
        self.assertIn("sb_nrp_clear_boundary_confrontation_runtime = yes", permanent_loss)
        self.assertIn("remove_variable = sb_nrp_boundary_launch_lease_var", permanent_loss)

    def test_unrelated_imperial_wars_do_not_stall_the_nrp_boundary_demand(self):
        trigger = object_block(
            "common/scripted_triggers/sb_zululand_settlement_triggers.txt",
            "sb_nrp_boundary_demand_can_open",
        )
        selector = object_block(
            "common/scripted_effects/sb_zululand_settlement_effects.txt",
            "sb_nrp_select_boundary_initiator",
        )

        for country in ("c:NAL", "c:GBR"):
            self.assertIn(country + " ?= { sb_nrp_can_issue_boundary_demand = yes }", trigger)
            self.assertIn(country + " ?= { sb_nrp_can_issue_boundary_demand = yes }", selector)
        self.assertIn("sb_nrp_at_peace_on_boundary = yes", trigger)
        launch = object_block(
            "common/scripted_triggers/sb_zululand_settlement_triggers.txt",
            "sb_nrp_boundary_current_launch_authority",
        )
        self.assertIn("is_active_in_diplomatic_play = no", launch)

    def test_direct_rebellion_boundary_targets_natal_without_changing_the_crown_route(self):
        path = "common/scripted_effects/sb_zululand_settlement_effects.txt"
        cutback = object_block(path, "sb_nrp_accept_boundary_cutback")
        goals = object_block(path, "sb_nrp_add_boundary_war_goals")
        launch = object_block(path, "sb_nrp_launch_boundary_confrontation")
        event = object_block(
            "events/sb_zululand_settlement_events.txt",
            "sb_zululand_settlement.230",
        )
        crown_event = object_block(
            "events/sb_zululand_settlement_events.txt",
            "sb_zululand_settlement.210",
        )
        notice = object_block(
            "events/sb_zululand_settlement_events.txt",
            "sb_zululand_settlement.231",
        )

        self.assertIn("sb_nrp_direct_annexation_rebellion_var", cutback)
        self.assertIn("c:NAL = { sb_nrp_return_boundary_districts = yes }", cutback)
        self.assertIn("global_var:sb_zululand_live_zul_scope = { sb_nrp_return_boundary_districts = yes }", cutback)
        self.assertEqual({"xBE6FEE", "x904EBE", "x9E9742"}, province_values(object_block(path, "sb_nrp_return_boundary_districts")))

        self.assertIn("type = annex_country", goals)
        self.assertIn("holder = c:NAL", goals)
        self.assertIn("target_country = c:NRP", goals)
        self.assertIn("holder = c:NRP", goals)
        self.assertIn("target_country = c:NAL", goals)
        self.assertIn("target_state = scope:sb_nrp_boundary_natal_state", goals)
        self.assertIn("sb_nrp_boundary_current_launch_authority = yes", launch)
        self.assertIn("sb_nrp_boundary_initiator_scope", launch)
        self.assertIn("set_variable = sb_nrp_boundary_launch_lease_var", launch)
        self.assertIn("target_country = c:TRN", launch)
        self.assertIn("target_country = c:NRP", launch)
        authority = object_block(
            "common/scripted_triggers/sb_zululand_settlement_triggers.txt",
            "sb_nrp_boundary_current_launch_authority",
        )
        self.assertIn("sb_nrp_direct_annexation_rebellion_var", authority)

        self.assertIn("sb_nrp_direct_annexation_rebellion_var", event)
        self.assertIn("sb_nrp_notify_natal_of_boundary_cutback = yes", event)
        self.assertIn("sb_nrp_notify_natal_of_boundary_cutback = yes", crown_event)
        self.assertIn("sb_nrp_refuse_boundary_demand = yes", event)
        self.assertIn("country_definition = cd:NAL", notice)
        self.assertIn("sb_nrp_boundary_cutback_notification_pending_var", notice)
        self.assertIn("sb_nrp_accept_boundary_cutback = yes", notice)
        self.assertIn("sb_nrp_seed_livestock_ranch = yes", cutback)

    def test_nieuwe_republiek_uses_the_supplied_flag(self):
        coa = object_block("common/coat_of_arms/coat_of_arms/sb_countries.txt", "NRP")
        flag = object_block("common/flag_definitions/sb_flag_definitions.txt", "NRP")
        self.assertIn('texture = "te_nrp_nieuwe_republiek_flag.tga"', coa)
        self.assertIn("coa = NRP", flag)
        self.assertTrue(
            (ROOT / "gfx/flags/source/Flag_of_Nieuwe_Republiek.svg").is_file()
        )
        self.assertTrue(
            (
                ROOT
                / "gfx/coat_of_arms/textured_emblems/te_nrp_nieuwe_republiek_flag.tga"
            ).is_file()
        )

    def test_nieuwe_republiek_has_a_distinct_sky_blue_map_colour(self):
        country = object_block(
            "common/country_definitions/zz_sb_southern_africa_country_definition_overrides.txt",
            "NRP",
        )
        self.assertIn("color = { 87 178 224 }", country)

    def test_shepstone_land_mechanics_follow_natal_government_law(self):
        amendment = object_block(
            "common/amendments/sb_amendments.txt", "amendment_sb_shepstone_system"
        )

        self.assertIn("tax_land_add = 0.1", amendment)
        self.assertNotIn("country_tax_income_add", amendment)
        for modifier in (
            "building_subsistence_output_mult = 0.30",
            "building_minimum_incorporated_subsistence_employment_add = 0.80",
            "state_minimum_incorporated_subsistence_arable_land_add = 0.15",
            "state_migration_pull_mult = -0.35",
        ):
            self.assertIn(modifier, amendment)
        self.assertNotIn(
            "sb_natal_shepstone_reserves",
            text("common/static_modifiers/sb_modifiers.txt"),
        )
        self.assertNotIn(
            "sb_natal_sync_shepstone_state_modifier",
            text("common/scripted_effects/sb_natal_interwar_effects.txt"),
        )


if __name__ == "__main__":
    unittest.main()
