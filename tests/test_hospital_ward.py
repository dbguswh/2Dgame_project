import unittest
from unittest.mock import Mock,patch
from hospital import HospitalStage
from session import GameSession
from physics import Motion,RUN_SPEED
from world import restore_enemies


class HospitalWardTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.g=GameSession(HospitalStage);self.g.start_game()
        self.p,self.s=self.g.player,self.g.stage;self.w=self.s.ward

    def at(self,pos):
        self.p.x,self.p.feet_y=pos;self.p.motion.on_ground=True;self.p.motion.velocity_y=0

    def clear_guard(self):
        e=self.g.enemies[10];e.take_damage(amount=e.max_health);self.s.update_combat_seals(self.g.enemies)

    def activate(self):
        self.clear_guard();self.at(self.w.power_position);self.s.interact(self.p)

    def take_fuse(self):
        self.activate();self.s.update(1);self.s.room_cleared['A']=True
        self.at((384,288));self.s.interact(self.p)

    def test_initial_objective_is_lower_ward_and_upper_route_is_physically_locked(self):
        self.assertEqual(self.s.navigation_target(self.p)[:2],self.w.power_position)
        self.assertIn(self.w.gate.solid,self.s.solids);self.assertIn(self.w.hatch_solid,self.s.solids)
        m=Motion(656,240);m.jump()
        for _ in range(90):m.step(1/120,-1,self.s.solids,self.s.width)
        self.assertGreaterEqual(m.x,self.w.gate.solid.right+12-1e-6)

    def test_lower_passage_under_shutter_remains_walkable(self):
        m=Motion(720,96)
        for _ in range(300):m.step(1/120,-1 if m.x>448 else 0,self.s.solids,self.s.width)
        self.assertLess(m.x,460);self.assertEqual(m.feet_y,96)

    def test_stun_and_light_dissolution_do_not_unlock_emergency_power(self):
        e=self.g.enemies[10];e.receive_flash(1);self.s.update_combat_seals(self.g.enemies)
        self.assertFalse(self.w.guard_cleared)
        e.dissolve();self.s.update_combat_seals(self.g.enemies)
        self.at(self.w.power_position);self.s.interact(self.p);self.assertFalse(self.w.activated)
        e.reset();self.clear_guard();self.s.interact(self.p);self.assertTrue(self.w.activated)

    def test_power_rejects_airborne_remote_and_wrong_circuit(self):
        self.clear_guard();self.at((224,120));self.p.motion.on_ground=False
        self.assertFalse(self.s.interact(self.p));self.assertFalse(self.w.activated)
        self.at((400,96));self.s.interact(self.p);self.assertFalse(self.w.activated)
        self.at(self.w.power_position);self.s.circuit='B';self.s.interact(self.p)
        self.assertFalse(self.w.activated)

    def test_zero_battery_power_opens_only_after_full_animation_and_latches(self):
        self.p.battery=0;self.activate();self.s.update(.99)
        self.assertIn(self.w.gate.solid,self.s.solids)
        self.s.update(.01);self.assertNotIn(self.w.gate.solid,self.s.solids)
        self.assertEqual(self.p.battery,0)
        self.s.circuit='B';self.s.update(1);self.assertTrue(self.w.gate.is_open)
        m=Motion(656,240);m.jump()
        for _ in range(80):m.step(1/120,-1 if m.x>560 else 0,self.s.solids,self.s.width)
        self.assertLess(m.x,584);self.assertEqual(m.feet_y,288)

    def test_upper_guard_alone_does_not_allow_fuse_before_emergency_power(self):
        self.s.room_cleared['A']=True;self.at((384,288));self.s.interact(self.p)
        self.assertFalse(self.s.parts['A'])
        self.activate();self.s.update(1);self.at((384,288));self.s.interact(self.p)
        self.assertTrue(self.s.parts['A'])

    def test_hatch_opens_after_recovery_without_dropping_player_at_goal(self):
        self.take_fuse();self.s.update(.79)
        self.assertIn(self.w.hatch_solid,self.s.solids)
        self.p.update(.1,self.s.width,self.s.solids);self.assertEqual(self.p.feet_y,288)
        self.s.update(.01);self.assertNotIn(self.w.hatch_solid,self.s.solids)
        self.assertEqual(self.s.navigation_target(self.p)[:2],self.w.hatch_position)
        m=Motion(440,288)
        for _ in range(150):m.step(1/120,1 if m.x<496 else 0,self.s.solids,self.s.width)
        self.assertEqual(m.feet_y,96)

    def test_open_hatch_can_be_jumped_across(self):
        self.take_fuse();self.s.update(.8);m=Motion(430,288);m.jump()
        for _ in range(90):m.step(1/120,1 if m.x<560 else 0,self.s.solids,self.s.width,speed=RUN_SPEED)
        self.assertGreater(m.x,544);self.assertEqual(m.feet_y,288)

    def test_death_stabilizes_devices_and_restart_restores_initial_locks(self):
        self.activate();self.s.update(.3);self.g.records.remember(self.p,self.s)
        self.g.records.restore_after_death(self.p,self.s)
        self.assertTrue(self.w.gate.is_open);self.assertFalse(self.w.hatch_open)
        self.s.room_cleared['A']=True;self.at((384,288));self.s.interact(self.p);self.s.update(.2)
        self.g.records.remember(self.p,self.s);self.g.records.restore_after_death(self.p,self.s)
        self.assertTrue(self.w.hatch_open);self.assertTrue(self.s.parts['A'])
        self.assertEqual((self.p.x,self.p.feet_y),(384,288))
        self.g.restart_stage();self.assertFalse(self.g.stage.ward.activated or self.g.stage.ward.hatch_open)
        self.assertFalse(self.g.stage.ward.guard_cleared)

    def test_older_progress_with_carried_fuse_keeps_return_route_open(self):
        self.take_fuse();state=self.s.capture_state()[:10]
        fresh=HospitalStage();fresh.restore_state(state);fresh.restore_after_death()
        self.assertTrue(fresh.ward.gate.is_open and fresh.ward.hatch_open)

    def test_first_b_repair_does_not_bypass_a_ward_sequence(self):
        self.s.installed['B']=True;self.s.circuit='A';self.s.update(1)
        self.assertFalse(self.w.activated or self.w.hatch_open)
        self.activate();self.s.update(1)
        self.assertTrue(self.w.gate.is_open);self.assertFalse(self.s.parts['A'])

    def test_power_lamps_do_not_dissolve_upper_marked_guard(self):
        self.activate();self.s.update(1);restore_enemies(self.g.enemies,self.s)
        self.assertTrue(self.g.enemies[0].alive)
        self.assertFalse(self.s.is_temporarily_lit(self.g.enemies[0].get_bb()))
