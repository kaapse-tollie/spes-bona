"""A delay only runs if a living country set it (EVT-16). Trace what sets each delay in the mod."""
from collections import defaultdict
from functools import lru_cache
import re
import unittest

from tests.test_script_usage import top_level
from tests.test_zulu_institutions_laws import ROOT, statements
from tools.validate import contextless_journal_groups

DELAYS = {'days', 'weeks', 'months', 'years'}
# Blocks that leave the scope alone. Any other block must be known to lead to a country.
SAME_SCOPE = set('''if else_if else random random_list while option immediate after effect hidden_effect
    custom_tooltip outcome when_taken on_activate on_deactivate on_post_government_type_change
    on_weekly_pulse on_monthly_pulse on_yearly_pulse'''.split())
# A play, a catalyst or a lobby targets a country. A journal entry can target anything.
COUNTRY_LINKS = {'owner', 'overlord', 'top_overlord', 'initiator', 'target'}
COUNTRY_LISTS = re.compile(
    r'(every|random|ordered)_(\w*country|direct_subject|subject_of_subject|subject_or_below|overlord_or_above)')
COUNTRY_FOLDERS = {'decisions', 'scripted_buttons', 'laws', 'government_types'}
# The game's own hooks with a country as root.
COUNTRY_HOOKS = re.compile(r'''on_(?:(?:monthly|half_yearly|yearly|five_year|decade)_pulse_country(?:_\w+)?
    |become_subject|become_independent|country_released_as_\w+|country_formed|civil_war_won
    |(?:revolution|secession)_(?:start|end)|acquired_technology|law_enactment_started|election_campaign_end)''', re.X)
# Scopes the game itself fills with a country, by the hook or folder where the script starts. Elsewhere
# the same name can hold a party, a character or a province.
GAME_SCOPES = {
    'actor': {'character_interactions', 'on_wargoal_enforced', 'on_wargoal_enforced_by_timer'},
    'initiator': {'on_diplomatic_play_started'},
    'target': {'on_diplomatic_play_started', 'on_revolution_start', 'on_revolution_end', 'on_secession_start',
               'on_secession_end', 'on_country_released_as_independent', 'on_country_released_as_own_subject',
               'on_country_released_as_overlord_subject', 'on_country_released_as_company_subject'},
}
CONTEXTLESS = contextless_journal_groups(ROOT, None, None)
ALL_INVOLVED = {'effect_all_involved', 'immediate_all_involved'}
SAVES = ('save_scope_as', 'save_temporary_scope_as')
STORES = ('set_variable', 'set_global_variable', 'set_local_variable')
# Other ways to set a delay or to run an on-action. The mod uses none. Trace them here before using them.
UNTRACED = ('delay', 'random_on_actions', 'first_valid_on_action', 'fallback',
            'my_trigger_event', 'com_delay_event_switch', 'com_run_weekly_event_country_effect')
PARAMETER = re.compile(r'\$(\w+)\$')
# The game reads a delayed on-action's trigger on the day it is queued.
EARLY_TRIGGERS = {'sb_check_crown_administration': 'runs every month as well, and only needs the right country'}


def delayed(event):
    return any(key in DELAYS or PARAMETER.search(key) for key, _, _ in event)


