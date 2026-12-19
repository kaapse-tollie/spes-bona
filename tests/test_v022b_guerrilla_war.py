"""WP-B4 source-driven regression checks. Native delivery is covered by DP replay."""
import re
import unittest

from tests.test_zulu_court_politics import CourtRuntime, definitions as parcel_definitions, with_parameters
from tests.test_zulu_frontier_followup import block, field
from tests.test_zulu_institutions_laws import ROOT as PARCEL_ROOT
from tools.check_override_inventory import extract_top_level_blocks as parcel_blocks
from tools.validate import HUB_RE


class GuerrillaParcelRuntime(CourtRuntime):
    """Execute B4's parcel effects, modelling native province moves and annexation."""
    effects = parcel_definitions('common/scripted_effects/sb_boer_guerrilla_effects.txt')
    parcel_gate = parcel_definitions('common/scripted_triggers/sb_boer_guerrilla_triggers.txt')['sb_bg_has_non_anchor_returns']
    regions = {
        'STATE_TRANSVAAL': 'MTB', 'STATE_EAST_TRANSVAAL': 'PDI',
        'STATE_NORTHERN_TRANSVAAL': 'VND', 'STATE_VRYSTAAT': 'ORA',
        'STATE_DRAKENSBERG': 'BST', 'STATE_NATAL': 'NGI', 'STATE_ZULULAND': 'ZUL',
    }
    map_blocks = parcel_blocks((PARCEL_ROOT / 'map_data/state_regions/04_subsaharan_africa.txt').read_text(encoding='utf-8-sig'))

    def __init__(self):
        super().__init__([])
        self.scopes['root'] = {'id': 'foreign_play', 'vars': {}}
        self.refs = {}
        self.splits = {}
        self.provinces = {}
        self.fail_transfer = None
        self.trace = []
        for tag in (*self.regions.values(), 'TRN', 'CAP', 'GBR'):
            self.refs['c:' + tag] = {'id': tag, 'alive': True, 'vars': {}}
        self.gbr = self.refs['c:GBR']
        self.gbr['sb_bg_members'] = [self.refs['c:ORA'], self.refs['c:TRN']]
        for name, tag in self.regions.items():
            region = self.refs['s:' + name] = {'id': name, 'vars': {}}
            group = re.search(r'provinces\s*=\s*\{([^}]+)\}', self.map_blocks[name])[1]
            for province in re.findall(r'x[\dA-F]{6}', group):
                self.provinces[province] = self.refs['p:' + province] = {'id': province, 'region': region}
                self.move(province, self.refs['c:' + tag])

    def move(self, province, country):
        parcel = self.provinces[province]
        split = self.splits.setdefault((parcel['region']['id'], id(country)),
                                       {'state_region': parcel['region'], 'owner': country, 'vars': {}, 'num_provinces': 0})
        if 'state' in parcel:
            parcel['state']['num_provinces'] -= 1
        parcel['state'] = split
        split['num_provinces'] += 1

    def owners(self):
        return {p: node['state']['owner']['id'] for p, node in self.provinces.items()}

    def ref(self, key, scope, prev=None):
        if key.startswith(('c:', 'p:', 's:')):
            head, _, tail = key.partition('.')
            item = self.refs.get(head)
            return self.ref(tail, item) if tail and item else item
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key == 'is_capital':
                if (scope['owner'].get('capital') is scope) != (value == 'yes'):
                    return False
            elif key == 'is_player':
                if scope.get('player', False) != (value == 'yes'):
                    return False
            elif key == 'sb_bg_has_non_anchor_returns':
                if self.condition(self.parcel_gate, scope, prev) != (value == 'yes'):
                    return False
            elif key == 'any_scope_state':
                states = [s for s in self.splits.values() if s['num_provinces'] and s['owner'] is scope]
                conditions = [n for n in value if n[0] != 'count']
                minimum = next((int(v) for k, op, v in value if k == 'count' and op == '>='), 1)
                if sum(self.condition(conditions, s, scope) for s in states) < minimum:
                    return False
            elif not super().condition([(key, op, value)], scope, prev):
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key.startswith(('c:', 's:', 'p:')):
                target = self.ref(key, scope, prev)
                if target is not None:
                    self.effect(value, target, scope)
                elif op != '?=':
                    raise AssertionError(key)
            elif key in self.effects:
                body = with_parameters(self.effects[key], value) if isinstance(value, list) else self.effects[key]
                self.effect(body, scope, prev)
            elif key == 'create_country':
                fields = {k: v for k, _, v in value}
                country = self.refs['c:' + fields['tag']] = {'id': fields['tag'], 'alive': True, 'vars': {}}
                donor = self.ref(fields['origin'], scope)
                province = self.ref(fields['province'], scope)
                assert province['state']['owner'] is donor
                self.move(province['id'], country)
                self.trace.append(('seed', province['id']))
            elif key == 'set_capital':
                scope['capital'] = self.splits[(value, id(scope))]
            elif key == 'set_owner_of_provinces':
                fields = {k: v for k, _, v in value}
                recipient = self.ref(fields['country'], scope, prev)
                for province, _, _ in fields['provinces']:
                    assert self.provinces[province]['region'] is scope
                    if (province, recipient['id']) != self.fail_transfer:
                        self.move(province, recipient)
            elif key == 'annex':
                source = self.ref(value, scope, prev)
                self.trace.append(('annex', source['id'], scope['id']))
                for province, node in self.provinces.items():
                    if node['state']['owner'] is source:
                        self.move(province, scope)
                source['alive'] = False
                self.refs.pop('c:' + source['id'])
            elif key == 'save_temporary_scope_as':
                self.scopes[value] = scope
            elif key == 'remove_list_variable':
                fields = {k: v for k, _, v in value}
                target = self.ref(fields['target'], scope, prev)
                scope[fields['name']] = [item for item in scope.get(fields['name'], []) if item is not target]
            elif key == 'sb_normalize_afrikaner_primary':
                pass  # Merger behaviour is exercised by the v0.22a tests.
            else:
                super().effect([(key, op, value)], scope, prev)

    def run(self, effect):
        self.effect(self.effects[effect], self.gbr)


