from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import pico2d

from game_settings import GameSettings, OPTION_ROWS
from session import GameSession
from tests.test_management import tap


class GameSettingsTests(unittest.TestCase):
    def test_saved_title_options_survive_relaunch_and_game_start_still_opens_book(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)/'settings.json'
            game = GameSession(settings_path=path,fullscreen_action=lambda enabled: True)
            tap(game,pico2d.SDLK_DOWN)
            tap(game,pico2d.SDLK_e)
            self.assertEqual(game.state,'SETTINGS')
            tap(game,pico2d.SDLK_LEFT)
            game.selection = 2
            tap(game,pico2d.SDLK_e)
            game.selection = 3
            tap(game,pico2d.SDLK_e)
            self.assertEqual(GameSettings.load(path),GameSettings(music=90,fullscreen=True,key_hints=False))
            game.selection = len(OPTION_ROWS)
            tap(game,pico2d.SDLK_e)
            self.assertEqual(game.state,'HELP')
            tap(game,pico2d.SDLK_ESCAPE)
            tap(game,pico2d.SDLK_ESCAPE)
            self.assertEqual((game.state,game.selection),('TITLE',1))
            tap(game,pico2d.SDLK_UP)
            tap(game,pico2d.SDLK_e)
            self.assertEqual(game.state,'FIELD_GUIDE')

    def test_current_stage_help_and_settings_freeze_combat_then_resume(self):
        with patch('pico2d.load_image',return_value=Mock()):
            game = GameSession()
            game.start_game()
        tap(game,pico2d.SDLK_ESCAPE)
        game.selection = 2
        tap(game,pico2d.SDLK_e)
        self.assertEqual((game.state,game.help_page),('HELP',1))
        before = game.play_time
        game.update(3)
        tap(game,pico2d.SDLK_LEFT)
        self.assertEqual(game.help_page,0)
        tap(game,pico2d.SDLK_ESCAPE)
        self.assertEqual((game.state,game.selection),('PAUSED',2))
        tap(game,pico2d.SDLK_UP)
        tap(game,pico2d.SDLK_e)
        game.update(3)
        self.assertEqual(game.play_time,before)
        tap(game,pico2d.SDLK_ESCAPE)
        tap(game,pico2d.SDLK_ESCAPE)
        self.assertEqual(game.state,'PLAY')

    def test_failed_fullscreen_keeps_previous_mode(self):
        game = GameSession(fullscreen_action=lambda enabled: False)
        game.open_settings()
        game.selection = 2
        tap(game,pico2d.SDLK_e)
        self.assertFalse(game.settings.fullscreen)
        self.assertTrue(game.settings_notice)
