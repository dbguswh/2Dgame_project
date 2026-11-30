import unittest
from unittest.mock import Mock, patch

import pico2d

from combat_balance import FLASH_DAMAGE
from guardian_finish import DURATION
from session import GameSession
from tests.test_management import key, tap
from tower import TowerStage


class GuardianFinishTests(unittest.TestCase):
    def setUp(self):
        loader = patch('pico2d.load_image',return_value=Mock())
        loader.start()
        self.addCleanup(loader.stop)
        self.game = GameSession(TowerStage)
        self.game.start_game()
        self.stage, self.player = self.game.stage,self.game.player
        self.boss = self.game.enemies[0]
        self.player.x = self.boss.x-55
        self.advance(1.17)
        self.boss.recover(2)
        self.boss.phase_shown = True

    def advance(self, seconds):
        for _ in range(round(seconds/.01)):
            self.game.update(.01)

    def land_flash(self, health):
        self.boss.health = health
        tap(self.game,pico2d.SDLK_q)
        self.advance(.22)

    def test_lethal_hit_plays_once_and_releases_the_core_after_the_cut(self):
        self.land_flash(FLASH_DAMAGE)
        finish = self.game.guardian_finish
        self.assertIsNotNone(finish)
        self.assertTrue(self.stage.guard_complete('core'))
        self.assertEqual(self.stage.core_state,'PROTECTED')
        self.assertNotIn('core-seal-ring',dict(self.stage.ring_targets(self.player)))
        self.advance(.55)
        self.assertGreater(finish.focus,.9)
        self.advance(DURATION)
        self.assertIsNone(self.game.guardian_finish)
        self.assertFalse(self.stage.controls_locked)
        self.assertEqual(self.boss.state,'DEAD')
        self.assertEqual(self.stage.core_state,'EXPOSED')
        self.assertIn('core-seal-ring',dict(self.stage.ring_targets(self.player)))
        self.advance(.5)
        self.assertIsNone(self.game.guardian_finish)

    def test_nonlethal_hit_does_not_play_the_cut(self):
        self.land_flash(FLASH_DAMAGE+20)
        self.assertEqual(self.boss.health,20)
        self.assertIsNone(self.game.guardian_finish)

    def test_pause_and_restart_clear_the_cut_without_replaying_it(self):
        self.land_flash(FLASH_DAMAGE)
        finish = self.game.guardian_finish
        x = self.player.x
        key(self.game,pico2d.SDLK_RIGHT)
        self.advance(.25)
        self.assertEqual(self.player.x,x)
        tap(self.game,pico2d.SDLK_ESCAPE)
        elapsed = finish.elapsed
        self.advance(.7)
        self.assertEqual(finish.elapsed,elapsed)
        self.game.restart_stage()
        self.assertIsNone(self.game.guardian_finish)
        self.assertFalse(self.stage.guardian_finishing)
        self.assertTrue(self.boss.alive)