class GuerrillaParcelTests(unittest.TestCase):
    def test_manifest_protects_hub_provinces_and_uses_live_fixed_city(self):
        rt = GuerrillaParcelRuntime()
        manifests = {}
        hubs = {}
        for key, _, value in rt.effects['sb_bg_each_parcel']:
            if key.startswith('p:'):
                city = key[2:]
                continue
            self.assertEqual(key, '$ACTION$')
            row = {k: v for k, _, v in value}
            region = row['REGION']
            source = rt.map_blocks[region]
            self.assertEqual(city, re.search(r'\bcity\s*=\s*"(x[\dA-F]+)"', source)[1])
            hubs.update({(region, kind): province for kind, province in HUB_RE.findall(source)})
            impassable = re.search(r'\bimpassable\s*=\s*\{([^}]*)\}', source)
            self.assertTrue(impassable is None or row['ID'] not in impassable[1])
            self.assertEqual(rt.provinces[row['ID']]['region']['id'], region)
            self.assertNotIn(row['ID'], manifests)
            manifests[row['ID']] = region
        self.assertEqual(set(manifests), {
            'xA84679', 'xBD0AEB', 'xD34CB1', 'x0A09B9', 'xE1EAA4',
            'x11A090', 'xB1F868', 'xCD31DB', 'x1A084B', 'xBFA16B', 'xE882CE',
        })
        self.assertEqual(len(hubs), 30)
        self.assertEqual(hubs["STATE_NATAL", "farm"], hubs["STATE_NATAL", "wood"])
        self.assertEqual(hubs["STATE_EAST_TRANSVAAL", "farm"], "xA30505")
        hub_provinces = set(hubs.values())
        self.assertEqual(len(hub_provinces), 29)
        self.assertTrue(hub_provinces.isdisjoint(manifests))

    def test_neutral_owners_lose_no_parcels_and_only_seed_returns_to_ora(self):
        rt = GuerrillaParcelRuntime()
        before = rt.owners()
        rt.run('sb_bg_create_parcels')
        self.assertEqual([('seed', 'x0A09B9')], rt.trace)
        self.assertEqual({'x0A09B9'}, {p for p, owner in rt.owners().items() if owner == 'BCM'})
        district = rt.refs['c:BCM']['capital']
        district['vars']['sb_bg_district_army'] = {'owner': rt.refs['c:BCM']}
        rt.run('sb_bg_return_parcels')
        self.assertNotIn('sb_bg_district_army', district['vars'])
        self.assertEqual(before, rt.owners())
        self.assertEqual(('annex', 'BCM', 'ORA'), rt.trace[-1])

    def test_capital_without_fixed_city_and_last_province_are_protected(self):
        rt = GuerrillaParcelRuntime()
        trn = rt.refs['c:TRN']
        rt.move('xA84679', trn)
        rt.move('x1EFDDB', trn)
        trn['capital'] = rt.provinces['xA84679']['state']
        for province in ('x11A090', 'xB1F868', 'xCD31DB'):
            rt.move(province, trn)
        rt.run('sb_bg_create_parcels')
        self.assertEqual('TRN', rt.owners()['xA84679'])
        self.assertEqual(['BCM', 'BCM', 'TRN'], [rt.owners()[p] for p in ('x11A090', 'xB1F868', 'xCD31DB')])
        self.assertEqual(['STATE_VRYSTAAT', 'STATE_NATAL'], [s['id'] for s in rt.gbr['sb_bg_districts']])

    def test_all_eleven_can_move_and_third_party_acquisitions_survive_both_settlements(self):
        for pacify in (True, False):
            with self.subTest(pacify=pacify):
                rt = GuerrillaParcelRuntime()
                for province, node in rt.provinces.items():
                    if node['region']['id'] != 'STATE_VRYSTAAT':
                        rt.move(province, rt.refs['c:TRN'])
                rt.refs['c:TRN']['capital'] = rt.provinces['x04FA29']['state']
                before = rt.owners()
                rt.run('sb_bg_create_parcels')
                self.assertEqual(11, len(rt.gbr['sb_bg_parcels']))
                self.assertEqual(7, len(rt.gbr['sb_bg_districts']))
                self.assertEqual(('seed', 'xA84679'), rt.trace[0])
                rt.move('xBD0AEB', rt.refs['c:CAP'])
                rt.move('xCD31DB', rt.gbr)
                before.update(xBD0AEB='CAP', xCD31DB='GBR')
                if pacify:
                    rt.gbr['vars']['sb_bg_pacifying'] = True
                rt.run('sb_bg_return_parcels')
                self.assertEqual(before, rt.owners())
                self.assertEqual(('annex', 'BCM', 'TRN'), rt.trace[-1])  # final province's verified home
                self.assertEqual([], rt.gbr['sb_bg_returnable_parcels'])
                self.assertFalse(any(k.startswith('sb_bg_owner_') for k in rt.gbr['vars']))
                self.assertTrue(all('sb_bg_recruiting_home' not in s['vars'] for s in rt.splits.values() if s['num_provinces']))

    def test_failed_transfer_rolls_back_only_this_attempt_and_allows_retry(self):
        rt = GuerrillaParcelRuntime()
        rt.move('xA84679', rt.refs['c:TRN'])
        rt.move('x04FA29', rt.refs['c:TRN'])
        before = rt.owners()
        rt.fail_transfer = ('x0A09B9', 'BCM')
        rt.run('sb_bg_create_parcels')
        self.assertEqual(before, rt.owners())
        self.assertNotIn('c:BCM', rt.refs)
        self.assertFalse(rt.gbr['vars'])
        rt.fail_transfer = None
        rt.run('sb_bg_create_parcels')
        self.assertEqual(2, len(rt.gbr['sb_bg_parcels']))

    def test_unrelated_bcm_and_no_admissible_land_leave_no_episode_records(self):
        for pre_existing in (False, True):
            with self.subTest(pre_existing=pre_existing):
                rt = GuerrillaParcelRuntime()
                if pre_existing:
                    rt.refs['c:BCM'] = {'id': 'BCM', 'alive': True}
                else:
                    rt.gbr['sb_bg_members'] = []
                before = rt.owners()
                rt.run('sb_bg_create_parcels')
                self.assertEqual(before, rt.owners())
                self.assertEqual([], rt.trace)
                self.assertFalse(rt.gbr['vars'])

    def test_muster_uses_researched_unit_types_in_the_recruiting_split(self):
        rt = GuerrillaParcelRuntime()
        muster = rt.effects['sb_bg_muster'][0][2]
        army_setup = next(body for key, _, body in muster if key == 'c:BCM')
        self.assertEqual(2, sum(key == 'if' for key, _, _ in army_setup[:6]))
        # Keep each complete if/else_if/else chain.
        select_units = army_setup[:6]
        profiles = [(set(), 'irregular_infantry', 'irregular_infantry'),
                    ({'standing_army'}, 'irregular_infantry', 'hussars'),
                    ({'line_infantry'}, 'line_infantry', 'dragoons'),
                    ({'general_staff', 'line_infantry'}, 'skirmish_infantry', 'dragoons')]
        class MusterTechnology(CourtRuntime):
            def condition(self, nodes, scope, prev=None):
                if len(nodes) == 1 and nodes[0][0] == 'has_technology_researched':
                    return nodes[0][2] in scope['techs']
                return super().condition(nodes, scope, prev)
        selector = MusterTechnology([])
        for techs, infantry, support in profiles:
            with self.subTest(techs=techs):
                scopes = {body[0][2]: key for key, _, body in selector.branches(select_units, {'techs': techs})}
                self.assertEqual(scopes, {'sb_bg_infantry': 'unit_type:combat_unit_type_' + infantry,
                                          'sb_bg_support': 'unit_type:combat_unit_type_' + support})
        create = next(body for key, _, body in rt.effects['sb_bg_raise_commando'] if key == 'create_military_formation')
        units = [{k: v for k, _, v in body} for key, _, body in create if key == 'combat_unit']
        self.assertEqual([(u['type'], u['count']) for u in units], [('scope:sb_bg_infantry', '2'), ('scope:sb_bg_support', '1')])
        self.assertTrue(all(u['state_region'] == 'scope:sb_bg_recruiting_state.state_region' for u in units))

    def test_historical_generals_export_handles_and_match_their_coming_of_age(self):
        rt = GuerrillaParcelRuntime()
        templates = parcel_definitions('common/character_templates/sb_boer_guerrilla_characters.txt')
        effects = parcel_blocks((PARCEL_ROOT / 'common/scripted_effects/sb_boer_guerrilla_effects.txt').read_text(encoding='utf-8-sig'))
        sources = effects['sb_bg_muster'] + effects['sb_bg_call_up_smuts']
        calls = re.findall(r'TEMPLATE = (BCM_\w+) ADULT = ([\d.]+) DEATH = ([\d.]+)', sources)
        self.assertEqual({t for t, _, _ in calls}, set(templates))
        for template, adult, death in calls:
            fields = {k: v for k, _, v in templates[template]}
            year, month, day = map(int, fields['birth_date'].split('.'))
            self.assertEqual(adult, f'{year + 16}.{month}.{day}')
            self.assertGreater(int(death.split('.')[0]), year + 16)
            self.assertEqual((fields['culture'], fields['historical'], fields['is_general']), ('cu:boer', 'yes', 'yes'))
        assign = rt.effects['sb_bg_assign_officer']
        branches = [body for key, _, body in assign if key in ('if', 'else_if')]
        creations = [options for branch in branches for key, _, options in branch if key == 'create_character']
        self.assertEqual(2, len(creations))
        for options in creations:
            self.assertIn(('save_scope_as', '=', 'sb_bg_officer'), options)
        self.assertIn('NOT = { is_template_used = $TEMPLATE$ }', effects['sb_bg_assign_officer'])


