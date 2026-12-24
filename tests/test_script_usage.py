"""The launch log's "set but never used" and "used but never set" check, repeated offline.

On 0.23.12 this named the same eleven variables and flags as the game's own error.log.
"""
import re
import unittest

from tests.test_zulu_institutions_laws import ROOT

CALLED = ('common/scripted_effects/', 'common/scripted_triggers/')
VALUES = 'common/script_values/'
KIND = r'(?:local_|global_)?'
NAME = r'([\w$]+)'
TOKEN = re.compile(r'"[^"\n]*"|([A-Za-z_][\w.:\-]*)\s*=\s*(?=\{)|[{}]|([A-Za-z_]\w*)\s*=\s*([^\s{}]+)')
WORD = re.compile(r'(?<![\w$])([A-Za-z_]\w*)(?=(\s*\??=\s*(?:(?:yes|no)\b|\{(?:([^{}]*)\})?))?)')
WITH_ARGUMENTS = re.compile(r'(?<![\w$])([A-Za-z_]\w*)\s*\??=\s*\{[^{}]*\}')
ARGUMENT = re.compile(r'([A-Z][A-Z0-9_]*)\s*=\s*("[^"]*"|[^\s{}]+)')


def top_level(text):
    """Yield each definition's name and body."""
    depth, name, start = 0, None, 0
    for m in TOKEN.finditer(text):
        if m[0][0] == '"':
            continue
        if m[0] == '{':
            depth += 1
        elif m[0] == '}':
            depth -= 1
            if depth == 0 and name:
                yield name, text[start:m.end()]
                name = None
        elif depth == 0 and m[1]:
            name, start = m[1].split(':')[-1], m.end()
        elif depth == 0 and m[2]:
            yield m[2], m[3]


def script_usage(sources):
    """sources: {repository path: text}. Helpers nothing calls are ignored, as in the game."""
    called, values, todo = {}, {}, []
    for path, text in sources.items():
        found = top_level(re.sub(r'#[^\n]*', '', text))
        if path.startswith(CALLED):
            called.update(found)
        elif path.startswith(VALUES):
            values.update(found)
        else:
            # A definition is not a call, even when a modifier shares an effect's name.
            todo += [body for _, body in found]
    seen, reached = set(), []
    while todo:
        text = todo.pop()
        # What a helper receives counts only for what the helper does with it.
        reached.append(WITH_ARGUMENTS.sub(lambda m: m[1] if m[1] in called else m[0], text))
        for m in WORD.finditer(text):
            # An effect or trigger is called with yes, no or arguments. A value can stand anywhere.
            helpers = called if m[1] in called and m[2] else values
            if m[1] not in helpers:
                continue
            call = m[1], tuple(sorted(ARGUMENT.findall(m[3] or '')))
            if call in seen:
                continue
            seen.add(call)
            body = helpers[m[1]]
            for key, value in call[1]:
                body = body.replace(f'${key}$', value.strip('"'))
            todo.append(body)
    script = '\n'.join(reached)

    def find(*patterns):
        return {name for p in patterns for name in re.findall(p, script)}

    stored = find(rf'\bset_{KIND}variable\s*=\s*{NAME}',
                  rf'\bset_{KIND}variable\s*=\s*\{{[^{{}}]*?\bname\s*=\s*{NAME}')
    read = find(rf'\b{KIND}var:{NAME}', rf'\b(?:has|remove)_{KIND}variable\s*=\s*{NAME}',
                rf'\b(?:change|clamp|round)_{KIND}variable\s*=\s*\{{[^{{}}]*?\bname\s*=\s*{NAME}')
    given = (rf'(\b(?:set_{KIND}variable\s*=\s*\{{[^{{}}]*?\bvalue|add_to_{KIND}variable_list\s*=\s*\{{[^{{}}]*?\btarget)'
             rf'\s*=\s*)flag:{NAME}')
    flags = {flag for _, flag in re.findall(given, script)}
    compared = set(re.findall(rf'flag:{NAME}', re.sub(given, r'\1', script)))
    own = lambda names: sorted(n for n in names if n.startswith('sb_'))
    return own(stored - read), own(read - stored), sorted(flags - compared), sorted(compared - flags)


class ScriptUsageTests(unittest.TestCase):
    def test_no_variable_or_flag_is_left_without_a_reader_or_a_writer(self):
        sources = {p.relative_to(ROOT).as_posix(): p.read_text(encoding='utf-8-sig')
                   for folder in ('common', 'events') for p in (ROOT / folder).rglob('*.txt')}
        # Vanilla's own journal sets flag:reform. We only copy the movements that read it.
        self.assertEqual(([], [], [], ['reform']), script_usage(sources))

    def test_the_check_follows_parameters_and_ignores_unused_helpers(self):
        helper = 'common/scripted_effects/a.txt', '''
            sb_store = { set_variable = { name = sb_reason_var value = flag:$REASON$ } }
            sb_dead = { set_variable = sb_unreachable_var has_variable = sb_gone_var }'''
        event = '''e.1 = { option = { sb_store = { REASON = lost } sb_store = { REASON = won } set_variable = sb_idle_var } %s }'''
        read = 'trigger = { var:sb_reason_var = flag:won has_variable = sb_missing_var }'
        self.assertEqual((['sb_idle_var'], ['sb_missing_var'], ['lost'], []),
                         script_usage(dict([helper, ('events/e.txt', event % read)])))

    def test_only_a_real_call_or_comparison_counts(self):
        sources = {
            'common/scripted_effects/a.txt': '''
                sb_shared_name = { set_variable = sb_a_var has_variable = sb_a_var var:sb_b_var = flag:never_set }
                sb_keep = { set_variable = { name = sb_c_var value = $VALUE$ } }''',
            # A modifier may carry an effect's name, and naming it is not calling the effect.
            'common/static_modifiers/a.txt': 'sb_shared_name = { icon = x }',
            'events/e.txt': '''e.1 = { immediate = { add_modifier = { name = sb_shared_name days = 5 }
                has_variable = sb_a_var has_variable = sb_c_var sb_keep = { VALUE = flag:handed_over } } }''',
        }
        self.assertEqual(([], ['sb_a_var'], ['handed_over'], []), script_usage(sources))
        sources['events/e.txt'] += ' e.2 = { option = { sb_shared_name = yes } trigger = { var:sb_c_var = flag:handed_over } }'
        self.assertEqual(([], ['sb_b_var'], [], ['never_set']), script_usage(sources))


if __name__ == '__main__':
    unittest.main()
