"""Exercise the global history and intro paths before checking totals in game."""
from tests import test_gaza_consolidation_bc_and_succession as gaza


class GazaOpeningTests(gaza.GazaTestCase):
    def test_history_seeds_once_and_only_a_missed_start_needs_the_intro(self):
        history = gaza.block('common/history/global/sb_gaza_consolidation.txt', 'GLOBAL')
        seed = gaza.field(history, 'c:GZA')
        self.assertEqual([('c:GZA', '?=', seed)], history)
        for seeded in (True, False):
            with self.subTest(seeded=seeded):
                rt = gaza.GazaRuntime()
                country = rt.country
                other = rt.state(country, 's:STATE_NATAL', 'tsonga')
                rt.lm['cultures'].append('cu:chewa')
                targets = ((rt.lm, ['cu:tsonga', 'cu:shona', 'cu:chewa']), (rt.north, ['cu:shona', 'cu:sena']))
                rt.effect(gaza.OPENING, country)
                rt.scopes['root'] = rt.por
                if seeded:
                    rt.lm['pops'].append({'culture': 'cu:tsonga'})
                rt.effect(seed, country)
                rt.effect(seed, country)
                if seeded:
                    for state, cultures in targets:
                        self.assertEqual([(c, .30) for c in cultures], state['add_radicals_in_state'])
                else:
                    rt.lm['pops'].append({'culture': 'cu:tsonga'})
                rt.effect(gaza.DAY_ZERO, country)
                rt.effect(gaza.AFTER_LOBBY, country)
                rt.scopes['root'] = country
                rt.effect(gaza.field(gaza.EVENTS[1], 'immediate'), country)
                self.assertEqual(seeded, 'add_radicals_in_state' in rt.trace)
                self.assertFalse(country['movements'])
                self.assertNotIn(gaza.REGIMENTS, country['modifiers'])
                rt.answer(gaza.EVENTS[1])
                rt.answer(gaza.EVENTS[1])
                for state, cultures in targets:
                    self.assertEqual([(c, .30) for c in cultures], state['add_radicals_in_state'])
                self.assertNotIn('add_radicals_in_state', other)
                self.assertNotIn('add_radicals_in_state', rt.por['states'][0])
                self.assertNotIn('sb_gaza_opening_radicals_pending_var', country['vars'])

    def test_imported_intro_without_a_pending_grant_preserves_existing_radicals(self):
        rt = self.rt
        rt.effect(gaza.OPENING, self.gaza)
        rt.effect(gaza.DAY_ZERO, self.gaza)
        self.gaza['vars'].pop('sb_gaza_opening_radicals_pending_var')
        rt.effect(gaza.field(gaza.EVENTS[1], 'immediate'), self.gaza)
        rt.answer(gaza.EVENTS[1])
        self.assertIn(gaza.REGIMENTS, self.gaza['modifiers'])
        self.assertNotIn('add_radicals_in_state', rt.trace)