class GuerrillaFrontAndGoalTests(unittest.TestCase):
    """Exercise the shipped gates with independent country, battle and play roots."""

    @classmethod
    def setUpClass(cls):
        from tests.test_klip_river_colonial_delivery import expression
        from tools.check_override_inventory import find_object
        from pathlib import Path

        cls.directory = Path(__file__).resolve().parents[1]
        def source(path):
            return (cls.directory / path).read_text(encoding="utf-8-sig")

        def trigger(name):
            return expression(find_object(source("common/scripted_triggers/sb_boer_guerrilla_triggers.txt"), name))

        cls.gates = {name: trigger(name) for name in (
            "sb_bg_is_war_region", "sb_bg_is_bound_battle", "sb_bg_is_skirmish_battle_side",
            "sb_bg_is_bound_demand",
        )}
        cls.gates["is_in_guerilla_war"] = expression(find_object(
            source("common/scripted_triggers/zz_sb_guerrilla_war_override.txt"), "is_in_guerilla_war", directive="REPLACE"
        ))
        cls.goals = {}
        for outcome in ("liberation", "pacification"):
            block = find_object(source("common/war_goal_types/sb_boer_guerrilla_war_goals.txt"),
                                "sb_boer_guerrilla_" + outcome)
            # settings contains native list atoms; only parse the two predicate blocks.
            from tools.validate import extract_braced
            for section in ("valid", "on_enforced"):
                start = block.index("\t" + section + " =")
                nodes = expression(extract_braced(block, start))
                cls.goals[outcome, section] = nodes if section == "valid" else dict(dict(nodes)["if"])["limit"]

    def setUp(self):
        self.links = {
            ("side", "province"): "rural", ("rural", "state"): "split",
            ("split", "state_region"): "s:STATE_TRANSVAAL", ("side", "battle"): "engagement",
            ("engagement", "front"): "southern", ("play", "war"): "war",
        }
        self.names = {"root": "side", "scope:character": "general", "global_var:sb_bg_play_scope": "play",
                      "c:GBR": "GBR", "scope:target_country": "GBR", "scope:diplomatic_play": "play"}
        self.fronts = {"war": ["southern", "second_southern_front"]}
        self.lists = {"sb_bg_skirmish_var"}
        self.carlist = set()
        self.variables = {"GBR": {"sb_bg_active"}}

    def evaluate(self, nodes, current, parameters=None):
        parameters = parameters or {}
        def resolve(path):
            first, *rest = path.split(".")
            if first == "this":
                result = current
            elif first in self.names:
                result = self.names[first]
            elif first.startswith("s:"):
                result = first
            else:
                result = self.links.get((current, first))
            for link in rest:
                result = self.links.get((result, link))
            return result

        def test(key, value):
            if key in ("AND", "OR", "NOT"):
                terms = (test(k, v) for k, v in value)
                return all(terms) if key == "AND" else (any(terms) if key == "OR" else not any(terms))
            if key == "trigger_if":
                return (not self.evaluate(dict(value)["limit"], current, parameters)
                        or self.evaluate([(k, v) for k, v in value if k != "limit"], current, parameters))
            if key in self.gates:
                arguments = dict(value) if isinstance(value, list) else parameters
                return self.evaluate(self.gates[key], current, arguments)
            if key == "exists":
                return resolve(value) is not None
            if key == "has_global_variable":
                return value in self.lists
            if key == "is_involved_in_journal_entry":
                return (current, value) in self.carlist
            if key == "has_variable":
                return value in self.variables.get(current, ())
            if key == "country_definition":
                tag = value.removeprefix("cd:")
                return current == parameters.get(tag.strip("$"), tag)
            if key == "is_diplomatic_play_type":
                return current == "play" and value == "dp_sb_boer_guerrilla_war"
            if key == "save_temporary_scope_as":
                self.names["scope:" + value] = current
                return True
            if key == "any_scope_front":
                return any(self.evaluate(value, front, parameters) for front in self.fronts.get(current, ()))
            target = resolve(key)
            if isinstance(value, list):
                return target is not None and self.evaluate(value, target, parameters)
            if key in ("this", "scope:diplomatic_play"):
                return target is not None and target == resolve(value)
            self.fail(f"Unmodelled trigger {key} = {value}")

        return all(test(key, value) for key, value in nodes)

    def test_simultaneous_fronts_and_hot_phase(self):
        def conditions():
            return self.evaluate(self.gates["is_in_guerilla_war"], "GBR")
        def occupation():
            return self.evaluate(self.gates["sb_bg_is_skirmish_battle_side"], "side")

        self.assertTrue(conditions())
        self.assertTrue(occupation())
        self.links["engagement", "front"] = "unrelated_war_front"
        self.assertFalse(conditions())
        self.assertFalse(occupation())
        self.links["engagement", "front"] = "second_southern_front"
        self.links["split", "state_region"] = "s:STATE_WALES"
        self.assertFalse(conditions())
        self.assertFalse(occupation())
        self.links["split", "state_region"] = "s:STATE_NATAL"
        self.lists.clear()
        self.assertFalse(conditions())
        self.assertFalse(occupation())

    def test_vanilla_carlist_conjunction_survives(self):
        self.lists.clear()
        nodes = self.gates["is_in_guerilla_war"]
        self.carlist.add(("SPA", "je_the_first_carlist_war"))
        self.assertFalse(self.evaluate(nodes, "SPA"))
        self.lists.add("carlist_war_skirmish_phase")
        self.assertTrue(self.evaluate(nodes, "SPA"))
        self.assertFalse(self.evaluate(nodes, "GBR"))

    def test_missing_war_or_missing_front_cannot_cap_occupation(self):
        nodes = self.gates["sb_bg_is_skirmish_battle_side"]
        for edge in [("play", "war"), ("engagement", "front"), ("side", "battle"), ("rural", "state")]:
            with self.subTest(edge=edge):
                target = self.links.pop(edge)
                self.assertFalse(self.evaluate(nodes, "side"))
                self.links[edge] = target

    def test_play_and_parties_gate_each_enforcement(self):
        for outcome, holder, target in (("liberation", "BCM", "GBR"), ("pacification", "GBR", "BCM")):
            for section in ("valid", "on_enforced"):
                with self.subTest(outcome=outcome, section=section):
                    nodes = self.goals[outcome, section]
                    self.names.update({"scope:diplomatic_play": "play", "scope:target_country": target})
                    self.assertTrue(self.evaluate(nodes, holder))
                    self.assertFalse(self.evaluate(nodes, target))
                    self.names["scope:diplomatic_play"] = "different_play"
                    self.assertFalse(self.evaluate(nodes, holder))
                    self.names.update({"scope:diplomatic_play": "play", "scope:target_country": "ZUL"})
                    self.assertFalse(self.evaluate(nodes, holder))

    def test_signed_unbound_launch_only_validates_opening_demand(self):
        self.names.pop("global_var:sb_bg_play_scope")
        self.names.pop("scope:diplomatic_play")
        self.assertFalse(self.evaluate(self.goals["liberation", "valid"], "BCM"))
        self.variables["GBR"].add("sb_bg_launching")
        self.assertTrue(self.evaluate(self.goals["liberation", "valid"], "BCM"))
        self.assertFalse(self.evaluate(self.goals["liberation", "on_enforced"], "BCM"))
        self.names["scope:diplomatic_play"] = "different_play"
        self.assertFalse(self.evaluate(self.goals["liberation", "valid"], "BCM"))
        self.names["scope:target_country"] = "BCM"
        self.assertFalse(self.evaluate(self.goals["pacification", "valid"], "GBR"))

    def test_keyed_objects_match_inventory_and_installed_carlist_calculation(self):
        import json
        from tools.check_override_inventory import find_object, sha256_bytes
        from tools.validate import find_game_root

        entries = json.loads((self.directory / "Docs/compatibility/override_inventory.json").read_text())["keyed_overrides"]
        files = {"is_in_guerilla_war": "zz_sb_guerrilla_war_override.txt", "battle_victory_score": "zz_sb_guerrilla_occupation.txt"}
        records = [r for r in entries if r["mod_path"].split("/")[-1] in files.values()]
        self.assertCountEqual([r["key"] for r in records], files)
        for r in records:
            source = (self.directory / r["mod_path"]).read_text(encoding="utf-8-sig")
            block = find_object(source, r["key"], directive="REPLACE")
            self.assertEqual(sha256_bytes(block.encode()), r["mod_object_sha256"])
            if r["key"] == "battle_victory_score":
                self.assertIn("@min_victory_score = 100", source)
                self.assertLess(block.index("CARLIST_WAR_TEST_OCCUPATION_SCORE"), block.index("SB_BG_SKIRMISH_OCCUPATION"))
                # Removing just the southern cap must reproduce the pinned Vanilla object byte for byte.
                from tools.validate import extract_braced
                start = block.rindex("\tif = {", 0, block.index("SB_BG_SKIRMISH_OCCUPATION"))
                cap = extract_braced(block, start)
                upstream = block[:start] + block[block.index(cap, start) + len(cap) + 2:]
                self.assertEqual(sha256_bytes(upstream.removeprefix("REPLACE:").encode()), r["upstream"]["object_sha256"])
            game = find_game_root(None)
            if game:
                installed = (game / r["upstream"]["path"]).read_text(encoding="utf-8-sig")
                upstream = find_object(installed, r["key"])
                self.assertEqual(sha256_bytes(upstream.encode()), r["upstream"]["object_sha256"])


