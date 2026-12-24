"""Gaza settlement, the Swazi household and accession. Native reunion timing needs DP replay."""
from decimal import Decimal
from itertools import product

from tests import test_gaza_consolidation_bc_and_succession as gaza
from tests.test_zulu_frontier_followup import block, field


HOOKS = gaza.definitions('common/on_actions/sb_gaza_mawewe_on_actions.txt')
RECEPTION = 'sb_gaza_succession.121'
ACCESSION = 'sb_gaza_succession.122'
EVENTS = {name: block('events/sb_gaza_mawewe_events.txt', name) for name in (RECEPTION, ACCESSION)}
VICTOR = 'sb_gaza_civil_war_victor'
REFUGEE = 'sb_gaza_swazi_refugee_var'
RECHECK = 'sb_gaza_recheck_mawewe_followers'


class RefugeRuntime(gaza.GazaRuntime):
    reject_transfer = False

    def condition(self, nodes, scope, prev=None):
        for node in nodes:
            if node[0] == 'has_claim':
                if node[2] not in scope['claims']:
                    return False
            elif not super().condition([node], scope, prev):
                return False
        return True

    def effect(self, nodes, scope, prev=None):
        for node in self.branches(nodes, scope, prev):
            key, _, value = node
            if key == 'move_partial_pop':
                # All fixture cohorts divide exactly. Leave fractional people to native replay.
                moved = Decimal(field(value, 'population_ratio')) * scope['total_size']
                assert int(moved) == moved
                super().effect([(key, '=', [('state', '=', field(value, 'state')), ('population', '=', str(int(moved)))])], scope)
            elif key == 'add_claim':
                assert scope is self.refs[gaza.LM]
                self.ref(value, scope)['claims'].append(gaza.LM)
            elif key != 'transfer_character' or not self.reject_transfer:
                super().effect([node], scope, prev)

    def hook(self, name, root):
        self.scopes = {'root': root}
        if self.condition(field(HOOKS[name], 'trigger'), root):
            self.effect(field(HOOKS[name], 'effect'), root)

    def recheck(self, root):
        """The day after it was queued. The game no longer reads the trigger of a delayed on-action by then."""
        self.scopes = {'root': root}
        self.effect(field(HOOKS[RECHECK], 'effect'), root)


