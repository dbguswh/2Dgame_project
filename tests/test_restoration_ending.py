import unittest
from unittest.mock import patch,Mock
import pico2d
from session import GameSession
from tower import TowerStage as SubstationStage
from restoration_ending import RestorationEnding
from tests.test_session import key


class EndingTimelineTests(unittest.TestCase):
    def test_power_starts_after_blackout_and_reaches_entire_city(self):
        c=RestorationEnding();c.update(.9);self.assertEqual(c.power,0)
        c.update(1.2);self.assertGreater(c.light_at(680),c.light_at(100))
        c.update(3.1)
        for x in (0,155,476,680,836,960):self.assertAlmostEqual(c.light_at(x),1)

    def test_shadows_clear_in_order_and_are_all_gone_before_clear_title(self):
        c=RestorationEnding(2.5)
        self.assertLess(c.shadow_opacity(680),c.shadow_opacity(100))
        c.update(4.1)
        for x in range(0,961,80):self.assertEqual(c.shadow_opacity(x),0)

    def test_clear_title_precedes_menu_and_skip_is_not_an_exit(self):
        c=RestorationEnding();self.assertFalse(c.skip())
        c.update(7);self.assertGreater(c.clear_opacity,0);self.assertFalse(c.ready)
        self.assertTrue(c.skip());self.assertTrue(c.ready);self.assertEqual(c.power,1)

    def test_pause_and_negative_time_never_advance(self):
        c=RestorationEnding(2,True);c.update(10);self.assertEqual(c.elapsed,2)
        self.assertFalse(c.skip());c.paused=False;c.update(-10);self.assertEqual(c.elapsed,2)
        c.update(99);self.assertEqual(c.elapsed,c.DURATION)


class EndingSessionTests(unittest.TestCase):
    def setUp(self):
        p=patch('pico2d.load_image',return_value=Mock());p.start();self.addCleanup(p.stop)
        self.g=GameSession(SubstationStage);self.g.start_game()
        self.g.stage.completed=True;self.g.update(0)

    def tap(self,k):key(self.g,k);key(self.g,k,False)

    def test_no_world_resource_or_play_time_changes_during_ending(self):
        g=self.g;before=(g.stage.capture_state(),g.play_time,g.player.health,g.player.battery,g.enemies[0].x)
        g.update(4)
        self.assertEqual(before,(g.stage.capture_state(),g.play_time,g.player.health,g.player.battery,g.enemies[0].x))
        self.assertEqual(g.ending.elapsed,4)

    def test_escape_pauses_focus_loss_freezes_and_resume_advances(self):
        self.g.update(2);self.tap(pico2d.SDLK_ESCAPE);self.g.update(2)
        self.assertEqual(self.g.ending.elapsed,2)
        self.tap(pico2d.SDLK_ESCAPE);self.g.update(2,focused=False)
        self.assertEqual(self.g.ending.elapsed,2)
        self.g.update(.5);self.assertEqual(self.g.ending.elapsed,2.5)

    def test_e_and_held_skip_do_not_accidentally_restart(self):
        self.tap(pico2d.SDLK_e);self.assertEqual(self.g.state,'ENDING')
        key(self.g,pico2d.SDLK_SPACE);self.g.update(2);key(self.g,pico2d.SDLK_SPACE)
        self.assertFalse(self.g.ending.ready)
        key(self.g,pico2d.SDLK_SPACE,False);self.tap(pico2d.SDLK_SPACE)
        self.assertTrue(self.g.ending.ready);self.assertEqual(self.g.state,'ENDING')
        self.tap(pico2d.SDLK_e);self.assertEqual(self.g.state,'PLAY');self.assertIsNone(self.g.ending)

    def test_natural_end_keeps_city_visible_until_new_menu_action(self):
        self.g.update(9);self.assertTrue(self.g.ending.ready)
        self.assertEqual(self.g.state,'ENDING');self.tap(pico2d.SDLK_DOWN);self.tap(pico2d.SDLK_e)
        self.assertEqual(self.g.state,'TITLE');self.assertIsNone(self.g.ending)

    def test_held_e_remains_held_across_skip_and_cannot_restart(self):
        key(self.g,pico2d.SDLK_e);self.g.update(2);self.tap(pico2d.SDLK_SPACE)
        key(self.g,pico2d.SDLK_e);self.assertEqual(self.g.state,'ENDING')
        key(self.g,pico2d.SDLK_e,False);self.tap(pico2d.SDLK_e)
        self.assertEqual(self.g.state,'PLAY')