class ConstitutionRuntime(GuerrillaParcelRuntime):
    """Run the game's side, law, amendment and actor-routing script with mock native effects."""
    triggers = parcel_definitions('common/scripted_triggers/sb_boer_guerrilla_triggers.txt')
    triggers.update(parcel_definitions('common/scripted_triggers/sb_dutch_settler_triggers.txt'))

    def __init__(self):
        super().__init__()
        self.live_plays = []
        self.wars = []
        self.scopes['root'] = {'id': 'unrelated_callback', 'vars': {}}

    def ref(self, key, scope, prev=None):
        if key.startswith('flag:'):
            return key
        lookup = re.fullmatch(r'"scope:(\w+)\.variable_map\((\w+)\|scope:(\w+)\)"', key)
        if lookup:
            owner, mapping, index = lookup.groups()
            return self.scopes[owner][mapping][self.scopes[index]]
        return super().ref(key, scope, prev)

    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key in self.triggers:
                result = self.condition(self.triggers[key], scope, prev) == (value == 'yes')
            elif key == 'save_temporary_scope_as':
                self.scopes[value] = scope
                result = True
            elif key in ('any_scope_initiator_ally', 'any_scope_target_ally'):
                result = any(self.condition(value, country, scope) for country in scope[key[10:]])
            elif key == 'any_diplomatic_play':
                result = any(self.condition(value, play, scope) for play in self.live_plays)
            elif key == 'any_scope_war':
                result = any(self.condition(value, war, scope) for war in self.wars)
            elif key == 'is_country_type':
                result = scope['country_type'] == value
            elif key == 'country_has_primary_culture':
                result = value in scope['primaries']
            elif key == 'is_subject_of':
                result = scope.get('overlord') is self.ref(value, scope, prev)
            elif key == 'is_subject':
                result = bool(scope.get('overlord')) == (value == 'yes')
            elif key == 'can_have_as_subject':
                member = self.ref(dict((k, v) for k, _, v in value)['who'], scope, prev)
                result = member.get('eligible', True)
            elif key == 'is_direct_subject_of':
                result = scope.get('overlord') is self.ref(value, scope, prev)
            elif key == 'is_subject_type':
                result = scope.get('subject_type') == value
            elif key == 'is_diplomatic_play_type':
                result = scope.get('play_type') == value
            elif key == 'has_law':
                result = any(law['type'] == self.ref(value, scope, prev) for law in scope['active_laws'])
            elif key == 'has_amendment':
                result = any(a['type'] == self.ref(value, scope, prev) for a in scope['amendments'])
            elif key == 'is_key_in_variable_map':
                fields = {k: v for k, _, v in value}
                result = self.ref(fields['target'], scope, prev) in scope.get(fields['name'], {})
            else:
                result = super().condition([(key, op, value)], scope, prev)
            if not result:
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for key, op, value in self.branches(nodes, scope, prev):
            if key in ('every_scope_initiator_ally', 'every_scope_target_ally', 'every_scope_amendment', 'every_active_law'):
                collection = {'every_scope_initiator_ally': 'initiator_ally', 'every_scope_target_ally': 'target_ally',
                              'every_scope_amendment': 'amendments', 'every_active_law': 'active_laws'}[key]
                gate = next((v for k, _, v in value if k == 'limit'), [])
                for item in list(scope[collection]):
                    if self.condition(gate, item, scope):
                        self.effect([node for node in value if node[0] != 'limit'], item, scope)
            elif key in ('initiator', 'target'):
                self.effect(value, scope[key], scope)
            elif key == 'clear_variable_map':
                scope.pop(value, None)
            elif key == 'add_to_variable_map':
                fields = {k: v for k, _, v in value}
                index = self.ref(fields['key'], scope, prev)
                scope.setdefault(fields['name'], {})[index] = self.ref(fields['value'], scope, prev)
            elif key == 'make_independent':
                scope.pop('overlord')
            elif key == 'set_country_type':
                scope['country_type'] = value
            elif key == 'change_subject_type':
                scope['subject_type'] = value
            elif key == 'transfer_subject':
                self.ref(value, scope, prev)['overlord'] = scope
            elif key == 'resolve_play_for':
                self.trace.append(('resolve', scope['id'], self.ref(value, scope, prev)['id']))
            elif key == 'sb_end_crown_appointments':
                self.trace.append(('end_appointments', scope['id']))
            elif key == 'activate_law':
                law_type = self.ref(value, scope, prev)
                group = law_type.split('/')[0]
                scope['active_laws'] = [law for law in scope['active_laws'] if not law['type'].startswith(group+'/')]
                scope['active_laws'].append({'type': law_type, 'amendments': []})
                self.trace.append(('law', scope['id']))
            elif key == 'add_amendment':
                fields = {k: self.ref(v, scope, prev) for k, _, v in value}
                scope['amendments'].append(fields)
            elif key == 'remove_amendment':
                prev['amendments'].remove(scope)
            elif key == 'play_as':
                target = self.ref(value, scope, prev)
                assert scope['player'] and not target.get('player')
                self.trace.append(('switch', scope['id'], target['id']))
                scope['player'], target['player'] = False, True
            elif key == 'save_scope_value_as':
                fields = {k: v for k, _, v in value}
                self.scopes[fields['name']] = self.ref(fields['value'], scope, prev)
            else:
                super().effect([(key, op, value)], scope, prev)


