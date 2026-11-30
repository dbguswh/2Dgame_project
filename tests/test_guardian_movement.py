import unittest
from unittest.mock import Mock, patch

from combat import overlaps
from session import GameSession
from tower import TowerStage


class GuardianMovementTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock())
        loader.start()
        self.addCleanup(loader.stop)
        self.game=GameSession(TowerStage)
        self.game.start_game()
        self.stage,self.player=self.game.stage,self.game.player
        self.boss=self.game.enemies[0]
        self.stage.boss_started=True
        self.stage.boss_intro=1.1
        self.player.x=3614
        self.boss.update(0,self.player,self.stage)

    def run_until(self,state):
        for _ in range(260):
            if self.boss.state==state:return
            self.boss.update(.01,self.player,self.stage)
        self.fail(f'Expected {state}, reached {self.boss.state}')

    def test_rush_locks_direction_and_uses_swept_low_hitbox_once(self):
        b=self.boss
        b._enter('BOSS_CHASE')
        self.run_until('RUSH_WINDUP')
        plan=b.maneuver
        self.player.x=3350
        self.run_until('BOSS_RUSH')
        b.update(.08,self.player,self.stage)
        self.assertGreater(b.x,plan.origin)
        hit=b.consume_attack()
        self.assertGreaterEqual(hit[0],plan.danger_box[0])
        self.assertLessEqual(hit[2],plan.danger_box[2])
        self.assertFalse(overlaps(hit,(hit[0],plan.floor+65,hit[2],plan.floor+150)))
        b.mark_attack_contact()
        b.update(.08,self.player,self.stage)
        self.assertIsNone(b.consume_attack())
        self.run_until('RECOVER')
        self.assertAlmostEqual(b.x,plan.target)
        self.assertFalse(b.guarding)

    def test_leap_uses_fixed_landing_circle_and_never_hits_midair(self):
        b=self.boss
        b.start_maneuver('leap',self.player)
        plan=b.maneuver
        self.player.x=3400
        self.run_until('BOSS_LEAP')
        b.update(plan.travel/2,self.player,self.stage)
        self.assertGreater(b.feet_y,plan.floor+80)
        self.assertIsNone(b.consume_attack())
        self.run_until('LEAP_IMPACT')
        self.assertEqual((b.x,b.feet_y),(plan.target,plan.floor))
        self.assertEqual(b.consume_attack(),plan.danger_box)
        self.assertFalse(overlaps(plan.danger_box,self.player.get_bb()))
        self.run_until('RECOVER')
        self.assertIsNone(b.maneuver)
        self.assertFalse(b.guarding)

    def test_backflow_interrupts_airborne_approach_and_uses_floor(self):
        b=self.boss
        b.start_maneuver('leap',self.player)
        self.run_until('BOSS_LEAP')
        b.update(.15,self.player,self.stage)
        self.assertGreater(b.feet_y,96)
        b.take_damage(amount=b.max_health//2)
        b.update(.05,self.player,self.stage)
        self.assertEqual(b.state,'BACKFLOW')
        self.assertEqual(b.backflow.floor,96)
        self.assertEqual(b.feet_y,96)
        self.assertIsNone(b.maneuver)

    def test_armor_break_cancels_leap_before_impact(self):
        b=self.boss
        b.start_maneuver('leap',self.player)
        self.run_until('BOSS_LEAP')
        b.update(.20,self.player,self.stage)
        b.receive_weapon(1,(b.x,b.feet_y+20),'breaker')
        self.assertEqual(b.state,'STUNNED')
        self.assertTrue(b.motion.on_ground)
        self.assertEqual(b.feet_y,96)
        self.assertIsNone(b.maneuver)
        self.assertIsNone(b.consume_attack())
