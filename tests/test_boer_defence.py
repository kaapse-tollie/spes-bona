"""An ordinary attack on an AI Boer republic brings in the others; authored plays do not.

Source execution. Native side assignment and the real callback remain DP's checks.
"""
import re
import unittest
from pathlib import Path

from tests.test_sotho_tswana_formation import GAME
from tests.test_zulu_institutions_laws import statements
from tools.check_override_inventory import extract_top_level_blocks

ROOT = Path(__file__).resolve().parents[1]
MARK = 'sb_scripted_play_launch_var'


def text(path): return (ROOT/path).read_text(encoding='utf-8-sig')
def definitions(path): return {k: statements(v) for k, v in extract_top_level_blocks(text(path)).items()}


TRIGGERS = definitions('common/scripted_triggers/sb_boer_defence_triggers.txt')
TRIGGERS.update(definitions('common/scripted_triggers/sb_dutch_settler_triggers.txt'))
EFFECTS = definitions('common/scripted_effects/sb_boer_defence_effects.txt')


def country(tag, culture='cu:boer', **state):
    return dict({'tag': tag, 'culture': culture, 'alive': True, 'ai': True, 'overlord': None, 'war': False, 'play': False,
                 'truces': set(), 'allies': set(), 'bloc': None, 'bloc_bans_war': False}, **state)


class Runtime:
    def __init__(self, kind='dp_annex_war', attacker=None, defender=None, others=()):
        self.attacker = attacker or country('ZUL', 'cu:zulu', ai=False)
        self.defender = defender or country('LYD')
        self.world = [self.attacker, self.defender, *others]
        self.play = {'type': kind, 'backers': [], 'target_allies': []}
        self.demands = set()  # (attacker's side, demand, country it is aimed at)
        self.globals = set()
        self.scopes = {'initiator': self.attacker, 'target': self.defender}

    def ref(self, key, scope, prev):
        if key == 'this': return scope
        if key == 'prev': return prev
        return self.scopes[key.removeprefix('scope:')]

    def condition(self, nodes, scope, prev=None): return all(self.check(n, scope, prev) for n in nodes)

    def check(self, node, scope, prev):
        key, op, value = node
        yes = value == 'yes'
        if key == 'NOT' or key == 'NOR': return not any(self.check(n, scope, prev) for n in value)
        if key == 'OR': return any(self.check(n, scope, prev) for n in value)
        if key == 'AND': return self.condition(value, scope, prev)
        if key in TRIGGERS: return self.condition(TRIGGERS[key], scope, prev) == yes
        if key == 'has_global_variable': return value in self.globals
        if key == 'is_diplomatic_play_type': return scope['type'] == value
        if key == 'country_has_primary_culture': return scope['culture'] == value
        if key == 'is_country_alive': return scope['alive'] == yes
        if key == 'is_ai': return scope['ai'] == yes
        if key == 'is_subject': return (scope['overlord'] is not None) == yes
        if key == 'is_subject_of': return scope['overlord'] == self.ref(value, scope, prev)['tag']
        if key == 'is_at_war': return scope['war'] == yes
        if key == 'is_active_in_diplomatic_play': return scope['play'] == yes
        if key == 'this': return scope is self.ref(value, scope, prev)
        if key == 'has_truce_with': return self.ref(value, scope, prev)['tag'] in scope['truces']
        if key == 'has_treaty_alliance_with': return self.ref(value[0][2], scope, prev)['tag'] in scope['allies']
        if key == 'is_in_same_power_bloc': return scope['bloc'] is not None and scope['bloc'] == self.ref(value, scope, prev)['bloc']
        if key == 'any_scope_target_ally': return any(self.condition(value, c, scope) for c in scope['target_allies'])
        if key == 'save_temporary_scope_as': self.scopes[value] = scope; return True
        if key == 'play_participant_has_war_goal_of_type_against':
            f = {k: v for k, _, v in value}
            return (scope['tag'], f['type'], self.ref(f['target'], scope, prev)['tag']) in self.demands
        if key == 'power_bloc': return scope['bloc'] is not None and scope['bloc_bans_war']
        if key.startswith('scope:'):
            found = self.scopes.get(key[6:])
            return found is not None and self.condition(value, found, scope)
        raise AssertionError(key)

    def run(self, name, scope=None):
        for key, _, value in EFFECTS[name]: self.effect(key, value, scope or self.play, None)

    def effect(self, key, value, scope, prev):
        if key == 'if':
            if self.condition(value[0][2], scope, prev):
                for k, _, v in value[1:]: self.effect(k, v, scope, prev)
        elif key in EFFECTS: self.run(key, scope)
        elif key == 'set_global_variable': self.globals.add(value)
        elif key == 'remove_global_variable': self.globals.remove(value)
        elif key == 'save_scope_as': self.scopes[value] = scope
        elif key == 'every_country':
            for c in list(self.world):
                if self.condition(value[0][2], c, scope):
                    for k, _, v in value[1:]: self.effect(k, v, c, scope)
        elif key == 'add_target_backers': scope['backers'] += [self.scopes[k.removeprefix('scope:')]['tag'] for k in names(value)]
        elif key.startswith('scope:'):
            for k, _, v in value: self.effect(k, v, self.scopes[key[6:]], scope)
        else: raise AssertionError(key)

    def start(self):
        self.play['backers'] = []
        self.run('sb_rally_boer_defence')
        return self.play['backers']


