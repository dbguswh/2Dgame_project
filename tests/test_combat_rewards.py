import unittest
from unittest.mock import Mock, patch

from combat_rewards import claim_kill_rewards
from enemy import Shade
from wraith import Wraith
from brute import Brute
from core_guardian import CoreGuardian
from session import GameSession
from world import update_world


class CombatRewardTests(unittest.TestCase):
    def setUp(self):
        loader = patch('pico2d.load_image', return_value=Mock())
        loader.start(); self.addCleanup(loader.stop)
        self.g = GameSession(); self.g.start_game()
        self.p, self.s = self.g.player, self.g.stage

    def test_each_kind_pays_once_but_dissolve_does_not_pay(self):
        for i, (kind, amount) in enumerate(((Shade, 10), (Wraith, 15), (Brute, 20), (CoreGuardian, 80))):
            enemy = kind(600, 96, identity=i)
            if kind is CoreGuardian: enemy.awake = True
            enemy.take_damage(amount=999)
            self.assertEqual(claim_kill_rewards(self.p, self.s, [enemy]), amount)
            self.assertEqual(claim_kill_rewards(self.p, self.s, [enemy]), 0)
            enemy.reset()
            if kind is CoreGuardian: enemy.awake = True
            enemy.take_damage(amount=999)
            self.assertEqual(claim_kill_rewards(self.p, self.s, [enemy]), 0)
        self.assertEqual(self.p.money, 125)
        enemy = Shade(600, 96, identity=99); enemy.dissolve()
        self.assertEqual(claim_kill_rewards(self.p, self.s, [enemy]), 0)

    def test_actual_world_weapon_kill_pays_and_records_before_player_death(self):
        enemy = self.g.enemies[0]; self.g.enemies = [enemy]
        self.p.x, self.p.feet_y = enemy.x-55, enemy.feet_y
        self.p.attack_elapsed = .1; enemy.health = 35
        self.g.update(.02)
        self.assertEqual(self.p.money, 10)
        self.assertEqual(self.g.records.latest.money, 10)
        self.assertIn((self.s.stage_id, enemy.identity), self.p.rewarded_enemies)
        self.p.health = 1; self.p.take_damage()
        self.g.records.restore_after_death(self.p, self.s)
        enemy.reset(); enemy.take_damage(amount=999)
        self.assertEqual(claim_kill_rewards(self.p, self.s, [enemy]), 0)
        self.assertEqual(self.p.money, 10)

    def test_restart_restores_money_and_claims_together(self):
        enemy = self.g.enemies[0]; enemy.take_damage(amount=999)
        claim_kill_rewards(self.p, self.s, [enemy]); self.g.records.remember(self.p, self.s)
        self.g.restart_stage()
        self.assertEqual((self.p.money, self.p.rewarded_enemies), (0, set()))
        enemy.take_damage(amount=999)
        self.assertEqual(claim_kill_rewards(self.p, self.s, [enemy]), 10)

    def test_stage_scoped_ids_pay_separately_and_carry_into_next_restart(self):
        enemy = Shade(600, 96, identity=0); enemy.take_damage(amount=999)
        claim_kill_rewards(self.p, self.s, [enemy])
        self.s.completed = True; self.g.update(0); self.g.open_city_map(); self.g.open_management()
        self.g.weapon_tip_open = False; self.assertTrue(self.g.depart()); self.g.update(2)
        self.assertEqual(self.p.money, 10)
        enemy = Shade(600, 96, identity=0); enemy.take_damage(amount=999)
        self.assertEqual(claim_kill_rewards(self.p, self.g.stage, [enemy]), 10)
        self.g.restart_stage()
        self.assertEqual(self.p.money, 10)
        self.assertEqual(self.p.rewarded_enemies, {('residential', 0)})

    def test_flash_bomb_and_device_damage_kills_are_rewardable(self):
        for i, attack in enumerate(('receive_flash', 'receive_bomb', 'take_damage')):
            enemy = Shade(600, 96, identity=i); enemy.health = 1
            if attack == 'take_damage': enemy.take_damage(amount=70)
            else: getattr(enemy, attack)(1)
            self.assertEqual(claim_kill_rewards(self.p, self.s, [enemy]), 10)
