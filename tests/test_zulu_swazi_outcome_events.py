"""Zulu's terminal Swazi result is reserved once and applied by its own event option."""
from pathlib import Path
import unittest
from tests.test_blood_river_outcome_events import DYNASTY, OutcomeRuntime
from tests.test_zulu_court_event_package import fields, COURT_MODIFIERS
from tests.test_zulu_court_politics import definitions
from tests.test_zulu_institutions_laws import statements
from tools.check_override_inventory import find_object

SUCCESSION = definitions('common/scripted_effects/sb_zulu_dynasty_succession_effects.txt')
EVENT_SOURCE = (Path(__file__).resolve().parents[1]/'events/sb_swazi_frontier_events.txt').read_text(encoding='utf-8-sig')
EVENTS = {key:statements(find_object(EVENT_SOURCE,key)) for key in ('sb_swazi_frontier.097','sb_swazi_frontier.098')}
ROOT = Path(__file__).resolve().parents[1]
FRONTIER=(ROOT/'events/sb_frontier_ai_wars_events.txt').read_text(encoding='utf-8-sig')
GAZA_ROLL=fields(statements(find_object(FRONTIER,'sb_frontier_ai_wars.041')))
GAZA_LAUNCH=fields(statements(find_object(FRONTIER,'sb_frontier_ai_wars.040')))

class SwaziRuntime(OutcomeRuntime):
    def ref(self, key, scope, prev=None):
        if key.startswith('p:') and key.endswith('.state.owner'):
            return self.countries[self.owners[key[2:].split('.')[0]]]
        return super().ref(key, scope, prev)

    def effect(self,nodes,scope,prev=None):
        for node in self.branches(nodes,scope,prev):
            key,_,value=node
            if key in SUCCESSION:
                body=SUCCESSION[key]
                if isinstance(value,list):
                    def subst(nodes):
                        params=fields(value)
                        if isinstance(nodes,list):return [(subst(k),op,subst(v)) for k,op,v in nodes]
                        for k,v in params.items():nodes=nodes.replace('$'+k+'$',v)
                        return nodes
                    body=subst(body)
                self.effect(body,scope,prev)
            elif key=='s:STATE_EAST_TRANSVAAL':
                assert value == [('add_claim', '=', 'c:ZUL')]
                self.country.setdefault('claims',[]).append(key)
            elif key=='trigger_event' and fields(value)['id']=='sb_frontier_ai_wars.041':
                assert self.condition(GAZA_ROLL['trigger'],scope), 'Gaza roll rejected at dispatch'
                scope.setdefault('gaza_delays',[]).append(int(fields(value)['months']))
            elif key=='custom_tooltip':
                scope.setdefault('tooltips',[]).append(value)
            else: super().effect([node],scope,prev)
    def condition(self,nodes,scope,prev=None):
        flags=('is_subject','is_at_war','is_active_in_diplomatic_play','aggressive_diplomatic_plays_permitted')
        for key,_,value in nodes:
            if key=='sb_is_zulu_dynasty_country' and scope['id'] not in ('ZUL','NGN'):return False
            if key in flags and scope.get(key,False)!=(value=='yes'):return False
        return super().condition([n for n in nodes if n[0] not in flags and n[0]!='sb_is_zulu_dynasty_country'],scope,prev)
    def deliver_gaza_roll(self):
        self.scopes={'root':self.country}
        if self.condition(GAZA_ROLL['trigger'],self.country):
            self.effect(GAZA_ROLL['immediate'],self.country)
    def queue(self,result):
        event='sb_swazi_frontier.'+('097' if result==1 else '098')
        self.effect(statements('effect = { sb_zulu_queue_swazi_campaign_outcome = { RESULT = '+str(result)+' } }'),self.country)
        return event
    def open_outcome(self,event):
        body=fields(EVENTS[event]);self.scopes['root']=self.country
        if not self.condition(body['trigger'],self.country):return False
        self.effect(body['immediate'],self.country)
        self.contexts[event]=dict(self.scopes)
        return True
    def answer_outcome(self,event):
        self.scopes=dict(self.contexts[event])
        option=next(v for k,_,v in EVENTS[event] if k=='option')
        self.effect([n for n in option if n[0] not in ('name','default_option','ai_chance')],self.country)

