"""Blackout 실행과 단일 게임 루프."""

from time import perf_counter
import argparse

import pico2d

from screens import draw_session
from session import GameSession
from window import has_input_focus, open_game_window, set_fullscreen
from world import update_world
from effects import clear_resources
from game_audio import GameAudio
from game_settings import GameSettings, SETTINGS_PATH
from ui_text import UIFont
from title_view import title_font_path
from residential import ResidentialStage


def main(argv=None):
    parser=argparse.ArgumentParser(description='Blackout 실행')
    parser.add_argument('--stage',choices=('residential','hospital','substation','tower'),default='residential',
                        help='확인할 스테이지 선택 (기본: residential)')
    options=parser.parse_args(argv)
    open_game_window()
    settings = GameSettings.load(SETTINGS_PATH)
    if settings.fullscreen:
        settings.fullscreen = set_fullscreen(True)
    game = GameSession(GameSession.NEXT_STAGES.get(options.stage,ResidentialStage),
                       show_field_guide=options.stage=='residential', settings=settings,
                       settings_path=SETTINGS_PATH, fullscreen_action=set_fullscreen)
    font = menu_font = title_font = None
    audio = None
    try:
        audio = GameAudio(settings=settings)
        font = UIFont(18)
        menu_font = UIFont(26)
        title_font = UIFont(82, title_font_path())
        previous_time = perf_counter()
        while game.running:
            now = perf_counter()
            delta_time = min(now - previous_time, 0.05)
            previous_time = now
            for event in pico2d.get_events():
                game.handle_event(event)
            if not game.running:
                break
            focused = has_input_focus()
            game.update(delta_time, focused=focused)
            audio.sync(game, delta_time, focused=focused)
            draw_session(game, font, menu_font, title_font)
            pico2d.update_canvas()
            pico2d.delay(0.001)
    finally:
        if audio is not None:
            audio.close()
        game.close_world()
        for loaded_font in (font, menu_font, title_font):
            if loaded_font is not None:
                loaded_font.close()
        font = menu_font = title_font = None
        clear_resources()
        pico2d.close_canvas()


if __name__ == '__main__':
    main()
