import unittest
from unittest.mock import Mock, patch

from hospital import HospitalStage
from player import Player
from physics import Motion, MOVE_SPEED, RUN_SPEED
from progress import ProgressRecords
from enemy import Shade
from world import update_world, restore_enemies
from inventory import SHIELD
from visibility import build_field
from projectiles import ShadowBolt


class HospitalTests(unittest.TestCase):
    def setUp(self):
        loader = patch('pico2d.load_image', return_value=Mock())
        loader.start()
        self.addCleanup(loader.stop)
        self.s = HospitalStage()
        self.p = Player(*self.s.start)

    def at(self, x, y=96):
        self.p.x, self.p.feet_y = x, y
        self.p.motion.on_ground = True

    def interact(self, position):
        self.at(*position)
        return self.s.interact(self.p)

    def take(self,key):
        # 이 파일은 분리 이후 설비/지형 검사. 실제 교전 잠금은 test_hospital_flow에서 검증한다.
        self.s.room_cleared[key]=True;self.s.circuit=key
        if key=='A':self.s.ward.activated=True;self.s.ward.guard_cleared=True
        x,y=self.s.part_positions[key];self.interact((x,y-16))

    def test_initial_circuit_lights_corridor_but_not_part_rooms(self):
        self.assertEqual(len(self.s.enemy_placements), 11)
        self.assertTrue(self.s.doors['A'].is_open)
        self.assertFalse(self.s.doors['B'].is_open)
        for x, lit in ((192, False), (1200, True), (1472, True), (1900, False), (2752, False)):
            self.at(x)
            self.assertEqual(self.s.is_temporarily_lit(self.p.get_bb()), lit)

    def test_part_return_stays_open_and_installation_selects_remaining_branch(self):
        self.take('A');self.s.update(.55)
        self.assertTrue(self.s.doors['A'].is_open)
        self.assertFalse(self.s.is_temporarily_lit((1200,96,1240,180)))
        self.interact(self.s.terminal_position)
        self.assertEqual(self.s.circuit,'A')
        self.at(*self.s.start);self.s.collect_pickups(self.p)
        self.interact(self.s.fixture_position)
        self.assertTrue(self.s.installed['A'])
        self.assertEqual(self.s.circuit,'B')
        self.s.update(.55)
        self.assertTrue(self.s.doors['A'].is_open and self.s.doors['B'].is_open)
        self.assertNotIn(self.s.doors['B'].solid,self.s.solids)

    def test_final_exit_is_back_wall_door_and_never_blocks_b_corridor(self):
        self.assertNotIn(self.s.doors['exit'].solid, self.s.solids)
        self.assertFalse(self.s.doors['exit'].is_open)
        m = Motion(1500, 96)
        self.walk(m, 1780)
        self.assertFalse(self.s.completed)

    def test_global_restoration_fades_dark_rooms_and_hub_absorbs_shadow_bolts(self):
        self.at(1472)
        self.s.fixture_powered = True
        start = build_field(self.s, self.p, 0).sample(192, 200)
        self.s.update(.6)
        halfway = build_field(self.s, self.p, 0).sample(192, 200)
        self.s.update(.6)
        self.assertGreater(start, halfway)
        self.assertEqual(build_field(self.s, self.p, 0).sample(192, 200), 0)
        self.s.fixture_powered = False
        self.at(1360)
        bolt = ShadowBolt.aimed((1310, 140), (1360, 140))
        bolt.update(.3, self.s.solids, self.p, fixed_light=self.s.is_temporarily_lit)
        self.assertTrue(bolt.absorbed)
        self.assertFalse(bolt.consume_hit())

    def test_a_then_b_requires_both_and_grants_reward_once(self):
        for order in (('A', 'B'),):
            self.s = HospitalStage()
            self.p.fragments = 0
            for i, key in enumerate(order):
                self.take(key)
                self.at(*self.s.start);self.s.collect_pickups(self.p)
                self.assertEqual(self.s.part_count, i+1)
                self.interact(self.s.fixture_position)
                self.assertEqual(self.s.fixture_powered, i == 1)
            self.s.apply_rewards(self.p)
            self.assertEqual(self.p.fragments, 2)
            self.assertFalse(self.s.completed)
            self.interact(self.s.exit_position)
            self.assertFalse(self.s.completed)
            self.s.update(.55)
            self.interact(self.s.exit_position)
            self.assertTrue(self.s.completed)

    def test_fuse_cannot_be_collected_from_ground_and_cache_is_optional(self):
        self.at(192)
        self.s.collect_pickups(self.p)
        self.assertFalse(self.s.parts['A'])
        self.at(160)
        self.assertFalse(self.s.interact(self.p))
        self.at(160, 288)
        self.s.interact(self.p)
        self.s.interact(self.p)
        self.assertEqual(self.p.fragments, 1)
        self.assertEqual(self.s.part_count, 0)

    def test_hub_shield_requires_first_part_and_battery_does_not_waste_at_full(self):
        shield = next(b for b in self.s.supply_boxes if b.item == SHIELD)
        self.at(shield.x, shield.feet_y)
        self.assertEqual(self.s.interaction_prompt(self.p)[2], 'A 구역 복구 후 개방')
        self.interact((shield.x, shield.feet_y))
        self.assertFalse(shield.opened)
        self.s.installed['A'] = True
        self.assertEqual(self.s.interaction_prompt(self.p)[2], 'E: 보호막 팩 보급함')
        self.s.interact(self.p)
        self.assertTrue(shield.opened)
        self.at(self.s.battery_pack_position[0])
        self.s.collect_pickups(self.p)
        self.assertFalse(self.s.battery_pack_collected)
        self.p.battery = 20
        self.s.collect_pickups(self.p)
        self.assertEqual(self.p.battery, 70)
        self.s.collect_pickups(self.p)
        self.assertEqual(self.p.battery, 70)

    def test_latest_restore_keeps_branch_repair_cache_and_spent_battery(self):
        records=ProgressRecords(self.p,self.s)
        self.take('A');self.interact((160,288))
        self.at(*self.s.start);self.s.collect_pickups(self.p)
        self.interact(self.s.fixture_position);self.p.battery=0
        records.remember(self.p,self.s);records.restore_after_death(self.p,self.s)
        self.assertEqual(self.s.circuit,'B')
        self.assertTrue(self.s.parts['A'] and self.s.installed['A'])
        self.assertTrue(self.s.fragment_cache.opened)
        self.assertEqual((self.p.x,self.p.feet_y),self.s.start)
        self.assertEqual((self.p.health,self.p.battery,self.p.fragments),(3,0,1))
        records.restore_entry(self.p,self.s)
        self.assertEqual(self.s.circuit,'A')
        self.assertFalse(any(self.s.installed.values()) or self.s.fragment_cache.opened)
        self.assertEqual((self.p.battery,self.p.fragments),(100,0))

    def test_powered_corridor_pauses_respawn_then_darkness_resumes_delay(self):
        enemies = [Shade(e.x, e.feet_y, identity=e.identity, combat_bounds=e.bounds, can_shoot=e.ranged)
                   for e in self.s.enemy_placements]
        restore_enemies(enemies, self.s)
        point = self.s.respawns.points[2]
        for _ in range(120):
            update_world(1/60, self.p, enemies, self.s)
        self.assertFalse(enemies[2].alive)
        self.assertEqual(point.remaining, 9)
        self.s.parts['A']=True
        for _ in range(541):
            update_world(1/60, self.p, enemies, self.s)
        self.assertEqual(point.state, 'WARNING')
        self.assertFalse(enemies[2].alive)
        for _ in range(61):
            update_world(1/60, self.p, enemies, self.s)
        self.assertTrue(enemies[2].alive)
        self.assertTrue(enemies[4].alive)
        self.s.fixture_powered = True
        update_world(0, self.p, enemies, self.s)
        self.assertTrue(all(p.state == 'SEALED' for p in self.s.respawns.points))
        self.assertFalse(any(e.alive for e in enemies))

    def walk(self, motion, x, speed=MOVE_SPEED):
        direction = 1 if x > motion.x else -1
        for _ in range(1200):
            motion.step(min(1/120, abs(x-motion.x)/speed), direction, self.s.solids, self.s.width, speed=speed)
            if abs(x-motion.x) < 1e-5:
                return
        self.fail(f'보행 실패 {motion.x, motion.feet_y} -> {x}')

    def hop(self, motion, x, y):
        self.assertTrue(motion.jump())
        self.walk(motion, x)
        for _ in range(180):
            motion.step(1/120, 0, self.s.solids, self.s.width)
            if motion.on_ground:
                break
        self.assertAlmostEqual(motion.feet_y, y, places=3)

    def test_basic_jump_reaches_archive_cache_and_returns_from_below_gallery(self):
        self.s.ward.activated=True;self.s.update(1)
        m = Motion(912,96)
        for x,y,takeoff in ((816,144,912),(704,192,772),(656,240,704),(576,288,624)):
            self.walk(m,takeoff);self.hop(m,x,y)
        self.walk(m,384)
        self.at(m.x,m.feet_y);self.take('A')
        self.walk(m,160);self.interact((m.x,m.feet_y))
        self.assertEqual(self.p.fragments,1)
        # 상층 끝에서 추락한 뒤에도 첫 운반대 오른쪽으로 돌아 재상승할 수 있다.
        m=Motion(480,96)
        self.walk(m,720);self.hop(m,784,144)
        self.walk(m,912)
        for _ in range(120):m.step(1/120,0,self.s.solids,self.s.width)
        self.assertEqual(m.feet_y,96)

    def test_b_upper_module_requires_lift_and_ground_drop_can_return_to_call(self):
        m=Motion(1800,96);m.jump()
        for _ in range(100):m.step(1/120,1,self.s.solids,self.s.width,speed=RUN_SPEED*1.3)
        self.assertLessEqual(m.x,self.s.doors['B'].solid.left-12)
        self.s.installed['A']=True;self.s.circuit='B';self.s.update(.55)
        m=Motion(2112,96)
        self.hop(m,2192,144)
        self.assertTrue(m.jump())
        height = m.feet_y
        for _ in range(180):
            m.step(1/120,1 if m.x<2480 else 0,self.s.solids,self.s.width,speed=RUN_SPEED*1.3)
            height = max(height,m.feet_y)
        self.assertLess(height,self.s.transfer_pieces[1].top)
        self.at(m.x,m.feet_y)
        self.assertEqual(self.s.navigation_target(self.p)[:2], (1792,96))

        self.interact((1792,96));self.s.update(1.5)
        self.assertEqual(self.p.feet_y,288)
        m=self.p.motion
        self.walk(m,2192)
        for _ in range(40):m.step(1/120,0,self.s.solids,self.s.width)
        self.assertEqual(m.feet_y,240)
        self.hop(m,2288,288)
        self.walk(m,2608);self.hop(m,2672,336)
        self.walk(m,2816);self.at(m.x,m.feet_y);self.take('B')
        self.assertTrue(self.s.parts['B'])
        # 상층 아래로 내려가면 낮은 엄폐물을 건너 다시 승강대로 돌아올 수 있다.
        m=Motion(2800,96);self.walk(m,2272);self.hop(m,2208,144)
        self.walk(m,1792)
        self.assertEqual(m.feet_y,96)


if __name__ == '__main__':
    unittest.main()
