import unittest
from unittest.mock import Mock, patch

import pico2d

from audio_events import AudioEvents
from enemy import Shade
from game_audio import GameAudio
from guardian_finish import KNEEL_AT
from hospital import HospitalStage
from restoration_ending import CORE_POWER_LINK_AT, RestorationEnding
from session import GameSession
from tests.test_management import key, tap
from tower import TowerStage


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

    def test_tower_music_keeps_boss_track_until_power_is_linked(self):
        self.game.stage_factory = TowerStage
        self.game.start_game()
        with patch('game_audio.canvas.audio_on', False):
            audio = GameAudio()
        self.assertEqual(audio.desired_music(self.game), 'tower')

        self.game.player.x = 3233
        for _ in range(25):
            self.game.update(.05)
        self.assertTrue(self.game.stage.boss_active)
        self.assertEqual(audio.desired_music(self.game), 'boss')

        guardian = self.game.enemies[0]
        self.assertTrue(guardian.take_damage(amount=guardian.max_health))
        self.game.update(.05)
        self.assertTrue(self.game.stage.guard_complete('core'))
        self.assertEqual(self.game.state, 'PLAY')
        self.assertEqual(audio.desired_music(self.game), 'boss')
        self.game.update(KNEEL_AT)
        self.assertEqual(audio.desired_music(self.game), 'boss')
        self.game.update(2)
        self.assertIsNone(self.game.guardian_finish)
        self.assertEqual(audio.desired_music(self.game), 'boss')

        stage = self.game.stage
        stage.sealed = True
        stage.seal_elapsed = CORE_POWER_LINK_AT-.01
        self.assertEqual(audio.desired_music(self.game), 'boss')
        stage.seal_elapsed = CORE_POWER_LINK_AT
        self.assertEqual(audio.desired_music(self.game), 'ending')

        self.game.state = 'ENDING'
        self.assertEqual(audio.desired_music(self.game), 'ending')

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
        self.assertEqual(self.names.count('pickup_shield'), 1)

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

        self.assertEqual(self.names.count('shade_shot_warn'), 1)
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

    def test_residential_relay_bridge_drive_and_lock_follow_repair(self):
        self.game.start_game()
        stage = self.game.stage
        self.game.player.x, self.game.player.feet_y = stage.fixture_position
        stage.fuse_state = 'CARRIED'
        self.audio.sync(self.game)
        self.assertNotIn('residential_relay', self.names)
        tap(self.game, pico2d.SDLK_e)
        self.tick(.025)
        self.assertTrue(stage.fixture_powered)
        self.assertIn('residential_relay', self.names)
        self.assertNotIn('bridge', self.names)
        for _ in range(150):
            self.tick(.025)
        cues = {'residential_relay', 'bridge', 'bridge_lock'}
        self.assertEqual([cue for cue in self.names if cue in cues],
                         ['residential_relay', 'bridge', 'bridge_lock'])

    def test_hospital_auxiliary_and_full_power_have_separate_cues(self):
        self.game.stage_factory = HospitalStage
        self.game.start_game()
        self.game.enemies.clear()
        stage = self.game.stage
        player = self.game.player
        player.x, player.feet_y = stage.fixture_position
        self.audio.sync(self.game)
        for part in ('A','B'):
            stage.parts[part] = stage.returned[part] = True
            stage.install_part(player)
            self.tick(.025)
        self.assertEqual(self.names.count('hospital_aux'), 1)
        self.assertEqual(self.names.count('hospital_mains'), 1)
        self.assertLess(self.names.index('hospital_aux'), self.names.index('hospital_mains'))

    def test_ending_power_waits_for_lights_and_clear_waits_for_title(self):
        self.game.start_game()
        self.audio.sync(self.game)
        self.game.state = 'ENDING'
        self.game.ending = RestorationEnding()
        for _ in range(36):
            self.tick(.025)
        self.assertNotIn('ending_power', self.names)
        for _ in range(245):
            self.tick(.025)
        cues = {'ending_power', 'city_online', 'clear'}
        self.assertEqual([cue for cue in self.names if cue in cues],
                         ['ending_power', 'city_online', 'clear'])

    def test_ring_release_contact_turn_and_catch_use_distinct_cues(self):
        self.game.start_game()
        player = self.game.player
        shade = self.game.enemies[0]
        self.game.enemies[:] = [shade]
        player.x, player.feet_y = 475, 96
        player.face_dir = 1
        shade.motion.x, shade.motion.feet_y = 565, 96
        player.unlock_ring()
        player.weapon = 'ring'
        self.audio.sync(self.game)
        key(self.game, pico2d.SDLK_w)
        for _ in range(8):
            self.tick(.025)
        self.assertNotIn('ring_throw', self.names)
        key(self.game, pico2d.SDLK_w, False)
        for _ in range(60):
            self.tick(.025)

        cues = ('ring_ready', 'ring_throw', 'ring_hit', 'ring_return', 'ring_catch')
        self.assertEqual([cue for cue in self.names if cue in cues], list(cues))
        self.assertNotIn('blade', self.names)
        self.assertNotIn('hit', self.names)