class GuerrillaEpisodeTests(unittest.TestCase):
    def setUp(self):
        self.rt = ConstitutionRuntime()
        self.gbr = self.rt.gbr
        self.ora = self.rt.refs['c:ORA']
        self.trn = self.rt.refs['c:TRN']
        self.cap = self.rt.refs['c:CAP']
        self.bst = self.rt.refs['c:BST']
        for country, culture, recognition in ((self.ora, 'boer', 'recognized'),
                                               (self.trn, 'afrikaner', 'unrecognized'),
                                               (self.cap, 'boer', 'colonial'),
                                               (self.bst, 'sotho', 'unrecognized')):
            country.update(primaries={'cu:'+culture}, country_type=recognition,
                           modifiers={'sb_boer_blossoming_nationhood': 1},
                           active_laws=[{'type': 'government/republic', 'amendments': []}])
        self.trn['active_laws'].append({'type': 'army/militia',
                                       'amendments': [{'type': 'commando', 'sponsor': 'rural_folk'}]})

    def play(self, initiator, target, initiator_ally=(), target_ally=()):
        return dict(id='test_play', initiator=initiator, target=target,
                    initiator_ally=initiator_ally, target_ally=target_ally)

    def test_prewar_capture_for_any_play_and_both_primary_cultures(self):
        # The callback's ROOT is intentionally a different object throughout.
        first = self.play(self.gbr, self.ora, target_ally=[self.trn, self.cap, self.bst])
        self.rt.live_plays = [first]
        self.rt.effect(self.rt.effects['sb_bg_observe_prewar_play'], first)
        self.assertEqual(self.ora['sb_bg_prewar_laws'], ['government/republic'])
        self.assertEqual(self.trn['sb_bg_prewar_laws'], ['government/republic', 'army/militia'])
        self.assertEqual(self.trn['sb_bg_prewar_amendments'], [1])
        self.assertEqual(self.trn['sb_bg_amendment_types'], {1: 'commando'})
        self.assertEqual(self.trn['sb_bg_parent_laws'], {1: 'army/militia'})
        self.assertNotIn('sb_bg_prewar_laws', self.cap)
        self.assertNotIn('sb_bg_prewar_laws', self.bst)
        self.assertNotIn('sb_bg_prewar_laws', self.gbr)
        self.assertNotIn('sb_bg_prewar_laws', self.rt.scopes['root'])

    def test_escalated_overlapping_war_preserves_original_laws_and_expired_play_refreshes(self):
        first = self.play(self.trn, self.cap, target_ally=[self.gbr])
        self.rt.live_plays = [first]
        self.rt.effect(self.rt.effects['sb_bg_observe_prewar_play'], first)
        self.trn['active_laws'] = [{'type': 'government/colonial', 'amendments': []}]
        second = self.play(self.cap, self.trn, initiator_ally=[self.gbr])
        self.rt.live_plays = [second]
        self.rt.wars = [{'diplomatic_play': first}]
        self.rt.effect(self.rt.effects['sb_bg_observe_prewar_play'], second)
        self.assertEqual(len(self.trn['sb_bg_prewar_laws']), 2)
        self.assertEqual(len(self.trn['sb_bg_snapshot_plays']), 2)
        third = self.play(self.trn, self.gbr)
        self.rt.live_plays, self.rt.wars = [third], []
        self.rt.effect(self.rt.effects['sb_bg_observe_prewar_play'], third)
        self.assertEqual(self.trn['sb_bg_prewar_laws'], ['government/colonial'])
        self.assertEqual(self.trn['sb_bg_snapshot_plays'], [third])

    def test_liberation_restores_each_type_law_and_amendment_to_its_own_republic(self):
        play = self.play(self.trn, self.gbr, initiator_ally=[self.ora])
        self.rt.live_plays = [play]
        self.rt.effect(self.rt.effects['sb_bg_observe_prewar_play'], play)
        for country in (self.trn, self.ora):
            country.update(overlord=self.gbr, country_type='colonial',
                           active_laws=[{'type': 'government/colonial', 'amendments': []}])
            self.rt.effect(self.rt.effects['sb_bg_restore_republic'], country)
            self.assertNotIn('overlord', country)
        self.assertEqual(self.ora['country_type'], 'recognized')
        self.assertEqual(self.trn['country_type'], 'unrecognized')
        self.assertEqual(self.ora['active_laws'], [{'type': 'government/republic', 'amendments': []}])
        self.assertEqual(self.trn['active_laws'][-1], {'type': 'army/militia',
                         'amendments': [{'type': 'commando', 'sponsor': 'rural_folk'}]})
        self.assertLess(self.rt.trace.index(('end_appointments', 'TRN')), self.rt.trace.index(('law', 'TRN')))

    def test_council_ticket_checks_recipient_relationship_modifier_and_generation(self):
        self.gbr['vars'].update(sb_bg_council_host=self.trn, sb_bg_council_serial=2)
        self.trn['vars']['sb_bg_subject_acquired'] = 1
        self.trn['overlord'] = self.gbr
        self.rt.scopes['sb_bg_ticket'] = 2
        trigger = self.rt.triggers['sb_bg_can_answer_council']
        self.assertTrue(self.rt.condition(trigger, self.trn))
        self.assertFalse(self.rt.condition(trigger, self.ora))
        self.rt.scopes['sb_bg_ticket'] = 1
        self.assertFalse(self.rt.condition(trigger, self.trn))
        self.rt.scopes['sb_bg_ticket'] = 2
        self.trn['overlord'] = self.cap
        self.assertFalse(self.rt.condition(trigger, self.trn))
        self.trn['overlord'] = self.gbr
        self.trn['modifiers'].clear()
        self.assertFalse(self.rt.condition(trigger, self.trn))

    def test_commando_flag_uses_the_trekker_arms(self):
        flags = parcel_definitions('common/flag_definitions/sb_flag_definitions.txt')
        definition, = [v for k, _, v in flags['BCM'] if k == 'flag_definition']
        fields = {k: v for k, _, v in definition}
        self.assertEqual((fields['coa'], fields['subject_canton']), ('TRN_trek', 'TRN_trek'))
        self.assertNotIn('trigger', fields)

    def test_founding_laws_amendment_and_landowners_belong_to_bcm(self):
        class FoundingRuntime(ConstitutionRuntime):
            def ref(self, key, scope, prev=None):
                if key.startswith(('law_type:', 'amendment_type:')):
                    return key.split(':')[1]
                if key == 'PREV.ig:ig_rural_folk':
                    return prev['ig:ig_rural_folk']
                return super().ref(key, scope, prev)

            def effect(self, nodes, scope, prev=None):
                for key, op, value in self.branches(nodes, scope, prev):
                    if key == 'active_law:lawgroup_army_model':
                        self.effect(value, scope['army'], scope)
                    elif key == 'activate_law':
                        group = 'army' if value == 'law_type:law_national_militia' else 'slavery'
                        scope[group].update(type=self.ref(value, scope), amendments=[])
                    elif key == 'add_amendment':
                        scope['amendments'].append({k: self.ref(v, scope, prev) if k == 'sponsor' else v
                                                    for k, _, v in value})
                    elif key == 'add_ideology':
                        scope['ideology'] = value
                    else:
                        super().effect([(key, op, value)], scope, prev)

        rt = FoundingRuntime()
        helper = 'sb_apply_boer_pro_inboekstelsel_ideology'
        rt.effects = {**rt.effects, helper: block('common/scripted_effects/sb_treaty_effects.txt', helper)}
        rt.run('sb_bg_create_parcels')
        bcm = rt.refs['c:BCM']
        army = dict(type='law_professional_army', amendments=[])
        slavery = dict(type='law_slavery_banned', amendments=[])
        bcm.update(army=army, slavery=slavery, active_laws=[army, slavery],
                   **{'ig:ig_rural_folk': 'BCM farmers', 'ig:ig_landowners': {}})
        rt.scopes['sb_bg_volunteering_country'] = rt.refs['c:ORA']
        council = field(field(rt.effects['sb_bg_accept_council'], 'if'), 'c:GBR')
        after_creation = council[council.index(('sb_bg_create_parcels', '=', 'yes')) + 1:]
        for _ in range(2):
            rt.effect(after_creation, rt.gbr)
            self.assertEqual(army['type'], 'law_national_militia')
            self.assertEqual(army['amendments'], [dict(type='amendment_sb_commando_corps', sponsor='BCM farmers')])
            self.assertEqual(slavery['type'], 'law_discrete_inboekstelsel')
            self.assertEqual(bcm['ig:ig_landowners']['ideology'], 'ideology_sb_pro_inboekstelsel')

    def test_each_exit_returns_human_before_last_land_and_never_switches_britain(self):
        from tools.check_override_inventory import find_object
        source = (PARCEL_ROOT/'common/scripted_effects/sb_boer_guerrilla_effects.txt').read_text(encoding='utf-8-sig')
        finish = find_object(source, 'sb_bg_finish_episode')
        self.assertLess(finish.index('sb_bg_return_commanders'), finish.index('sb_bg_return_parcels'))
        returns = find_object(source, 'sb_bg_return_parcels')
        self.assertLess(returns.index('sb_bg_return_player'), returns.index('annex = c:BCM'))
        for result in ('liberating', 'pacifying', 'white_peace', 'cancelled'):
            for volunteer in (True, False):
                with self.subTest(result=result, volunteer=volunteer):
                    rt = ConstitutionRuntime()
                    rt.run('sb_bg_create_parcels')
                    bcm, home = rt.refs['c:BCM'], rt.refs['c:ORA']
                    bcm['player'] = volunteer
                    rt.gbr['player'] = not volunteer
                    if volunteer:
                        rt.gbr['vars']['sb_bg_player_home'] = home
                    if result in ('liberating', 'pacifying'):
                        rt.gbr['vars']['sb_bg_'+result] = True
                    rt.run('sb_bg_return_parcels')
                    transfers = [row for row in rt.trace if row[0] == 'switch']
                    self.assertEqual(transfers, [('switch', 'BCM', 'ORA')] if volunteer else [])
                    self.assertEqual(rt.gbr['player'], not volunteer)
                    self.assertNotIn('c:BCM', rt.refs)
                    self.assertEqual(rt.owners()['x0A09B9'], 'ORA')

    def test_first_enforced_outcome_wins_and_war_end_defers_white_peace(self):
        for result, other in [('liberation', 'pacification'), ('pacification', 'liberation')]:
            rt = ConstitutionRuntime()
            rt.gbr['vars'].update(sb_bg_active=1, sb_bg_council_serial=4)
            for action in ['sb_bg_queue_settlement', 'sb_bg_commit_'+result, 'sb_bg_commit_'+other]:
                rt.run(action)
            self.assertEqual(rt.gbr['events'], ['sb_boer_guerrilla.103'])
            self.assertEqual('sb_bg_pacifying' in rt.gbr['vars'], result == 'pacification')
            self.assertEqual('sb_bg_liberating' in rt.gbr['vars'], result == 'liberation')

    def test_pacification_installs_verified_level_one_retries_and_preserves_laws(self):
        # A junior subject needs reparenting. A refused pact stays pending.
        self.cap['overlord'] = self.gbr
        for republic, government, desired in [(self.trn, 'unrecognized', 'puppet'),
                                               (self.ora, 'colonial', 'colony')]:
            with self.subTest(government=government):
                republic.update(country_type=government, overlord=self.cap, eligible=False,
                                subject_type='subject_type_protectorate',
                                active_laws=[{'type': 'government/imposed', 'amendments': []}])
                self.rt.effect(self.rt.effects['sb_bg_pacify_member'], republic)
                self.assertIn('sb_bg_level_one_pending', republic['vars'])
                self.assertIs(republic['overlord'], self.cap)
                republic['eligible'] = True
                self.rt.effect(self.rt.effects['sb_bg_pacify_member'], republic)
                self.assertNotIn('sb_bg_level_one_pending', republic['vars'])
                self.assertIs(republic['overlord'], self.gbr)
                self.assertEqual(republic['subject_type'], 'subject_type_'+desired)
                self.assertEqual(republic['active_laws'], [{'type': 'government/imposed', 'amendments': []}])

    def test_deadline_tie_break_wins_exact_war_and_cannot_overwrite_enforcement(self):
        bcm = self.rt.refs['c:BCM'] = dict(id='BCM', vars={}, alive=True)
        play = self.play(bcm, self.gbr)
        play['play_type'] = 'dp_sb_boer_guerrilla_war'
        self.rt.global_vars['sb_bg_play_scope'] = play
        self.gbr['vars']['sb_bg_active'] = 1
        for points, winner in ((49, 'GBR'), (50, 'BCM'), (100, 'BCM')):
            self.gbr['vars']['sb_bg_resistance_var'] = points
            self.rt.run('sb_bg_resolve_deadline')
            self.assertEqual(self.rt.trace[-1], ('resolve', 'test_play', winner))
        self.gbr['vars']['sb_bg_committed'] = 1
        count = len(self.rt.trace)
        self.rt.run('sb_bg_resolve_deadline')
        self.assertEqual(len(self.rt.trace), count)
        del self.gbr['vars']['sb_bg_committed']
        self.rt.global_vars['sb_bg_play_scope'] = self.play(bcm, self.cap)
        self.rt.run('sb_bg_resolve_deadline')
        self.assertEqual(len(self.rt.trace), count)

    def test_additive_hooks_deadline_and_final_subject_contract(self):
        from tools.check_override_inventory import find_object
        hooks = (PARCEL_ROOT/'common/on_actions/sb_boer_guerrilla_on_actions.txt').read_text(encoding='utf-8-sig')
        for name in ('on_diplomatic_play_started', 'on_become_subject', 'on_diplo_play_join_side',
                     'on_battle_won', 'on_war_end', 'on_diplo_play_back_down', 'on_monthly_pulse'):
            self.assertIn('on_actions =', find_object(hooks, name))
        effects = (PARCEL_ROOT/'common/scripted_effects/sb_boer_guerrilla_effects.txt').read_text(encoding='utf-8-sig')
        bind = find_object(effects, 'sb_bg_bind_play')
        self.assertLess(bind.index('set_global_variable'), bind.index('add_war_goal'))
        self.assertIn('name = sb_bg_deadline months = 24', bind)
        monthly = find_object(effects, 'sb_bg_monthly')
        self.assertIn('sb_bg_resolve_deadline = yes', monthly)
        deadline = find_object(effects, 'sb_bg_resolve_deadline')
        self.assertIn('var:sb_bg_resistance_var >= 50', deadline)
        self.assertIn('resolve_play_for = c:BCM', deadline)
        self.assertIn('sb_bg_request_pacification = yes', deadline)
        self.assertIn('else = { set_variable = sb_bg_level_one_pending }', find_object(effects, 'sb_bg_install_level_one'))
        finish = find_object(effects, 'sb_bg_finish_episode')
        self.assertNotIn('remove_variable = sb_guerrilla_harshness_var', finish)
        self.assertIn('is_subject_of = c:GBR', finish.split('sb_bg_restore_republic')[0])
        self.assertNotIn('activate_law', find_object(effects, 'sb_bg_pacify_member'))