class MaweweTests(gaza.GazaTestCase):
    def contest(self, result):
        rt = RefugeRuntime()
        g = rt.country
        g['alive'] = True
        swz = rt.refs['c:SWZ'] = dict(id='SWZ', alive=True, states=[], vars={}, queue=[], claims=[], overlord=rt.por)
        swz['capital'] = rt.state(swz, 's:STATE_EAST_TRANSVAAL')
        mawewe, mzila = rt.character('GZA_mawewe'), rt.character('GZA_mzila')
        incumbent, rival = (mawewe, mzila) if result in (3, 8) else (mzila, mawewe)
        g['ruler'] = incumbent
        g['vars'].update(sb_gaza_100_resolved_var=1, sb_gaza_succession_rework_var=1,
                         sb_gaza_incumbent_scope=incumbent, sb_gaza_rival_scope=rival)
        if result in (2, 3):
            rebel = dict(id='REV', alive=True, vars=g['vars'].copy(), states=[], movements=[], queue=[], ruler=rival)
            rival['owner'] = rebel
            rebel['vars']['sb_gaza_rebel_side_var'] = 1
            for side, other in ((g, rebel), (rebel, g)):
                side['vars'].update(sb_gaza_candidate_scope=side['ruler'], sb_gaza_dynastic_opponent_scope=other,
                                    sb_gaza_dynastic_war_prep_var=1, sb_gaza_dynastic_war_active_var=1,
                                    sb_gaza_dynastic_ended_var=1)
            if result == 2:
                rt.transfer(rt.lm, rebel)
        rt.add_pop(rt.lm, 5000, 'cu:shangaan', 'peasants')
        rt.add_pop(rt.lm, 1500, 'cu:shangaan_tsonga', 'laborers')
        rt.add_pop(rt.lm, 4000, 'cu:tsonga', 'peasants')
        rt.add_pop(rt.north, 2000, 'cu:shangaan', 'peasants')
        rt.add_pop(rt.por['states'][0], 3000, 'cu:shangaan', 'peasants')
        rt.add_pop(swz['capital'], 700, 'cu:shangaan', 'peasants')
        return rt, swz, mawewe, mzila

    def settle(self, rt, result, winner):
        if result in (2, 3):
            rt.scopes = {'root': winner}
            hook = gaza.HOOKS['sb_gaza_on_civil_war_won']
            self.assertTrue(rt.condition(field(hook, 'trigger'), winner))
            rt.effect(field(hook, 'effect'), winner)
            self.assertFalse(rt.condition(field(hook, 'trigger'), winner))
        else:
            rt.scopes = {'root': rt.por}  # The country helper must capture its own donor.
            rt.effect([('sb_gaza_resolve_succession', '=', [('RESULT', '=', str(result))])], rt.country)

    def test_defeated_prince_brings_only_his_cultures_once_after_reunion(self):
        modifier = block('common/static_modifiers/sb_gaza_mawewe_modifiers.txt', VICTOR)
        self.assertEqual('25', field(modifier, 'character_popularity_add'))
        for result, subject in product((1, 2, 3, 8), (True, False)):
            with self.subTest(result=result, subject=subject):
                rt, swz, prince, king = self.contest(result)
                if not subject:
                    swz.pop('overlord')
                winner = king['owner']
                self.settle(rt, result, winner)
                self.assertEqual(result, winner['vars'][gaza.RESULT])
                self.assertIs(prince['owner'], swz)
                self.assertEqual(100, prince['careers']['politician'])
                self.assertNotIn('heir', swz)
                self.assertNotIn(VICTOR, prince.get('modifiers', {}))
                self.assertEqual(-1 if result in (2, 3) else None, king.get('modifiers', {}).get(VICTOR))
                if result in (1, 2, 3):
                    self.assertEqual(24, winner['modifiers']['sb_gaza_throne_settled'])
                rt.scopes['root'] = swz
                self.assertTrue(rt.condition(field(EVENTS[RECEPTION], 'trigger'), swz))
                self.assertEqual([RECEPTION], [e['id'] for e in swz['queue'] if 'id' in e])
                if result in (2, 3):
                    self.assertIn(dict(on_action=RECHECK, days='1'), swz['queue'])
                    rt.recheck(swz)
                    self.assertEqual(700, swz['capital']['pops'][0]['total_size'])
                    rt.transfer(rt.lm, winner)
                    rt.recheck(swz)
                rt.recheck(swz)
                self.assertEqual([4900, 1470, 4000], [p['total_size'] for p in rt.lm['pops']])
                self.assertEqual([800, 30], [p['total_size'] for p in swz['capital']['pops']])
                self.assertEqual(2000, rt.north['pops'][0]['total_size'])
                self.assertEqual(3000, rt.por['states'][0]['pops'][0]['total_size'])

    def test_missing_host_or_rejected_transfer_leaves_exile_only(self):
        for alive in (True, False):
            rt, swz, prince, _ = self.contest(1)
            swz['alive'] = rt.reject_transfer = alive
            self.settle(rt, 1, rt.country)
            self.assertTrue(prince['is_in_exile_pool'])
            self.assertNotIn(REFUGEE, prince['vars'])
            self.assertFalse(swz['queue'])
            self.assertEqual(5000, rt.lm['pops'][0]['total_size'])

    def test_return_to_original_tag_and_loss_of_the_region(self):
        for retains_region in (True, False):
            rt, swz, _, king = self.contest(3)
            rebel = king['owner']
            self.settle(rt, 3, rebel)
            rebel['alive'] = False
            king['owner'] = rt.country
            rt.country['ruler'] = king
            if not retains_region:
                rt.transfer(rt.lm, rt.por)
            rt.recheck(swz)
            rt.recheck(swz)
            self.assertEqual(4900 if retains_region else 5000, rt.lm['pops'][0]['total_size'])
            self.assertFalse(swz['vars'])

    def test_a_host_that_changed_overnight_receives_no_followers(self):
        rt, swz, _, king = self.contest(3)
        winner = king['owner']
        self.settle(rt, 3, winner)
        self.assertIn(dict(on_action=RECHECK, days='1'), swz['queue'])
        rt.transfer(rt.lm, winner)
        swz['id'] = 'NGI'  # It formed another country before the recheck arrived.
        rt.recheck(swz)
        self.assertEqual(5000, rt.lm['pops'][0]['total_size'])
        self.assertEqual([700], [pop['total_size'] for pop in swz['capital']['pops']])

    def test_rejected_installation_cannot_reward_or_send_a_household(self):
        for result in (3, 8):
            rt, swz, prince, king = self.contest(result)
            if result == 3:
                king['owner']['ruler'] = None
            rt.reject_ruler = king
            self.settle(rt, result, king['owner'])
            self.assertNotIn(VICTOR, king.get('modifiers', {}))
            self.assertIs(prince['owner'], rt.country)
            self.assertFalse(swz['queue'])

    def test_only_the_received_prince_can_earn_a_claim_on_accession(self):
        for existing in (True, False):
            rt, swz, prince, _ = self.contest(1)
            self.settle(rt, 1, rt.country)
            hook, = [k for k, _, _ in field(HOOKS['on_ruler_selected'], 'on_actions')]
            rt.hook(hook, prince)
            other = swz['ruler'] = rt.character('GZA_mawewe')
            other['owner'] = swz
            rt.hook(hook, other)
            prince['owner'] = rt.por
            rt.por['ruler'] = prince
            rt.hook(hook, prince)
            prince['owner'] = swz
            self.assertFalse(swz['claims'])
            if existing:
                swz['claims'].append(gaza.LM)
            swz['ruler'] = prince
            rt.hook(hook, prince)
            rt.scopes['root'] = swz
            self.assertTrue(rt.condition(field(EVENTS[ACCESSION], 'trigger'), swz))
            self.assertEqual([gaza.LM], swz['claims'])
            swz['claims'].clear()
            rt.hook(hook, prince)
            self.assertFalse(swz['claims'])
            self.assertEqual([RECEPTION, ACCESSION], [e['id'] for e in swz['queue']])
            self.assertNotIn(REFUGEE, prince['vars'])
