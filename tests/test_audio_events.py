import unittest
from unittest.mock import Mock, patch

import pico2d

from audio_events import AudioEvents
from enemy import Shade
from hospital import HospitalStage
from session import GameSession
from tests.test_management import key, tap


class AudioEventTests(unittest.TestCase):
    def setUp(self):
        patcher = patch('pico2d.load_image', return_value=Mock())
        patcher.start()
        self.addCleanup(patcher.stop)
        self.game = GameSession()
        self.names = []
        self.audio = AudioEvents(lambda cue, *_: self.names.append(cue))

    def tick(self, dt):
        self.game.update(dt)
        self.audio.sync(self.game)

    def test_held_sword_key_plays_one_swing_and_no_illusory_hit(self):
        self.game.start_game()
        self.game.enemies.clear()
        self.audio.sync(self.game)
        key(self.game, pico2d.SDLK_w)
        for _ in range(65):
            key(self.game, pico2d.SDLK_w)
            self.tick(1/120)
        self.assertEqual(self.names.count('blade'), 1)
        self.assertNotIn('hit', self.names)

    def test_hospital_chest_is_silent_when_locked_and_plays_on_real_open(self):
        self.game.stage_factory = HospitalStage
        self.game.start_game()
        stage, player = self.game.stage, self.game.player
        box = stage.supply_boxes[2]
        player.x, player.feet_y = box.x, box.feet_y
        self.audio.sync(self.game)
        tap(self.game, pico2d.SDLK_e)
        self.tick(0)
        self.assertNotIn('chest', self.names)
        stage.installed['A'] = True
        tap(self.game, pico2d.SDLK_e)
        self.tick(0)
        self.tick(.3)
        self.assertEqual(self.names.count('chest'), 1)
        self.assertEqual(self.names.count('pickup'), 1)

    def test_residential_shade_warning_and_projectile_play_once(self):
        self.game.start_game()
        shade = next(enemy for enemy in self.game.enemies if type(enemy) is Shade)
        self.audio.sync(self.game)

        shade._enter('RANGED_WINDUP')
        self.audio.sync(self.game)
        player = self.game.player
        shade.shot_event = ((shade.x, shade.feet_y + 40), (player.x, player.feet_y + 40))
        shade.launch_pending_shot()
        self.audio.sync(self.game)
        self.audio.sync(self.game)

        self.assertEqual(self.names.count('shade_warn'), 1)
        self.assertEqual(self.names.count('shade_shot'), 1)

    def test_footstrike_and_normal_jump_follow_stone_contacts(self):
        self.game.start_game()
        self.game.enemies.clear()
        self.audio.sync(self.game)
        key(self.game, pico2d.SDLK_RIGHT)
        for _ in range(22):
            self.tick(.025)
        key(self.game, pico2d.SDLK_RIGHT, False)
        tap(self.game, pico2d.SDLK_SPACE)
        for _ in range(38):
            self.tick(.025)

        self.assertGreaterEqual(self.names.count('foot_stone'), 2)
        self.assertEqual(self.names.count('jump_stone'), 1)
        self.assertEqual(self.names.count('land_stone'), 1)
        self.assertNotIn('land_heavy_stone', self.names)

    def test_long_hospital_drop_uses_heavy_tile_contact(self):
        self.game.stage_factory = HospitalStage
        self.game.start_game()
        self.game.enemies.clear()
        motion = self.game.player.motion
        # Clear part of the main floor, below the roof and away from the lift.
        motion.x = 240
        motion.feet_y = 230
        motion.on_ground = False
        self.audio.sync(self.game)
        for _ in range(28):
            self.tick(.025)

        self.assertEqual(self.names.count('land_heavy_tile'), 1)
        self.assertNotIn('land_tile', self.names)
        self.assertNotIn('jump_metal', self.names)

    def test_field_guide_turn_and_departure_do_not_repeat_transition_cue(self):
        self.audio.sync(self.game)
        tap(self.game, pico2d.SDLK_e)
        self.tick(0)
        tap(self.game, pico2d.SDLK_RIGHT)
        self.tick(0)
        tap(self.game, pico2d.SDLK_RETURN)
        self.tick(.03)
        self.tick(1)
        self.tick(1)
        self.assertEqual(self.names, ['page', 'page', 'guide_depart'])

    def test_title_navigation_plays_dedicated_selection_sound(self):
        self.audio.sync(self.game)
        tap(self.game, pico2d.SDLK_DOWN)
        self.tick(0)
        tap(self.game, pico2d.SDLK_UP)
        self.tick(0)
        self.assertEqual(self.names, ['title_move', 'title_move'])