class SwaziOutcomes(unittest.TestCase):
    def test_queued_victory_checks_the_complete_legacy_sale_after_swz_disappears(self):
        districts = ('x73CDE8', 'x25A652', 'x50A011', 'x452304')
        for exception in (None, 'tracked', 'unresolved', 'missing_trn', *districts):
            with self.subTest(exception=exception):
                rt = SwaziRuntime()
                if exception != 'missing_trn':
                    rt.countries['c:TRN'] = dict(id='TRN', alive=True, vars={})
                rt.owners = {d: 'c:ORA' if d == exception else 'c:TRN' for d in districts}
                if exception != 'unresolved':
                    rt.globals.add('sb_swazi_boer_border_resolved_global_var')
                if exception == 'tracked':
                    rt.globals.add('sb_swz_east_transvaal_claim_tracked_global_var')
                event = rt.queue(1)
                self.assertTrue(rt.open_outcome(event))
                rt.answer_outcome(event)
                self.assertEqual(exception is None, 'sb_swz_east_transvaal_claim_ceded_global_var' in rt.globals)
                self.assertEqual(exception is not None, 'claims' in rt.country)

    def test_only_a_victory_with_no_living_swz_consumes_claim_inheritance(self):
        receipt = 'sb_swz_east_transvaal_claim_inherited_global_var'
        for result in (1, 2):
            for alive in (True, False, None):
                rt = SwaziRuntime()
                rt.countries['c:SWZ'] = dict(id='SWZ', alive=True, vars={})
                event = rt.queue(result)
                self.assertTrue(rt.open_outcome(event))
                self.assertNotIn(receipt, rt.globals)
                if alive is None:
                    del rt.countries['c:SWZ']
                else:
                    rt.countries['c:SWZ']['alive'] = alive
                rt.answer_outcome(event)
                self.assertEqual(result == 1 and not alive, receipt in rt.globals, (result, alive))
                self.assertEqual(result == 1, 'claims' in rt.country)

    def test_victory_respects_both_legacy_sale_and_permanent_cession(self):
        for sold, ceded in ((True, False), (False, True), (True, True)):
            rt = SwaziRuntime()
            if sold:
                rt.countries['c:SWZ'] = dict(id='SWZ', alive=True, vars={'sb_swazi_boer_land_sold_var': 1})
            if ceded:
                rt.globals.add('sb_swz_east_transvaal_claim_ceded_global_var')
            event = rt.queue(1)
            self.assertTrue(rt.open_outcome(event))
            rt.answer_outcome(event)
            self.assertNotIn('claims', rt.country)
            self.assertEqual(not sold, 'sb_swz_east_transvaal_claim_inherited_global_var' in rt.globals)

    def swazi_victory_with_gaza_roll(self,months,roll):
        rt=SwaziRuntime()
        rt.country.update(is_ai=True,is_player=False,rules={'sb_frontier_ai_behavior_dynamic_historical'})
        rt.country['vars']['sb_zulu_blood_river_victory_var']=1
        rt.countries['c:GZA']=dict(id='GZA',alive=True,is_ai=True,vars={})
        event=rt.queue(1)
        self.assertTrue(rt.open_outcome(event))
        # Pick the midpoint of the quarter's slot, then the invasion decision.
        rt.rolls=[(months//3+0.5)/9,roll]
        rt.answer_outcome(event)
        rt.answer_outcome(event)
        self.assertEqual([months] if months else [],rt.country.get('gaza_delays',[]))
        return rt

    def test_gaza_roll_is_once_at_a_uniform_quarter_after_swazi_victory(self):
        for months in range(0,25,3):
            for roll in (0.7999,0.8):
                with self.subTest(months=months,roll=roll):
                    rt=self.swazi_victory_with_gaza_roll(months,roll)
                    z=rt.country
                    weights=rt.choices[0]
                    self.assertGreater(weights[0],0)
                    self.assertEqual([weights[0]]*9,weights)
                    if months:
                        self.assertIn('sb_zulu_gaza_followup_waiting_var',z['vars'])
                        self.assertNotIn('sb_zulu_gaza_followup_pending_var',z['vars'])
                        self.assertEqual([roll],rt.rolls)
                        rt.deliver_gaza_roll()
                        rt.deliver_gaza_roll()
                    self.assertEqual([weights,[80,20]],rt.choices)
                    self.assertNotIn('sb_zulu_gaza_followup_waiting_var',z['vars'])
                    self.assertIn('sb_zulu_gaza_followup_resolved_var',z['vars'])
                    # The 50 Prerogative threshold governs launch, not the roll.
                    self.assertLess(z['vars']['sb_prerogative_var'],50)
                    self.assertEqual(roll<0.8,'sb_zulu_gaza_followup_pending_var' in z['vars'])

    def test_gaza_roll_rechecks_political_eligibility_at_delivery(self):
        for case in ('subject','annexed','player_gaza','player_zulu','retag','successor','strict','off','no_victory'):
            with self.subTest(case=case):
                rt=self.swazi_victory_with_gaza_roll(12,0)
                z=rt.country
                gaza=rt.countries['c:GZA']
                if case=='subject':gaza['is_subject']=True
                elif case=='annexed':gaza['alive']=False
                elif case=='player_gaza':gaza['is_ai']=False
                elif case=='player_zulu':z.update(is_ai=False,is_player=True)
                elif case=='retag':z['id']='NGN'
                elif case=='successor':z['ruler']=z['members'][1]
                elif case=='no_victory':del z['vars']['sb_zulu_blood_river_victory_var']
                else:z['rules']={'sb_frontier_ai_behavior_'+('off' if case=='off' else 'strict_historical')}
                rt.deliver_gaza_roll()
                self.assertEqual(1,len(rt.choices))
                self.assertNotIn('sb_zulu_gaza_followup_waiting_var',z['vars'])
                self.assertNotIn('sb_zulu_gaza_followup_pending_var',z['vars'])

    def test_gaza_launch_needs_a_pending_roll_peace_and_fifty_prerogative(self):
        source=(ROOT/'common/on_actions/sb_boer_story_on_action_handlers.txt').read_text(encoding='utf-8-sig')
        pulse=fields(statements(find_object(source,'sb_on_trek_monthly_pulse_country')))['effect']
        i=next(i for i,(k,_,v) in enumerate(pulse) if k=='if' and
               fields(fields(v).get('trigger_event',[])).get('id')=='sb_frontier_ai_wars.040')
        launch=pulse[i:i+2]  # Monthly dispatch and its cancellation branch.
        rt=self.swazi_victory_with_gaza_roll(3,0)
        z=rt.country
        gaza=rt.countries['c:GZA']
        for country in (z,gaza):country['aggressive_diplomatic_plays_permitted']=True
        z['vars']['sb_prerogative_var']=50
        self.assertFalse(rt.condition(GAZA_LAUNCH['trigger'],z))
        rt.effect(launch,z)
        rt.deliver_gaza_roll()
        for p,war in ((49,None),(50,z),(50,gaza),(50,None)):
            z['vars']['sb_prerogative_var']=p
            z['is_at_war']=war is z
            gaza['is_at_war']=war is gaza
            ready=p==50 and war is None
            self.assertEqual(ready,rt.condition(GAZA_LAUNCH['trigger'],z))
            rt.effect(launch,z)
            self.assertEqual(int(ready),z['events'].count('sb_frontier_ai_wars.040'))
            self.assertIn('sb_zulu_gaza_followup_pending_var',z['vars'])
        self.assertEqual('7',fields(fields(pulse[i][2])['trigger_event'])['days'])
        gaza['is_subject']=True
        self.assertFalse(rt.condition(GAZA_LAUNCH['trigger'],z))
        rt.effect(launch,z)
        self.assertNotIn('sb_zulu_gaza_followup_pending_var',z['vars'])

    def test_both_outcomes_wait_for_the_event_and_cannot_be_applied_twice(self):
        for result,label,count in ((1,'victory',2),(2,'defeat',1)):
            with self.subTest(result=result):
                rt=SwaziRuntime();z=rt.country;king=z['ruler']
                event=rt.queue(result);rt.queue(result)
                self.assertEqual([event],z['events'])
                self.assertNotIn('sb_court_swazi_result_var',z['vars'])
                self.assertNotIn('sb_court_swazi_'+label,king.get('modifiers',{}))
                self.assertEqual(15,z['vars']['sb_prerogative_var'])
                self.assertTrue(rt.open_outcome(event))
                self.assertEqual(count,len(z['sb_court_swazi_changes']))
                self.assertNotIn('sb_court_swazi_'+label,king.get('modifiers',{}))
                self.assertEqual(15,z['vars']['sb_prerogative_var'])
                self.assertNotIn('sb_court_swazi_result_var',z['vars'])
                self.assertTrue(all(c['vars']['sb_court_endorsement_var']==0 for c in z['sb_court_swazi_changes']))
                rt.answer_outcome(event);rt.answer_outcome(event)
                self.assertIn('sb_court_swazi_'+label,king['modifiers'])
                self.assertEqual(15 if result==1 else -15,z['vars']['sb_prerogative_var'])
                self.assertNotIn('sb_court_swazi_outcome_pending_var',z['vars'])
                self.assertFalse(rt.open_outcome(event));rt.queue(result)
                self.assertEqual([event],z['events'])
                self.assertEqual({},rt.play['vars'])
                if result==1:self.assertEqual(['s:STATE_EAST_TRANSVAAL'],z['claims'])
                else:self.assertNotIn('claims',z)

    def test_prior_blood_river_defeat_alone_increases_swazi_defeat_shock(self):
        for prior in ('defeat','victory','neutral'):
            for initial in (15,-40):
                with self.subTest(prior=prior,initial=initial):
                    rt=SwaziRuntime();z=rt.country
                    # ROOT remains the diplomatic play: the history belongs to ZUL.
                    rt.effect(DYNASTY['sb_zulu_apply_blood_river_'+prior],z)
                    self.assertEqual(prior=='defeat','sb_zulu_blood_river_defeat_var' in z['vars'])
                    self.assertEqual(-10 if prior=='defeat' else 15,z['vars']['sb_prerogative_var'])
                    # Choosing a Swazi campaign clears the temporary AI context.
                    if prior=='defeat':
                        rt.effect(DYNASTY['sb_zulu_mark_swazi_question_after_blood_river_loss'],z)
                    rt.effect(DYNASTY['sb_zulu_clear_swazi_question_ai_context'],z)
                    self.assertNotIn('sb_zulu_swazi_ai_lost_blood_river_var',z['vars'])
                    z['vars']['sb_prerogative_var']=initial
                    event=rt.queue(2)
                    self.assertTrue(rt.open_outcome(event))
                    self.assertEqual(initial,z['vars']['sb_prerogative_var'])
                    rt.answer_outcome(event);rt.answer_outcome(event)
                    self.assertEqual(initial-(50 if prior=='defeat' else 30),z['vars']['sb_prerogative_var'])
                    tooltip='sb_swazi_frontier.098.prerogative'+('_after_blood_river' if prior=='defeat' else '')
                    self.assertEqual([tooltip],[t for t in z['tooltips'] if t.startswith('sb_swazi_frontier.098.prerogative')])
                    self.assertEqual({},rt.play['vars'])
                    self.assertNotIn('sb_zulu_blood_river_defeat_var',rt.ora['vars'])

    def test_swazi_victory_after_blood_river_defeat_has_no_extra_shock(self):
        rt=SwaziRuntime();z=rt.country
        rt.effect(DYNASTY['sb_zulu_apply_blood_river_defeat'],z)
        event=rt.queue(1)
        self.assertTrue(rt.open_outcome(event))
        rt.answer_outcome(event)
        self.assertEqual(-10,z['vars']['sb_prerogative_var'])

    def test_successor_does_not_receive_the_old_rulers_credit_or_blame(self):
        for result in (1,2):
            rt=SwaziRuntime();z=rt.country;king=z['ruler'];event=rt.queue(result)
            z['ruler']=z['members'][1]
            self.assertTrue(rt.open_outcome(event))
            name='sb_court_swazi_'+('victory' if result==1 else 'defeat')
            self.assertNotIn(name,king.get('modifiers',{}))
            rt.answer_outcome(event)
            self.assertIn(name,king['modifiers'])
            self.assertNotIn(name,z['ruler'].get('modifiers',{}))
            self.assertIs(king,rt.scopes['sb_court_outcome_portrait'])

    def test_dead_ruler_has_no_modifier_and_picture_uses_the_successor(self):
        rt=SwaziRuntime();z=rt.country;king=z['ruler'];event=rt.queue(2)
        king['alive']=False;z['ruler']=z['members'][1]
        self.assertTrue(rt.open_outcome(event))
        rt.answer_outcome(event)
        self.assertNotIn('sb_court_swazi_defeat',king.get('modifiers',{}))
        self.assertIs(z['ruler'],rt.scopes['sb_court_outcome_portrait'])

    def test_terminal_handlers_queue_both_backdowns_and_war_results(self):
        source=(ROOT/'common/on_actions/sb_diplomatic_play_on_action_handlers.txt').read_text()
        self.assertEqual(2,source.count('RESULT = 1'))
        self.assertEqual(2,source.count('RESULT = 2'))
        self.assertNotIn('sb_zulu_apply_swazi_campaign_victory = yes',source)
        self.assertNotIn('sb_zulu_apply_swazi_campaign_defeat = yes',source)
        timer_source=find_object(source,'sb_on_spes_bona_wargoal_enforced_by_timer')
        timer=fields(statements(timer_source))['effect']
        self.assertEqual('enforced_by_timer',fields(timer)['save_temporary_scope_as'])
        self.assertEqual({'save_temporary_scope_as','if','scope:actor','sb_bechuanaland_track_crisis_wargoal_enforcement',
                          'sb_sync_swz_east_transvaal_claim_state'},set(fields(timer)))
        self.assertIn(('scope:actor','?=',[('sb_klip_river_handle_wargoal_enforced','=','yes')]),timer)
        self.assertNotIn('sb_zulu_swazi_',timer_source)

if __name__=='__main__':unittest.main()
