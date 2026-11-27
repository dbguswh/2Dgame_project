import unittest
from unittest.mock import patch,Mock
import pico2d
from context_motion import ContextMotion
from session import GameSession
from substation import PowerFacilityStage as SubstationStage
# 공유 설비/핵 판정의 단위 검사. 실제 분리 구역은 test_tower_discovery에서 검증.
from physics import Solid
from halo import Halo
from world import update_world
from tests.test_session import key


class ContextMotionTests(unittest.TestCase):
    def setUp(self):
        p=patch('pico2d.load_image',return_value=Mock());p.start();self.addCleanup(p.stop)
        self.g=GameSession(SubstationStage);self.g.start_game();self.p=self.g.player;self.s=self.g.stage
        self.p.invulnerability=100

    def tap(self,k):key(self.g,k);key(self.g,k,False)

    def test_lift_phases_and_arrival_keep_actual_platform_under_feet(self):
        self.s.breakers[0]=True;self.p.x,self.p.feet_y=1792,96
        self.tap(pico2d.SDLK_e);self.g.update(0)
        self.assertEqual(self.p.context_motion.frame,0)
        x=self.p.x
        for dt,expected in ((.2,2),(.4,4),(.72,5)):
            self.g.update(dt)
            self.assertEqual(self.p.context_motion.frame,expected)
            self.assertEqual(self.p.feet_y,self.s.lift.y);self.assertEqual(self.p.x,x)
            self.assertEqual(self.p.battery,100)
        self.g.update(.18);self.assertEqual(self.p.context_motion.kind,'arrive')
        self.assertEqual(self.p.feet_y,288)
        self.g.update(.3);self.assertIsNone(self.p.context_motion)

    def test_pause_and_focus_loss_freeze_lift_and_context_together(self):
        self.s.breakers[0]=True;self.p.x,self.p.feet_y=1792,96
        self.tap(pico2d.SDLK_e);self.g.update(.1)
        self.tap(pico2d.SDLK_ESCAPE)
        old=(self.p.context_motion.elapsed,self.s.lift.y)
        self.g.update(2);self.assertEqual((self.p.context_motion.elapsed,self.s.lift.y),old)
        self.tap(pico2d.SDLK_ESCAPE);self.g.update(2,focused=False)
        self.assertEqual((self.p.context_motion.elapsed,self.s.lift.y),old)

    def test_console_and_arrival_are_cancellable_without_control_delay(self):
        for kind in ('console','arrive'):
            self.p.begin_context(kind,.45,direction=-1)
            key(self.g,pico2d.SDLK_RIGHT);self.g.update(.05);key(self.g,pico2d.SDLK_RIGHT,False)
            self.assertIsNone(self.p.context_motion);self.assertEqual(self.p.face_dir,1)

    def test_failed_breaker_has_no_success_pose_and_charge_does(self):
        self.p.x,self.p.feet_y=self.s.breaker_positions[0];self.s.interact(self.p)
        self.assertIsNone(self.p.context_motion)
        self.s.breakers[0]=True
        self.p.x,self.p.feet_y=self.s.charger_position;self.p.battery=0;self.s.interact(self.p)
        self.assertEqual(self.p.battery,100);self.assertEqual(self.p.context_motion.kind,'console')

    def test_beginning_ride_cancels_previous_attack_and_does_not_swap_weapon(self):
        self.p.weapon='ring';self.p.attack_elapsed=.1;self.p.attack_requested=True
        self.p.combo_queued=True;self.p.hit_pause.trigger(.1)
        self.s.lift.attach(self.p)
        self.assertFalse(self.p.is_attacking);self.assertFalse(self.p.attack_requested)
        self.assertFalse(self.p.combo_queued);self.assertEqual(self.p.hit_pause.remaining,0)
        self.assertEqual(self.p.weapon,'ring')

    def test_seal_motion_turns_toward_core_and_uses_no_more_battery(self):
        self.s.breakers=[True,True];self.s.defeated_guards.update(self.s.guard_groups['core'])
        self.s.core_cut=True;self.s.core_cut_elapsed=.8;self.p.battery=0
        self.p.x,self.p.feet_y=self.s.seal_position;self.s.interact(self.p)
        self.assertEqual(self.p.face_dir,-1);self.assertTrue(self.s.sealed)
        for dt,frame in ((.15,1),(.35,3),(.4,4),(.85,5)):
            self.g.update(dt);self.assertEqual(self.p.context_motion.frame,frame)
            self.assertEqual(self.p.battery,0);self.assertEqual(self.p.x,3736)

    def test_previous_saved_q_progress_migrates_only_when_completed(self):
        state=list(self.s.capture_state()[:11])
        for count,expected in ((0,False),(1,False),(2,True)):
            state[5]=count;self.s.restore_state(tuple(state))
            self.assertEqual(self.s.core_cut,expected)
            self.assertEqual(self.s.core_cut_elapsed,.8 if expected else 0)

    def test_ring_must_clear_wall_and_cannot_cut_protected_core(self):
        self.p.x,self.p.feet_y=3488,96
        for unlocked,wall in ((False,False),(True,True),(True,False)):
            self.s.core_cut=False
            self.s.breakers=[unlocked,unlocked]
            if unlocked:self.s.defeated_guards.update(self.s.guard_groups['core'])
            extra=Solid(3550,96,3560,300)
            if wall:self.s.base_solids.append(extra)
            self.s.update(0);self.p.halo=Halo(3512,144,1)
            for _ in range(80):update_world(1/120,self.p,[],self.s)
            self.assertEqual(self.s.core_cut,unlocked and not wall)
            if wall:self.s.base_solids.remove(extra)

    def test_core_cut_cannot_be_repeated_and_terminal_waits_for_ring_break(self):
        self.s.breakers=[True,True];self.s.defeated_guards.update(self.s.guard_groups['core'])
        self.assertTrue(self.s.receive_stage_ring('core-seal-ring',self.p))
        self.assertFalse(self.s.receive_stage_ring('core-seal-ring',self.p))
        self.p.x,self.p.feet_y=self.s.seal_position;self.s.interact(self.p)
        self.assertFalse(self.s.sealed);self.s.update(.8);self.s.interact(self.p)
        self.assertTrue(self.s.sealed)

    def test_damage_and_restart_clear_interaction_pose_without_granting_immunity(self):
        self.p.invulnerability=0;self.p.begin_context('console',.45)
        self.assertTrue(self.p.take_damage());self.assertEqual(self.p.health,2)
        self.assertIsNone(self.p.context_motion)
        self.p.begin_context('arrive',.28);self.g.restart_stage()
        self.assertIsNone(self.p.context_motion)

    def test_pause_during_seal_freezes_light_injection_and_preserves_paid_energy(self):
        self.s.breakers=[True,True];self.s.defeated_guards.update(self.s.guard_groups['core'])
        self.s.core_cut=True;self.s.core_cut_elapsed=.8;self.p.battery=0
        self.p.x,self.p.feet_y=self.s.seal_position;self.s.interact(self.p);self.g.update(.9)
        old=(self.s.seal_elapsed,self.p.context_motion.elapsed,self.p.battery)
        self.tap(pico2d.SDLK_ESCAPE);self.g.update(3)
        self.assertEqual(old,(self.s.seal_elapsed,self.p.context_motion.elapsed,self.p.battery))
        self.tap(pico2d.SDLK_ESCAPE);self.g.update(.2)
        self.assertGreater(self.s.seal_elapsed,old[0]);self.assertEqual(self.p.battery,0)
