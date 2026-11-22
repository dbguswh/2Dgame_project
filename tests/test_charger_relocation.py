import unittest
from unittest.mock import Mock,patch
from session import GameSession
from substation import SubstationStage
from physics import Motion


class ChargerRelocationTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.g=GameSession(SubstationStage);self.g.start_game();self.s=self.g.stage;self.p=self.g.player
        self.p.x,self.p.feet_y=self.s.charger_position;self.p.motion.on_ground=True

    def test_sprinting_past_lower_enemies_cannot_unlock_charge(self):
        self.p.battery=7;self.p.health=1
        self.s.interact(self.p)
        self.assertEqual((self.p.battery,self.p.health),(7,1))
        self.assertIsNone(self.p.context_motion)
        self.assertIn('1번 차단기',self.s.interaction_prompt(self.p)[2])

    def test_unlocked_station_refills_capacity_without_health_or_item_reward(self):
        self.s.breakers[0]=True;self.p.max_battery=140;self.p.health=1
        inventory=self.p.inventory.counts[:];fragments=self.p.fragments
        for battery in (0,17,140):
            self.p.battery=battery;self.s.interact(self.p)
            self.assertEqual(self.p.battery,140);self.assertEqual(self.p.health,1)
            self.assertEqual(self.p.inventory.counts,inventory);self.assertEqual(self.p.fragments,fragments)

    def test_station_does_not_conflict_with_lift_or_upstairs_call_panel(self):
        self.s.breakers[0]=True
        self.assertEqual(self.s._target(self.p)[0],'charger')
        self.p.x,self.p.feet_y=self.s.call_positions[1]
        self.assertEqual(self.s._target(self.p)[0],'call')
        self.p.x,self.p.feet_y=self.s.lift.x,self.s.lift.lower_y
        self.assertEqual(self.s._target(self.p)[0],'ride')
        self.p.x,self.p.feet_y=240,96
        self.assertIsNone(self.s._target(self.p))

    def test_location_is_after_lower_encounters_and_outside_enemy_patrols(self):
        x,y=self.s.charger_position
        self.assertGreater(x,self.s.breaker_positions[0][0]+150)
        self.assertFalse(self.s.lift.on_platform(self.p))
        self.assertTrue(self.s.is_temporarily_lit(self.p.get_bb()))
        self.assertTrue(all(e.feet_y!=y or not e.bounds[0]<=x<=e.bounds[1]
                            for e in self.s.enemy_placements))
        self.assertTrue(any(f.left+44<=x<=f.right-44 and f.top==y for f in self.s.base_solids))

    def test_dropping_from_upper_gallery_can_reach_station_without_lift(self):
        self.s.breakers=[True,True]
        motion=Motion(2064,288)
        for _ in range(500):
            # 1856은 상층 서쪽 끝. 밖으로 내려온 뒤 충전소까지 아래층으로 이동한다.
            direction=-1 if motion.feet_y>96 and motion.x>1824 else 1 if motion.x<1920 else 0
            motion.step(1/120,direction,self.s.solids,self.s.width)
            if motion.feet_y==96 and abs(motion.x-1920)<2:break
        self.assertEqual(motion.feet_y,96);self.assertAlmostEqual(motion.x,1920,delta=2)

    def test_death_keeps_unlock_but_does_not_recharge_and_restart_relocks(self):
        self.s.breakers[0]=True;self.p.battery=9
        self.g.records.remember(self.p,self.s);self.g.records.restore_after_death(self.p,self.s)
        self.assertTrue(self.s.breakers[0]);self.assertEqual(self.p.battery,9)
        self.g.restart_stage();self.assertFalse(self.s.breakers[0])