def names(value):
    """A bare list such as { scope:x } can parse as strings or as single tokens."""
    return [n if isinstance(n, str) else n[0] for n in value]


class BoerDefenceTests(unittest.TestCase):
    def republics(self): return [country('ORA'), country('TRN'), country('ZPB', 'cu:afrikaner')]

    def test_the_1867_attack_on_lydenburg_brings_in_every_free_ai_republic(self):
        orange, transvaal, zoutpansberg = self.republics()
        # Their own mutual truce does not matter to an attack by somebody else.
        orange['truces'].add('ZPB'); zoutpansberg['truces'].add('ORA')
        cape = country('CAP', 'cu:cape_dutch', overlord='GBR')
        rt = Runtime(others=[orange, transvaal, zoutpansberg, cape, country('SWZ', 'cu:swazi')])
        self.assertEqual(['ORA', 'TRN', 'ZPB'], rt.start())

    def test_commitments_that_forbid_joining_are_respected(self):
        for label, state in (('human', dict(ai=False)), ('subject', dict(overlord='GBR')), ('dead', dict(alive=False)),
                             ('at war', dict(war=True)), ('in another play', dict(play=True)), ('truce', dict(truces={'ZUL'})),
                             ('ally of the attacker', dict(allies={'ZUL'})),
                             ('bloc that bans war', dict(bloc='B', bloc_bans_war=True)), ('not Boer', dict(culture='cu:sotho'))):
            with self.subTest(label):
                rt = Runtime(attacker=country('ZUL', 'cu:zulu', bloc='B'), others=[country('ORA', **state), country('TRN')])
                self.assertEqual(['TRN'], rt.start())
        rt = Runtime(attacker=country('BST', 'cu:sotho', overlord='ORA'), others=self.republics())
        self.assertEqual(['TRN', 'ZPB'], rt.start())

    def test_boer_attackers_human_targets_and_civil_wars_bring_nobody(self):
        for label, kwargs in (('Boer attacker', dict(attacker=country('NRP'))), ('human target', dict(defender=country('LYD', ai=False))),
                              ('other target', dict(defender=country('SWZ', 'cu:swazi'))),
                              ('revolution', dict(kind='dp_revolution')), ('secession', dict(kind='dp_secession'))):
            with self.subTest(label): self.assertEqual([], Runtime(others=self.republics(), **kwargs).start())
        self.assertTrue(Runtime('dp_native_uprising', others=self.republics()).start())

    def subject_attacked(self, demand='conquer_state', **subject):
        """Britain takes over the defence of its Boer subject before the callback names a target."""
        orange, transvaal, zoutpansberg = self.republics()
        britain = country('GBR', 'cu:british', ai=False)
        lydenburg = country('LYD', **{'overlord': 'GBR', **subject})
        rt = Runtime(defender=britain, others=[lydenburg, orange, transvaal, zoutpansberg])
        rt.play['target_allies'] = [lydenburg]
        if demand: rt.demands.add(('ZUL', demand, 'LYD'))
        return rt

    def test_an_attack_on_a_boer_subject_counts_when_its_overlord_leads_the_defence(self):
        self.assertEqual(['ORA', 'TRN', 'ZPB'], self.subject_attacked().start())
        self.assertEqual(['ORA', 'TRN', 'ZPB'], self.subject_attacked('annex_country').start())

    def test_a_boer_subject_who_is_only_helping_its_overlord_brings_nobody(self):
        for label, rt in (('no demand on it', self.subject_attacked(None)), ('human subject', self.subject_attacked(ai=False)),
                          ('not Boer', self.subject_attacked(culture='cu:sotho')), ('somebody else’s', self.subject_attacked(overlord='CAP'))):
            with self.subTest(label): self.assertEqual([], rt.start())
        rt = self.subject_attacked(None); rt.demands.add(('ZUL', 'conquer_state', 'GBR'))
        self.assertEqual([], rt.start())

    def test_every_demand_that_can_open_an_ordinary_play_is_recognised(self):
        source = text('common/scripted_triggers/sb_boer_defence_triggers.txt')
        listed = re.findall(r'war_goal_of_type_against = \{ type = (\w+)', source)
        self.assertEqual(sorted(set(listed)), listed)
        if GAME is None or not (GAME/'common/diplomatic_plays').is_dir(): self.skipTest('Vanilla plays unavailable')
        plays = ''.join(p.read_text(encoding='utf-8-sig') for p in (GAME/'common/diplomatic_plays').glob('*.txt'))
        opening = set(re.findall(r'^\s*war_goal\s*=\s*(\w+)', re.sub(r'#.*', '', plays), re.M))
        # Only an overlord, a subject, a unifier or a strait's owner can meet the rest.
        others = {'independence', 'increase_autonomy', 'liberate_subject', 'transfer_subject', 'secession', 'restore_union', 'unification',
                  'unification_leadership', 'demand_toll_exemption', 'demand_strait_access', 'demand_no_tolls', 'demand_no_strait_closure'}
        self.assertEqual(set(), opening - set(listed) - others)

    def test_a_scripted_launch_is_exempt_and_never_shields_a_later_play(self):
        rt = Runtime(others=self.republics())
        rt.run('sb_begin_scripted_play')
        self.assertEqual([], rt.start())
        self.assertEqual(set(), rt.globals)
        # A play opened from inside the same callback is judged for itself.
        self.assertEqual(3, len(rt.start()))
        rt.run('sb_end_scripted_play')
        # The launch was refused, so no callback read the mark.
        rt.run('sb_begin_scripted_play'); rt.run('sb_end_scripted_play')
        self.assertEqual(set(), rt.globals)
        self.assertEqual(3, len(rt.start()))


