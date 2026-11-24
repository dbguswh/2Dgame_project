import unittest
from unittest.mock import Mock,patch
import pico2d
from session import GameSession
from hospital import HospitalStage
from physics import Motion
from world import restore_enemies
from tests.test_management import tap


class HospitalTransferTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.g=GameSession(HospitalStage);self.g.start_game();self.s,self.p=self.g.stage,self.g.player

    def at(self,x,y=96):
        self.p.x,self.p.feet_y=x,y;self.p.motion.on_ground=True;self.p.motion.velocity_y=0
        self.p.clear_input()

    def repair_a(self):
        self.s.parts['A']=self.s.returned['A']=True
        self.at(*self.s.fixture_position);self.s.interact(self.p)

    def test_b_first_is_blocked_by_doors_power_and_part_rule(self):
        self.s.circuit='B';self.s.room_cleared['B']=True
        self.at(2816,288);self.assertFalse(self.s.interact(self.p))
        self.assertFalse(self.s.parts['B']);self.assertIsNone(self.s.powered_circuit)
        self.assertIn(self.s.transfer_gate.solid,self.s.solids)
        self.at(*self.s.call_positions[0]);self.s.interact(self.p)
        self.assertFalse(self.s.lift.moving)
        self.at(*self.s.terminal_position);self.s.interact(self.p)
        self.assertEqual(self.s.circuit,'A')

    def test_first_repair_opens_only_b_access_and_seals_a_respawns(self):
        self.repair_a();self.s.update(.54)
        self.assertFalse(self.s.transfer_gate.is_open)
        self.s.update(.02)
        self.assertTrue(self.s.transfer_gate.is_open and self.s.doors['B'].is_open)
        self.assertEqual(self.s.circuit,'B');self.assertFalse(self.s.fixture_powered)
        restore_enemies(self.g.enemies,self.s)
        self.assertTrue(self.g.enemies[7].alive)
        self.assertTrue(all(not e.alive for e in self.g.enemies if e.spawn_position[0]<1344))
        self.assertFalse(self.s.doors['exit'].is_open)

    def test_real_game_update_carries_both_weapons_and_directions_at_all_rates(self):
        for fps in (30,60,120):
            for weapon in ('sword','ring'):
                for direction in (-1,1):
                    with self.subTest(fps=fps,weapon=weapon,direction=direction):
                        self.s.lift.reset_lower();self.repair_a();self.s.update(1)
                        self.at(1792);self.p.weapon=weapon;self.p.face_dir=direction
                        self.p.battery=0;self.g.enemies=[]
                        tap(self.g,pico2d.SDLK_e);self.g.update(0)
                        self.assertTrue(self.s.controls_locked)
                        for _ in range(fps//2):self.g.update(1/fps)
                        self.assertAlmostEqual(self.p.feet_y,self.s.lift.y)
                        self.assertGreater(self.p.feet_y,96)
                        self.assertEqual(self.p.context_motion.kind,'lift')
                        for _ in range(fps+2):self.g.update(1/fps)
                        self.assertEqual((self.p.x,self.p.feet_y,self.p.weapon,self.p.battery),(1792,288,weapon,0))
                        self.assertFalse(self.s.controls_locked)

    def test_call_from_either_floor_and_death_reset_do_not_lock_upper_player(self):
        self.repair_a();self.s.update(1)
        self.at(*self.s.call_positions[1]);self.s.interact(self.p);self.s.update(1.5)
        self.assertEqual(self.s.lift.y,288)
        self.at(1792,288);self.s.interact(self.p);self.s.update(1.5)
        self.assertEqual(self.p.feet_y,96)
        self.at(2816,288);self.p.checkpoint_position=(2816,288)
        self.g.records.remember(self.p,self.s);self.g.records.restore_after_death(self.p,self.s)
        self.assertTrue(self.s.installed['A']);self.assertEqual(self.s.lift.y,96)
        self.at(*self.s.call_positions[1]);self.s.interact(self.p);self.s.update(1.5)
        self.assertEqual(self.s.lift.y,288)
        self.g.restart_stage()
        self.assertFalse(self.s.installed['A']);self.assertFalse(self.s.transfer_gate.is_open)
        self.assertEqual(self.s.lift.y,96)

    def test_connection_gap_can_be_crossed_and_returned_to_ground_with_basic_jump(self):
        self.repair_a();self.s.update(1)
        m=Motion(2100,288)
        for _ in range(90):m.step(1/120,1 if m.x<2192 else 0,self.s.solids,self.s.width)
        self.assertEqual(m.feet_y,240)
        self.assertTrue(m.jump())
        for _ in range(100):m.step(1/120,1 if m.x<2288 else 0,self.s.solids,self.s.width)
        self.assertEqual(m.feet_y,288)
        for _ in range(230):m.step(1/120,-1 if m.x>2070 else 0,self.s.solids,self.s.width)
        self.assertEqual(m.feet_y,96)
        self.assertLess(m.x,2144)

    def test_pause_focus_and_old_snapshot_restore_keep_transfer_coherent(self):
        self.repair_a();self.s.update(1);self.at(1792)
        tap(self.g,pico2d.SDLK_e);self.g.update(.2)
        before=self.s.lift.snapshot()
        self.g.update(2,focused=False);self.assertEqual(self.s.lift.snapshot(),before)
        tap(self.g,pico2d.SDLK_ESCAPE);self.g.update(2)
        self.assertEqual(self.s.lift.snapshot(),before)
        old=self.s.capture_state()[:11]
        fresh=HospitalStage();fresh.restore_state(old);fresh.restore_after_death()
        self.assertTrue(fresh.installed['A'] and fresh.transfer_gate.is_open)
        self.assertEqual(fresh.lift.y,96)
