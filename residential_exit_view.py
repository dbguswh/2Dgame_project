"""운하 다리 끝의 병원 연결문과 통과 연출."""

import pico2d

from controls_view import fonts, keycap
from effects import blended, glow, segment
from hospital_access_view import GREEN, draw_passage
from window import SCREEN_HEIGHT, SCREEN_WIDTH


def draw_gate(game, camera_x):
    stage = game.stage
    wx, y = stage.exit_position
    x = wx - camera_x
    if not -70 < x < SCREEN_WIDTH + 70:
        return

    opening = (min(1, game.transition_elapsed / game.RESIDENTIAL_DOOR_TIME)
               if game.state == 'RESIDENTIAL_EXIT' else float(stage.completed))
    draw_passage(x, y, opening, 151)
    color = GREEN if stage.bridge_ready else (111, 86, 74)
    segment((x - 28, y + 1), (x + 28, y + 1), color, 3)
    for dx in (-61, -46, -31):
        segment((x + dx - 4, y + 2), (x + dx + 3, y + 2), color, 2)
    if stage.bridge_ready:
        with blended():
            glow(x, y + 9, 51, (241, 204, 135), alpha=35 + 46 * opening, squash=.26)
            glow(x, y + 97, 28, GREEN, alpha=34)


def draw_gate_sign(game, camera_x):
    stage, player = game.stage, game.player
    wx, y = stage.exit_position
    x = wx - camera_x
    if not 0 <= x < SCREEN_WIDTH:
        return

    left = max(12, min(x - 71, SCREEN_WIDTH - 155))
    color = GREEN if stage.bridge_ready else (184, 164, 142)
    pico2d.draw_rectangle(left, y + 147, left + 142, y + 175, 18, 32, 36, filled=True)
    pico2d.draw_rectangle(left, y + 147, left + 142, y + 175, 125, 135, 111)
    pico2d.draw_circle(left + 13, y + 161, 3, *color, filled=True)
    small, keys = fonts()
    small.draw(left + 26, y + 161, '운하 병원 연결 통로', (236, 230, 210))

    if game.state == 'PLAY' and stage.near_exit(player):
        if stage.bridge_ready:
            pico2d.draw_rectangle(left + 16, y + 177, left + 126, y + 205, 15, 26, 33, filled=True)
            keycap('E', '통로 진입', left + 23, y + 191, small, keys, width=24)
        else:
            small.draw(left + 30, y + 190, '다리 복구 필요', color)


def draw_exit_cut(game):
    elapsed = game.transition_elapsed
    bars = min(34, round(elapsed * 140))
    if bars:
        pico2d.draw_rectangle(0, 0, SCREEN_WIDTH - 1, bars, 6, 12, 19, filled=True)
        pico2d.draw_rectangle(0, SCREEN_HEIGHT - bars, SCREEN_WIDTH - 1, SCREEN_HEIGHT - 1,
                              6, 12, 19, filled=True)
    fade = min(1, max(0, (elapsed - .84) / (game.RESIDENTIAL_EXIT_TIME - .84)))
    if fade:
        with blended():
            pico2d.draw_rectangle(0, 0, SCREEN_WIDTH - 1, SCREEN_HEIGHT - 1,
                                  6, 12, 19, a=round(212 * fade), filled=True)
