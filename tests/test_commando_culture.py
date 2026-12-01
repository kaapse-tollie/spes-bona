"""Execute the Commando and Inboekstelsel effects against shared culture objects."""
import unittest
from unittest.mock import patch

from tests.test_zulu_court_politics import CourtRuntime, TRIGGERS, definitions, with_parameters
from tests.test_zulu_institutions_laws import ROOT, child, read, statements
from tools.check_override_inventory import find_object


EFFECTS = definitions("common/scripted_effects/sb_afrikaner_merger_effects.txt")
EFFECTS.update(definitions("common/scripted_effects/sb_dutch_settler_effects.txt"))
INBOEKSTELSEL = definitions("common/scripted_effects/sb_inboekstelsel_effects.txt")
AMENDMENT = find_object(read(ROOT, "common/amendments/sb_amendments.txt"), "amendment_sb_commando_corps")
COMMANDO = "amendment_type:amendment_sb_commando_corps"


class CommandoRuntime(CourtRuntime):
    def __init__(self):
        super().__init__([])
        self.cultures = {key: {"id": key, "vars": {}, "obsessions": {"meat"}}
                         for key in ("cu:cape_dutch", "cu:boer", "cu:afrikaner")}
        self.countries = {}
        self.add_country("SAF", "cu:british")

    def add_country(self, tag, primary):
        country = {
            "id": tag, "alive": True, "vars": {}, "primaries": {primary},
            "active_law:lawgroup_army_model": {"amendments": set()},
        }
        self.countries["c:" + tag] = country
        return country

    def ref(self, key, scope, prev=None):
        if key in self.cultures:
            return self.cultures[key]
        if key in self.countries:
            return self.countries[key]
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key == "has_cultural_obsession":
                valid = value in scope["obsessions"]
            elif key == "has_amendment":
                valid = value in scope["amendments"]
            elif key == "any_country":
                valid = any(self.condition(value, c, scope) for c in self.countries.values())
            elif key == "country_has_primary_culture":
                valid = value in scope["primaries"]
            elif key == "any_scope_pop":
                valid = any(self.condition(value, pop, scope) for pop in scope["pops"])
            else:
                valid = super().condition([(key, op, value)], scope, prev)
            if not valid:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key in EFFECTS:
                body = with_parameters(EFFECTS[key], value) if isinstance(value, list) else EFFECTS[key]
                self.effect(body, scope, prev)
            elif key == "add_cultural_obsession":
                scope["obsessions"].add(value)
            elif key == "remove_cultural_obsession":
                scope["obsessions"].remove(value)
            elif key == "add_primary_culture":
                scope["primaries"].add(value)
            elif key == "remove_primary_culture":
                scope["primaries"].remove(value)
            elif key == "every_scope_state":
                limit = next(v for k, _, v in value if k == "limit")
                for state in scope["states"]:
                    if self.condition(limit, state, scope):
                        self.effect([n for n in value if n[0] != "limit"], state, scope)
            elif key == "add_loyalists_in_state":
                args = {name: arg for name, _, arg in value}
                scope["awards"].append((self.ref(args["culture"], scope)["id"], args["value"]))
            elif key in ("every_country", "every_scope_pop", "every_state_region", "every_character"):
                # The fixture only populates countries. The WP-A1 population and homeland tests
                # exercise the other iterators with actual candidates.
                candidates = self.countries.values() if key == "every_country" else ()
                limit = next((v for k, _, v in value if k == "limit"), [])
                for candidate in candidates:
                    if self.condition(limit, candidate, scope):
                        self.effect([n for n in value if n[0] != "limit"], candidate, scope)
            else:
                super().effect([(key, op, value)], scope, prev)

    def amendment(self, callback, country, *, native_change_first=True):
        amendments = country["active_law:lawgroup_army_model"]["amendments"]
        change = amendments.add if callback == "on_activate" else amendments.remove
        if native_change_first:
            change(COMMANDO)
        self.effect(statements(child(AMENDMENT, callback)), country)
        if not native_change_first:
            change(COMMANDO)

    def legacy_holder(self, tag):
        country = self.add_country(tag, "cu:boer")
        country["active_law:lawgroup_army_model"]["amendments"].add(COMMANDO)
        self.obsessions("boer").add("small_arms")
        return country

    def obsessions(self, culture):
        return self.cultures["cu:" + culture]["obsessions"]