class ScriptedLaunchTests(unittest.TestCase):
    def launches(self):
        for path in sorted([*ROOT.glob('common/**/*.txt'), *ROOT.glob('events/*.txt')]):
            source = re.sub(r'#.*', '', path.read_text(encoding='utf-8-sig'))
            for m in re.finditer(r'\bcreate_diplomatic_play\s*=\s*\{', source):
                depth, end = 1, m.end()
                while depth: depth += {'{': 1, '}': -1}.get(source[end], 0); end += 1
                kind = re.search(r'\btype\s*=\s*(\w+)', source[m.end():end])[1]
                yield path.name, kind, source[:m.start()].split()[-3:], source[end:].split()[:3]

    def test_every_scripted_launch_uses_its_own_type_or_carries_the_mark(self):
        authored = set(re.findall(r'^(dp_sb_\w+)\s*=', ''.join(p.read_text(encoding='utf-8-sig')
                       for p in (ROOT/'common/diplomatic_plays').glob('*.txt')), re.M))
        excluded = set(re.findall(r'is_diplomatic_play_type = (\w+)', text('common/scripted_triggers/sb_boer_defence_triggers.txt')))
        self.assertEqual(authored | {'dp_revolution', 'dp_secession'}, excluded)
        launches = list(self.launches())
        ordinary = [l for l in launches if l[1] not in authored]
        self.assertEqual((61, 19), (len(launches), len(ordinary)))
        for name, kind, before, after in ordinary:
            with self.subTest(name, kind=kind):
                self.assertEqual(['sb_begin_scripted_play', '=', 'yes'], before)
                self.assertEqual(['sb_end_scripted_play', '=', 'yes'], after)
        for name, kind, before, after in launches:
            if kind in authored: self.assertNotIn('sb_begin_scripted_play', before, name)

    def test_the_rally_runs_before_every_other_handler(self):
        handler = definitions('common/on_actions/sb_diplomatic_play_on_action_handlers.txt')['sb_on_spes_bona_diplomatic_play_started']
        self.assertEqual(('sb_rally_boer_defence', '=', 'yes'), handler[0][2][0])
        self.assertEqual(1, text('common/on_actions/sb_diplomatic_play_on_action_handlers.txt').count('sb_rally_boer_defence'))


if __name__ == '__main__':
    unittest.main()