class Delays:
    """Walk outward from each delay, then through every caller of the helper that contains it."""

    def __init__(self, sources):
        self.definitions = []
        for path, text in sources.items():
            folder = path.split('/')[1] if path.startswith('common/') else 'events'
            for name, body in top_level(re.sub(r'#[^\n]*', '', text)):
                if body.startswith('{'):
                    self.definitions.append((folder, name, statements('x = ' + body)))
        self.uses = defaultdict(list)
        helpers = {name for folder, name, _ in self.definitions if folder == 'scripted_effects'}
        wanted = helpers.union(SAVES, STORES, UNTRACED, ('trigger_event', 'on_actions'))
        for i, (folder, _, body) in enumerate(self.definitions):
            if folder not in ('scripted_triggers', 'script_values'):
                self.index(i, body, (), wanted)
        # The name of an effect can be an argument itself: $THEN$ = yes.
        named = [(use, key) for key in list(self.uses) if PARAMETER.search(key) for use in self.uses[key]]
        while new := [(name, use) for use, key in named for name in self.texts(key, use[0])
                      if name in (wanted if isinstance(use[2], list) else helpers) and use not in self.uses[name]]:
            for name, use in new:
                self.uses[name].append(use)
        self.queued, self.saved, self.stored = defaultdict(list), defaultdict(list), defaultdict(list)
        for i, path, event in self.uses['trigger_event']:
            for name in (name for key, _, value in event if key == 'on_action' for name in self.texts(value, i)):
                self.queued[name].append((i, path, event))
        for i, path, value in (use for save in SAVES for use in self.uses[save]):
            for name in self.texts(value, i):
                self.saved[name].append((i, path))
        for i, path, value in (use for store in STORES for use in self.uses[store]):
            given = {key: text for key, _, text in value}
            for name in self.texts(given['name'], i):
                if isinstance(given.get('value'), str):
                    self.stored[name].append((given['value'], i, path))

    def index(self, i, body, path, wanted):
        for key, _, value in body:
            if isinstance(value, list):
                self.index(i, value, path + (key,), wanted)
            elif key in STORES + ('trigger_event',):
                continue  # A plain flag, or an event that fires at once.
            if key in wanted or PARAMETER.search(key):
                self.uses[key].append((i, path, value))

    def texts(self, text, i):
        """The text itself, or what each caller of this helper makes of it with its $arguments$."""
        if not PARAMETER.search(text):
            return {text}
        calls = [(j, {key: value for key, _, value in call}) for j, _, call in self.uses[self.definitions[i][1]]
                 if isinstance(call, list)]
        return {found for j, given in calls if given.keys() >= set(PARAMETER.findall(text))
                for found in self.texts(PARAMETER.sub(lambda name: given[name[1]], text), j)}

    def callers(self, i):
        """Where the mod runs this helper or on-action, and whether the game or a player can start it too."""
        folder, name, _ = self.definitions[i]
        if folder == 'scripted_effects':
            return [(j, path) for j, path, _ in self.uses[name]], False
        if folder == 'on_actions':
            return [(j, path) for j, path, _ in self.queued[name]] + [
                (j, ()) for j, _, names in self.uses['on_actions'] if (name, 'bare', name) in names], name.startswith('on_')
        return [], True

    @lru_cache(None)
    def ask(self, question, *place):
        """Answer with scope names, or with further questions: this, prev, root, saved, filled or stored."""
        if question == 'saved':
            name, i = place
            found = [('this', *save) for save in self.saved[name]]
            return found + [('filled', name, i)] if name in GAME_SCOPES else found or ['unsaved scope:' + name]
        if question == 'filled':
            name, i = place
            callers, native = self.callers(i)
            known = GAME_SCOPES[name].intersection(self.definitions[i][:2])
            return [('filled', name, j) for j, _ in callers] + native * [
                'country' if known else 'scope:%s in %s' % (name, self.definitions[i][1])]
        if question == 'stored':
            found = [answer for value in self.stored[place[0]] for answer in self.follow(*value)]
            return found or ['unset var:' + place[0]]
        i, path = place
        folder, name, body = self.definitions[i]
        if question != 'root' and path:
            *outer, key = path
            outer = tuple(outer)
            if key in SAME_SCOPE or key.isdigit():
                return [(question, i, outer)]
            return [('this', i, outer)] if question == 'prev' else self.enter(key, i, outer)
        callers, native = self.callers(i)
        settings = {key: value for key, _, value in body if not isinstance(value, list)}
        group = 'none' if settings.get('group') in CONTEXTLESS else 'country'
        rooted = {'events': settings.get('type') == 'country_event', 'on_actions': COUNTRY_HOOKS.fullmatch(name),
                  'journal_entries': settings.get('context', group) == 'country',
                  'scripted_guis': settings.get('scope') == 'country'}.get(folder, folder in COUNTRY_FOLDERS)
        return [(question if folder == 'scripted_effects' else 'this', *caller) for caller in callers] + native * [
            'country' if rooted else 'the root of ' + name]

    def enter(self, key, i, outer):
        if key == 'on_created':
            return ['country' if outer[-1] == 'create_country' else 'character']
        if re.match('(every|random|ordered)_', key):
            return ['country' if COUNTRY_LISTS.fullmatch(key) else key]
        return ['country'] if key in ALL_INVOLVED else self.follow(key, i, outer)

    def follow(self, link, i, path):
        """A caller's text is read where it lands in the helper, so `prev` means prev there (SCP-04)."""
        answers = []
        for text in self.texts(link, i):
            *before, last = [key for key in (*path, *text.split('.')) if key not in SAME_SCOPE]
            kind, _, name = last.partition(':')
            if last.lower() in ('this', 'prev', 'root'):
                answers.append((last.lower(), i, path))
            elif last == 'target' and before and before[-1].startswith(('je:', 'scope:journal_entry')):
                answers.append('the target of ' + before[-1])
            elif kind == 'scope':
                answers.append(('saved', name, i))
            elif kind.endswith('var'):
                answers.append(('stored', name))
            else:
                answers.append('country' if kind == 'c' or last in COUNTRY_LINKS else last)
        return answers

    def owners(self, *question):
        found, seen, waiting = set(), set(), [question]
        while waiting:
            question = waiting.pop()
            if isinstance(question, str):
                found.add(question)
            elif question not in seen:
                seen.add(question)
                waiting += self.ask(*question)
        return found

    def __iter__(self):
        for i, path, event in self.uses['trigger_event']:
            if delayed(event):
                yield self.definitions[i][1], self.owners('this', i, path)

    def without_a_country(self):
        return sorted((where, sorted(owners - {'country'})) for where, owners in self if owners - {'country'})

    def untraced(self):
        return [route for route in UNTRACED if self.uses[route]]

    def delayed_actions(self):
        """Each delayed on-action, its waits, and every part of it. Several files can declare the same one."""
        parts = defaultdict(set)
        for folder, name, body in self.definitions:
            if folder == 'on_actions':
                parts[name].update(key for key, _, _ in body)
        for name, uses in self.queued.items():
            if waits := [(key, value) for _, _, event in uses if delayed(event) for key, _, value in event if key != 'on_action']:
                yield name, waits, parts[name]


class DelayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = Delays({path.relative_to(ROOT).as_posix(): path.read_text(encoding='utf-8-sig')
                          for folder in ('common', 'events') for path in (ROOT / folder).rglob('*.txt')})

    def test_every_delay_is_set_by_a_country(self):
        self.assertGreater(len(list(self.mod)), 400)
        self.assertEqual([], self.mod.without_a_country())
        # Only Vanilla calls this helper, on countries. Every other delay was followed back to where it starts.
        self.assertEqual(['sb_add_abolish_monarchy_journal_when_ready'], [name for name, owners in self.mod if not owners])
        self.assertEqual([], self.mod.untraced())

    def test_a_delayed_on_action_is_short_and_checks_its_conditions_when_it_runs(self):
        delayed_actions = list(self.mod.delayed_actions())
        self.assertGreater(len(delayed_actions), 10)
        for name, waits, parts in delayed_actions:
            with self.subTest(name):
                # A save stores its place in the load order, so an update can turn a long wait into another script.
                self.assertEqual({'days'}, {unit for unit, _ in waits})
                self.assertLessEqual(max(int(length) for _, length in waits), 7)
                self.assertEqual({'effect', 'trigger'} if name in EARLY_TRIGGERS else {'effect'}, parts)

    def faults(self, files):
        return [owner for _, owner in Delays(files).without_a_country()]

    def test_the_check_finds_a_delay_on_anything_but_a_country(self):
        event = '{ trigger_event = { id = a.1 days = 9 } }'
        start = 'common/on_actions/a.txt'
        for body, fault in (
                ('every_country = %s', []), ('c:GBR ?= %s', []), ('p:x1.state.owner = %s', []),
                ('c:GBR = { every_subject_or_below = %s }', []), ('c:GBR = { every_scope_state = %s }', ['every_scope_state']),
                ('scope:diplomatic_play.target = %s', []), ('c:GBR = { je:je_a.target = %s }', ['the target of je:je_a']),
                ('c:GBR = { je:je_a = { if = { target = %s } } }', ['the target of je:je_a']),
                ('random_character = { owner = %s }', []), ('random_character = { limit = { a = b } if = %s }', ['random_character']),
                ('s:STATE_NATAL = { random_list = { 5 = %s } }', ['s:STATE_NATAL']), ('c:GBR = { ruler = %s }', ['ruler']),
                ('c:GBR = { create_character = { on_created = %s } }', ['character']),
                ('create_country = { on_created = %s }', []), ('c:GBR = { capital = { prev = %s } }', []),
                ('c:GBR = { save_scope_as = b } scope:b = %s', []),
                ('c:GBR = { ruler = { save_scope_as = b } } scope:b ?= %s', ['ruler']),
                ('c:GBR = { set_variable = { name = b value = ruler } var:b = %s }', ['ruler']), ('scope:b = %s', ['unsaved scope:b']),
                ('root = %s', ['the root of on_monthly_pulse']), ('scope:target = %s', ['scope:target in on_monthly_pulse'])):
            with self.subTest(body):
                hook = 'on_monthly_pulse = { on_actions = { sb_a } } sb_a = { effect = { %s } }' % (body % event)
                self.assertEqual([fault] if fault else [], self.faults({start: hook}))

    def test_the_check_knows_what_the_game_supplies(self):
        event = '{ trigger_event = { id = a.1 days = 9 } }'
        world = 'group = je_group_global_international_situations'
        for path, text, fault in (
                ('common/on_actions/a.txt', 'on_acquired_technology = { effect = %s }', []),
                ('common/on_actions/a.txt', 'on_monthly_pulse_country_france = { effect = %s }', []),
                ('common/on_actions/a.txt', 'on_secession_start = { effect = %s }', []),
                ('common/on_actions/a.txt', 'on_revolution_end = { effect = { scope:target = %s } }', []),
                ('common/on_actions/a.txt', 'on_country_released_as_own_subject = { effect = { scope:target = %s } }', []),
                ('common/on_actions/a.txt', 'on_party_created = { effect = { scope:target = %s } }', ['scope:target in on_party_created']),
                ('common/character_interactions/a.txt', 'sb_a = { effect = { scope:actor = %s } }', []),
                ('common/character_interactions/a.txt', 'sb_a = { effect = { scope:target_character = %s } }', ['unsaved scope:target_character']),
                ('common/scripted_guis/a.txt', 'sb_a = { scope = country effect = %s }', []),
                ('common/scripted_guis/a.txt', 'sb_a = { scope = character effect = %s }', ['the root of sb_a']),
                ('common/journal_entries/a.txt', 'je_a = { group = je_group_internal_affairs on_yearly_pulse = { effect = %s } }', []),
                ('common/journal_entries/a.txt', 'je_a = { context = none immediate = %s }', ['the root of je_a']),
                ('common/journal_entries/a.txt', 'je_a = { ' + world + ' immediate = %s }', ['the root of je_a']),
                ('common/journal_entries/a.txt', 'je_a = { ' + world + ' context = country immediate = %s }', []),
                ('common/journal_entries/a.txt', 'je_a = { ' + world + ' immediate = { c:GBR = %s } }', []),
                ('common/journal_entries/a.txt', 'je_a = { ' + world + ' outcome = { effect_all_involved = %s } }', []),
                ('events/a.txt', 'a.1 = { type = country_event option = %s }', []),
                ('events/a.txt', 'a.1 = { type = state_event option = %s }', ['the root of a.1'])):
            with self.subTest(text):
                self.assertEqual([fault] if fault else [], self.faults({path: text % event}))

    def test_the_check_follows_hooks_and_every_caller_of_a_helper(self):
        helper = {'common/scripted_effects/a.txt': '''
            sb_wait = { if = { trigger_event = { on_action = sb_later days = 1 } } }
            sb_wait_for = { $WHO$ = { sb_wait = yes } }
            sb_ruler_waits_for = { ruler = { $WHO$ = { sb_wait = yes } } }
            sb_pass_on = { sb_wait_for = { WHO = $WHO$ } }
            sb_then = { $THEN$ = yes }
            sb_and_then = { sb_then = { THEN = $THEN$ } }
            sb_long = { trigger_event = { on_action = sb_later $UNIT$ = 1 } }
            sb_do = { $ACTION$ = { on_action = sb_later days = 1 } }
            sb_find = { ruler = { save_scope_as = sb_$WHO$_prince } set_variable = { name = sb_$WHO$_heir value = heir } }
            sb_news = { scope:target = { sb_wait = yes } }'''}
        later = 'sb_later = { effect = { trigger_event = { id = a.1 months = 2 } } } '
        country = 'on_monthly_pulse_country = { effect = { %s } }'
        for calls, faults in (
                (country % 'sb_wait = yes', []),
                ('on_monthly_pulse_character = { effect = { sb_wait = yes } }', [['the root of on_monthly_pulse_character']] * 2),
                (country % 'sb_wait = yes ruler = { sb_wait = yes }', [['ruler']] * 2),
                (country % 'sb_wait_for = { WHO = capital }', [['capital']] * 2),
                (country % 'sb_pass_on = { WHO = capital }', [['capital']] * 2),
                (country % 'ruler = { sb_wait_for = { WHO = prev } }', []),
                (country % 'sb_ruler_waits_for = { WHO = prev }', []),
                (country % 'sb_ruler_waits_for = { WHO = this }', [['ruler']] * 2),
                (country % 'sb_wait = yes ruler = { sb_then = { THEN = sb_wait } }', [['ruler']] * 2),
                (country % 'sb_wait = yes ruler = { sb_and_then = { THEN = sb_wait } }', [['ruler']] * 2),
                (country % 'ruler = { sb_long = { UNIT = weeks } }', [['ruler']] * 2),
                (country % 'ruler = { sb_do = { ACTION = trigger_event } }', [['ruler']] * 2),
                (country % 'save_scope_as = sb_new_prince sb_find = { WHO = old } scope:sb_new_prince = { sb_wait = yes }', []),
                (country % 'save_scope_as = sb_old_prince sb_find = { WHO = old } scope:sb_old_prince = { sb_wait = yes }', [['ruler']] * 2),
                (country % 'sb_find = { WHO = old } var:sb_old_heir = { sb_wait = yes }', [['heir']] * 2),
                ('on_monthly_pulse_country = { on_actions = { on_monthly_pulse_country_gaza } } on_monthly_pulse_character = '
                 '{ on_actions = { on_monthly_pulse_country_gaza } } on_monthly_pulse_country_gaza = { effect = { sb_wait = yes } }',
                 [['the root of on_monthly_pulse_character']] * 2),
                ('on_revolution_start = { on_actions = { sb_b } } sb_b = { effect = { sb_news = yes } }', []),
                ('on_revolution_start = { effect = { sb_news = yes } } on_party_created = { effect = { sb_news = yes } }',
                 [['scope:target in on_party_created']] * 2)):
            with self.subTest(calls):
                self.assertEqual(faults, self.faults({**helper, 'common/on_actions/a.txt': later + calls}))

    def test_the_check_refuses_every_route_it_cannot_trace(self):
        hook = 'on_monthly_pulse_country = { effect = { %s } }'
        helper = {'common/scripted_effects/a.txt': 'sb_do = { $ACTION$ = { a = b } }'}
        for route in UNTRACED:
            for call in (route + ' = { a = b }', 'sb_do = { ACTION = %s }' % route):
                self.assertEqual([route], Delays({**helper, 'common/on_actions/a.txt': hook % call}).untraced(), call)

    def test_the_check_reads_every_declaration_of_an_on_action(self):
        files = {'common/on_actions/a.txt': 'sb_a = { trigger = { a = b } }', 'common/on_actions/b.txt': 'sb_a = { effect = { a = b } }',
                 'events/a.txt': 'a.1 = { type = country_event immediate = { trigger_event = { on_action = sb_a days = 1 } } }'}
        for order in (sorted(files), sorted(files, reverse=True)):
            self.assertEqual([('sb_a', [('days', '1')], {'trigger', 'effect'})],
                             list(Delays({path: files[path] for path in order}).delayed_actions()))


if __name__ == '__main__':
    unittest.main()
