import unittest
from unittest.mock import Mock, patch

from brute import Brute
from enemy import Shade
from inventory import ATTACK_BOOST
from player import Player
from stage import Stage
from world import update_world


class AttackBoostTests(unittest.TestCase):
    def setUp(self):
        loader = patch('pico2d.load_image', return_value=Mock())
        loader.start(); self.addCleanup(loader.stop)
        self.p = Player(400, 96)
        self.s = Stage()

    def test_world_uses_boost_for_actual_sword_hit_then_expiry(self):
        for remaining, expected in ((8, 47), (.005, 65)):
            enemy = Shade(*self.s.enemy_spawn)
            self.p.item_effects.attack_remaining = remaining
            self.p.attack_hits.clear(); self.p.attack_elapsed = .1
            self.p.hit_pause.reset()
            update_world(.02, self.p, [enemy], self.s)
            self.assertEqual(enemy.health, expected)

    def test_heavy_and_ring_scale_but_flash_and_bomb_do_not(self):
        for kind, expected in (('sword', 47), ('ring', 47), ('breaker', 0)):
            enemy = Shade(500, 96)
            enemy.receive_weapon(1, (500, 140), kind, damage_multiplier=1.5)
            self.assertEqual(enemy.health, expected)
        for attack, expected in (('receive_flash', 65), ('receive_bomb', 30)):
            enemy = Shade(500, 96)
            self.p.item_effects.activate(ATTACK_BOOST)
            getattr(enemy, attack)(1, (500, 140))
            self.assertEqual(enemy.health, expected)

    def test_boost_does_not_bypass_front_armor_but_heavy_still_breaks_it(self):
        enemy = Brute(500, 96); enemy.face_dir = -1
        self.assertFalse(enemy.receive_weapon(1, (500, 140), damage_multiplier=1.5))
        self.assertEqual(enemy.health, 140)
        self.assertTrue(enemy.receive_weapon(1, (500, 140), 'breaker', damage_multiplier=1.5))
        self.assertEqual(enemy.health, 35)
        self.assertGreater(enemy.armor_open_remaining, 0)

    def test_two_normal_sword_hits_kill_only_during_boost(self):
        for multiplier, expected in ((1, 30), (1.5, 0)):
            enemy = Shade(500, 96)
            for _ in range(2):
                enemy.receive_weapon(1, (500, 140), damage_multiplier=multiplier)
            self.assertEqual(enemy.health, expected)
