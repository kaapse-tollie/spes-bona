"""Shepstone repeal and restoration across the loss of Natal's country variables."""
from itertools import product
import unittest

from tests.test_crown_administration import (
    COLONIES, LOCKED, NATAL_SETUP, RESOLVED, TRACKED, RestorationRuntime, restoration_body,
)
from tests.test_not_grouping import definition, field
from tests.test_zulu_court_politics import definitions


SETTLEMENT = 'common/scripted_effects/sb_zululand_settlement_effects.txt'
DECISIONS = definitions('common/decisions/sb_natal_interwar_decisions.txt')
PROTECTORATE = 'sb_natal_unload_zulu_refugees_protectorate'
DIRECT = 'sb_natal_repeal_shepstone_direct_annex'
REPEALED = 'sb_natal_shepstone_repealed_global_var'
ACCEPTED = 'sb_natal_shepstone_accepted_global_var'
LAW = 'active_law:lawgroup_land_reform'
AMENDMENT = 'amendment_type:amendment_sb_shepstone_system'
NATAL = field(restoration_body('sb_reestablish_british_natal_colony'), 'c:NAL')
RESTORE = NATAL[NATAL.index((NATAL_SETUP, '=', 'yes')) + 1:]


class ShepstoneSettlementTests(unittest.TestCase):
    def test_refugee_returns_prevent_reattachment_even_before_the_next_pulse(self):
        for route in ('sb_zululand_unload_zulu_refugees', PROTECTORATE):
            with self.subTest(route=route):
                body = field(definition(SETTLEMENT, route), 'if')
                marker = body.index(('set_variable', '=', 'sb_natal_shepstone_repeal_response_resolved_var'))
                repeal = body[marker + 1]
                self.assertEqual('hidden_effect', repeal[0])
                self.assertEqual(LAW, body[marker + 2][0])
                rt = RestorationRuntime()
                rt.global_vars.update({ACCEPTED: 1, LOCKED: 1})
                rt.effect([repeal], rt.country_for('NAL', alive=True))
                self.assertEqual({ACCEPTED, TRACKED, RESOLVED, REPEALED}, set(rt.global_vars))
                restored = rt.country_for('NAL', alive=True)
                restored[LAW] = {'amendments': []}
                rt.effect(RESTORE, restored)
                self.assertIn('sb_natal_shepstone_repealed_var', restored['vars'])
                self.assertEqual([], restored[LAW]['amendments'])

    def test_monthly_backfill_distinguishes_pending_and_repeal_from_an_active_system(self):
        monthly = definition('common/scripted_effects/sb_natal_interwar_effects.txt',
                             'sb_natal_interwar_monthly_housekeeping')
        backfill = [n for n in monthly if 'sb_natal_shepstone_' in str(n) and 'global_var' in str(n)]
        for pending, accepted, active, resolved in (
            (True, False, False, False),
            (False, False, False, False),
            (False, True, True, False),
            (False, True, False, False),
            (False, True, False, True),
        ):
            rt = RestorationRuntime()
            colony = rt.country_for('NAL', alive=True)
            colony[LAW] = {'amendments': [AMENDMENT] if active else []}
            if pending:
                colony['vars']['sb_natal_shepstone_pending_var'] = 1
            else:
                colony['vars']['sb_natal_shepstone_repeal_response_resolved_var'] = 1
                if accepted:
                    colony['vars']['sb_natal_shepstone_accepted_var'] = 1
                if resolved:
                    rt.global_vars.update({ACCEPTED: 1, RESOLVED: 1})
            rt.effect(backfill, colony)
            self.assertIn(TRACKED, rt.global_vars)
            self.assertEqual(not pending and not active, REPEALED in rt.global_vars)
            self.assertEqual(not pending, RESOLVED in rt.global_vars)
            self.assertEqual(accepted, ACCEPTED in rt.global_vars)

    def test_all_repeal_gates_respect_either_lock_and_reopen_after_expiry(self):
        amendment = definition('common/amendments/sb_amendments.txt', 'amendment_sb_shepstone_system')
        gates = {'amendment': field(amendment, 'can_repeal'),
                 'refugees': definition('common/scripted_triggers/sb_zululand_settlement_triggers.txt',
                                        'sb_zululand_can_unload_refugees')}
        for decision in ('decision_sb_natal_unload_refugees_protectorate', 'decision_' + DIRECT):
            gates[decision] = field(DECISIONS[decision], 'possible')
        for effect in (PROTECTORATE, DIRECT):
            gates[effect] = field(field(definition(SETTLEMENT, effect), 'if'), 'limit')
        self.assertNotIn(LOCKED, str(NATAL + COLONIES[NATAL_SETUP]))
        for local, global_lock in product((False, True), repeat=2):
            rt = RestorationRuntime()
            rt.global_vars.update({TRACKED: 1, RESOLVED: 1, ACCEPTED: 1})
            if global_lock:
                rt.global_vars[LOCKED] = 1
            colony = rt.country_for('NAL', alive=True)
            colony[LAW] = {'amendments': []}
            rt.effect(RESTORE, colony)
            self.assertEqual([AMENDMENT], colony[LAW]['amendments'])
            self.assertNotIn('sb_natal_shepstone_repeal_locked_var', colony['vars'])
            self.assertEqual(global_lock, LOCKED in rt.global_vars)
            if local:
                colony['vars']['sb_natal_shepstone_repeal_locked_var'] = 1
            for name, nodes in gates.items():
                with self.subTest(gate=name, local=local, global_lock=global_lock):
                    gate, = [n for n in nodes if 'sb_natal_shepstone_repeal_locked_var' in str(n)]
                    self.assertEqual(not (local or global_lock), rt.condition([gate], colony))