class PretoriusEligibilityRuntime(ConstitutionRuntime):
    def condition(self, nodes, scope, prev=None):
        for key, op, value in nodes:
            if key in ('is_at_war', 'is_active_in_diplomatic_play'):
                if scope.get(key, False) != (value == 'yes'):
                    return False
            elif not super().condition([(key, op, value)], scope, prev):
                return False
        return True


class GreyDeprecationTests(unittest.TestCase):
    events = 'events/sb_martinus_confederation_events.txt'
    ids = ('001', '002', '130', '131')

    def test_no_dispatchers_eligibility_triggers_or_grey_variables_remain(self):
        from tools.validate import mask_script_comments

        retired = re.compile(
            r'\bsb_martinus_(?:\w*grey\w*|\w*cape_alignment\w*|ora_cape_offer_live)\b'
            r'|\bsb_martinus_confederation\.(?:' + '|'.join(self.ids) + r')\b'
        )
        for folder in ('common', 'events'):
            for path in (PARCEL_ROOT / folder).rglob('*.txt'):
                text = path.read_text(encoding='utf-8-sig')
                if 'sb_martinus_' not in text:
                    continue
                # Only the four definitions may mention these IDs, even in event pools.
                expected = [f'sb_martinus_confederation.{n}' for n in self.ids] if path == PARCEL_ROOT / self.events else []
                self.assertCountEqual(expected, retired.findall(mask_script_comments(text)), path)

    def test_queued_and_held_grey_events_cannot_apply_any_effect(self):
        for number in self.ids:
            with self.subTest(number=number):
                event = block(self.events, f'sb_martinus_confederation.{number}')
                self.assertCountEqual(event, [
                    ('type', '=', 'country_event'),
                    ('orphan', '=', 'yes'),
                    ('hidden', '=', 'yes'),
                    ('trigger', '=', [('always', '=', 'no')]),
                    ('cancellation_trigger', '=', [('always', '=', 'yes')]),
                ])

    def test_existing_cape_dependency_keeps_its_pact_and_restoration_goal(self):
        subject = 'subject_type_sb_cape_confederal_dependency'
        action = 'sb_cape_confederal_dependency'
        goal = 'sb_reestablish_cape_confederal_dependency'
        dependency = block('common/subject_types/sb_subject_types.txt', subject)
        self.assertEqual(action, field(dependency, 'diplomatic_action'))
        self.assertEqual(goal, field(dependency, 're_establish_war_goal'))
        pact = field(block('common/diplomatic_actions/sb_subject_relationships.txt', action), 'pact')
        restoration = block('common/war_goal_types/sb_subject_restoration_war_goals.txt', goal)
        self.assertEqual(subject, field(pact, 'subject_type'))
        self.assertEqual(subject, field(restoration, 'subject_type'))

    def test_pretorius_requires_current_independence_even_with_old_save_flags(self):
        rt = PretoriusEligibilityRuntime()
        ora = rt.refs['c:ORA']
        ora.update(primaries={'cu:boer'}, laws={'law_type:law_presidential_republic'})
        ora['vars'].update(sb_great_trek_completed_var=1, sb_martinus_blocked_by_cape_alignment_var=1,
                           sb_martinus_cape_alignment_resolved_var=1)
        for key in ('sb_martinus_ora_is_independent_candidate', 'sb_martinus_ora_has_durable_independent_authority'):
            gate = block('common/scripted_triggers/sb_martinus_confederation_triggers.txt', key)
            ora['overlord'] = rt.refs['c:CAP']
            self.assertFalse(rt.condition(gate, ora))
            del ora['overlord']
            self.assertTrue(rt.condition(gate, ora))

    def test_imperial_control_still_requires_a_level_one_subject(self):
        rt = ConstitutionRuntime()
        ora = rt.refs['c:ORA']
        gate = block('common/scripted_triggers/sb_eastern_sphere_triggers.txt',
                     'sb_is_imperial_confederation_level_1_british_subject')
        ora.update(overlord=rt.gbr, top_overlord=rt.gbr, subject_type='subject_type_protectorate')
        self.assertFalse(rt.condition(gate, ora))
        ora['subject_type'] = 'subject_type_puppet'
        self.assertTrue(rt.condition(gate, ora))