@patch.dict(TRIGGERS, definitions("common/scripted_triggers/sb_afrikaner_bond_triggers.txt"))
class CommandoCultureTests(unittest.TestCase):
    def test_only_final_repeal_removes_the_shared_grant_in_either_callback_order(self):
        for native_change_first in (False, True):
            with self.subTest(native_change_first=native_change_first):
                world = CommandoRuntime()
                republics = [world.add_country(tag, "cu:boer") for tag in ("TRN", "ORA")]
                for country in republics:
                    world.amendment("on_activate", country, native_change_first=native_change_first)
                world.amendment("on_deactivate", republics[0], native_change_first=native_change_first)
                self.assertEqual({"meat", "small_arms"}, world.obsessions("boer"))
                world.amendment("on_deactivate", republics[1], native_change_first=native_change_first)
                self.assertEqual({"meat"}, world.obsessions("boer"))

    def test_legacy_repeal_keeps_the_grant_until_the_last_boer_holder(self):
        for native_change_first in (False, True):
            for holders in (("legacy", "legacy"), ("legacy", "tracked"), ("tracked", "legacy")):
                with self.subTest(native_change_first=native_change_first, holders=holders):
                    world = CommandoRuntime()
                    republics = []
                    for tag, kind in zip(("ORA", "TRN"), holders):
                        if kind == "legacy":
                            country = world.legacy_holder(tag)
                            country["primaries"] = {"cu:british"}
                        else:
                            country = world.add_country(tag, "cu:boer")
                            world.amendment("on_activate", country)
                        republics.append(country)
                    cape = world.add_country("CAP", "cu:cape_dutch")
                    world.amendment("on_activate", cape)
                    world.amendment("on_deactivate", republics[0], native_change_first=native_change_first)
                    self.assertEqual({"meat", "small_arms"}, world.obsessions("boer"))
                    world.amendment("on_deactivate", republics[1], native_change_first=native_change_first)
                    self.assertEqual({"meat"}, world.obsessions("boer"))
                    self.assertEqual({"meat", "small_arms"}, world.obsessions("cape_dutch"))

    def test_merger_transfers_legacy_grants_even_after_a_holder_loses_boer_primary(self):
        world = CommandoRuntime()
        republic = world.legacy_holder("TRN")
        other = world.legacy_holder("ORA")
        other["primaries"] = {"cu:british"}
        world.effect(EFFECTS["sb_apply_afrikaner_merger"], world.countries["c:SAF"])
        self.assertEqual({"meat"}, world.obsessions("boer"))
        self.assertEqual({"cu:british"}, other["primaries"])
        for holder in (republic, other):
            self.assertIs(holder["vars"]["sb_commando_culture"], world.cultures["cu:afrikaner"])
        world.amendment("on_deactivate", republic)
        self.assertEqual({"meat", "small_arms"}, world.obsessions("afrikaner"))
        world.amendment("on_deactivate", other)
        self.assertEqual({"meat"}, world.obsessions("afrikaner"))

    def test_merger_moves_a_live_amendment_even_after_its_holder_loses_the_primary(self):
        for tag in ("ABY", "CAP"):
            with self.subTest(tag=tag):
                world = CommandoRuntime()
                country = world.add_country(tag, "cu:cape_dutch")
                world.amendment("on_activate", country)
                self.assertIn("small_arms", world.obsessions("cape_dutch"))
                country["primaries"] = {"cu:anglo_african"}
                world.effect(EFFECTS["sb_apply_afrikaner_merger"], world.countries["c:SAF"])
                self.assertEqual({"cu:anglo_african"}, country["primaries"])
                self.assertEqual({"meat"}, world.obsessions("cape_dutch"))
                self.assertEqual({"meat", "small_arms"}, world.obsessions("afrikaner"))
                world.amendment("on_deactivate", country)
                self.assertEqual({"meat"}, world.obsessions("afrikaner"))

    def test_amendment_leaves_independently_acquired_obsessions_intact(self):
        world = CommandoRuntime()
        republic = world.add_country("TRN", "cu:boer")
        for culture in ("boer", "afrikaner"):
            world.obsessions(culture).add("small_arms")
        world.amendment("on_activate", republic)
        world.effect(EFFECTS["sb_apply_afrikaner_merger"], world.countries["c:SAF"])
        world.amendment("on_deactivate", republic)
        for culture in ("boer", "afrikaner"):
            self.assertEqual({"meat", "small_arms"}, world.obsessions(culture))

    def test_cape_dutch_secession_grants_the_obsession_to_its_own_culture(self):
        world = CommandoRuntime()
        republic = world.add_country("D01", "cu:cape_dutch")
        world.amendment("on_activate", republic)
        self.assertEqual({"meat"}, world.obsessions("boer"))
        self.assertEqual({"meat", "small_arms"}, world.obsessions("cape_dutch"))


class InboekstelselRecipientsTests(unittest.TestCase):
    def test_each_action_uses_one_phase_appropriate_settler_cohort_per_state(self):
        calls = []
        def find_awards(nodes):
            for key, _, value in nodes:
                if key == "sb_change_inboekstelsel_loyalists":
                    calls.append(value)
                elif isinstance(value, list):
                    find_awards(value)
        for action in ("sb_inboekstelsel_enforce", "sb_inboekstelsel_relax"):
            find_awards(INBOEKSTELSEL[action])
        self.assertEqual(["0.05", "0.025", "-0.01"], [args[0][2] for args in calls])
        for tag, primary in (("TRN", "cu:boer"), ("CAP", "cu:cape_dutch"), ("ABY", "cu:cape_dutch")):
            for merged in (False, True):
                with self.subTest(tag=tag, merged=merged):
                    world = CommandoRuntime()
                    country = world.add_country(tag, primary)
                    if merged:
                        world.global_vars["sb_afrikaner_merger_done"] = 1
                    country["states"] = [
                        {"pops": [{"culture": culture} for culture in world.cultures.values()], "awards": []},
                        {"pops": [], "awards": []},
                    ]
                    for args in calls:
                        world.effect(with_parameters(INBOEKSTELSEL["sb_change_inboekstelsel_loyalists"], args), country)
                    recipient = "cu:afrikaner" if merged else primary
                    self.assertEqual([(recipient, v) for v in ("0.05", "0.025", "-0.01")], country["states"][0]["awards"])
                    self.assertEqual([], country["states"][1]["awards"])
