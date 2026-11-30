import unittest
from unittest.mock import Mock, patch

import pico2d

from physics import camera_offset
from power_backflow import WARNING_TIME, BEAT_TIME, EXPOSURE_TIME
from session import GameSession
from tests.test_management import key, tap
from tower import TowerStage


class PowerBackflowTests(unittest.TestCase):
    def setUp(self):
        loader = patch('pico2d.load_image',return_value=Mock())
        loader.start()
        self.addCleanup(loader.stop)
        self.game = GameSession(TowerStage)
        self.game.start_game()
        self.st, self.p, self.b = self.game.stage,self.game.player,self.game.enemies[0]
        self.p.x = 3240
        self.advance(1.2)
        self.assertEqual(self.b.max_health,560)
        self.assertTrue(self.b.take_damage(amount=self.b.max_health//2))
        self.advance(.05)
        self.pattern = self.st.backflow
        self.assertIsNotNone(self.pattern)

    def advance(self, seconds):
        for _ in range(round(seconds/.025)):
            self.game.update(.025)

    def run_to(self, x):
        direction = pico2d.SDLK_RIGHT if x>self.p.x else pico2d.SDLK_LEFT
        key(self.game,pico2d.SDLK_LSHIFT)
        key(self.game,direction)
        for _ in range(round(WARNING_TIME/.025)-3):
            if abs(x-self.p.x)<8:
                break
            self.advance(.025)
        key(self.game,direction,False)
        key(self.game,pico2d.SDLK_LSHIFT,False)
        self.assertLess(abs(x-self.p.x),12)

    def test_two_safe_lanes_with_real_running_then_shell_opens_once(self):
        self.assertFalse(self.b.receive_flash(1))
        for step in (0,1):
            self.assertEqual(self.pattern.step,step)
            safe = self.pattern.safe_lane
            left,right = self.pattern.edges[safe:safe+2]
            target = min(right-34,max(left+34,self.p.x))
            self.run_to(target)
            while self.st.backflow is not None and self.pattern.step==step:
                self.advance(.025)
            self.assertEqual(self.p.health,3)
        self.assertAlmostEqual(self.b.environment_open_remaining,EXPOSURE_TIME)
        self.assertFalse(self.b.guarding)
        self.advance(EXPOSURE_TIME+.15)
        self.assertIsNone(self.st.backflow)

    def test_pause_freezes_warning_and_strike_hits_at_most_once(self):
        tap(self.game,pico2d.SDLK_ESCAPE)
        elapsed = self.pattern.elapsed
        self.advance(3)
        self.assertEqual(self.pattern.elapsed,elapsed)
        tap(self.game,pico2d.SDLK_ESCAPE)
        self.advance(WARNING_TIME+.10)
        self.assertEqual(self.p.health,2)
        self.advance(.22)
        self.assertEqual(self.p.health,2)
        self.assertLess(self.pattern.elapsed,BEAT_TIME)

    def test_camera_and_floor_extend_to_east(self):
        self.assertGreater(self.st.width,3840)
        x = self.st.width-20
        self.assertGreater(self.st.camera_position(self.p,camera_offset(x,self.st.width,960)),2880)
        self.assertTrue(any(s.left<x<s.right and s.top==96 for s in self.st.base_solids))