class GuerrillaCampaignActionTests(unittest.TestCase):
    """Click the scripted JE buttons against two owned splits and an unrelated war."""

    entry = 'je_sb_bittereinder_resistance'

    def setUp(self):
        from tests import test_zulu_court_politics as court
        from unittest.mock import patch

        def data(file):
            return court.definitions('common/' + file)

        def fields(nodes):
            return {key: value for key, _, value in nodes}

        class Runtime(court.CourtRuntime):
            def ref(runtime, key, scope, prev=None):
                if key.startswith(('c:', 's:')):
                    tag, _, link = key.partition('.')
                    target = runtime.refs.get(tag)
                    return runtime.ref(link, target) if link and target else target
                return super().ref(key, scope, prev)

            def condition(runtime, nodes, scope, prev=None):
                iterators = {'any_combat_unit': 'units', 'any_scope_general': 'generals', 'any_scope_front': 'fronts'}
                for key, op, value in nodes:
                    if key == 'save_temporary_scope_as':
                        runtime.scopes[value] = scope
                    elif key in iterators:
                        if not any(runtime.condition(value, item, scope) for item in scope[iterators[key]]):
                            return False
                    elif key in ('is_mobilized', 'is_in_battle', 'is_army'):
                        if scope[key] != (value == 'yes'):
                            return False
                    elif key == 'is_diplomatic_play_type':
                        if scope['play_type'] != value:
                            return False
                    elif key == 'has_technology_researched':
                        return False
                    elif not super().condition([(key, op, value)], scope, prev):
                        return False
                return True

            def effect(runtime, nodes, scope, prev=None):
                for key, op, value in runtime.branches(nodes, scope, prev):
                    if key in ('ordered_scope_state', 'ordered_military_formation'):
                        items = 'states' if key == 'ordered_scope_state' else 'armies'
                        super().effect([('ordered_in_list', '=', [('variable', '=', items)] + value)], scope, prev)
                    elif key == 'random_scope_state':
                        for state in scope['states']:
                            if runtime.condition(fields(value)['limit'], state, scope):
                                runtime.effect([n for n in value if n[0] != 'limit'], state, scope)
                                break
                    elif key == 'create_military_formation':
                        # Native formations cannot own variables.
                        army = dict(owner=scope, name=fields(value)['name'], is_army=True, is_mobilized=True,
                                    units=[{}], generals=[{'is_in_battle': False}], organization=30)
                        scope['armies'].append(army)
                        runtime.scopes[fields(value)['save_scope_as']] = army
                    elif key == 'sb_bg_assign_officer':
                        runtime.commissions.append((fields(value)['TEMPLATE'], runtime.scopes['sb_bg_formation'],
                                                    runtime.scopes['sb_bg_recruiting_state']))
                    elif key.startswith('unit_type:'):
                        runtime.effect(value, key, scope)
                    elif key == 'save_temporary_scope_as':
                        runtime.scopes[value] = scope
                    elif key.startswith(('c:', 'je:', 's:')) or key in ('region_state:BCM', 'capital'):
                        target = runtime.ref(key, scope, prev)
                        if target is not None:
                            runtime.effect(value, target, scope)
                    elif key == 'add_war_goal':
                        scope.setdefault('goals', []).append(value)
                    elif key == 'save_scope_value_as':
                        runtime.scopes[fields(value)['name']] = runtime.ref(fields(value)['value'], scope, prev)
                    elif key == 'set_bar_progress':
                        f = fields(value)
                        scope[f['name']] = runtime.ref(f['value'], scope, prev)
                    elif key == 'clamp_variable':
                        f = fields(value)
                        scope['vars'][f['name']] = max(float(f['min']), min(float(f['max']), scope['vars'][f['name']]))
                    elif key in ('add_organization', 'add_devastation'):
                        scope['organization' if key == 'add_organization' else 'devastation'] += float(value)
                    elif key == 'sb_bg_request_pacification':
                        runtime.calls.append(key)
                    elif key == 'custom_tooltip':
                        runtime.named.append(scope)
                    else:
                        if key in ('set_variable', 'add_modifier') and isinstance(value, list) and 'days' in fields(value):
                            f = fields(value)
                            runtime.durations[f['name']] = int(f['days'])
                        super().effect([(key, op, value)], scope, prev)

        self.runtime = runtime = Runtime([])
        runtime.durations, runtime.named, runtime.calls, runtime.commissions = {}, [], [], []
        self.buttons = data('scripted_buttons/sb_boer_guerrilla_buttons.txt')
        self.journal = fields(data('journal_entries/1-17_sb_boer_guerrilla_war.txt')[self.entry])
        self.phase_effects = data('scripted_effects/sb_boer_guerrilla_effects.txt')
        for pool, additions in ((court.EFFECTS, self.phase_effects),
                                (court.TRIGGERS, data('scripted_triggers/sb_boer_guerrilla_triggers.txt'))):
            patched = patch.dict(pool, additions)
            patched.start()
            self.addCleanup(patched.stop)
        self.field = fields
        self.gbr, self.bcm = [dict(id=tag, alive=True, vars={}, journal_entries=set()) for tag in ('GBR', 'BCM')]
        runtime.refs = {'c:GBR': self.gbr, 'c:BCM': self.bcm}
        self.gbr['vars'].update(sb_bg_active=1, sb_bg_commando_country=self.bcm, sb_bg_council_serial=1)
        self.gbr.update(gold_reserves=20000, **{'ig:ig_intelligentsia': {'vars': {}}})
        self.splits = [dict(id=name, owner=self.bcm, state_region={'id': name, 'vars': {}}, vars={}, devastation=0,
                            state_population=pop)
                       for name, pop in [('West', 1000), ('East', 500)]]
        self.bcm.update(armies=[], capital=self.splits[0])
        self.bcm['capital']['land_hq'] = {}
        self.front = {'states': [self.splits[0]]}
        self.play = dict(play_type='dp_sb_boer_guerrilla_war', initiator=self.bcm, target=self.gbr,
                         war={'fronts': [self.front]})

    def activate(self, country):
        if all(self.runtime.condition(self.journal[k], country) for k in ('is_shown_when_inactive', 'possible')):
            country['journal_entries'].add(self.entry)
            self.runtime.scopes['journal_entry'] = country['je:' + self.entry] = {}
            self.runtime.effect(self.journal['immediate'], country)

    def launch(self, *districts):
        districts = districts or ('STATE_TRANSVAAL', 'STATE_NATAL')
        self.bcm['states'] = self.splits[:len(districts)]
        self.gbr['sb_bg_districts'] = [s['state_region'] for s in self.bcm['states']]
        for state, district in zip(self.bcm['states'], districts):
            state['state_region']['region_state:BCM'] = state
            self.runtime.refs['s:' + district] = state['state_region']
        self.runtime.effect(self.phase_effects['sb_bg_muster'], self.gbr)
        self.army = self.bcm['armies'][0]
        self.gbr['vars']['sb_bg_launching'] = 1
        self.runtime.effect(self.phase_effects['sb_bg_bind_play'], self.play)
        for owner in (self.gbr, self.bcm):
            self.activate(owner)

    def test_inactive_entries_activate_on_binding_and_recover_the_live_score(self):
        for owner in (self.gbr, self.bcm):
            self.activate(owner)
            self.assertFalse(owner['journal_entries'])
        self.launch()
        self.assert_resistance(50)
        self.gbr['vars']['sb_bg_resistance_var'] = 40
        for owner in (self.gbr, self.bcm):
            owner['journal_entries'].clear()
            del owner['je:' + self.entry]
            self.activate(owner)
        self.assert_resistance(40)
        self.assertFalse(self.runtime.condition(self.journal['is_shown_when_inactive'], {'id': 'CAP'}))
        self.play['target'] = self.bcm
        self.assertFalse(self.runtime.condition(self.journal['possible'], self.gbr))
        self.play['target'] = self.gbr
        self.assertEqual(self.journal['can_deactivate'], 'yes')
        self.gbr['vars']['sb_bg_peace_pending'] = 1
        for owner in (self.gbr, self.bcm):
            self.assertFalse(self.runtime.condition(self.journal['possible'], owner))

    def test_vrystaat_commando_prevents_fallback_and_muster_is_once_only(self):
        self.launch('STATE_VRYSTAAT')
        self.runtime.effect(self.phase_effects['sb_bg_muster'], self.gbr)
        self.assertEqual([a['name'] for a in self.bcm['armies']], ['sb_bg_free_state_commando'])
        self.assertTrue(self.press('raid_depots', self.bcm))

    def test_monthly_rebind_recovers_mustered_armies_without_reusing_or_raising_one(self):
        self.launch('STATE_VRYSTAAT', 'STATE_EAST_TRANSVAAL')
        west, east = self.splits
        first, second = self.bcm['armies']
        link = 'sb_bg_district_army'
        for state, army in zip(self.splits, (first, second)):
            state['vars'].pop(link)
            state['vars']['sb_bg_recruiting_home'] = self.gbr
            army['units'] = [{'building': {'state': state}}]
        # The old Vrystaat save also has an unmobilised fallback from the same barracks.
        fallback = dict(first, is_mobilized=False, organization=90)
        self.bcm['armies'][:] = [fallback, second, first]
        pulse, = [node for node in self.phase_effects['sb_bg_monthly'] if 'sb_bg_rebind_district_armies' in str(node)]
        self.gbr['vars']['sb_bg_peace_pending'] = 1
        self.runtime.effect([pulse], self.gbr)
        self.assertNotIn(link, west['vars'])
        del self.gbr['vars']['sb_bg_peace_pending']
        self.runtime.effect([pulse], self.gbr)
        self.assertIs(first, west['vars'][link])
        self.assertIs(second, east['vars'][link])
        # A mixed formation already assigned to the east cannot also fill the west.
        del west['vars'][link]
        second['units'] += first['units']
        second['organization'] = 100
        self.runtime.effect([pulse], self.gbr)
        fallback.update(is_mobilized=True, organization=100)
        self.runtime.effect([pulse], self.gbr)
        self.assertIs(first, west['vars'][link])
        self.assertIs(second, east['vars'][link])
        self.assertEqual(3, len(self.bcm['armies']))
        self.assertTrue(self.press('raid_depots', self.bcm))
        self.assertTrue(self.press('disperse_commandos', self.bcm))
        self.runtime.effect(self.phase_effects['sb_bg_call_up_smuts'], self.gbr)
        self.assertIs(first, self.runtime.commissions[-1][1])
        self.assertEqual('BCM_jan_smuts', self.runtime.commissions[-1][0])

    def test_fallback_only_for_unnamed_district_and_stale_army_is_ineligible(self):
        self.launch('STATE_NATAL')
        self.assertEqual([a['name'] for a in self.bcm['armies']], ['sb_bg_district_commando'])
        self.assertTrue(self.runtime.condition(self.field(self.buttons['sb_bg_raid_depots'])['possible'], self.bcm))
        self.army['owner'] = self.gbr
        self.assertFalse(self.press('raid_depots', self.bcm))
        self.assertFalse(self.press('disperse_commandos', self.bcm))
        self.runtime.effect(self.phase_effects['sb_bg_call_up_smuts'], self.gbr)
        self.assertEqual(len(self.runtime.commissions), 1)

    def press(self, action, actor=None):
        actor = actor or self.gbr
        button = self.field(self.buttons['sb_bg_' + action])
        possible = self.runtime.condition(button['possible'], actor)
        # An already open tooltip can outlive its candidate. Always exercise the click guard too.
        self.runtime.effect(button['effect'], actor)
        return possible

    def assert_resistance(self, value):
        self.assertEqual(self.gbr['vars']['sb_bg_resistance_var'], value)
        for owner in (self.bcm, self.gbr):
            self.assertEqual(owner['je:je_sb_bittereinder_resistance']['sb_bg_resistance_bar'], value)

    def test_clearance_camps_and_blockhouses_keep_separate_district_receipts(self):
        self.launch()
        west, east = self.splits
        self.assertEqual(self.gbr['modifiers']['sb_bg_campaign_expenses'], 600)
        self.assertTrue(self.press('scorched_earth'))
        self.assertEqual(west['devastation'], 10)
        self.assertNotIn('sb_bg_forage', west['modifiers'])
        self.assertEqual(self.gbr['modifiers']['sb_bg_campaign_expenses'], 500)
        self.assertTrue(self.press('camps'))
        self.assertIn('sb_bg_camp_hardship', west['modifiers'])
        self.assert_resistance(30)
        self.assertTrue(self.press('camps'))
        self.assertIn('sb_bg_camp_hardship', east['modifiers'])
        self.assertFalse(self.press('camps'))
        self.assertEqual(self.gbr['events'], ['sb_boer_guerrilla.104', 'sb_boer_guerrilla.003'])
        self.assertEqual(self.gbr['vars']['sb_guerrilla_harshness_var'], 5)
        self.assertEqual(self.gbr['modifiers']['sb_bg_campaign_expenses'], 100)
        self.assertTrue(self.press('blockhouse_lines'))
        self.assertEqual(self.gbr['gold_reserves'], 0)
        self.assertNotIn('sb_bg_depot', west['modifiers'])
        self.assertFalse(self.press('blockhouse_lines'))
        self.assertIn('sb_bg_depot', east['modifiers'])
        self.assert_resistance(12)
        self.assertEqual([s['id'] for s in self.runtime.named], ['West', 'West', 'East', 'West'])

    def test_raid_checks_front_formation_and_cooldown_and_remounts_consume_forage(self):
        self.launch()
        west, east = self.splits
        self.front['states'] = [east]
        self.assertFalse(self.press('raid_depots', self.bcm))
        self.front['states'] = [west]
        self.army['is_mobilized'] = False
        self.assertFalse(self.press('raid_depots', self.bcm))
        self.army['is_mobilized'] = True
        self.assertFalse(self.press('raid_depots', self.gbr))
        self.assertTrue(self.press('raid_depots', self.bcm))
        self.assertFalse(self.press('raid_depots', self.bcm))
        self.assertEqual(self.runtime.durations['sb_bg_captured_stores'], 60)
        self.assertEqual(self.runtime.durations['sb_bg_raid_cooldown'], 90)
        self.assertTrue(self.press('requisition_remounts', self.bcm))
        self.assertTrue(self.press('requisition_remounts', self.bcm))
        self.assertFalse(self.press('requisition_remounts', self.bcm))
        self.assert_resistance(64)

    def test_dispersal_recovers_only_selected_formation_for_sixty_days(self):
        self.launch('STATE_TRANSVAAL', 'STATE_EAST_TRANSVAAL')
        self.assertEqual(len(self.bcm['armies']), 2)
        self.assertTrue(self.press('disperse_commandos', self.bcm))
        self.assertFalse(self.press('disperse_commandos', self.bcm))
        self.assertIs(self.bcm['vars']['sb_bg_recovering_army'], self.army)
        self.assertEqual(self.runtime.durations['sb_bg_recovering_army'], 60)
        self.assertEqual(self.runtime.durations['sb_bg_disperse_cooldown'], 120)
        pulse = self.field(self.journal['on_weekly_pulse'])['effect']
        self.runtime.effect(pulse, self.gbr)
        self.runtime.effect(pulse, self.bcm)
        self.assertEqual(self.army['organization'], 35)
        self.assertEqual(self.bcm['armies'][1]['organization'], 30)
        self.bcm['vars'].pop('sb_bg_recovering_army')
        self.runtime.effect(pulse, self.bcm)
        self.assertEqual(self.army['organization'], 35)

    def test_resistance_limits_activate_breakout_or_request_pacification(self):
        self.launch()
        self.gbr['vars']['sb_bg_resistance_var'] = 99
        self.assertTrue(self.press('raid_depots', self.bcm))
        self.assert_resistance(100)
        self.assertNotIn('sb_bg_skirmish_var', self.runtime.global_vars)
        self.assertNotIn('sb_bg_skirmish_warfare', self.bcm['modifiers'])
        self.assertIn('sb_bg_bittereinder_breakout', self.bcm['modifiers'])
        self.assertEqual(self.bcm['events'], ['sb_boer_guerrilla.002'])
        self.assertEqual(len(self.runtime.commissions), 2)
        template, army, district = self.runtime.commissions[-1]
        self.assertEqual(template, 'BCM_jan_smuts')
        self.assertIs(army, self.army)
        self.assertIs(district, self.splits[0])
        self.assertTrue(self.runtime.condition(self.journal['possible'], self.bcm))
        self.assertFalse(self.press('camps'))
        self.runtime.global_vars['sb_bg_skirmish_var'] = 1
        self.gbr['vars']['sb_bg_resistance_var'] = 2
        self.assertTrue(self.press('camps'))
        self.assert_resistance(0)
        self.assertEqual(self.runtime.calls[-1], 'sb_bg_request_pacification')

    def test_peace_callback_window_closes_buttons_and_resistance_changes(self):
        self.launch()
        for receipt in ('sb_bg_committed', 'sb_bg_peace_pending'):
            with self.subTest(receipt=receipt):
                self.gbr['vars'][receipt] = 1
                self.assertFalse(self.press('scorched_earth'))
                self.assertFalse(self.press('raid_depots', self.bcm))
                self.runtime.effect([('sb_bg_change_resistance', '=', [('AMOUNT', '=', '5')])], self.gbr)
                self.assertEqual(self.gbr['vars']['sb_bg_resistance_var'], 50)
                self.assertEqual(self.splits[0]['devastation'], 0)
                self.gbr['vars'].pop(receipt)
